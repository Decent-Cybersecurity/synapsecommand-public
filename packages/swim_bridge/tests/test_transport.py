"""The bridge against a loopback peer: security first, then what happens to each message."""

import datetime
import hashlib
import json
import logging
import os
import socket
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from helpers import AIXM, FIXTURES, IWXXM, NOTAM, receive
from peer import Peer, message
from proton import Link, Message
from synapse_cdm import times
from synapse_cdm.adapters.aixm511 import Aixm511Adapter
from synapse_cdm.adapters.iwxxm import IwxxmAdapter
from synapse_cdm.schemas import generate, validator_for
from synapse_swim_bridge import Consumer, HandoverFailed, LinkFailed, tls
from synapse_swim_bridge.config import parse

DAY = datetime.timedelta(days=1)


@pytest.fixture
def peer(server_files, authority):
    def build(*messages, **options):
        return Peer(server_files, authority.ca_file, messages, **options)

    return build


def refused_link(document, code: str, **limits) -> LinkFailed:
    with pytest.raises(LinkFailed) as caught:
        receive(document, max_seconds=10, **limits)
    assert caught.value.code == code, caught.value
    return caught.value


# ---------------------------------------------------------------------------------- payloads


def cdm_valid(record) -> None:
    """Every object of a result passes the CDM schema of its kind."""
    schema = validator_for(generate()["cdm_object"])
    assert record["objects"]
    for obj in record["objects"]:
        assert list(schema.iter_errors(obj)) == []
        assert list(schema.iter_errors({**obj, "source": None}))  # the check can fail


@pytest.mark.parametrize(
    ("kind", "payload", "adapter"),
    [
        ("aixm-5.1.1", AIXM, Aixm511Adapter),
        ("digital-notam", NOTAM, Aixm511Adapter),
        ("iwxxm", IWXXM, IwxxmAdapter),
    ],
)
def test_a_payload_reaches_its_adapter_byte_for_byte(
    monkeypatch, document, peer, kind, payload, adapter
):
    handed = []
    to_cdm = adapter.to_cdm

    def spy(self, octets):
        handed.append(octets)
        return to_cdm(self, octets)

    monkeypatch.setattr(adapter, "to_cdm", spy)
    with peer(message(payload)) as broker:
        changes = {"source": {"address": "swim.test", "payload": kind}}
        (result,) = receive(document(broker.port, **changes), max_messages=1)
    assert handed == [payload]
    assert result.adapter == adapter.name
    assert result.provenance["payload_sha256"] == hashlib.sha256(payload).hexdigest()
    cdm_valid(result.record())
    assert broker.outcomes == {0: ("accepted", None, None)}


def test_the_result_is_what_the_adapter_gives_without_a_transport(document, peer):
    with peer(message(AIXM)) as broker:
        (result,) = receive(document(broker.port), max_messages=1)
    received_at = times.parse(result.provenance["received_at"])
    direct = Aixm511Adapter(lambda: received_at, synthetic=True).to_cdm(AIXM)
    assert result.record()["objects"] == [obj.model_dump(mode="json") for obj in direct]


def test_the_configured_content_type_selects_the_adapter(document, peer):
    source = {
        "address": "swim.test",
        "payload_by_content_type": {
            "application/aixm+xml": "aixm-5.1.1",
            "application/iwxxm+xml": "iwxxm",
        },
    }
    sent = [message(IWXXM, "application/iwxxm+xml"), message(AIXM, "application/aixm+xml")]
    with peer(*sent) as broker:
        results = receive(document(broker.port, source=source), max_messages=2)
    assert [result.adapter for result in results] == ["iwxxm", "aixm511"]
    assert results[0].provenance["message_properties"]["content_type"] == "application/iwxxm+xml"


