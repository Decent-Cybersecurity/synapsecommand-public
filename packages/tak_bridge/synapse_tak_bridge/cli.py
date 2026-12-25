"""Console entry point. JSON records use UTF-8, one per line."""

import argparse
import asyncio
import http.client
import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

from . import events, mission, wire
from .transport import Bridge, Credentials, Endpoint, log


def _certificates(parser):
    parser.add_argument("--ca", help="PEM trust bundle (default: system trust)")
    parser.add_argument("--cert", help="PEM client certificate chain")
    parser.add_argument("--key", help="PEM client key. Use TAK_KEY_PASSWORD for encrypted keys")


def _credentials(args):
    return Credentials(args.ca, args.cert, args.key, os.environ.get("TAK_KEY_PASSWORD"))


def parser():
    cli = argparse.ArgumentParser(prog="synapse-tak")
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("decode", "encode"):
        cmd = commands.add_parser(name)
        cmd.add_argument("file", type=Path)
        cmd.add_argument("--format", choices=["xml", "mesh", "payload"], default="xml")
        if name == "encode":
            cmd.add_argument("--lifetime", type=int)
    net = commands.add_parser("connect", help="receive JSONL on stdout, optionally send from stdin")
    net.add_argument("host")
    net.add_argument("port", type=int)
    net.add_argument("--transport", choices=["tcp", "udp", "tls"], default="tls")
    net.add_argument("--protocol", choices=["auto", "v1", "xml"], default="auto")
    net.add_argument("--uid", default="synapse-bridge")
    net.add_argument(
        "--login", action="store_true", help="TLS login via TAK_USERNAME and TAK_PASSWORD"
    )
    net.add_argument(
        "--heartbeat", type=float, default=15, help="idle seconds before ping (0 disables)"
    )
    net.add_argument("--interface", default="0.0.0.0")
    net.add_argument("--bind-port", type=int)
    net.add_argument("--lifetime", type=int)
    net.add_argument("--send-stdin", action="store_true", help="enable outgoing JSONL input")
    net.add_argument(
        "--outbox", type=Path, help="private directory for persistent outgoing messages"
    )
    net.add_argument("--capacity", type=int, default=128, help="maximum queued messages")
    net.add_argument("--live-source", action="store_true", help="mark inbound CDM as non-synthetic")
    _certificates(net)
    enroll = commands.add_parser(
        "enroll", help="enroll or renew a TAK Server v2 client certificate"
    )
    enroll.add_argument("server", help="HTTPS enrollment origin including port")
    enroll.add_argument("directory", type=Path)
    enroll.add_argument("--uid", required=True)
    enroll.add_argument("--ca", required=True)
    enroll.add_argument("--issuer", help="trusted client issuer PEM bundle, defaults to --ca")
    enroll.add_argument("--renew-before", type=int, default=7, metavar="DAYS")
    enroll.add_argument("--watch", action="store_true", help="check every 12 hours until stopped")
    package = commands.add_parser("pack")
    package.add_argument("output", type=Path)
    package.add_argument("files", type=Path, nargs="+")
    package.add_argument("--name", required=True)
    commands.add_parser("inspect").add_argument("file", type=Path)
    for name in ("upload", "download"):
        cmd = commands.add_parser(name)
        cmd.add_argument("server", help="HTTPS origin including port")
        cmd.add_argument("file", type=Path)
        _certificates(cmd)
        if name == "upload":
            cmd.add_argument("--uid", required=True)
        else:
            cmd.add_argument("--url", required=True)
            cmd.add_argument("--digest", required=True)
            cmd.add_argument("--size", type=int, required=True)
    return cli


def _print(obj):
    print(json.dumps(obj, allow_nan=False), flush=True)


def _stdin(loop, bridge, lifetime, failure):
    # Console reads can block indefinitely. A daemon thread keeps cancellation independent of EOF.
    # A blocked read must not hold the interpreter's stdin lock at shutdown.
    def report(error):
        if not failure.done():
            failure.set_exception(error)

    try:
        with os.fdopen(os.dup(sys.stdin.fileno()), "rb") as source:
            _send_records(source, loop, bridge, lifetime)
    except (OSError, sqlite3.Error, RuntimeError) as exc:
        # A disk or input failure must stop the process so the supervisor can detect it.
        if not loop.is_closed():
            loop.call_soon_threadsafe(report, exc)


def _record(line):
    try:
        return json.loads(line)
    except (ValueError, RecursionError) as exc:
        raise wire.Rejected("not a JSON record", "not_json") from exc


