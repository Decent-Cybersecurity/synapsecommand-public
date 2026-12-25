"""Persistence, multi-client interoperability and controlled loopback load."""

import asyncio
import contextlib
import io
import json
import os
import socket
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import timedelta
from pathlib import Path

import pytest
from synapse_cdm import times

from synapse_tak_bridge import cli, events, wire
from synapse_tak_bridge.transport import Bridge, Endpoint

HOST = "127.0.0.1"


def test_process_exit_and_reconnect(tmp_path):
    async def exercise():
        accepted = asyncio.Queue()
        server = await asyncio.start_server(lambda r, w: accepted.put_nowait((r, w)), HOST, 0)
        port = server.sockets[0].getsockname()[1]
        ep = Endpoint(HOST, port, "tcp", "xml")
        folder = tmp_path / "queue"
        package = Path(__file__).resolve().parents[1]
        code = """
import asyncio, os, sys
from synapse_tak_bridge import events
from synapse_tak_bridge.transport import Bridge, Endpoint

async def submit():
    b = Bridge(Endpoint("127.0.0.1", int(sys.argv[1]), "tcp", "xml"), None, outbox=sys.argv[2])
    for text in ("first", "second"):
        await b.send(events.chat("demo", "Demo", "Room", text, 0, 0))
    await b.outbox.get()
    os._exit(0)

asyncio.run(submit())
"""
        async with server:
            await asyncio.to_thread(
                subprocess.run,
                [sys.executable, "-c", code, str(port), str(folder)],
                env={
                    **os.environ,
                    "PYTHONPATH": os.pathsep.join(
                        [str(package), str(package.parent / "cdm"), os.getenv("PYTHONPATH", "")]
                    ),
                },
                check=True,
                timeout=20,
            )
            b = Bridge(ep, None, outbox=folder)
            task = asyncio.create_task(b.run())
            try:
                reader, writer = await accepted.get()
                try:
                    for text in ("first", "second"):
                        assert events.incoming(await wire.read_frame(reader, False))["text"] == text
                    await b.outbox.join()
                finally:
                    writer.close()
                    await writer.wait_closed()
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                b.close()
            again = Bridge(ep, None, outbox=folder)
            try:
                await asyncio.wait_for(again.outbox.join(), 1)
            finally:
                again.close()

    asyncio.run(asyncio.wait_for(exercise(), 30))


def test_exclusive_outbox_and_destination(tmp_path):
    ep = Endpoint(HOST, 8089)
    folder = tmp_path / "queue"
    b = Bridge(ep, None, outbox=folder)
    try:
        with pytest.raises(sqlite3.OperationalError):
            Bridge(ep, None, outbox=folder)
    finally:
        b.close()
    for target in (
        Endpoint(HOST, 8087),
        Endpoint(HOST, 8089, uid="other"),
        Endpoint(HOST, 8089, "tcp"),
    ):
        with pytest.raises(ValueError, match="different endpoint"):
            Bridge(target, None, outbox=folder)


def test_backpressure_and_expiration(tmp_path, monkeypatch):
    async def exercise():
        b = Bridge(Endpoint(HOST, 8089), None, outbox=tmp_path / "queue", capacity=1)
        now = times.utc_now()
        try:
            await b.send(events.chat("demo", "A", "B", "expired", 0, 0, lifetime=2, now=now))
            data = events.chat("demo", "A", "B", "new", 0, 0, now=now)
            with pytest.raises(TimeoutError):
                await asyncio.wait_for(b.send(data), 0.05)
            monkeypatch.setattr(times, "utc_now", lambda: now + timedelta(seconds=3))
            await b.send(data)
            assert await b.outbox.get() == data
            # Reacquiring an unacknowledged item after a failed write must be safe.
            assert await b.outbox.get() == data
            await b.outbox.acknowledge()
            await b.outbox.join()
        finally:
            b.close()

    asyncio.run(asyncio.wait_for(exercise(), 5))


def test_outbox_requires_explicit_sending(tmp_path):
    from synapse_tak_bridge.cli import main

    assert main(["connect", HOST, "8089", "--outbox", str(tmp_path / "queue")]) == 1
    assert not (tmp_path / "queue").exists()


