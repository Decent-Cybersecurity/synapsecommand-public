"""The configuration refuses what it does not know, and no setting turns a check off."""

import copy
import json
import ssl
from pathlib import Path

import pytest
from helpers import AIXM, FIXTURES, IWXXM, NOTAM
from peer import message, symbol
from synapse_cdm import times
from synapse_swim_bridge import ConfigRefused, load, payloads
from synapse_swim_bridge.config import MAX_CONFIG_BYTES, parse
from synapse_swim_bridge.tls import client_context


def refused(document, environ=None) -> str:
    with pytest.raises(ConfigRefused) as caught:
        parse(document, environ=environ or {})
    return caught.value.text


def test_a_complete_configuration_and_its_defaults(document):
    config = parse(document(limits={}), environ={})
    assert (config.host, config.port, config.container_id) == (
        "localhost",
        5671,
        "synapse-swim-bridge",
    )
    assert config.limits.max_message_bytes == 16 * 1024 * 1024 and config.limits.queue_depth == 10
    assert config.aixm_as_of == "refuse"


@pytest.mark.parametrize("name", ["ca_file", "crl_file", "cert_file", "key_file"])
def test_each_tls_file_is_mandatory(document, name):
    base = document()
    del base["tls"][name]
    assert name in refused(base)
    base["tls"][name] = "no-such-file.pem"
    assert name in refused(base)


@pytest.mark.parametrize("name", ["verify", "insecure", "check_hostname", "enabled"])
def test_there_is_no_switch_for_verification(document, name):
    base = document()
    base["tls"][name] = False
    assert "does not know" in refused(base)


def test_the_context_verifies_name_chain_and_revocation(document):
    context = client_context(parse(document(), environ={}).tls)
    assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
    assert context.minimum_version == ssl.TLSVersion.TLSv1_2
    assert context.verify_flags & ssl.VERIFY_CRL_CHECK_CHAIN == ssl.VERIFY_CRL_CHECK_CHAIN
    assert context.cert_store_stats()["x509"] == 1


def test_files_that_do_not_hold_what_they_should_are_refused(
    document, client_files, authority, other_authority, tmp_path
):
    _, cert_file, key_file = client_files
    _, _, other_key = authority.leaf("someone-else")
    crl_file = document()["tls"]["crl_file"]
    # A revocation file is not a second way to add a trust anchor.
    smuggled = tmp_path / "with-anchor.crl"
    smuggled.write_bytes(
        Path(crl_file).read_bytes() + Path(other_authority.ca_file).read_bytes()
    )
    for changes in (
        {"ca_file": key_file},
        {"ca_file": cert_file},
        {"ca_file": crl_file},
        {"crl_file": authority.ca_file},
        {"crl_file": str(smuggled)},
        {"cert_file": key_file},
        {"key_file": other_key},
    ):
        with pytest.raises(ConfigRefused) as caught:
            client_context(parse(document(tls=changes), environ={}).tls)
        assert caught.value.code == "tls-files-refused", changes


def test_an_encrypted_key_takes_its_password_from_the_environment(document, authority):
    secret = b"for this run only"
    _, cert_file, key_file = authority.leaf("locked", password=secret)
    changes = {"cert_file": cert_file, "key_file": key_file, "key_password_env": "KEY_PASSWORD"}
    config = parse(document(tls=changes), environ={"KEY_PASSWORD": secret.decode()})
    client_context(config.tls)
    assert secret.decode() not in repr(config)
    del changes["key_password_env"]
    with pytest.raises(ConfigRefused):
        client_context(parse(document(tls=changes), environ={}).tls)


def test_the_sasl_mechanisms_are_the_two_the_profile_pairs_with_mutual_tls(document):
    for mechanism in ("EXTERNAL", "CRAM-MD5", "plain", None, []):
        assert "SWIM-TIYP-0037" in refused(document(sasl={"mechanism": mechanism}))
    plain = {"mechanism": "PLAIN", "username": "u", "password_env": "P"}
    assert parse(document(sasl=plain), environ={"P": "x"}).sasl.password == "x"
    assert "is not set" in refused(document(sasl=plain))
    assert "NUL" in refused(document(sasl=plain), {"P": "a\0b"})
    assert "password" in refused(document(sasl={**plain, "password": "x"}), {"P": "x"})
    assert "username" in refused(document(sasl={"mechanism": "ANONYMOUS", "username": "u"}))


