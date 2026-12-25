"""A loopback AMQP 1.0 peer for one connection.

The TLS side is Python's `ssl` and demands a client certificate. The SASL exchange is written
from OASIS AMQP 1.0 part 5 (5.3), octet by octet, so the bridge's SASL is not judged by the
library it uses. After it, Proton's engine plays the sending container.
"""

import socket
import ssl
import threading
import time

from proton import Condition, Connection, Delivery, Endpoint, Link, Transport

SASL_HEADER = b"AMQP\x03\x01\x00\x00"
OUTCOMES = {
    Delivery.ACCEPTED: "accepted",
    Delivery.REJECTED: "rejected",
    Delivery.RELEASED: "released",
}


def sasl_frame(descriptor: int, fields: bytes, count: int) -> bytes:
    body = b"\x00\x53" + bytes([descriptor, 0xC0, len(fields) + 1, count]) + fields
    return (len(body) + 8).to_bytes(4, "big") + b"\x02\x01\x00\x00" + body


def symbol(text: str) -> bytes:
    return b"\xa3" + bytes([len(text)]) + text.encode("ascii")


def message(payload: bytes, content_type: str | None = None, extra: bytes = b"") -> bytes:
    """An AMQP message with one data section, written by hand from part 3."""
    properties = b""
    if content_type is not None:
        fields = b"\x40" * 6 + symbol(content_type)
        properties = b"\x00\x53\x73\xc0" + bytes([len(fields) + 1, 7]) + fields
    data = b"\x00\x53\x75\xb0" + len(payload).to_bytes(4, "big") + payload
    return extra + properties + data