def test_an_unmapped_payload_is_refused_by_name_and_not_dropped(document, peer):
    source = {"address": "swim.test", "payload_by_content_type": {"application/aixm+xml": "iwxxm"}}
    # A payload an adapter here would read: only the configuration decides, so it is refused.
    with peer(message(AIXM, "application/fixm+xml"), message(AIXM)) as broker:
        first, second = receive(document(broker.port, source=source), max_messages=2)
    assert first.code == second.code == "no-adapter-configured"
    assert "'application/fixm+xml'" in first.text and "'swim.test'" in first.text
    assert "no content-type" in second.text
    assert first.provenance["payload_sha256"] == hashlib.sha256(AIXM).hexdigest()
    for index, refusal in enumerate((first, second)):
        condition = "synapse-swim-bridge:no-adapter-configured"
        assert broker.outcomes[index] == ("rejected", condition, refusal.text)


def test_a_payload_its_adapter_refuses_is_rejected_and_the_next_is_read(document, peer):
    with peer(message(b"<not-aixm/>"), message(AIXM)) as broker:
        refusal, result = receive(document(broker.port), max_messages=2)
    assert (refusal.code, refusal.provenance["payload_bytes"]) == ("adapter-refused", 11)
    assert refusal.detail
    assert result.objects
    assert [broker.outcomes[i][0] for i in (0, 1)] == ["rejected", "accepted"]


def test_every_shipped_iwxxm_message_passes_over_one_link_in_order(document, peer):
    names = sorted((FIXTURES / "iwxxm").glob("*.xml"))
    with peer(*(message(name.read_bytes()) for name in names)) as broker:
        source = {"address": "swim.test", "payload": "iwxxm"}
        results = receive(document(broker.port, source=source), max_messages=len(names))
    assert len(names) > 3
    assert [r.record()["outcome"] for r in results] == ["translated"] * len(names)
    digests = [hashlib.sha256(name.read_bytes()).hexdigest() for name in names]
    assert [r.provenance["payload_sha256"] for r in results] == digests


# ----------------------------------------------------------------------------- TLS and SASL


@pytest.mark.parametrize("version", [ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3])
def test_both_sides_authenticate_over_tls(document, peer, version):
    with peer(message(AIXM), maximum_version=version) as broker:
        receive(document(broker.port), max_messages=1)
    assert broker.tls_version == {"TLSv1_2": "TLSv1.2", "TLSv1_3": "TLSv1.3"}[version.name]
    assert broker.client_subject == {"commonName": "bridge"}
    assert b"ANONYMOUS" in broker.sasl_init


def test_an_untrusted_server_certificate_is_refused(document, other_authority, authority):
    stranger = other_authority.leaf("stranger", san=["localhost"], server=True)
    with Peer(stranger, authority.ca_file, [message(AIXM)]) as broker:
        refused_link(document(broker.port), "server-certificate-refused")
    assert broker.sasl_init is None and broker.outcomes == {}


def test_a_server_certificate_for_another_name_is_refused(document, authority):
    other = authority.leaf("elsewhere", san=["broker.example"], server=True)
    with Peer(other, authority.ca_file, [message(AIXM)]) as broker:
        failure = refused_link(document(broker.port), "server-certificate-refused")
    assert "localhost" in failure.text
    assert broker.sasl_init is None


def test_a_client_certificate_is_not_a_server_certificate(document, authority):
    client = authority.leaf("not-a-server", san=["localhost"])
    with Peer(client, authority.ca_file) as broker:
        refused_link(document(broker.port), "server-certificate-refused")


def test_an_expired_server_certificate_is_refused(document, authority):
    old = authority.leaf("old", san=["localhost"], server=True, end=-DAY)
    with Peer(old, authority.ca_file) as broker:
        failure = refused_link(document(broker.port), "server-certificate-refused")
    assert "expired" in failure.text


def test_a_revoked_server_certificate_is_refused(document, peer, authority, server_files):
    crl = authority.revocations("revoked.crl", server_files[0].serial_number)
    with peer(message(AIXM)) as broker:
        failure = refused_link(
            document(broker.port, tls={"crl_file": crl}), "server-certificate-refused"
        )
    assert "revoked" in failure.text
    assert broker.sasl_init is None


def test_an_expired_revocation_list_refuses_the_server(document, peer, authority):
    crl = authority.revocations("stale.crl", end=-DAY)
    with peer(message(AIXM)) as broker:
        failure = refused_link(
            document(broker.port, tls={"crl_file": crl}), "server-certificate-refused"
        )
    assert "CRL has expired" in failure.text