@contextlib.contextmanager
def taky(tmp_path, creds, tls):
    """A local server that is not part of this project."""
    if not (program := os.getenv("TAK_TAKY")):
        pytest.skip("set TAK_TAKY to a local taky executable")
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    config = tmp_path / "taky.conf"
    config.write_text(f"""[taky]
hostname=localhost
bind_ip={HOST}
root_dir={tmp_path}
[cot_server]
port={port}
[ssl]
enabled={tls}
client_cert_required=True
ca={creds.ca}
cert={creds.cert}
key={creds.key}
""")
    with (tmp_path / "taky.log").open("wb") as log:
        process = subprocess.Popen(
            [program, "-c", str(config)], cwd=tmp_path, stdout=log, stderr=subprocess.STDOUT
        )
        try:
            yield port
            assert process.poll() is None
        finally:
            process.terminate()
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=4)


@pytest.mark.parametrize("tls", [False, True])
def test_taky_two_clients(certificates, tmp_path, tls):
    _, creds = certificates

    async def exercise(port):
        q1, q2 = asyncio.Queue(), asyncio.Queue()

        def client(uid, q):
            ep = Endpoint(
                HOST, port, "tls" if tls else "tcp", "xml", creds if tls else None, uid=uid
            )
            return Bridge(ep, q.put)

        a, b = client("client-a", q1), client("client-b", q2)
        tasks = [asyncio.create_task(c.run()) for c in [a, b]]
        try:
            await asyncio.gather(a.connected.wait(), b.connected.wait())
            for sender, queue, uid in ((a, q2, "lake"), (b, q1, "hill")):
                point = wire.xml(events.envelope("a-f-G", uid, 1, 2))
                await sender.send(point)
                while (rec := await queue.get())["uid"] != uid:
                    pass
                assert rec["objects"][0]["position"]["lat"] == 1
                await sender.send(events.chat(uid, uid, "All Chat Rooms", "Hello " + uid, 1, 2))
                while (rec := await queue.get())["kind"] != "chat":
                    pass
                assert rec["text"] == "Hello " + uid
                fixture = (
                    Path(__file__).resolve().parents[2] / "cdm/synapse_cdm/fixtures/tak/egress"
                )
                route = json.loads((fixture / "patrol_route_linestring.json").read_bytes())
                route["source_ids"][0]["external_id"] = uid + "-route"
                await sender.send(
                    events.outgoing({"objects": [route], "native_route": True}, lifetime=90)
                )
                while (rec := await queue.get())["uid"] != uid + "-route":
                    pass
                assert rec["cot_type"] == "b-m-r"
                assert rec["objects"][0]["geometry"] == route["geometry"]
                await sender.send(events.deletion(uid + "-route", 1, 2))
                while (rec := await queue.get())["kind"] != "delete":
                    pass
                assert rec["target"] == uid + "-route"
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    with taky(tmp_path, creds, tls) as port:
        asyncio.run(asyncio.wait_for(exercise(port), 12))


def test_taky_delivers_an_addressed_message_to_its_recipient_only(certificates, tmp_path):
    def identity(uid, callsign):
        root = events.envelope("a-f-G-U-C", uid, 1, 2)
        detail = root.find("detail")
        ET.SubElement(detail, "takv", device="d", platform="p", os="o", version="1")
        ET.SubElement(detail, "contact", callsign=callsign, endpoint="*:-1:stcp")
        ET.SubElement(detail, "__group", name="Cyan", role="Team Member")
        return wire.xml(root)

    def named(uid):
        return wire.xml(events.envelope("a-n-G", uid, 1, 2))

    async def exercise(port):
        names = ("Lake", "Hill", "Wood")
        queues = [asyncio.Queue() for _ in names]
        clients = [
            Bridge(Endpoint(HOST, port, "tcp", "xml", uid="uid-" + n), q.put)
            for n, q in zip(names, queues, strict=True)
        ]
        tasks = [asyncio.create_task(c.run()) for c in clients]

        async def until(queue, uid):
            seen = []
            while not seen or seen[-1] != uid:
                seen.append((await queue.get())["uid"])
            return seen

        try:
            await asyncio.gather(*(c.connected.wait() for c in clients))
            for client, name in zip(clients, names, strict=True):
                await client.send(identity("uid-" + name, name))
                # The server has registered a client once the others have heard of it.
                await asyncio.gather(
                    *(
                        until(q, "uid-" + name)
                        for n, q in zip(names, queues, strict=True)
                        if n != name
                    )
                )
            lake = clients[0]
            await lake.send(events.address(named("for-hill"), ["Hill"]))
            # This server routes a chat by its room, which for one device is the device's UID.
            direct = events.chat("uid-Lake", "Lake", "uid-Hill", "hi", 1, 2, message_id="1")
            await lake.send(events.address(direct, ["Hill"]))
            await lake.send(named("for-all"))
            hill, wood = await asyncio.gather(*(until(q, "for-all") for q in queues[1:]))
            for uid in ("for-hill", wire.parse(direct).get("uid")):
                assert uid in hill and uid not in wood
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for client in clients:
                client.close()

    _, creds = certificates
    with taky(tmp_path, creds, False) as port:
        asyncio.run(asyncio.wait_for(exercise(port), 12))


