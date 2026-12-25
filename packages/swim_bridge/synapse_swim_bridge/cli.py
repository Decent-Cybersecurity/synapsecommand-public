"""The command line. Records go to one file, one JSON object per line."""

import argparse
import json
import logging
import os
import signal
import sys
from pathlib import Path

from . import tls
from .config import load
from .consumer import Consumer
from .errors import ConfigRefused, HandoverFailed, LinkFailed

EXIT_CONFIG, EXIT_LINK, EXIT_HANDOVER = 2, 3, 4


class Journal:
    """An append-only JSON Lines file. A record counts as taken once it is on the disk."""

    def __init__(self, path: Path) -> None:
        self.file = os.open(path, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            # A new file is on the disk only when its directory entry is.
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
            # A crash can leave half a record, whose message was never acknowledged. End its line.
            if size := os.lseek(self.file, 0, os.SEEK_END):
                os.lseek(self.file, size - 1, os.SEEK_SET)
                if os.read(self.file, 1) != b"\n":
                    self._write(b"\n")
        except OSError:
            self.close()
            raise

    def _write(self, octets: bytes) -> None:
        while octets:
            octets = octets[os.write(self.file, octets) :]

    def take(self, outcome) -> None:
        line = json.dumps(outcome.record(), ensure_ascii=False, allow_nan=False)
        self._write(line.encode("utf-8") + b"\n")
        os.fsync(self.file)

    def close(self) -> None:
        os.close(self.file)


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(
        prog="synapse-swim-bridge",
        description="Receive SWIM messages over AMQP 1.0 and translate them with synapse-cdm.",
    )
    commands = cli.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check-config", help="read the configuration and its files")
    check.add_argument("config", type=Path)
    receive = commands.add_parser("receive", help="receive until stopped")
    receive.add_argument("config", type=Path)
    receive.add_argument("--output", type=Path, required=True, help="JSON Lines file to append to")
    receive.add_argument("--max-messages", type=_positive, help="end after this many messages")
    receive.add_argument("--max-seconds", type=_positive, help="end after this many seconds")
    return cli


def _positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def _receive(args, config) -> int:
    consumer = Consumer(config)
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, lambda *_: consumer.stop())
    try:
        journal = Journal(args.output)
    except OSError as exc:
        print(f"output-refused: {exc.strerror}", file=sys.stderr)
        return EXIT_HANDOVER
    try:
        consumer.run(journal.take, max_messages=args.max_messages, max_seconds=args.max_seconds)
        return 0
    except LinkFailed as exc:
        print(exc, file=sys.stderr)
        return EXIT_LINK
    except HandoverFailed as exc:
        print(exc, file=sys.stderr)
        return EXIT_HANDOVER
    finally:
        journal.close()
        counts = consumer.summary
        print(f"translated {counts.translated}, refused {counts.refused}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    try:
        config = load(args.config)
        if args.command == "check-config":
            tls.client_context(config.tls)
            print("the configuration and its files can be used; nothing was connected")
            return 0
        return _receive(args, config)
    except ConfigRefused as exc:
        print(exc, file=sys.stderr)
        return EXIT_CONFIG


if __name__ == "__main__":
    sys.exit(main())
