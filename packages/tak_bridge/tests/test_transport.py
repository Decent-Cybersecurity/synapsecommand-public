"""All sockets are ephemeral and bound to the loopback interface."""

import asyncio
import contextlib
import os
import socket
import ssl
import xml.etree.ElementTree as ET

import pytest
from synapse_cdm import times

from synapse_tak_bridge import events, wire
from synapse_tak_bridge.messages import TakMessage
from synapse_tak_bridge.transport import Bridge, Endpoint, Mesh

HOST = "127.0.0.1"


def message():
    return events.chat("one", "Lake", "Test", "hello", 45, 4)


def handshake(code, tag, **attrs):
    root = events.envelope("t-x-takp-" + code, "neg-1", 0, 0)
    parent = ET.SubElement(root.find("detail"), "TakControl")
    ET.SubElement(parent, tag, **attrs)
    return wire.xml(root)


async def stop(task):
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


async def exercise_stream(tls, accept):
    records = asyncio.Queue()
    connections = asyncio.Queue()

    async def peer(reader, writer):
        await connections.put((reader, writer))

    ctx, creds = tls or (None, None)
    server = await asyncio.start_server(peer, HOST, 0, ssl=ctx)
    port = server.sockets[0].getsockname()[1]
    bridge = Bridge(
        Endpoint(HOST, port, "tls" if tls else "tcp", "v1" if accept else "auto", creds, timeout=3),
        records.put,
    )
    async with server:
        task = asyncio.create_task(bridge.run())
        try:
            reader, writer = await connections.get()
            if tls:
                assert writer.get_extra_info("peercert")
            writer.write(handshake("v", "TakProtocolSupport", version="1"))
            request = wire.parse(await wire.read_frame(reader, False))
            assert request.get("uid") == "neg-1"
            assert request.find("./detail/TakControl/TakRequest").get("version") == "1"
            await bridge.send(message())
            with pytest.raises(asyncio.TimeoutError):
                await asyncio.wait_for(reader.read(1), 0.05)
            packet = wire.frame(message(), binary=accept)
            response = handshake("r", "TakResponse", status=str(accept).lower())
            writer.write(response + packet[:3])
            await writer.drain()
            writer.write(packet[3:] + packet)
            assert events.incoming(await wire.read_frame(reader, accept))["text"] == "hello"
            for _ in range(2):
                assert (await records.get())["text"] == "hello"
            await bridge.outbox.join()
            writer.close()
            await writer.wait_closed()
            reader, writer = await connections.get()
            writer.write(message())
            assert (await records.get())["kind"] == "chat"
            writer.close()
            await writer.wait_closed()
        finally:
            await stop(task)


def test_mutual_tls_negotiation_and_reconnect(certificates):
    asyncio.run(asyncio.wait_for(exercise_stream(certificates, True), 10))


def test_tcp_refusal_resumes_xml():
    asyncio.run(asyncio.wait_for(exercise_stream(None, False), 10))


def text(value):
    return events.chat("one", "Lake", "Test", value, 45, 4)


def framed(payload):
    size = len(payload)
    assert 128 <= size < 16384
    return bytes([0xBF, 0x80 | size & 0x7F, size >> 7]) + payload


def extended():
    msg = TakMessage.FromString(wire.encode(text("extended")))
    msg.cotEvent.detail.extensionDetails.add(extensionId=7, data=b"new")
    return msg.SerializeToString()


async def against(serve, wanted, **options):
    """Run a bridge against serve(reader, writer, bridge, number) until `wanted` records arrive."""
    records, writers = asyncio.Queue(), []

    async def peer(reader, writer):
        writers.append(writer)
        with contextlib.suppress(EOFError, OSError):
            await serve(reader, writer, bridge, len(writers))

    server = await asyncio.start_server(peer, HOST, 0)
    async with server:
        port = server.sockets[0].getsockname()[1]
        bridge = Bridge(Endpoint(HOST, port, "tcp", **options), records.put)
        task = asyncio.create_task(bridge.run())
        try:
            got = [await records.get() for _ in range(wanted)]
            return got, len(writers), bridge
        finally:
            await stop(task)
            for writer in writers:
                writer.close()


