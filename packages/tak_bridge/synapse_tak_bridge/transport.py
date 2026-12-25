"""Outbound server connections and IPv4 mesh transport. The caller owns the event loop."""

import asyncio
import contextlib
import ipaddress
import logging
import socket
import ssl
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from synapse_cdm import times

from . import wire
from .events import Lifecycle, envelope, incoming
from .outbox import Outbox

LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class Credentials:
    ca: str | None = None
    cert: str | None = None
    key: str | None = None
    password: str | None = field(default=None, repr=False)

    def context(self):
        ctx = ssl.create_default_context(cafile=self.ca)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        if self.key and not self.cert:
            raise ValueError("client key requires a certificate")
        if self.cert:
            ctx.load_cert_chain(self.cert, self.key, password=self.password or "")
        return ctx


@dataclass(frozen=True)
class Endpoint:
    host: str
    port: int
    transport: str = "tls"
    protocol: str = "auto"
    credentials: Credentials | None = None
    interface: str = "0.0.0.0"
    bind_port: int | None = None
    uid: str = "synapse-bridge"
    timeout: float = 15.0
    login: tuple[str, str] | None = field(default=None, repr=False)
    heartbeat: float = 15.0
    # protocol.txt requires a client to wait at least one minute for the answer to its request.
    negotiation: float = 60.0

    def __post_init__(self):
        if self.transport not in ("tls", "tcp", "udp") or self.protocol not in (
            "auto",
            "xml",
            "v1",
        ):
            raise ValueError("invalid TAK transport or protocol")
        if not self.uid or not 0 <= self.heartbeat <= 3600:
            raise ValueError("invalid client UID or heartbeat interval")
        if self.login is not None and (self.transport != "tls" or not all(self.login)):
            raise ValueError("server login requires TLS, a username and a password")
        if self.transport != "tls" and self.credentials:
            raise ValueError("certificates require TLS")
        if not self.host or not 1 <= self.port <= 65535 or not 0 < self.timeout <= 3600:
            raise ValueError("invalid host, port or timeout")
        if not 0 < self.negotiation <= 3600:
            raise ValueError("invalid negotiation timeout")
        if self.transport == "udp":
            ipaddress.IPv4Address(self.host)
            ipaddress.IPv4Address(self.interface)
            if not self.uid or self.bind_port is not None and not 0 <= self.bind_port <= 65535:
                raise ValueError("invalid mesh UID or bind port")


def _event(data):
    try:
        root = wire.parse(data)
    except ValueError as exc:
        raise wire.BadMessage("malformed CoT event") from exc
    if not root.get("uid"):
        raise wire.BadMessage("missing CoT uid")
    return root


class Mesh:
    """Keep advertised protocol ranges for 120s, falling back to last observed encoding."""

    def __init__(self, uid):
        self.uid = uid
        self.peers = {}

    def observe(self, data, now):
        binary = data.startswith(wire.MESH)
        event, control = wire.decode(data[len(wire.MESH) :]) if binary else (data, None)
        if event:
            root = wire.parse(event)
            stamps = wire.validate(root)
            uid = root.get("uid")
            if uid != self.uid:
                until = now + max(0, (stamps["stale"] - times.utc_now()).total_seconds())
                self._update(uid, now, binary, until)
        if control and control[0] != self.uid:
            uid, lo, hi = control
            if not uid or lo > hi:
                raise ValueError("invalid TAK mesh announcement")
            self._update(uid, now, True, now + 120, lo <= 1 <= hi)
        return event

    def _update(self, uid, now, binary, until, supported=None):
        if uid not in self.peers and len(self.peers) >= 4096:
            raise ValueError("mesh peer limit exceeded")
        _, expiry, capable, advertised = self.peers.get(uid, (False, 0, False, 0))
        if supported is not None:
            capable, advertised = supported, now + 120
        self.peers[uid] = binary, max(until, expiry), capable, advertised

    def version(self, now):
        self.peers = {k: v for k, v in self.peers.items() if v[1] > now}
        return all(
            capable if advertised > now else binary
            for binary, _, capable, advertised in self.peers.values()
        )


