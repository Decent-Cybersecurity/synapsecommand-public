"""The `aidc` adapter (#50): AIDC messages of the Pan Regional ICD, Version 1.0.

These tests hold the adapter to what `fixtures/aidc/spec/aidc_pin.json` says the document defines and
to decisions D91 to D94 and D101 of docs/adapter-expansion-implementation.md.
"""
from __future__ import annotations

import json
import pathlib
import pickle
import re

import pytest

import synapse_cdm
from synapse_cdm import harness, ids, suite, times
from synapse_cdm.adapter import InputTooDeep, InputTooLarge, discover
from synapse_cdm.adapters import aidc
from synapse_cdm.adapters.aidc import MESSAGES, AidcAdapter, AidcRefused, crc_of, twin_of
from synapse_cdm.manifest import ClaimStatus, LicenseClass, LimitKind, UnknownFields
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "aidc"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
FROZEN = times.frozen_clock()
CASES = sorted(p.stem for p in FIXTURES.glob("*.aidc"))
WHO = "EXRCS71-XZZA-XZZB"


def octets(name: str) -> bytes:
    return (FIXTURES / f"{name}.aidc").read_bytes()


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.parsed.json").read_text(encoding="utf-8"))


def sent(text: str) -> bytes:
    """A text under a header with its own checksum."""
    return f"280730 XZZUZQZX 2.000091-4.261228073015-5.{crc_of(text)}-\n{text}".encode()


def translate(document):
    return AidcAdapter(clock=FROZEN).to_cdm(document)


def block_of(document) -> dict:
    return translate(document)[0].payload["aidc"]


def dumped(objects):
    return [o.model_dump(mode="json") for o in objects]


def refused(document, code: str) -> AidcRefused:
    with pytest.raises(AidcRefused) as caught:
        translate(document)
    assert caught.value.code == code, str(caught.value)
    return caught.value


# -- the gate ------------------------------------------------------------------------------------


def test_the_adapter_is_registered_and_claims_its_ordinal():
    cls = discover()["aidc"]
    assert cls is AidcAdapter
    assert (cls.name, cls.version, cls.direction, cls.system) == ("aidc", "1.0.0", "ingest", "AIDC")
    assert aidc.__doc__.splitlines()[0].startswith("`aidc`, #50 in the ordinal table: ")


def test_the_harness_passes_every_fixture_on_every_column():
    report = harness.run(AidcAdapter.fixture_instance(clock=FROZEN), FIXTURES)
    assert report["failed"] == 0 and report["passed"] == 2 * len(CASES)
    for result in report["results"]:
        checks = result["checks"]
        for column in ("translate", "schema", "provenance", "golden"):
            assert checks[column] == "PASS", (result["fixture"], column, result["problems"])
        assert checks["roundtrip"] == "SKIP"  # ingest-only: inapplicable, never passed
        if result["fixture"].endswith(".parsed.json"):
            assert checks["lossless"] == "PASS", (result["fixture"], result["problems"])
            assert result["preservation"]["basis"] == "ledger"
            assert result["preservation"]["counts"]["LOST"] == 0


def test_the_fixture_set_is_listed_synthetic_and_paired_with_its_twins():
    assert support.provenance_problems(FIXTURES) == []
    assert support.twin_problems(FIXTURES) == []
    assert len(CASES) == 22