async def upgrade(reader, writer):
    writer.write(handshake("v", "TakProtocolSupport", version="1"))
    assert wire.parse(await wire.read_frame(reader, False)).get("type") == "t-x-takp-q"
    writer.write(handshake("r", "TakResponse", status="true"))


@pytest.mark.parametrize(
    "between,discarded",
    [
        (b"\r\n", 0),
        (b"<?xml version='1.0'?>\n<event uid='x'><open></event>", 1),
        (b"<event>\xff</event>", 1),
        (b"<event type='a-f-G'></event>", 1),
        (text("bad").replace(b'lat="45"', b'lat="95"'), 1),
    ],
    ids=["newline", "malformed", "not-utf8", "no-uid", "out-of-range"],
)
def test_xml_stream_outlives_a_bad_event(between, discarded):
    async def serve(reader, writer, bridge, number):
        writer.write(text("before") + between + text("after"))

    got, connections, bridge = asyncio.run(asyncio.wait_for(against(serve, 2), 10))
    assert [r["text"] for r in got] == ["before", "after"]
    assert connections == 1 and bridge.discarded == discarded


@pytest.mark.parametrize(
    "between,expected,discarded",
    [
        (b"\xff" * 200, ["before", "after"], 1),
        (extended(), ["before", "extended", "after"], 0),
    ],
    ids=["undecodable", "unknown-extension"],
)
def test_v1_stream_outlives_a_bad_message(between, expected, discarded):
    async def serve(reader, writer, bridge, number):
        await upgrade(reader, writer)
        for payload in (wire.encode(text("before")), between, wire.encode(text("after"))):
            writer.write(framed(payload))

    got, connections, bridge = asyncio.run(asyncio.wait_for(against(serve, len(expected)), 10))
    assert [r["text"] for r in got] == expected
    assert connections == 1 and bridge.discarded == discarded


def test_a_broken_v1_frame_still_ends_the_connection_and_the_next_one_stays_in_xml():
    # Without a frame boundary there is no next message to resume at.
    async def serve(reader, writer, bridge, number):
        if number == 1:
            await upgrade(reader, writer)
            writer.write(b"no frame here")
            await reader.read()
        writer.write(handshake("v", "TakProtocolSupport", version="1"))
        try:
            await asyncio.wait_for(reader.read(1), 0.3)
        except TimeoutError:
            writer.write(text("xml"))
        else:
            writer.write(text("asked for v1 again"))

    got, connections, _ = asyncio.run(asyncio.wait_for(against(serve, 1), 10))
    assert got[0]["text"] == "xml" and connections == 2


def test_negotiation_waits_the_minute_the_protocol_requires():
    assert Endpoint(HOST, 8089).negotiation >= 60

    async def serve(reader, writer, bridge, number):
        writer.write(handshake("v", "TakProtocolSupport", version="1"))
        await wire.read_frame(reader, False)
        await asyncio.sleep(0.5)  # longer than the network timeout below
        writer.write(handshake("r", "TakResponse", status="true"))
        writer.write(framed(wire.encode(text("late answer"))))

    got, connections, _ = asyncio.run(asyncio.wait_for(against(serve, 1, timeout=0.2), 10))
    assert got[0]["text"] == "late answer" and connections == 1


@pytest.mark.parametrize("protocol", ["auto", "v1"])
def test_an_unanswered_upgrade_makes_only_the_next_auto_connection_xml(protocol):
    seen = asyncio.Queue()

    async def serve(reader, writer, bridge, number):
        writer.write(handshake("v", "TakProtocolSupport", version="1"))
        if number == 2:
            writer.write(text("still receiving"))
            await asyncio.sleep(0.1)
            await bridge.send(text("outgoing"))
        seen.put_nowait(wire.parse(await wire.read_frame(reader, False)).get("type"))
        if number == 2 and protocol == "auto":
            writer.close()
            return
        await reader.read()

    async def exercise():
        task = asyncio.create_task(against(serve, 2, protocol=protocol, negotiation=0.3))
        try:
            return [await seen.get() for _ in range(3)]
        finally:
            await stop(task)

    kinds = asyncio.run(asyncio.wait_for(exercise(), 15))
    middle = "b-t-f" if protocol == "auto" else "t-x-takp-q"
    assert kinds == ["t-x-takp-q", middle, "t-x-takp-q"]