def test_a_revocation_list_of_another_authority_does_not_serve(document, peer, other_authority):
    crl = other_authority.revocations("foreign.crl")
    with peer(message(AIXM)) as broker:
        refused_link(document(broker.port, tls={"crl_file": crl}), "server-certificate-refused")


@pytest.mark.parametrize("version", [ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3])
def test_a_peer_refuses_the_bridge_without_a_client_certificate(
    monkeypatch, document, peer, version
):
    """The configuration has no way to leave the certificate out, so the test takes it away."""
    monkeypatch.setattr(
        tls, "client_context", lambda settings: ssl.create_default_context(cafile=settings.ca_file)
    )
    with peer(message(AIXM), maximum_version=version) as broker:
        failure = refused_link(document(broker.port), "tls-refused")
    assert "CERTIFICATE_REQUIRED" in failure.text or "HANDSHAKE_FAILURE" in failure.text
    assert broker.failure == "SSLError" and broker.sasl_init is None


def test_a_peer_refuses_a_client_certificate_it_does_not_trust(document, peer, other_authority):
    _, cert_file, key_file = other_authority.leaf("unknown-bridge")
    changes = {"tls": {"cert_file": cert_file, "key_file": key_file}}
    with peer(message(AIXM)) as broker:
        refused_link(document(broker.port, **changes), "tls-refused")
    assert broker.sasl_init is None


def test_a_plaintext_peer_is_refused(document):
    with socket.create_server(("127.0.0.1", 0)) as listener:

        def answer():
            sock, _ = listener.accept()
            sock.sendall(b"AMQP\x03\x01\x00\x00")
            sock.recv(100)
            sock.close()

        thread = threading.Thread(target=answer, daemon=True)
        thread.start()
        refused_link(document(listener.getsockname()[1]), "tls-refused")
        thread.join(5)


PLAIN = {"mechanism": "PLAIN", "username": "exercise", "password_env": "SWIM_TEST_PASSWORD"}


def test_sasl_plain_inside_tls(document, peer):
    secret = "for-this-test"
    options = {"mechanisms": ("PLAIN", "ANONYMOUS"), "accepts": b"\0exercise\0" + secret.encode()}
    with peer(message(AIXM), **options) as broker:
        environ = {"SWIM_TEST_PASSWORD": secret}
        results = receive(document(broker.port, sasl=PLAIN), environ=environ, max_messages=1)
    assert len(results) == 1
    assert b"PLAIN" in broker.sasl_init


def test_a_refused_password_is_a_named_refusal(document, peer, caplog):
    caplog.set_level(logging.DEBUG)
    secret = "sixteen-letters-x"
    with peer(mechanisms=("PLAIN",), accepts=b"something else") as broker:
        changed = document(broker.port, sasl=PLAIN)
        with pytest.raises(LinkFailed) as caught:
            receive(changed, environ={"SWIM_TEST_PASSWORD": secret}, max_seconds=5)
    assert caught.value.code == "sasl-refused"
    assert secret.encode() in broker.sasl_init
    assert secret not in caplog.text + str(caught.value)
    assert secret not in repr(parse(changed, environ={"SWIM_TEST_PASSWORD": secret}))


def test_the_password_and_the_payload_are_logged_nowhere(document, peer, tmp_path):
    """Proton writes its frames to stderr, the SASL one too, when its variables ask for it.

    It reads them once in a process, so this one is a process of its own.
    """
    secret = "sixteen-letters-x"
    options = {"mechanisms": ("PLAIN",), "accepts": secret.encode()}
    traces = dict.fromkeys(("PN_TRACE_FRM", "PN_TRACE_RAW", "PN_TRACE_DRV", "PN_TRACE_EVT"), "1")
    with peer(message(AIXM), **options) as broker:
        path = tmp_path / "bridge.json"
        path.write_text(json.dumps(document(broker.port, sasl=PLAIN)))
        run = subprocess.run(
            [sys.executable, "-m", "synapse_swim_bridge.cli", "receive", str(path)]
            + ["--output", str(tmp_path / "out"), "--max-messages", "1"],
            env={**os.environ, **traces, "PN_LOG": "trace+", "SWIM_TEST_PASSWORD": secret},
            cwd=Path(__file__).parents[1],
            capture_output=True,
            timeout=60,
        )
    assert run.returncode == 0, run.stderr
    assert secret.encode() in broker.sasl_init
    assert secret.encode() not in run.stdout + run.stderr
    assert b"AIXMBasicMessage" in AIXM and b"AIXMBasicMessage" not in run.stdout + run.stderr


