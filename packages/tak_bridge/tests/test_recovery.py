"""Persistence, multi-client interoperability and controlled loopback load."""

import asyncio
import json
import os
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from synapse_cdm import times

from synapse_tak_bridge import events, wire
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
        from datetime import timedelta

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


@pytest.mark.parametrize("tls", [False, True])
def test_taky_two_clients(certificates, tmp_path, tls):
    if not (program := os.getenv("TAK_TAKY")):
        pytest.skip("set TAK_TAKY to a local taky executable")
    _, creds = certificates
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

    async def exercise():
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

    with (tmp_path / "taky.log").open("wb") as log:
        process = subprocess.Popen(
            [program, "-c", str(config)], cwd=tmp_path, stdout=log, stderr=subprocess.STDOUT
        )
        try:
            asyncio.run(asyncio.wait_for(exercise(), 12))
            assert process.poll() is None
        finally:
            process.terminate()
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=4)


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