def test_the_builder_check_is_current_and_writes_nothing(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


#: CONTRIBUTING.md, "Identifiers and places in observation fixtures": what each part may state.
IDENTIFIERS = {
    r"\b([A-Z]{8})\b(?= 2\.| [A-Z]{8}|\n)": r"XZZ[UVW]ZQZX",
    r"\([A-Z]{3}-(?!/|RMK/)(\w+)": r"EXRCS\d\d",
    r"FMH/(\S+)": r"EXRCS\d\d",
    r"-(XZZ\w)[-)]": r"XZZ[A-C]",
    r"-(\w+)/\d{4,6}[FA]\d": r"XZZA[A-E](?:\d{6})?|\d{4}N\d{5}E",
    r"REG/(\S+)": r"[\d-]{7,8}",
    r"ADS/(\S+?)\)": r"0|\.00-00005\d[0-9A-F]+",
    r"CODE/(\w+)": r"0029[0-9A-F]{2}",
}


@pytest.mark.parametrize("name", CASES)
def test_every_identifier_and_position_follows_the_convention(name):
    text = octets(name).decode("ascii")
    seen = 0
    for part, admitted in IDENTIFIERS.items():
        for value in re.findall(part, text):
            assert re.fullmatch(admitted, value), (part, value)
            seen += 1
    assert seen
    assert support.positions_outside_the_rectangle(dumped(translate(octets(name)))) == []


@pytest.mark.parametrize("name", CASES)
def test_the_parse_of_each_text_is_its_twin_and_both_translate_to_one_result(name):
    assert twin_of(octets(name)) == load(name)
    assert dumped(translate(octets(name))) == dumped(translate(load(name)))
    assert json.loads((GOLDEN / f"{name}.cdm.json").read_text()) == json.loads(
        (GOLDEN / f"{name}.parsed.cdm.json").read_text()
    )


def test_the_pin_record_names_every_fixture_and_the_messages_read():
    from synapse_cdm.evidence import digest

    pin = json.loads((SPEC / "aidc_pin.json").read_text(encoding="utf-8"))
    on_disk = {
        p.relative_to(FIXTURES).as_posix()
        for directory in (FIXTURES, MALFORMED, REFUSALS)
        for p in directory.iterdir()
        if p.is_file() and p.name != "README.md"
    }
    assert set(pin["files"]) == on_disk and pin["file_count"] == len(on_disk)
    for name, record in pin["files"].items():
        assert digest(FIXTURES / name) == (record["sha256"], record["bytes"]), name
    defined = pin["what_the_document_defines"]["messages"]
    assert defined["count"] == len(MESSAGES) == 21
    assert defined["contents"] == {
        title: {
            "section": c.section,
            "role": c.role,
            "fields": ["3", *c.fields] + ["text"] * bool(c.text),
            "field_22_must_add": list(c.mandatory),
            "field_22_may_add": [n for n in c.optional if n not in c.mandatory],
        }
        for title, c in MESSAGES.items()
    }


def test_no_published_document_is_in_the_fixture_set():
    assert sorted(p.name for p in SPEC.iterdir() if p.suffix != ".pdf" and p.is_file()) == [
        "aidc_pin.json", "aidc_terms.json", "build_fixtures.py",
    ]


# -- which messages, and what each becomes -------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_every_message_is_one_event(name):
    (event,) = translate(octets(name))
    block = event.payload["aidc"]
    aidc.MessageBlock.model_validate(block)
    title = block["message_type"]
    assert event.event_type.value == ("PLAN_INJECT" if title == "CPL" else "STATUS_CHANGE")
    assert event.severity.value == ("WARNING" if title == "EMG" else "INFO")
    assert event.geometry is None
    assert block["contract"] == aidc.CONTRACT and block["role"] == MESSAGES[title].role


def test_the_messages_without_a_fixture_have_the_format_of_another():
    """PCA and AOC have the format of TOC, and ASM that of LAM."""
    held = {twin["fields"]["3"] for twin in map(load, CASES)}
    assert set(MESSAGES) - held == {"PCA", "AOC", "ASM"}
    for text in (f"(PCA-{WHO})", f"(AOC-{WHO})", "(ASM)"):
        assert block_of(sent(text))["message_type"] == text[1:4]


def test_a_proposal_never_reads_as_what_was_agreed():
    roles = {title: c.role for title, c in MESSAGES.items()}
    assert {t for t, r in roles.items() if r == "proposal"} == {"CDN"}
    assert {t for t, r in roles.items() if r == "answer"} == {"ACP", "REJ", "PCA", "LAM", "LRM"}
    answer = block_of(octets("acp_acceptance"))
    assert answer["referenced_message"] == {"location": "XZZV", "message_id": "000007"}
    assert "estimate" not in answer  # what was accepted is in the message it names


def test_an_estimate_is_read_item_by_item():
    estimate = block_of(octets("abi_block_level"))["estimate"]
    assert estimate == {
        "position": {"text": "5706N02124E", "lat": 57.1, "lon": 21.4},
        "time": "0822",
        "level": {
            "level": "F310", "block_upper": "F350", "crossing_level": "F290",
            "crossing_condition": "A",
        },
        "mach_restriction": {"mach": "M084", "limit": "or greater"},
        "deviation": {"kind": "weather", "distance_nm": 20, "side": "left"},
    }
    assert block_of(octets("pcm_profile"))["estimate"]["position"] == {
        "text": "XZZAC057030", "reference_point": "XZZAC", "bearing": "057", "distance_nm": "030",
    }


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("F330", {"level": "F330"}),
        ("A090", {"level": "A090"}),
        ("F320F340", {"level": "F320", "block_upper": "F340"}),
        ("F360F340C", {"level": "F360", "crossing_level": "F340", "crossing_condition": "C"}),
        ("F310F330B", {"level": "F310", "crossing_level": "F330", "crossing_condition": "B"}),
    ],
)
def test_a_block_and_a_crossing_level_are_told_apart_by_the_condition(text, level):
    block = block_of(sent(f"(EST-EXRCS71-XZZA-XZZAB/0815{text}-XZZB)"))
    assert block["estimate"]["level"] == level


