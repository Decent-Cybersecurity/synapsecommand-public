"""One connection, one receiving link, one message at a time.

Apache Qpid Proton is used as a protocol engine only: it is given octets and gives octets back.
The socket and the TLS layer are Python's own `ssl`, so the verification rules are the ones in
`tls.py` whatever Proton was compiled with, and no octet reaches Proton outside a verified TLS
session.

A record is handed over before its message is acknowledged:

* translated and handed over: `accepted`
* refused by name and the refusal handed over: `rejected`
* not handed over, for any reason: `released`, and the bridge stops
"""

import logging
import socket
import ssl
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from proton import Condition, Connection, Delivery, Endpoint, Link, ProtonException, SASL, Transport
from synapse_cdm import times

from . import tls
from .config import Config
from .errors import HandoverFailed, LinkFailed
from .payloads import Refusal, Result, provenance, translate

LOG = logging.getLogger(__name__)

CHUNK = 64 * 1024
MAX_FRAME_BYTES = 64 * 1024
#: What Proton may hold for this link before the bridge reads it: the AMQP session window.
SESSION_BYTES = 16 * MAX_FRAME_BYTES
#: The longest one wait for the socket lasts, so a stop request and a deadline are seen.
POLL_SECONDS = 0.5
CLOSE_SECONDS = 5
SIZE_EXCEEDED = "amqp:link:message-size-exceeded"


@dataclass
class Summary:
    translated: int = 0
    refused: int = 0

    @property
    def total(self) -> int:
        return self.translated + self.refused


class Channel:
    """A verified TLS socket with a Proton transport behind it."""

    def __init__(self, sock: ssl.SSLSocket, transport: Transport, send_seconds: float) -> None:
        self.sock, self.transport, self.send_seconds = sock, transport, send_seconds

    def flush(self) -> None:
        while (count := self.transport.pending()) > 0:
            self.sock.settimeout(self.send_seconds)
            try:
                sent = self.sock.send(self.transport.peek(min(count, CHUNK)))
            except OSError as exc:
                raise _socket_failure(exc, "sending") from None
            self.transport.pop(sent)

    def pump(self, wait: float) -> None:
        """Send what is waiting, then read once for at most `wait` seconds.

        The idle clock is read after the socket, so octets that arrived while a record was being
        handed over count as activity.
        """
        self.flush()
        self._raise_transport_error()
        room = self.transport.capacity()
        if room <= 0:
            raise LinkFailed("connection-lost", "the broker ended the AMQP exchange")
        self.sock.settimeout(max(wait, 0.001))
        try:
            octets = self.sock.recv(min(CHUNK, room))
        except TimeoutError:
            octets = None
        except OSError as exc:
            raise _socket_failure(exc, "receiving") from None
        if octets == b"":
            raise LinkFailed("connection-lost", "the broker closed the connection")
        try:
            if octets:
                self.transport.push(octets)
            self.transport.tick(time.monotonic())
        except ProtonException:
            pass  # the transport's own condition, read next, says what was wrong
        self._raise_transport_error()

    def _raise_transport_error(self) -> None:
        condition = self.transport.condition
        if condition is None:
            return
        try:
            self.flush()  # the peer is told why, if it still listens
        except LinkFailed:
            pass
        if self.transport.sasl().outcome not in (None, SASL.OK):
            raise LinkFailed("sasl-refused", "the broker refused the SASL authentication")
        raise LinkFailed("protocol-error", _stated(condition))


def _stated(condition: Condition | None) -> str:
    """A peer's or Proton's error condition, bounded and printable."""
    if condition is None:
        return "no reason was stated"
    return repr(f"{condition.name}: {condition.description or ''}"[:300])


def _socket_failure(exc: OSError, doing: str) -> LinkFailed:
    if isinstance(exc, ssl.SSLCertVerificationError):
        return LinkFailed("server-certificate-refused", exc.verify_message)
    if isinstance(exc, TimeoutError):
        return LinkFailed("timeout", f"{doing} took too long")
    if isinstance(exc, ssl.SSLError):
        return LinkFailed("tls-refused", f"{exc.reason or type(exc).__name__} while {doing}")
    return LinkFailed("connection-lost", f"{type(exc).__name__} while {doing}")