def test_a_failed_connection_attempt_does_not_use_up_the_xml_connection(monkeypatch):
    async def refuse(*args, **kwargs):
        raise ConnectionRefusedError

    bridge = Bridge(Endpoint(HOST, 8087, "tcp"), None)
    bridge._unproven = True
    monkeypatch.setattr(asyncio, "open_connection", refuse)
    with pytest.raises(ConnectionRefusedError):
        asyncio.run(bridge._session(None))
    assert bridge._unproven


def test_untrusted_server_fails_closed(certificates):
    async def exercise():
        ctx, _ = certificates
        server = await asyncio.start_server(lambda r, w: w.close(), HOST, 0, ssl=ctx)
        async with server:
            port = server.sockets[0].getsockname()[1]
            bridge = Bridge(Endpoint(HOST, port), asyncio.Queue().put)
            with pytest.raises(ssl.SSLCertVerificationError):
                await bridge.run()
            assert not bridge.connected.is_set()

    asyncio.run(asyncio.wait_for(exercise(), 5))


@pytest.mark.parametrize("version", ["xml", "v1", "auto"])
def test_udp_loopback(version):
    async def exercise():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as peer:
            peer.setblocking(False)
            peer.bind((HOST, 0))
            port = peer.getsockname()[1]
            records = asyncio.Queue()
            bridge = Bridge(
                Endpoint(HOST, port, "udp", version, interface=HOST, bind_port=0), records.put
            )
            task = asyncio.create_task(bridge.run())
            try:
                await bridge.send(message())
                loop = asyncio.get_running_loop()
                if version != "xml":
                    ctl, _ = await loop.sock_recvfrom(peer, 65535)
                    assert wire.decode(ctl[3:])[1] == ("synapse-bridge", 1, 1)
                data, address = await loop.sock_recvfrom(peer, 65535)
                assert data.startswith(wire.MESH) == (version != "xml")
                await loop.sock_sendto(peer, b"bad", address)
                await loop.sock_sendto(peer, data, address)
                assert (await records.get())["text"] == "hello"
            finally:
                await stop(task)

    asyncio.run(asyncio.wait_for(exercise(), 5))


def test_mesh_tracks_legacy_and_control_expiration():
    mesh = Mesh("me")
    cot = wire.xml(events.envelope("a-u-G", "peer", 20, 10, now=times.utc_now()))
    mesh.observe(cot, 1)
    assert not mesh.version(2)
    mesh.observe(wire.control_frame("peer"), 3)
    assert mesh.version(4)
    mesh.observe(cot, 5)
    assert mesh.version(6)
    assert not mesh.version(124)
    assert mesh.version(400)


def test_auth_precedes_traffic_and_heartbeats_stay_out_of_records(certificates):
    async def exercise():
        ctx, creds = certificates
        connections, records = asyncio.Queue(), asyncio.Queue()
        server = await asyncio.start_server(
            lambda r, w: connections.put_nowait((r, w)), HOST, 0, ssl=ctx
        )
        async with server:
            ep = Endpoint(
                HOST,
                server.sockets[0].getsockname()[1],
                credentials=creds,
                login=("sample", "test&<>"),
                heartbeat=0.1,
                timeout=2,
            )
            assert "test&" not in repr(ep)
            bridge = Bridge(ep, records.put)
            await bridge.send(message())
            task = asyncio.create_task(bridge.run())
            try:
                reader, writer = await connections.get()
                auth = wire.parse(await reader.readuntil(b"</auth>"), "auth").find("cot")
                assert auth.attrib == {"uid": ep.uid, "username": "sample", "password": "test&<>"}
                assert wire.parse(await wire.read_frame(reader, False)).get("type") == "b-t-f"
                ping = wire.parse(await wire.read_frame(reader, False))
                assert ping.get("type") == "t-x-c-t"
                ping.set("type", "t-x-c-t-r")
                writer.write(wire.xml(ping) + message())
                assert (await records.get())["kind"] == "chat"
                writer.close()
                await writer.wait_closed()
            finally:
                await stop(task)

    asyncio.run(asyncio.wait_for(exercise(), 6))


def test_plaintext_login_is_refused():
    with pytest.raises(ValueError, match="TLS"):
        Endpoint(HOST, 8087, "tcp", login=("sample", "test"))