def test_failed_drain_replays_the_unacknowledged_head(tmp_path, monkeypatch):
    async def exercise():
        class Writer:
            def __init__(self, fail):
                self.fail = fail
                self.writes = []

            def write(self, data):
                self.writes.append(data)

            async def drain(self):
                if self.fail:
                    raise ConnectionResetError("synthetic interruption")

            def close(self):
                pass

            async def wait_closed(self):
                pass

        failed, recovered = Writer(True), Writer(False)
        writers = iter([failed, recovered])

        async def connect(*args, **kwargs):
            return asyncio.StreamReader(), next(writers)

        monkeypatch.setattr(asyncio, "open_connection", connect)
        b = Bridge(Endpoint(HOST, 8087, "tcp", "xml"), None, outbox=tmp_path / "queue")
        original = events.chat("demo", "A", "B", "retry", 1, 2)
        try:
            await b.send(original)
            with pytest.raises(ConnectionResetError):
                await b._session(None)
            assert b.pending == original
            task = asyncio.create_task(b._session(None))
            try:
                await b.outbox.join()
                assert len(failed.writes) == 1 and failed.writes == recovered.writes
                assert events.incoming(recovered.writes[0])["text"] == "retry"
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        finally:
            b.close()

    asyncio.run(asyncio.wait_for(exercise(), 4))


NOW = times.utc_now()


def report(number, uid="m", to=None, kind="a-f-G"):
    """Report `number` of a marker, observed `number` seconds after the first."""
    now = NOW + timedelta(seconds=number)
    data = wire.xml(events.envelope(kind, uid, number, 4, now=now, lifetime=900))
    return events.address(data, to) if to else data


async def drain(bridge):
    sent = []
    while True:
        try:
            sent.append(await asyncio.wait_for(bridge.outbox.get(), 0.3))
        except TimeoutError:
            return sent
        await bridge.outbox.acknowledge()


@pytest.fixture(params=["memory", "disk"])
def queue(request, tmp_path):
    return None if request.param == "memory" else tmp_path / "queue"


def chat(value):
    return events.chat("s", "c", "r", value, 1, 2, message_id="same", now=NOW)


def delete(uid):
    return events.deletion(uid, 1, 2, now=NOW)


HI, BYE, GONE, OTHER = chat("one"), chat("two"), delete("m"), delete("other")