def test_the_fields_of_doc_4444_are_carried_as_text():
    block = block_of(octets("cpl_current_flight_plan"))
    assert (block["field_8"], block["field_9"], block["field_10"]) == (
        "IS", "B789/H", "SDE2FGIJ1RWY/LB1",
    )
    assert block["field_18"] == "PBN/A1L1 REG/0000053 RMK/SYNTHETIC FLIGHT"
    assert block["route"] == {
        "speed": "N0450", "level": "F350", "route": "XZZAA X901 XZZAB DCT XZZAC", "truncated": False,
    }
    assert block_of(octets("abi_notification"))["route"]["truncated"] is True


def test_a_track_update_states_a_change_or_its_end():
    change = block_of(octets("tru_track_update"))["track_update"]
    assert (change["present_level"], change["heading_magnetic"], change["speed"]) == (
        "F340", "045", "I0250",
    )
    assert change["deviation"] == {"kind": "weather", "distance_nm": 25, "side": "either"}
    assert block_of(octets("tru_cancelled"))["track_update"] == {
        "speed_cancelled": True, "deviation_cancelled": True,
    }


def test_the_data_link_messages_are_read_and_the_report_is_not_decoded():
    logon = block_of(octets("fan_logon"))["data_link_logon"]
    assert (logon["registration"], logon["applications"]) == ("00-00053", ["ATC01", "ADS01"])
    assert logon["position"] == {"text": "5706N02124E", "lat": 57.1, "lon": 21.4}
    assert block_of(octets("fcn_connected"))["connection"] == {"status": "2", "frequency": "118.005"}
    assert block_of(octets("ads_report"))["surveillance_report"] == "in the residual"
    assert block_of(octets("ads_no_more"))["surveillance_report"] == "none"


def test_an_error_report_names_the_code_the_field_and_the_text():
    assert block_of(octets("lrm_error"))["error"] == {
        "error_code": "17", "field_number": "16",
        "error_text": "SYNTHETIC ERROR TEXT WITH A / IN IT",
    }
    assert block_of(sent("(LRM-RMK/57//SYNTHETIC)"))["error"] == {
        "error_code": "57", "error_text": "SYNTHETIC",
    }
    assert block_of(sent("(LRM-RMK/1/ /)"))["error"] == {"error_code": "1"}


# -- the header: identity, time and the checksum -------------------------------------------------


def test_the_checksum_is_the_one_the_document_names():
    """`CF71` is what the document's own headers carry for `(LAM)`; `31C3` is the check value of
    CRC-CCITT (XModem) over the digits 1 to 9."""
    assert (crc_of("(LAM)"), crc_of("123456789")) == ("CF71", "31C3")
    assert crc_of("(LAM\r\n)") == "CF71"  # characters that do not print are left out


def test_a_text_that_was_changed_on_the_way_is_refused():
    text = octets("toc_transfer")
    refused(text.replace(b"EXRCS53", b"EXRCS54"), "crc-mismatch")
    twin = load("toc_transfer")
    twin["header"]["crc"] = "0000"
    refused(twin, "crc-mismatch")


def test_identity_is_the_message_number_and_never_the_call_sign():
    event = translate(octets("toc_transfer"))[0]
    key = "XZZUZQZX#000012@2026-12-28T07:12:15.000Z"
    assert [s.external_id for s in event.source_ids] == [key]
    assert event.event_id == ids.derive("AIDC", key, kind="event")
    assert event.source.original_id == "XZZUZQZX#000012"
    assert times.render(event.observed_at) == "2026-12-28T07:12:15.000Z"
    other = sent(f"(TOC-{WHO})")
    assert translate(other)[0].event_id == translate(sent("(TOC-EXRCS72-XZZA-XZZB)"))[0].event_id


def test_received_at_comes_from_the_injected_clock_and_identity_is_stable():
    first, second = translate(octets("est_estimate")), translate(octets("est_estimate"))
    assert dumped(first) == dumped(second)
    assert first[0].received_at == FROZEN()