class Bridge:
    """A finite outbox with backpressure, one connection and one consumer."""

    def __init__(self, endpoint, receive, *, synthetic=True, capacity=128, outbox=None):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.endpoint, self.receive, self.synthetic = endpoint, receive, synthetic
        self.lifecycle = Lifecycle()
        self.outbox = (
            asyncio.Queue(capacity) if outbox is None else Outbox(outbox, endpoint, capacity)
        )
        self.connected = asyncio.Event()
        self.pending = None
        self.discarded = 0
        self._unproven = False

    def close(self):
        if isinstance(self.outbox, Outbox):
            self.outbox.close()

    async def send(self, data):
        stamps = wire.validate(wire.parse(data))
        if stamps["stale"] <= times.utc_now():
            raise ValueError("expired outbound event")
        if self.endpoint.protocol == "v1":
            wire.encode(data)
        await self.outbox.put(bytes(data))

    def _discard(self):
        self.discarded += 1
        LOG.warning("discarded invalid CoT event (%d since start)", self.discarded)

    async def _dispatch(self, data):
        try:
            record = incoming(data, synthetic=self.synthetic)
            accepted = self.lifecycle.accept(record, times.utc_now())
        except (ValueError, TypeError, OverflowError, KeyError):
            self._discard()
            return
        if "undecoded_extensions" in record:
            LOG.warning("CoT event incompletely decoded, unknown binary detail extension")
        if accepted:
            # A consumer exception is an application error. Reconnecting to the
            # server cannot repair it and would suppress the failed delivery.
            try:
                await self.receive(record)
            except Exception as exc:
                raise RuntimeError("TAK record consumer failed") from exc

    async def _expire(self):
        while True:
            await asyncio.sleep(1)
            for record in self.lifecycle.expire(times.utc_now()):
                await self.receive(record)

    async def run(self):
        timer = asyncio.create_task(self._expire())
        client = asyncio.create_task(
            self._udp() if self.endpoint.transport == "udp" else self._reconnect()
        )
        try:
            done, _ = await asyncio.wait((timer, client), return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        finally:
            self.connected.clear()
            for task in (timer, client):
                task.cancel()
            await asyncio.gather(timer, client, return_exceptions=True)

    async def _reconnect(self):
        delay = 1
        while True:
            started = time.monotonic()
            ep = self.endpoint
            ctx = (ep.credentials or Credentials()).context() if ep.transport == "tls" else None
            try:
                await self._session(ctx)
            except (ssl.SSLCertVerificationError, FileNotFoundError, PermissionError):
                raise
            except (OSError, EOFError, asyncio.LimitOverrunError, ValueError) as exc:
                LOG.warning("TAK stream disconnected (%s)", type(exc).__name__)
            finally:
                self.connected.clear()
            if time.monotonic() - started > 30:
                delay = 1
            await asyncio.sleep(delay)
            delay = min(30, delay * 2)

    async def _session(self, ctx):
        ep = self.endpoint
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(ep.host, ep.port, ssl=ctx, limit=wire.MAX_SIZE), ep.timeout
        )
        # An upgrade is proven by its first v1 message, or settled by a refusal. If the last
        # connection ended before that, this one stays in XML and the one after it tries again.
        upgrade = ep.protocol == "v1" or (ep.protocol == "auto" and not self._unproven)
        self._unproven = False
        binary = False
        offered = False
        waiting = None
        deadline = time.monotonic() + ep.negotiation if ep.protocol == "v1" else None
        rx = tx = None

        async def write(data):
            writer.write(data)
            await asyncio.wait_for(writer.drain(), ep.timeout)

        try:
            if ep.login:
                auth = ET.Element("auth")
                ET.SubElement(auth, "cot", uid=ep.uid, username=ep.login[0], password=ep.login[1])
                await write(ET.tostring(auth, encoding="utf-8", xml_declaration=True))
            self.connected.set()
            next_ping = time.monotonic() + ep.heartbeat
            ping_sent = False
            while True:
                if rx is None:
                    rx = asyncio.create_task(wire.read_frame(reader, binary))
                ready = not waiting and (binary or ep.protocol != "v1")
                if ready and tx is None and self.pending is None:
                    tx = asyncio.create_task(self.outbox.get())
                tasks = {rx}
                if ready and tx is not None:
                    tasks.add(tx)
                now = time.monotonic()
                if deadline is not None and now >= deadline:
                    raise TimeoutError("TAK negotiation timed out")
                timeout = None if deadline is None else deadline - now
                if ready and ep.heartbeat:
                    if now >= next_ping and not rx.done():
                        if ping_sent:
                            raise TimeoutError("no response to TAK heartbeat")
                        ping = envelope("t-x-c-t", ep.uid + "-ping", 0, 0, how="m-g", lifetime=10)
                        await write(wire.frame(wire.xml(ping), binary=binary))
                        ping_sent = True
                        next_ping = now + ep.timeout
                    timeout = max(0, next_ping - now)
                if ready and self.pending is not None:
                    timeout = 0
                done, _ = await asyncio.wait(
                    tasks, timeout=timeout, return_when=asyncio.FIRST_COMPLETED
                )
                if not done and deadline is not None:
                    raise TimeoutError("TAK negotiation timed out")
                if rx in done:
                    received, rx = rx, None
                    next_ping = time.monotonic() + ep.heartbeat
                    ping_sent = False
                    try:
                        data = received.result()
                        root = None if data is None else _event(data)
                    except wire.BadMessage:
                        self._discard()
                        continue
                    if binary:
                        self._unproven = False
                    if data is not None:
                        kind = root.get("type")
                        if kind == "t-x-takp-v" and not offered and upgrade:
                            offered = True
                            if (
                                root.find("./detail/TakControl/TakProtocolSupport[@version='1']")
                                is not None
                            ):
                                waiting = root.get("uid")
                                req = envelope("t-x-takp-q", waiting, 0, 0, how="m-g")
                                ctl = ET.SubElement(req.find("detail"), "TakControl")
                                ET.SubElement(ctl, "TakRequest", version="1")
                                deadline = time.monotonic() + ep.negotiation
                                self._unproven = True
                                await write(wire.xml(req))
                                continue
                        elif kind == "t-x-takp-r" and waiting:
                            reply = root.find("./detail/TakControl/TakResponse")
                            if (
                                root.get("uid") != waiting
                                or reply is None
                                or reply.get("status") not in ("true", "false")
                            ):
                                raise ValueError("unexpected TAK negotiation response")
                            binary = reply.get("status") == "true"
                            if not binary and ep.protocol == "v1":
                                raise ValueError("server refused required v1")
                            self._unproven = binary
                            waiting = deadline = None
                            continue
                        elif kind == "t-x-c-t" and ready:
                            pong = envelope(
                                "t-x-c-t-r", root.get("uid"), 0, 0, how="m-g", lifetime=10
                            )
                            await write(wire.frame(wire.xml(pong), binary=binary))
                        elif kind not in ("t-x-takp-r", "t-x-takp-v", "t-x-c-t-r", "t-x-c-t"):
                            await self._dispatch(data)
                if ready and tx in done:
                    self.pending, tx = tx.result(), None
                if ready and self.pending is not None:
                    try:
                        data = self._encode(binary, False)
                    except ValueError:
                        LOG.warning("discarded expired or unrepresentable outbound message")
                    else:
                        await write(data)
                    await self._sent()
        finally:
            if tx is not None and tx.done() and not tx.cancelled():
                self.pending = tx.result()
            tasks = [t for t in (rx, tx) if t is not None]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            writer.close()
            with contextlib.suppress(OSError, TimeoutError):
                await asyncio.wait_for(writer.wait_closed(), ep.timeout)

    def _encode(self, binary, mesh):
        root = wire.parse(self.pending)
        if times.parse(root.get("stale")) <= times.utc_now():
            raise ValueError("expired outbound event")
        return wire.frame(self.pending, binary=binary, mesh=mesh)

    async def _sent(self):
        if isinstance(self.outbox, Outbox):
            await self.outbox.acknowledge()
        else:
            self.outbox.task_done()
        self.pending = None

    async def _udp(self):
        ep = self.endpoint
        loop = asyncio.get_running_loop()
        dest = (ep.host, ep.port)
        mesh = Mesh(ep.uid)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setblocking(False)
            multicast = ipaddress.IPv4Address(ep.host).is_multicast
            if multicast:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # The wildcard bind for multicast is deliberate. This one socket also sends, and
            # bound to the group address it cannot: macOS refuses the send with EADDRNOTAVAIL
            # (measured 2026-12-25), and datagrams addressed to this host no longer arrive. The
            # group is joined on ep.interface only, but the port does accept a datagram sent
            # directly to any address of this host. Every datagram passes the same size and
            # format checks, and UDP carries no sender authentication on any bind.
            sock.bind(
                (
                    "" if multicast else ep.interface,
                    ep.port if ep.bind_port is None else ep.bind_port,
                )
            )
            if multicast:
                iface = socket.inet_aton(ep.interface)
                sock.setsockopt(
                    socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton(ep.host) + iface
                )
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, iface)
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 0)
            self.connected.set()
            advertised = None
            due = 0
            rx = tx = None
            try:
                while True:
                    now = time.monotonic()
                    common = mesh.version(now)
                    binary = ep.protocol == "v1" or (ep.protocol == "auto" and common)
                    if ep.protocol != "xml" and (advertised != binary or now >= due):
                        await loop.sock_sendto(sock, wire.control_frame(ep.uid), dest)
                        due, advertised = now + 55, binary
                    if rx is None:
                        rx = asyncio.create_task(loop.sock_recvfrom(sock, 65535))
                    if tx is None:
                        tx = asyncio.create_task(self.outbox.get())
                    done, _ = await asyncio.wait(
                        {rx, tx}, timeout=1, return_when=asyncio.FIRST_COMPLETED
                    )
                    if rx in done:
                        packet, _ = rx.result()
                        rx = None
                        try:
                            data = mesh.observe(packet, time.monotonic())
                        except (ValueError, OverflowError):
                            LOG.warning("rejected malformed datagram")
                        else:
                            if data:
                                await self._dispatch(data)
                    if tx in done:
                        self.pending, tx = tx.result(), None
                        try:
                            if ep.protocol == "auto":
                                binary = mesh.version(time.monotonic())
                            packet = self._encode(binary, True)
                            if len(packet) > 65507:
                                raise ValueError("message exceeds UDP payload limit")
                            await loop.sock_sendto(sock, packet, dest)
                        except ValueError:
                            LOG.warning("rejected outbound datagram")
                        await self._sent()
            finally:
                tasks = [t for t in (rx, tx) if t is not None]
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