@pytest.mark.parametrize(
    "given,sent,replaced",
    [
        ([report(n) for n in range(10)], [report(9)], 9),
        ([report(1, "a"), report(1, "b"), report(2, "a")], [report(2, "a"), report(1, "b")], 1),
        ([report(5), report(3)], [report(5)], 1),
        ([report(1), GONE, report(2), report(3)], [GONE, report(3)], 2),
        ([report(1), OTHER, report(2)], [report(2), OTHER], 1),
        ([report(1, to=["A"]), report(2, to=["B"])], [report(1, to=["A"]), report(2, to=["B"])], 0),
        ([report(1, to=["A", "B"]), report(2, to=["B", "A"])], [report(2, to=["B", "A"])], 1),
        ([report(1), report(2, to=["A"])], [report(1), report(2, to=["A"])], 0),
        ([HI, BYE], [HI, BYE], 0),
        ([GONE, GONE], [GONE, GONE], 0),
        ([report(1, kind="b-a-o-tbl"), report(2, kind="b-a-o-tbl")],) * 2 + (0,),
        ([report(1, kind="u-d-f"), HI, report(2, kind="u-d-f")], [report(2, kind="u-d-f"), HI], 1),
    ],
    ids=[
        "ten-reports",
        "keeps-its-place",
        "older-arrives-late",
        "deletion-between",
        "other-deletion-between",
        "different-recipients",
        "same-recipients",
        "everyone-and-one",
        "chat",
        "deletions",
        "alerts",
        "drawings",
    ],
)
def test_only_the_newest_waiting_report_of_a_marker_is_sent(queue, given, sent, replaced):
    async def exercise():
        bridge = Bridge(Endpoint(HOST, 8087, "tcp"), None, outbox=queue)
        try:
            for data in given:
                await bridge.send(data)
            assert await drain(bridge) == sent
            assert bridge.discarded == ({"replaced": replaced} if replaced else {})
        finally:
            bridge.close()

    asyncio.run(asyncio.wait_for(exercise(), 10))


def test_a_full_queue_still_takes_a_newer_report_of_a_waiting_marker(queue):
    async def exercise():
        bridge = Bridge(Endpoint(HOST, 8087, "tcp"), None, outbox=queue, capacity=1)
        try:
            await bridge.send(report(1))
            await asyncio.wait_for(bridge.send(report(2)), 1)
            with pytest.raises(TimeoutError):
                await asyncio.wait_for(bridge.send(HI), 0.2)
            assert await drain(bridge) == [report(2)]
        finally:
            bridge.close()

    asyncio.run(asyncio.wait_for(exercise(), 10))


def test_a_report_being_written_is_not_changed(queue):
    async def exercise():
        bridge = Bridge(Endpoint(HOST, 8087, "tcp"), None, outbox=queue)
        try:
            await bridge.send(report(1))
            assert await bridge.outbox.get() == report(1)
            await bridge.send(report(2))
            await bridge.send(report(3))
            await bridge.outbox.acknowledge()
            assert await drain(bridge) == [report(3)]
        finally:
            bridge.close()

    asyncio.run(asyncio.wait_for(exercise(), 10))


def test_an_outage_replays_only_the_newest_position(queue, monkeypatch):
    """The report whose write failed is out of date too, once a newer one waits behind it."""

    async def exercise():
        connections = asyncio.Queue()
        server = await asyncio.start_server(
            lambda r, w: connections.put_nowait((r, w)), HOST, 0, limit=wire.MAX_SIZE
        )
        port = server.sockets[0].getsockname()[1]
        bridge = Bridge(Endpoint(HOST, port, "tcp", "xml", heartbeat=0), None, outbox=queue)
        broken = asyncio.Event()
        real = asyncio.StreamWriter.drain

        async def fail(self):
            if not broken.is_set():
                broken.set()
                raise ConnectionResetError
            await real(self)

        monkeypatch.setattr(asyncio.StreamWriter, "drain", fail)
        task = asyncio.create_task(bridge.run())
        async with server:
            try:
                await bridge.send(report(0))
                await broken.wait()
                for number in range(1, 11):
                    await bridge.send(report(number))
                await bridge.send(HI)
                (await connections.get())[1].close()
                reader, writer = await connections.get()
                assert [await wire.read_frame(reader, False) for _ in range(2)] == [report(10), HI]
                await bridge.outbox.join()
                assert bridge.discarded == {"replaced": 10}
                writer.close()
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                bridge.close()

    asyncio.run(asyncio.wait_for(exercise(), 15))


def test_a_message_that_expires_in_the_queue_is_counted(queue, monkeypatch):
    async def exercise():
        bridge = Bridge(Endpoint(HOST, 8087, "tcp"), None, outbox=queue)
        try:
            await bridge.send(events.chat("s", "c", "r", "short", 1, 2, lifetime=1))
            await bridge.send(events.chat("s", "c", "r", "short", 1, 2, lifetime=1))
            later = times.utc_now() + timedelta(seconds=5)
            monkeypatch.setattr(times, "utc_now", lambda: later)
            await bridge.send(report(30))
            assert await drain(bridge) == [report(30)]
            assert bridge.discarded == {"expired": 2}
        finally:
            bridge.close()

    asyncio.run(asyncio.wait_for(exercise(), 10))