class Consumer:
    """Receives from the configured source until told to stop. Use one instance for one run."""

    def __init__(self, config: Config, *, clock: Callable[[], datetime] = times.utc_now) -> None:
        self.config = config
        self.summary = Summary()
        self._clock = clock
        self._context = tls.client_context(config.tls)
        self._stopping = False
        self._buffer = bytearray()
        self._begun: float | None = None
        self._deadline = 0.0
        self._connection = self._session = self._link = self._channel = None

    def stop(self) -> None:
        """Ask `run` to end after the message it is working on. Safe from a signal handler."""
        self._stopping = True

    def run(
        self,
        handover: Callable[[Result | Refusal], object],
        *,
        max_messages: int | None = None,
        max_seconds: float | None = None,
    ) -> Summary:
        """Hand every record to `handover`, and acknowledge a message only after it returned."""
        ends = None if max_seconds is None else time.monotonic() + max_seconds
        self._connect()
        try:
            self._attach()
            LOG.info("attached to the source")
            while not self._stopping and (max_messages is None or self.summary.total < max_messages):
                if ends is not None and time.monotonic() >= ends:
                    break
                self._grant(max_messages)
                if not self._receive(handover):
                    self._wait()
        finally:
            self._close()
        return self.summary

    # ---------------------------------------------------------------------------- connection

    def _connect(self) -> None:
        config = self.config
        self._deadline = time.monotonic() + config.limits.connect_seconds
        try:
            raw = socket.create_connection(
                (config.host, config.port), timeout=config.limits.connect_seconds
            )
        except (OSError, ValueError) as exc:
            raise LinkFailed("unreachable", f"{type(exc).__name__} while connecting") from None
        try:
            raw.settimeout(max(self._deadline - time.monotonic(), 0.001))
            sock = self._context.wrap_socket(raw, server_hostname=config.host)
        except OSError as exc:
            raw.close()
            raise _socket_failure(exc, "negotiating TLS") from None

        transport = Transport(Transport.CLIENT)
        # Proton can trace frames to stderr on an environment variable, the SASL one included.
        transport.trace(Transport.TRACE_OFF)
        transport.max_frame_size = MAX_FRAME_BYTES
        transport.channel_max = 0
        transport.idle_timeout = config.limits.idle_seconds
        sasl = transport.sasl()
        sasl.allowed_mechs(config.sasl.mechanism)
        # Proton does not see the TLS layer, which is outside it, and would withhold PLAIN.
        sasl.allow_insecure_mechs = True
        self._connection = Connection()
        self._connection.container = config.container_id
        self._connection.hostname = config.host
        if config.sasl.mechanism == "PLAIN":
            self._connection.user = config.sasl.username
            self._connection.password = config.sasl.password
        transport.bind(self._connection)
        self._channel = Channel(sock, transport, config.limits.idle_seconds)

    def _attach(self) -> None:
        connection, limits = self._connection, self.config.limits
        connection.open()
        self._until(connection, "connection")
        session = connection.session()
        session.incoming_capacity = SESSION_BYTES
        session.open()
        link = session.receiver(f"{self.config.container_id}-{uuid.uuid4()}")
        link.source.address = self.config.source.address
        link.snd_settle_mode = Link.SND_UNSETTLED
        link.rcv_settle_mode = Link.RCV_FIRST
        link.max_message_size = limits.max_message_bytes
        link.open()
        self._session, self._link = session, link
        self._until(link, "link")
        if link.remote_source.address is None:
            # The refusal of an attach: an empty source, and a detach that says why.
            while time.monotonic() < self._deadline:
                self._wait()
            raise LinkFailed("link-refused", "the broker attached no source")
        if link.remote_snd_settle_mode == Link.SND_SETTLED:
            raise LinkFailed(
                "link-refused", "the broker settles messages as it sends them, so none is safe"
            )

    def _until(self, endpoint, name: str) -> None:
        while not endpoint.state & Endpoint.REMOTE_ACTIVE:
            if time.monotonic() >= self._deadline:
                raise LinkFailed("timeout", f"the broker did not open the {name} in time")
            self._wait()

    def _wait(self) -> None:
        """One exchange with the broker, then every way it may have ended the link."""
        self._channel.pump(POLL_SECONDS)
        self._check_peer()
        if self._begun is not None:
            if time.monotonic() - self._begun > self.config.limits.delivery_seconds:
                raise LinkFailed("timeout", "a message was not completed in time")

    def _check_peer(self) -> None:
        ends = (("link", self._link), ("session", self._session), ("connection", self._connection))
        for name, endpoint in ends:
            if endpoint is not None and endpoint.state & Endpoint.REMOTE_CLOSED:
                raise LinkFailed(
                    f"{name}-closed",
                    f"the broker ended the {name}: {_stated(endpoint.remote_condition)}",
                )

    # ------------------------------------------------------------------------------ messages

    def _grant(self, max_messages: int | None) -> None:
        """Keep at most `queue_depth` messages outstanding, and never more than will be used."""
        wanted = self.config.limits.queue_depth
        if max_messages is not None:
            wanted = min(wanted, max_messages - self.summary.total)
        # Proton counts a message against the link's credit until the bridge has settled it.
        if (missing := wanted - self._link.credit) > 0:
            self._link.flow(missing)

    def _receive(self, handover) -> bool:
        """Read the current delivery as far as it goes. True when one was finished."""
        delivery = self._link.current
        if delivery is None:
            return False
        if self._begun is None:
            self._begun = time.monotonic()
        if delivery.aborted:
            LOG.warning("the broker aborted a message before it was complete")
            self._settle(delivery, None)
            return True
        while chunk := self._link.recv(CHUNK):
            self._buffer += chunk
            if len(self._buffer) > self.config.limits.max_message_bytes:
                self._refuse_oversize(delivery, handover)
        if delivery.partial:
            return False
        settled = delivery.settled
        outcome = translate(self.config, bytes(self._buffer), self._clock, settled)
        self._hand_over(handover, outcome)
        if isinstance(outcome, Result):
            self._settle(delivery, Delivery.ACCEPTED)
            self.summary.translated += 1
        else:
            LOG.warning("refused a message: %s", outcome.code)
            self._settle(
                delivery,
                Delivery.REJECTED,
                Condition(f"synapse-swim-bridge:{outcome.code}", outcome.text),
            )
            self.summary.refused += 1
        self._channel.flush()
        return True

    def _hand_over(self, handover, outcome: Result | Refusal) -> None:
        try:
            handover(outcome)
        except Exception as exc:
            raise HandoverFailed(
                "handover-failed", "the record was not taken, so its message is released"
            ) from exc

    def _refuse_oversize(self, delivery: Delivery, handover) -> None:
        """The attach stated the largest message, so a larger one ends the link (AMQP 2.7.3)."""
        limit = self.config.limits.max_message_bytes
        text = f"a message is larger than the {limit} bytes this link accepts"
        known = provenance(self.config, self._clock(), None, delivery.settled)
        self._hand_over(handover, Refusal("message-too-large", text, None, known))
        self._settle(delivery, Delivery.REJECTED, Condition(SIZE_EXCEEDED, text))
        self.summary.refused += 1
        self._link.condition = Condition(SIZE_EXCEEDED, text)
        raise LinkFailed("message-too-large", text)

    def _settle(self, delivery: Delivery, state: int | None, condition=None) -> None:
        if state is not None:
            if condition is not None:
                delivery.local.condition = condition
            delivery.update(state)
        delivery.settle()
        self._buffer = bytearray()
        self._begun = None

    def _close(self) -> None:
        """Release what was not handed over, then end the link, the connection and the socket."""
        self._channel.send_seconds = CLOSE_SECONDS
        try:
            if self._link is not None:
                while (delivery := self._link.current) is not None:
                    self._settle(delivery, Delivery.RELEASED)
                self._link.close()
                self._session.close()
            self._connection.close()
            self._channel.flush()
            ends = time.monotonic() + CLOSE_SECONDS
            while not self._connection.state & Endpoint.REMOTE_CLOSED and time.monotonic() < ends:
                self._channel.pump(POLL_SECONDS)
        except (LinkFailed, ProtonException):
            pass  # the link is gone; the broker releases what was not settled
        finally:
            self._channel.sock.close()