# -- what is kept --------------------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_the_event_holds_the_whole_message(name):
    assert translate(octets(name))[0].residual.data == load(name)


def test_a_line_break_is_a_space_and_none_after_a_hyphen():
    one = f"(CDN-{WHO}-14/XZZAB/0815F350)"
    assert block_of(sent(one.replace("-14/", "-\r\n14/")))["estimate"] == block_of(sent(one))["estimate"]


def test_a_key_that_is_no_field_is_kept_and_never_read():
    twin = load("toc_transfer")
    twin["note"] = {"7": "EXRCS99"}
    twin["fields"]["note"] = "beside the fields"
    event = translate(twin)[0]
    assert event.payload == translate(octets("toc_transfer"))[0].payload
    assert event.residual.data["note"] == {"7": "EXRCS99"}
    assert event.residual.data["fields"]["note"] == "beside the fields"


@pytest.mark.parametrize(
    "change",
    [
        lambda t: t["fields"].__setitem__("7", "EXRCS99"),
        lambda t: t["fields"].__setitem__("14", "XZZAB/0815F350"),
        lambda t: t["fields"].pop("16"),
        lambda t: t.pop("text"),
        lambda t: t["header"].pop("time_stamp"),
        lambda t: t["header"].__setitem__("originator", "XZZU"),
        lambda t: t["header"].__setitem__("priority", "FF"),
        lambda t: t["header"].update(priority="FF", addressees=[]),
        lambda t: t.__setitem__("text", t["text"] + "\n"),
    ],
)
def test_a_twin_that_says_what_its_text_does_not_is_refused(change):
    twin = load("toc_transfer")
    change(twin)
    refused(twin, "bad-twin")


def test_the_conformance_suite_finds_every_unknown_field_it_injects():
    verdict = suite.check_unknown_fields(AidcAdapter(clock=FROZEN), FIXTURES, clock=FROZEN)
    assert (verdict["verdict"], verdict["details"]["documents_probed"]) == ("PASS", len(CASES)), verdict


# -- refusals ------------------------------------------------------------------------------------

REFUSAL_CODES = {
    "doc_4444_message": "unknown-message-type",
    "envelope_of_a_fixed_network": "bad-character",
    "message_number_in_the_text": "bad-message-type",
    "optional_data_field_1": "bad-header",
    "text_without_a_header": "no-header",
}
MALFORMED_CODES = {
    "acknowledgement_with_a_flight": "bad-composition",
    "amended_field_twice": "repeated-field",
    "checksum_of_another_text": "crc-mismatch",
    "connection_status_of_three": "bad-value",
    "cruise_climb_into_a_block": "bad-value",
    "degrees_with_minutes_on_one_side": "bad-position",
    "departure_with_a_time": "bad-value",
    "destination_before_another_field": "bad-amendment",
    "deviation_before_the_mach_number": "bad-value",
    "deviation_with_a_leading_zero": "bad-value",
    "error_code_with_a_leading_zero": "bad-value",
    "estimate_at_minute_sixty": "bad-value",
    "estimate_beyond_the_pole": "bad-position",
    "estimate_without_a_destination": "bad-composition",
    "field_the_message_does_not_have": "bad-amendment",
    "filing_time_of_day_zero": "bad-value",
    "heading_of_zero": "bad-value",
    "logon_without_an_application": "bad-element",
    "no_closing_parenthesis": "not-a-message",
    "no_time_stamp": "bad-header",
    "notification_without_a_route": "bad-composition",
    "offset_to_both_sides": "bad-value",
    "remark_without_its_indicator": "bad-value",
    "route_without_a_speed": "bad-value",
    "ssr_code_with_an_eight": "bad-value",
    "time_stamp_of_month_thirteen": "bad-date",
    "track_update_out_of_order": "bad-element",
    "track_update_with_nothing": "bad-composition",
    "two_messages": "not-a-message",
}