def test_a_peer_that_offers_only_another_mechanism_is_refused(document, peer):
    with peer(mechanisms=("EXTERNAL",)) as broker:
        refused_link(document(broker.port), "sasl-refused")


def test_a_peer_that_skips_sasl_is_refused(document, peer):
    with peer(message(AIXM), skip_sasl=True) as broker:
        refused_link(document(broker.port), "protocol-error")
    assert broker.attach == {}


# ------------------------------------------------------------------------- acknowledgement


def test_a_message_is_acknowledged_only_after_its_result_is_handed_over(document, peer):
    seen = []
    with peer(message(AIXM), message(AIXM)) as broker:

        def handover(result):
            time.sleep(0.3)
            seen.append(dict(broker.outcomes))

        receive(document(broker.port), handover, max_messages=2)
    assert 0 not in seen[0]
    assert 1 not in seen[1]
    assert broker.outcomes == {0: ("accepted", None, None), 1: ("accepted", None, None)}


def test_a_failed_handover_releases_the_message_and_stops_the_bridge(document, peer):
    def handover(result):
        raise OSError("the disk is full")

    with peer(message(AIXM), message(AIXM), message(AIXM)) as broker:
        with pytest.raises(HandoverFailed) as caught:
            receive(document(broker.port), handover, max_seconds=10)
    assert isinstance(caught.value.__cause__, OSError)
    assert broker.outcomes[0] == ("released", None, None)
    assert {outcome[0] for outcome in broker.outcomes.values()} == {"released"}


def test_messages_received_and_not_read_are_released_at_the_end(document, peer):
    with peer(*[message(AIXM)] * 5) as broker:
        consumer = Consumer(parse(document(broker.port), environ={}))
        consumer.run(lambda result: (time.sleep(0.3), consumer.stop()))
    outcomes = [broker.outcomes[index][0] for index in sorted(broker.outcomes)]
    assert outcomes[0] == "accepted"
    assert set(outcomes[1:]) <= {"released"}
    assert consumer.summary.total == 1


def test_a_message_the_sender_settled_is_read_and_marked(document, peer):
    with peer(message(AIXM), settled=True) as broker:
        (result,) = receive(document(broker.port), max_messages=1)
    assert result.provenance["settled_by_sender"] is True


def test_a_link_that_settles_every_message_as_sent_is_refused(document, peer):
    with peer(message(AIXM), snd_settle_mode=Link.SND_SETTLED) as broker:
        refused_link(document(broker.port), "link-refused")
    assert broker.outcomes == {}


def test_the_reason_a_broker_gives_for_ending_the_link_is_reported(document, peer):
    with peer(refuse_attach=True) as broker:
        failure = refused_link(document(broker.port), "link-closed")
    assert "amqp:not-found: no such node" in failure.text
    for ended in ("link", "connection"):
        with peer(message(AIXM), end_after_sending=ended) as broker:
            failure = refused_link(document(broker.port), f"{ended}-closed")
        assert "maintenance" in failure.text
        assert broker.outcomes == {0: ("accepted", None, None)}


def test_a_lost_connection_is_a_named_failure(document, peer):
    with peer(hang_up=True) as broker:
        refused_link(document(broker.port), "connection-lost")
    assert not broker.outcomes
    refused_link(document(broker.port), "unreachable")


# ---------------------------------------------------------------------------------- bounds