def test_a_restart_during_a_write_sends_only_the_newest_position(tmp_path):
    ep, folder = Endpoint(HOST, 8087, "tcp"), tmp_path / "queue"

    async def exercise():
        first = Bridge(ep, None, outbox=folder)
        await first.send(report(1))
        assert await first.outbox.get() == report(1)
        await first.send(report(2))
        first.close()
        again = Bridge(ep, None, outbox=folder)
        try:
            assert again.discarded == {"replaced": 1}
            assert await drain(again) == [report(2)]
        finally:
            again.close()

    asyncio.run(asyncio.wait_for(exercise(), 10))


def test_an_outbox_from_the_first_format_is_still_sent(tmp_path):
    folder = tmp_path / "queue"
    ep = Endpoint(HOST, 8087, "tcp")
    Bridge(ep, None, outbox=folder).close()
    with contextlib.closing(sqlite3.connect(folder / "outbox.sqlite")) as db, db:
        db.execute("DROP TABLE messages")
        db.execute("CREATE TABLE messages(id INTEGER PRIMARY KEY, expires REAL, data BLOB)")
        expires = (NOW + timedelta(seconds=900)).timestamp()
        for data in (report(1), HI):
            db.execute("INSERT INTO messages(expires,data) VALUES (?,?)", (expires, data))

    async def exercise():
        bridge = Bridge(ep, None, outbox=folder)
        try:
            await bridge.send(report(2))
            await bridge.send(report(3))
            assert await drain(bridge) == [report(1), HI, report(3)]
        finally:
            bridge.close()

    asyncio.run(asyncio.wait_for(exercise(), 10))


def test_every_bad_input_line_is_reported_and_the_next_one_is_read(caplog):
    good = {"kind": "chat", "sender": "s", "callsign": "c", "room": "r", "lat": 1, "lon": 2}
    past = "2020-01-01T00:00:00Z"
    old = events.chat("s", "c", "r", "private words", 1, 2, now=times.parse(past)).decode()
    given = [
        (b"private words", "not_json"),
        (b"\xff\xfe", "not_json"),
        (b"[" * 200000, "not_json"),
        (b'"private words"', "not_an_object"),
        (b'{"kind":"chat","text":"private words"}', "missing_field"),
        (json.dumps({**good, "text": "private words", "lat": 95}).encode(), "invalid_value"),
        (json.dumps({**good, "text": "private words", "to": []}).encode(), "invalid_recipients"),
        (json.dumps({"kind": "xml", "xml": old}).encode(), "expired"),
        (b" " * (wire.MAX_SIZE + 5) + b"{}", "input_too_large"),
    ]
    source = b"\n".join(line for line, _ in given) + b"\n"
    source += json.dumps({**good, "text": "good"}).encode() + b"\n"

    async def exercise():
        bridge = Bridge(Endpoint(HOST, 8087, "tcp"), None)
        try:
            await asyncio.to_thread(
                cli._send_records, io.BytesIO(source), asyncio.get_running_loop(), bridge, None
            )
            assert [events.incoming(d)["text"] for d in await drain(bridge)] == ["good"]
            return bridge.discarded
        finally:
            bridge.close()

    counts = asyncio.run(asyncio.wait_for(exercise(), 10))
    written = [json.loads(r.getMessage()) for r in caplog.records if r.name.startswith("synapse")]
    assert [(w["line"], w["reason"]) for w in written] == [
        (n, reason) for n, (_, reason) in enumerate(given, 1)
    ]
    assert {w["event"] for w in written} == {"rejected_input"}
    assert written[4]["field"] == "sender"
    assert counts["not_json"] == 3 and sum(counts.values()) == len(given)
    assert "private words" not in caplog.text


def test_a_stopped_connect_command_ends_with_one_json_line(tmp_path, capsys, caplog):
    assert cli.main(["connect", HOST, "8089", "--outbox", str(tmp_path / "queue")]) == 1
    (line,) = [json.loads(r.getMessage()) for r in caplog.records if r.name.startswith("synapse")]
    assert line["event"] == "stopped" and line["reason"] == "ValueError"
    assert "requires --send-stdin" in line["detail"]
    assert capsys.readouterr().out == ""