def _send_records(source, loop, bridge, lifetime):
    number = 0
    while line := source.readline(wire.MAX_SIZE + 1):
        number += 1
        try:
            if len(line) > wire.MAX_SIZE:
                while line and not line.endswith(b"\n"):
                    line = source.readline(wire.MAX_SIZE + 1)
                raise wire.Rejected("input record too large", "input_too_large")
            data = events.outgoing(_record(line), lifetime=lifetime)
            asyncio.run_coroutine_threadsafe(bridge.send(data), loop).result()
        except wire.Rejected as exc:
            facts = {"field": exc.field} if exc.field else {}
            bridge.discard("rejected_input", exc.reason, line=number, **facts)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
            # The text of these errors can repeat the input, so only the line number is reported.
            bridge.discard("rejected_input", "invalid_value", line=number)


async def _connect(args):
    async def receive(record):
        await asyncio.to_thread(_print, record)

    creds = (
        _credentials(args) if args.transport == "tls" or args.cert or args.key or args.ca else None
    )
    ep = Endpoint(
        args.host,
        args.port,
        args.transport,
        args.protocol,
        creds,
        args.interface,
        args.bind_port,
        args.uid,
        login=(os.environ.get("TAK_USERNAME"), os.environ.get("TAK_PASSWORD"))
        if args.login
        else None,
        heartbeat=args.heartbeat,
    )
    if args.outbox and not args.send_stdin:
        raise ValueError("replaying an outbox requires --send-stdin")
    bridge = Bridge(
        ep, receive, synthetic=not args.live_source, outbox=args.outbox, capacity=args.capacity
    )
    loop = asyncio.get_running_loop()
    failure = loop.create_future()
    task = asyncio.create_task(bridge.run())
    try:
        if args.send_stdin:
            threading.Thread(
                target=_stdin, args=(loop, bridge, args.lifetime, failure), daemon=True
            ).start()
        done, _ = await asyncio.wait({task, failure}, return_when=asyncio.FIRST_COMPLETED)
        for result in done:
            result.result()
    finally:
        failure.cancel()
        task.cancel()
        await asyncio.gather(task, failure, return_exceptions=True)
        bridge.close()


def _write(path, data):
    with path.open("xb") as file:
        file.write(data)
    _print(mission.inspect(data))


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "encode":
            data = events.outgoing(
                json.loads(mission.bounded_read(args.file)), lifetime=args.lifetime
            )
            if args.format == "payload":
                data = wire.encode(data)
            else:
                data = wire.frame(data, binary=args.format == "mesh", mesh=True)
            sys.stdout.buffer.write(data)
        elif args.command == "decode":
            data = mission.bounded_read(args.file)
            if args.format == "mesh":
                if not data.startswith(wire.MESH):
                    raise ValueError("missing mesh header")
                data = data[len(wire.MESH) :]
            if args.format != "xml":
                data, control = wire.decode(data)
                if not data:
                    _print({"kind": "control", "peer": control})
                    return 0
            _print(events.incoming(data))
        elif args.command == "connect":
            asyncio.run(_connect(args))
        elif args.command == "enroll":
            try:
                from .enrollment import enroll
            except ImportError as exc:
                raise RuntimeError(
                    "install the enrollment extra for certificate management"
                ) from exc
            while True:
                _print(
                    enroll(
                        args.server,
                        args.directory,
                        args.uid,
                        args.ca,
                        issuer=args.issuer,
                        renew_before=args.renew_before,
                    )
                )
                if not args.watch:
                    break
                time.sleep(43200)
        elif args.command == "pack":
            _write(args.output, mission.pack(args.name, args.files))
        elif args.command == "inspect":
            _print(mission.inspect(mission.bounded_read(args.file)))
        else:
            client = mission.Marti(args.server, _credentials(args))
            if args.command == "upload":
                _print(client.upload(args.file, args.uid))
            else:
                _write(args.file, client.download(args.url, args.digest, args.size))
    except KeyboardInterrupt:
        return 130
    except (
        ValueError,
        OSError,
        OverflowError,
        TypeError,
        AttributeError,
        RuntimeError,
        KeyError,
        http.client.HTTPException,
        subprocess.SubprocessError,
        sqlite3.Error,
        zipfile.BadZipFile,
    ) as exc:
        if args.command == "connect":
            log("stopped", type(exc).__name__, detail=str(exc))
        else:
            print(f"synapse-tak: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