def test_the_attach_states_the_configured_bounds(document, peer):
    limits = {"max_message_bytes": 100_000, "queue_depth": 3}
    with peer(*[message(AIXM)] * 9) as broker:
        receive(document(broker.port, limits=limits), max_messages=9)
    assert broker.attach["address"] == "swim.test"
    assert broker.attach["max_message_size"] == 100_000
    assert broker.credit_seen == 3
    assert len(broker.outcomes) == 9


def test_no_more_messages_are_asked_for_than_will_be_read(document, peer):
    with peer(*[message(AIXM)] * 5) as broker:
        receive(document(broker.port), max_messages=2)
    assert broker.credit_seen == 2 and len(broker.outcomes) == 2


def test_a_message_over_the_limit_is_refused_before_it_is_whole(document, peer):
    records = []
    big = message(b"x" * 3_000_000)
    with peer(big, message(AIXM)) as broker:
        with pytest.raises(LinkFailed) as caught:
            changed = document(broker.port, limits={"max_message_bytes": 200_000})
            receive(changed, records.append, max_seconds=10)
    assert caught.value.code == "message-too-large"
    assert [record.code for record in records] == ["message-too-large"]
    assert broker.link_error == "amqp:link:message-size-exceeded"
    assert "accepted" not in {outcome[0] for outcome in broker.outcomes.values()}


def test_a_large_message_within_the_limit_arrives_whole(document, peer):
    payload = AIXM + b"<!--" + b"x" * 5_000_000 + b"-->"
    with peer(message(payload)) as broker:
        (result,) = receive(document(broker.port), max_messages=1)
    assert result.provenance["payload_sha256"] == hashlib.sha256(payload).hexdigest()


def test_a_message_that_never_ends_is_given_up(document, peer):
    started = time.monotonic()
    changed = {"limits": {"delivery_seconds": 1}}
    with peer(message(AIXM), never_complete=True) as broker:
        failure = refused_link(document(broker.port, **changed), "timeout")
    assert "not completed" in failure.text
    assert time.monotonic() - started < 8


def test_an_aborted_message_is_discarded_and_the_next_is_read(document, peer, caplog):
    with peer(message(b"half"), message(AIXM), abort_first=True) as broker:
        (result,) = receive(document(broker.port), max_messages=1, max_seconds=10)
    assert "aborted a message" in caplog.text
    assert result.provenance["payload_sha256"] == hashlib.sha256(AIXM).hexdigest()
    assert broker.outcomes[1][0] == "accepted"


def test_a_peer_that_says_nothing_after_tls_is_given_up(document, peer):
    started = time.monotonic()
    with peer(silent=True) as broker:
        refused_link(document(broker.port, limits={"connect_seconds": 1}), "timeout")
    assert time.monotonic() - started < 8


def test_a_peer_that_falls_silent_is_given_up_after_the_idle_time(document, peer):
    started = time.monotonic()
    with peer(freeze=True) as broker:
        failure = refused_link(document(broker.port, limits={"idle_seconds": 2}), "protocol-error")
    assert "local-idle-timeout expired" in failure.text
    assert 1.5 < time.monotonic() - started < 8


def test_a_run_ends_at_its_time_limit(document, peer):
    with peer() as broker:
        started = time.monotonic()
        assert receive(document(broker.port), max_seconds=1) == []
    assert 0.9 < time.monotonic() - started < 5


# ------------------------------------------------------------------------------ provenance


def test_the_properties_are_provenance_and_nothing_else(document, peer):
    stated = Message(
        body=AIXM,
        inferred=True,
        id="notice-1",
        subject="AD.HP",
        content_type="application/xml",
        creation_time=1_760_000_000.123,
    )
    with peer(bytes(stated.encode()), message(AIXM)) as broker:
        one, two = receive(document(broker.port), max_messages=2)
    assert one.provenance["message_properties"] == {
        "message_id": {"type": "string", "value": "notice-1"},
        "subject": "AD.HP",
        "content_type": "application/xml",
        "content_encoding": None,
        "creation_time_ms": 1_760_000_000_123,
    }
    assert set(two.provenance["message_properties"].values()) == {None}
    assert "notice-1" not in json.dumps(one.record()["objects"])
    assert "AD.HP" not in json.dumps(one.record()["objects"])