@pytest.mark.parametrize(("directory", "codes"), [(MALFORMED, MALFORMED_CODES), (REFUSALS, REFUSAL_CODES)])
def test_every_text_of_the_refusal_sets_is_refused_for_its_own_reason(directory, codes):
    names = [p.name for p in harness.select_fixtures(directory)]
    assert names == sorted(f"{name}.aidc" for name in codes)
    for name in names:
        refused((directory / name).read_bytes(), codes[name.removesuffix(".aidc")])


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("(TOC-/ASUP-XZZA-XZZB)", "bad-value"),
        (f"(TRU-{WHO}-CFL/370)", "bad-value"),
        (f"(TRU-{WHO}-RFL/F330F310A)", "bad-value"),
        (f"(TRU-{WHO}-HDG/361)", "bad-value"),
        (f"(TRU-{WHO}-OTD/W0L)", "bad-value"),
        (f"(TRU-{WHO}-SPD/0 SPD/M084)", "bad-element"),
        (f"(FAN-{WHO}-SMI/FML FMH/EXRCS71 REG/0000071 FPO/XZZAB FCO/ADS01)", "bad-value"),
        (f"(FAN-{WHO}-SMI/FML FMH/EXRCS71 REG/0000071 FCO/ADS00)", "bad-value"),
        (f"(FCN-{WHO}-FREQ/118.005)", "bad-element"),
        (f"(FCN-{WHO}-CPD/2 FREQ/0118.00)", "bad-value"),
        (f"(ADS-{WHO}-0)", "bad-value"),
        (f"(CDN-{WHO}-NZAA)", "bad-amendment"),
        (f"(CDN-{WHO}-14/XZZAB/0815)", "bad-value"),
        (f"(CDN-{WHO}-14/XZZAB/0815F350/GM084/W20L/O30R)", "bad-value"),
        (f"(CDN-{WHO}-14/00N18100E/0815F350)", "bad-position"),
        (f"(CDN-{WHO}-15/N045F350 XZZAA)", "bad-value"),
        ("(EST)", "bad-composition"),
        ("(ESTX-EXRCS71-XZZA-XZZAB/0815F350-XZZB)", "unknown-message-type"),
        ("()", "not-a-message"),
    ],
)
def test_a_value_the_document_does_not_admit_is_refused(text, code):
    refused(sent(text), code)


def test_detect_reads_the_header_and_the_message_type():
    adapter = AidcAdapter()
    assert adapter.detect(octets("lam_acknowledgement")) and adapter.detect(load("fan_logon"))
    assert not adapter.detect((REFUSALS / "doc_4444_message.aidc").read_bytes())
    for other in (b"", b"{}", b"\xff\xfe", b"(LAM)", {}, {"fields": 3}, None):
        assert adapter.detect(other) is False


def test_a_refusal_never_quotes_the_text_and_survives_pickling():
    refusal = refused(sent(f"(TRU-{WHO}-CFL/SECRETVALUE)"), "bad-value")
    assert "SECRETVALUE" not in str(refusal)
    assert "XZSECRET" not in str(refused(sent("(XZSECRET)"), "unknown-message-type"))
    again = pickle.loads(pickle.dumps(refusal))
    assert (again.code, str(again)) == (refusal.code, str(refusal))


# -- bounds and the declaration ------------------------------------------------------------------


def test_a_twin_past_the_depth_bound_is_refused():
    deep: object = "x"
    for _ in range(aidc.MAX_DEPTH + 1):
        deep = {"a": deep}
    with pytest.raises(InputTooDeep):
        translate({**load("lam_acknowledgement"), "deep": deep})


def test_input_past_the_bound_or_of_another_type_is_refused():
    with pytest.raises(InputTooLarge):
        translate(b" " * (aidc.MAX_INPUT_BYTES + 1))
    long = {**load("lam_acknowledgement"), "text": "(" + " " * aidc.MAX_INPUT_BYTES + "LAM)"}
    refused(long, "too-large")
    refused(42, "unsupported-input")
    refused({}, "bad-twin")
    refused("280730 XZZUZQZX \u00e9", "bad-character")


def test_the_declaration_states_its_caps_its_class_and_an_honest_claim():
    metadata = AidcAdapter.metadata
    limits = metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth, limits.max_objects) == (64 * 1024, 8, 1)
    here = pathlib.Path(__file__).resolve().parent
    for name in ("max_input_bytes", "max_depth", "max_objects"):
        assert limits.declared_because[name].kind is LimitKind.IMPLEMENTATION_CAP
        module, function = limits.declared_because[name].test.split("::")
        assert f"def {function}(" in (here / pathlib.Path(module).name).read_text()
    assert metadata.license_class is LicenseClass.PUBLIC_GOVERNMENT
    # The 3.12.0 release commit (2026-12-25) flips the evidence declaration it landed with.
    assert metadata.evidence.available is True
    assert metadata.claim_status is ClaimStatus.VERIFIED
    assert metadata.capabilities.unknown_fields is UnknownFields.PRESERVED