@pytest.mark.skipif(os.name != "posix", reason="POSIX SIGINT exit code")
def test_cli_can_interrupt_while_waiting_for_another_record():
    import json
    import signal
    import subprocess
    import sys
    from pathlib import Path

    with socket.socket() as server:
        server.bind((HOST, 0))
        server.listen()
        server.settimeout(30)
        package = Path(__file__).resolve().parents[1]
        paths = [str(package), str(package.parent / "cdm"), os.getenv("PYTHONPATH", "")]
        # A shell starts a background job with SIGINT ignored, and a child inherits that. Python
        # then installs no KeyboardInterrupt handler, so the signal sent below would be lost.
        # The console case is the one under test: a handler held here is the default in the child.
        inherited = signal.signal(signal.SIGINT, signal.default_int_handler)
        try:
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "synapse_tak_bridge.cli",
                    "connect",
                    HOST,
                    str(server.getsockname()[1]),
                    "--transport",
                    "tcp",
                    "--protocol",
                    "xml",
                    "--send-stdin",
                    "--heartbeat",
                    "0",
                ],
                env={**os.environ, "PYTHONPATH": os.pathsep.join(paths)},
                stdin=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
        finally:
            signal.signal(signal.SIGINT, inherited)
        try:
            with server.accept()[0] as peer:
                peer.settimeout(10)
                msg = {
                    "kind": "chat",
                    "sender": "demo",
                    "callsign": "Lake",
                    "room": "Test",
                    "text": "CLI test",
                    "lat": 0,
                    "lon": 0,
                }
                proc.stdin.write(json.dumps(msg).encode() + b"\n")
                proc.stdin.flush()
                data = b""
                while b"</event>" not in data:
                    part = peer.recv(8192)
                    assert part
                    data += part
                assert events.incoming(data)["text"] == msg["text"]
                # Keep stdin open so the console reader is still waiting when interrupted.
                proc.send_signal(signal.SIGINT)
                assert proc.wait(timeout=10) == 130, proc.stderr.read()
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.communicate(timeout=10)


def test_sustained_v1_loopback(certificates):
    """Ordered end-to-end delivery through a deliberately small queue."""
    import time

    duration = int(os.getenv("TAK_SOAK_SECONDS", "0"))
    assert 0 <= duration <= 86400

    async def run():
        context, credentials = certificates
        accepted = asyncio.Queue()
        server = await asyncio.start_server(
            lambda r, w: accepted.put_nowait((r, w)), HOST, 0, ssl=context
        )
        addr = server.sockets[0].getsockname()
        received = 0
        complete = asyncio.Event()

        async def consume(record):
            nonlocal received
            assert record["text"] == str(received)
            received += 1
            if received % 128 == 0:
                complete.set()

        endpoint = Endpoint(*addr, "tls", "v1", credentials)
        bridge = Bridge(endpoint, consume, capacity=8)
        async with server:
            task = asyncio.create_task(bridge.run())
            writer = None
            try:
                reader, writer = await accepted.get()
                writer.write(handshake("v", "TakProtocolSupport", version="1"))
                assert wire.parse(await wire.read_frame(reader, False)).get("type") == "t-x-takp-q"
                writer.write(handshake("r", "TakResponse", status="true"))
                start = time.monotonic()
                sent = 0
                while not sent or time.monotonic() - start < duration:
                    complete.clear()

                    async def echo():
                        for _ in range(128):
                            data = await wire.read_frame(reader, True)
                            writer.write(wire.frame(data, binary=True))
                            await writer.drain()

                    async with asyncio.TaskGroup() as group:
                        group.create_task(echo())
                        for _ in range(128):
                            await bridge.send(
                                events.chat("sender", "Demo", "Room", str(sent), 1, 2)
                            )
                            sent += 1
                    await bridge.outbox.join()
                    await complete.wait()
                    assert received == sent
                print(
                    f"v1 mutual TLS: {received} ordered round trips in {time.monotonic() - start:.2f}s"
                )
            finally:
                if writer:
                    writer.close()
                await stop(task)
                if writer:
                    await writer.wait_closed()

    asyncio.run(asyncio.wait_for(run(), duration + 30))
