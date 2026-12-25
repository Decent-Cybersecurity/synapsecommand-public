"""The command line and the file it writes."""

import json
import logging
import os
import signal
import socket
import stat

import pytest
from helpers import AIXM
from peer import Peer, message
from synapse_swim_bridge import cli


@pytest.fixture(autouse=True)
def handlers():
    """`main` sets the root logger and two signal handlers; put them back."""
    saved = {name: signal.getsignal(name) for name in (signal.SIGINT, signal.SIGTERM)}
    before = list(logging.getLogger().handlers)
    yield
    for name, handler in saved.items():
        signal.signal(name, handler)
    logging.getLogger().handlers[:] = before


@pytest.fixture
def config_file(document, tmp_path):
    def write(port=5671, **changes):
        path = tmp_path / "bridge.json"
        path.write_text(json.dumps(document(port, **changes)))
        return str(path)

    return write


def test_check_config_connects_to_nothing(config_file, capsys):
    assert cli.main(["check-config", config_file(1)]) == 0
    assert "nothing was connected" in capsys.readouterr().out
    assert cli.main(["check-config", config_file(1, synthetic=None)]) == cli.EXIT_CONFIG
    assert "config-refused" in capsys.readouterr().err


def test_records_are_appended_one_to_a_line(
    config_file, tmp_path, server_files, authority, capsys
):
    output = tmp_path / "records.jsonl"
    source = {"address": "swim.test", "payload_by_content_type": {"a/b": "aixm-5.1.1"}}
    for _ in range(2):
        with Peer(server_files, authority.ca_file, [message(AIXM, "a/b"), message(AIXM)]) as broker:
            arguments = ["receive", config_file(broker.port, source=source)]
            arguments += ["--output", str(output), "--max-messages", "2"]
            assert cli.main(arguments) == 0
    records = [json.loads(line) for line in output.read_bytes().splitlines()]
    assert [record["outcome"] for record in records] == ["translated", "refused"] * 2
    assert records[1]["code"] == "no-adapter-configured"
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    assert "translated 1, refused 1" in capsys.readouterr().err


def test_a_half_written_record_is_closed_before_the_next(tmp_path):
    output = tmp_path / "records.jsonl"
    output.write_bytes(b'{"outcome": "transl')
    journal = cli.Journal(output)
    journal._write(b"{}\n")
    journal.close()
    assert output.read_bytes() == b'{"outcome": "transl\n{}\n'


def test_an_output_that_cannot_be_opened_stops_before_the_connection(config_file, tmp_path):
    arguments = ["receive", config_file(1), "--output", str(tmp_path)]
    assert cli.main(arguments) == cli.EXIT_HANDOVER


def test_an_output_that_fails_releases_the_message(
    config_file, tmp_path, server_files, authority, monkeypatch, capsys
):
    def full(self, octets):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(cli.Journal, "_write", full)
    with Peer(server_files, authority.ca_file, [message(AIXM)]) as broker:
        arguments = ["receive", config_file(broker.port), "--output", str(tmp_path / "out")]
        assert cli.main(arguments) == cli.EXIT_HANDOVER
    assert broker.outcomes[0][0] == "released"
    assert "handover-failed" in capsys.readouterr().err


def test_a_refused_connection_has_its_own_exit_code(config_file, tmp_path, capsys):
    with socket.create_server(("127.0.0.1", 0)) as listener:
        port = listener.getsockname()[1]
    arguments = ["receive", config_file(port), "--output", str(tmp_path / "out")]
    assert cli.main(arguments) == cli.EXIT_LINK
    assert "unreachable" in capsys.readouterr().err
    assert (tmp_path / "out").read_bytes() == b""


def test_a_signal_ends_the_run_after_the_message_in_hand(
    config_file, tmp_path, server_files, authority, monkeypatch
):
    take = cli.Journal.take

    def taken(self, outcome):
        take(self, outcome)
        os.kill(os.getpid(), signal.SIGTERM)

    monkeypatch.setattr(cli.Journal, "take", taken)
    output = tmp_path / "out"
    with Peer(server_files, authority.ca_file, [message(AIXM)] * 3) as broker:
        assert cli.main(["receive", config_file(broker.port), "--output", str(output)]) == 0
    assert len(output.read_bytes().splitlines()) == 1
    assert [outcome[0] for outcome in broker.outcomes.values()].count("accepted") == 1