def test_the_source_names_one_payload_or_a_mapping(document):
    for source in (
        {"address": "a"},
        {"address": "a", "payload": "fixm"},
        {"address": "a", "payload": "iwxxm", "payload_by_content_type": {"x": "iwxxm"}},
        {"address": "a", "payload_by_content_type": {}},
        {"address": "a", "payload_by_content_type": {"application/xml": "aixm511"}},
        {"address": "", "payload": "iwxxm"},
    ):
        refused(document(source=source))


@pytest.mark.parametrize(
    "change",
    [
        {"limits": {"max_message_bytes": 16 * 1024 * 1024 + 1}},
        {"limits": {"queue_depth": 0}},
        {"limits": {"idle_seconds": True}},
        {"limits": {"idle_seconds": 1.5}},
        {"limits": {"retries": 3}},
        {"synthetic": "false"},
        {"aixm_as_of": "now"},
        {"broker": {"host": "amqps://broker.example"}},
        {"broker": {"host": "localhost", "port": 0}},
        {"broker": {}},
        {"publish": {}},
    ],
)
def test_other_values_are_refused(document, change):
    refused(document(**change))


def test_synthetic_has_no_default(document):
    base = document()
    del base["synthetic"]
    assert "synthetic" in refused(base)


def test_a_file_is_read_strictly_and_its_names_are_relative_to_it(document, tmp_path):
    base = copy.deepcopy(document())
    for name, path in base["tls"].items():
        (tmp_path / name).write_bytes(Path(path).read_bytes())
        base["tls"][name] = name
    path = tmp_path / "bridge.json"
    path.write_text(json.dumps(base))
    client_context(load(path, environ={}).tls)
    text = path.read_text()
    for bad in (
        text.replace('"synthetic": true', '"synthetic": true, "synthetic": false'),
        text[:-1],
        "[" * 5000,
        " " * (MAX_CONFIG_BYTES + 1) + text,
        "[]",
    ):
        path.write_text(bad)
        with pytest.raises(ConfigRefused):
            load(path, environ={})
    with pytest.raises(ConfigRefused):
        load(tmp_path / "absent.json", environ={})


# ------------------------------------------------- one message, without a transport around it


def translate(document, octets, **changes):
    config = parse(document(**changes), environ={})
    return payloads.translate(config, octets, times.frozen_clock())


def test_the_payloads_are_the_adapters_the_task_names():
    assert {kind: adapter.name for kind, adapter in payloads.PAYLOADS.items()} == {
        "aixm-5.1.1": "aixm511",
        "digital-notam": "aixm511",
        "iwxxm": "iwxxm",
    }


def test_the_payload_is_never_looked_at_to_choose_the_adapter(document):
    """An IWXXM report on an address configured for AIXM goes to `aixm511`, which refuses it."""
    outcome = translate(document, message(IWXXM))
    assert outcome.code == "adapter-refused" and "aixm511" in outcome.text


def test_a_stated_content_encoding_is_refused_and_not_decoded(document):
    encoding = b"\x40" * 7 + symbol("gzip")
    octets = b"\x00\x53\x73\xc0" + bytes([len(encoding) + 1, 8]) + encoding + message(AIXM)
    outcome = translate(document, octets)
    assert outcome.code == "content-encoding-unsupported" and "gzip" in outcome.text


def test_any_failure_of_an_adapter_refuses_the_message(document, monkeypatch):
    def broken(self, payload):
        raise RecursionError("x" * 5000)

    monkeypatch.setattr(payloads.IwxxmAdapter, "to_cdm", broken)
    source = {"address": "a", "payload": "iwxxm"}
    outcome = translate(document, message(IWXXM), source=source)
    assert outcome.code == "adapter-refused" and len(outcome.detail) == payloads.MAX_DETAIL


def test_what_the_broker_is_told_of_a_refusal_holds_nothing_of_the_payload(document):
    """`text` goes back to the broker. The adapter's own message stays in the record."""
    outcome = translate(document, message(b"<private-plan/>"))
    assert outcome.code == "adapter-refused" and outcome.detail
    assert "private-plan" not in outcome.text


def test_the_synthetic_flag_is_the_configured_one(document):
    for synthetic in (True, False):
        outcome = translate(document, message(NOTAM), synthetic=synthetic)
        assert {obj.source.synthetic for obj in outcome.objects} == {synthetic}


def test_a_cancelled_slice_needs_the_configured_instant(document):
    path = FIXTURES / "aixm511/dnotam/cases/cancellation.xml"
    octets = message(path.read_bytes())
    refusal = translate(document, octets)
    assert refusal.code == "adapter-refused" and "as_of" in refusal.detail
    result = translate(document, octets, aixm_as_of="receipt")
    assert payloads.AS_OF_BASIS in json.dumps(result.record())