class Peer(threading.Thread):
    """Sends `messages` to the first link that attaches, and records what came back."""

    def __init__(self, certificate, ca_file: str, messages=(), **options) -> None:
        super().__init__(daemon=True)
        _, cert_file, key_file = certificate
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(cert_file, key_file)
        self.context.load_verify_locations(ca_file)
        self.context.verify_mode = ssl.CERT_REQUIRED
        if "maximum_version" in options:
            self.context.maximum_version = options["maximum_version"]
        self.messages = list(messages)
        self.mechanisms = options.get("mechanisms", ("ANONYMOUS",))
        self.accepts = options.get("accepts")
        self.options = options
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        self.client_subject = self.sasl_init = self.failure = self.tls_version = None
        self.attach: dict = {}
        self.outcomes: dict[int, tuple] = {}
        self.link_error = None
        self.octets_received = b""
        self.credit_seen = 0
        self.half_sent = None
        self.finished = threading.Event()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *_):
        self.finished.set()
        self.listener.close()
        self.join(10)
        assert not self.is_alive(), "the loopback peer did not end"

    def run(self) -> None:
        try:
            raw, _ = self.listener.accept()
        except OSError:
            return
        raw.settimeout(10)
        sock = self.context.wrap_socket(raw, server_side=True, do_handshake_on_connect=False)
        try:
            try:
                sock.do_handshake()
            except (ssl.SSLError, OSError) as exc:
                self.failure = type(exc).__name__
                self._linger(sock)
                return
            self.tls_version = sock.version()
            self.client_subject = dict(pair[0] for pair in sock.getpeercert()["subject"])
            if self.options.get("silent"):
                self.finished.wait(10)
                return
            if self._sasl(sock) and not self.options.get("hang_up"):
                self._amqp(sock)
        except OSError as exc:
            self.failure = self.failure or type(exc).__name__
        finally:
            sock.close()

    def _linger(self, sock) -> None:
        """Let the client read the TLS alert before the socket is gone."""
        try:
            socket.socket.shutdown(sock, socket.SHUT_WR)
            while socket.socket.recv(sock, 4096):
                pass
        except OSError:
            pass

    def _exactly(self, sock, count: int) -> bytes:
        octets = b""
        while len(octets) < count:
            chunk = sock.recv(count - len(octets))
            if not chunk:
                raise ConnectionError("the bridge closed the connection")
            octets += chunk
        return octets

    def _sasl(self, sock) -> bool:
        if self.options.get("skip_sasl"):
            # The AMQP header and an open frame at once, as a peer without a SASL layer would.
            opening = b"\x00\x53\x10\xc0\x04\x01\xa1\x01p"
            frame = (len(opening) + 8).to_bytes(4, "big") + b"\x02\x00\x00\x00" + opening
            sock.sendall(b"AMQP\x00\x01\x00\x00" + frame)
            while sock.recv(4096):
                pass
            return False
        assert self._exactly(sock, 8) == SASL_HEADER
        names = b"".join(symbol(name)[1:] for name in self.mechanisms)
        array = b"\xe0" + bytes([len(names) + 2, len(self.mechanisms), 0xA3]) + names
        sock.sendall(SASL_HEADER + sasl_frame(0x40, array, 1))
        size = int.from_bytes(self._exactly(sock, 4), "big")
        self.sasl_init = self._exactly(sock, size - 4)[4:]
        granted = self.accepts is None or self.accepts in self.sasl_init
        sock.sendall(sasl_frame(0x44, b"\x50" + (b"\x00" if granted else b"\x01"), 1))
        return granted

    def _amqp(self, sock) -> None:
        transport = Transport(Transport.SERVER)
        transport.max_frame_size = 16 * 1024
        connection = Connection()
        connection.container = "loopback-peer"
        transport.bind(connection)
        self.waiting = list(enumerate(self.messages))
        self.deliveries: dict[int, Delivery] = {}
        while not transport.closed:
            self._answer(connection)
            if self.options.get("freeze") and self.attach and not transport.pending():
                self.finished.wait(10)
                return
            while (count := transport.pending()) > 0:
                transport.pop(sock.send(transport.peek(count)))
            sock.settimeout(0.02)
            try:
                octets = sock.recv(65536)
                if not octets:
                    return
                self.octets_received += octets
                transport.push(octets)
            except TimeoutError:
                pass
            transport.tick(time.monotonic())
            if self.finished.is_set():
                return

    def _answer(self, connection) -> None:
        local, remote = Endpoint.LOCAL_UNINIT, Endpoint.REMOTE_ACTIVE
        if connection.state & local and connection.state & remote:
            connection.open()
        session = connection.session_head(local | remote)
        if session:
            session.open()
        link = connection.link_head(local | remote)
        if link:
            self._attached(link)
        link = connection.link_head(Endpoint.LOCAL_ACTIVE | remote)
        if link and link.source.address is not None:
            self._send(link)
        for index, delivery in list(self.deliveries.items()):
            if delivery.updated and delivery.settled:
                state = delivery.remote
                condition = getattr(state, "condition", None)
                self.outcomes[index] = (
                    OUTCOMES[delivery.remote_state],
                    condition and condition.name,
                    condition and condition.description,
                )
                delivery.settle()
                del self.deliveries[index]
        for find in (connection.link_head, connection.session_head):
            endpoint = find(Endpoint.LOCAL_ACTIVE | Endpoint.REMOTE_CLOSED)
            if endpoint:
                if isinstance(endpoint, Link) and endpoint.remote_condition:
                    self.link_error = endpoint.remote_condition.name
                endpoint.close()
        if connection.state & Endpoint.LOCAL_ACTIVE and connection.state & Endpoint.REMOTE_CLOSED:
            connection.close()

    def _attached(self, link) -> None:
        self.attach = {
            "address": link.remote_source.address,
            "max_message_size": link.remote_max_message_size,
            "snd_settle_mode": link.remote_snd_settle_mode,
            "is_sender": link.is_sender,
        }
        link.snd_settle_mode = self.options.get("snd_settle_mode", Link.SND_UNSETTLED)
        if self.options.get("refuse_attach"):
            link.open()
            link.condition = Condition("amqp:not-found", "no such node")
            link.close()
            return
        link.source.address = link.remote_source.address
        link.open()

    def _send(self, link) -> None:
        self.credit_seen = max(self.credit_seen, link.credit + len(self.deliveries))
        if self.half_sent is not None:
            self.half_sent.abort()
            self.half_sent = None
            return
        while self.waiting and link.credit > 0:
            index, octets = self.waiting.pop(0)
            delivery = link.delivery(str(index))
            link.send(octets)
            if self.options.get("never_complete"):
                self.waiting.clear()
                return
            if self.options.get("abort_first") and index == 0:
                # Half of it now; the next turn of the loop aborts it.
                self.half_sent = delivery
                return
            link.advance()
            if self.options.get("settled"):
                delivery.settle()
            else:
                self.deliveries[index] = delivery
        if self.options.get("end_after_sending") and not self.waiting and not self.deliveries:
            ended = link if self.options["end_after_sending"] == "link" else link.connection
            ended.condition = Condition("amqp:not-allowed", "maintenance")
            ended.close()
