"""The `oldi` adapter (#49): OLDI messages in ADEXP, on the reader it shares with `adexp`.

The document is EUROCONTROL-SPEC-106, Edition 6.0 (`fixtures/oldi/spec/oldi_pin.json`). These tests
hold the adapter to what the pin record says the document defines and to decisions D91 to D94, D99 and D100 of
docs/adapter-expansion-implementation.md. The grammar itself is tested in
`tests/test_cdm_adexp_adapter.py`.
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
from synapse_cdm.adapters import adexp, oldi
from synapse_cdm.adapters import adexp_codec as codec
from synapse_cdm.adapters.adexp_codec import AdexpRefused
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.adapters.oldi import MESSAGES, OldiAdapter, twin_of
from synapse_cdm.manifest import ClaimStatus, LicenseClass, LimitKind, UnknownFields
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "oldi"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
FROZEN = times.frozen_clock()
CASES = sorted(p.stem for p in FIXTURES.glob("*.oldi"))
AS_OF = AsOf("2026-12-28T06:00:00.000Z", "the delivery time of the test")
NUMBER = "-REFDATA -SENDER -FAC XZZU1 -RECVR -FAC XZZU2 -SEQNUM 090 "
ANSWERS = "-MSGREF -SENDER -FAC XZZU2 -RECVR -FAC XZZU1 -SEQNUM 089 "
FLIGHT = "-ARCID EXRCS41 -ADEP XZZA -ADES XZZB "


def octets(name: str) -> bytes:
    return (FIXTURES / f"{name}.oldi").read_bytes()


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.parsed.json").read_text(encoding="utf-8"))


def translate(document, as_of=AS_OF):
    return OldiAdapter(clock=FROZEN, as_of=as_of).to_cdm(document)


def packaged(document):
    return OldiAdapter.fixture_instance(clock=FROZEN).to_cdm(document)


def block_of(document, **options) -> dict:
    return translate(document, **options)[0].payload["oldi"]


def dumped(objects):
    return [o.model_dump(mode="json") for o in objects]


def refused(document, code: str, **options) -> AdexpRefused:
    with pytest.raises(AdexpRefused) as caught:
        translate(document, **options)
    assert caught.value.code == code, str(caught.value)
    return caught.value


# -- the gate ------------------------------------------------------------------------------------


def test_the_adapter_is_registered_and_claims_its_ordinal():
    cls = discover()["oldi"]
    assert cls is OldiAdapter
    assert (cls.name, cls.version, cls.direction, cls.system) == ("oldi", "1.0.0", "ingest", "OLDI")
    assert oldi.__doc__.splitlines()[0].startswith("`oldi`, #49 in the ordinal table: ")


def test_the_harness_passes_every_fixture_on_every_column():
    report = harness.run(OldiAdapter.fixture_instance(clock=FROZEN), FIXTURES)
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
    assert len(CASES) == 20


def test_the_builder_check_is_current_and_writes_nothing(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


#: CONTRIBUTING.md, "Identifiers and places in observation fixtures": what each field may state.
IDENTIFIERS = {
    r"-(?:ADEP|ADES|ALTRNT[12]) (\w+)": r"XZZ[A-Z]",
    r"-ARCID (\w+)": r"EXRCS\d\d",
    r"-ARCADDR (\w+)": r"0029[0-9A-F]{2}",
    r"-FAC (\w+)": r"XZZU\d",
    r"-UNITID (\w+)": r"XZZU\d",
    r"-(?:PTID|MFX|APPLIPT|COP) (\w+)": r"XZZ[A-Z]{2}|GEO\d\d|REF\d\d",
    r"-SID (\w+)": r"XZZ[A-Z]{2}\d[A-Z]",
    r"-(?:SECTOR|PNTSECTOR|SKSEC|SECID) (\w+)": r"XZ\w+",
    r"-(?:CMLTSP|ADSADDRESS|CPDLCADDRESS) (\w+)": r"0{34}(?:00)?\d\d",
}


@pytest.mark.parametrize("name", CASES)
def test_every_identifier_and_position_follows_the_convention(name):
    text = " ".join(octets(name).decode("ascii").split())
    seen = 0
    for field, admitted in IDENTIFIERS.items():
        for value in re.findall(field, text):
            assert re.fullmatch(admitted, value), (field, value)
            seen += 1
    assert seen
    assert support.positions_outside_the_rectangle(dumped(packaged(octets(name)))) == []


@pytest.mark.parametrize("name", CASES)
def test_the_parse_of_each_text_is_its_twin_and_both_translate_to_one_result(name):
    assert twin_of(octets(name)) == load(name)
    assert dumped(packaged(octets(name))) == dumped(packaged(load(name)))
    assert json.loads((GOLDEN / f"{name}.cdm.json").read_text()) == json.loads(
        (GOLDEN / f"{name}.parsed.cdm.json").read_text()
    )


def test_the_pin_record_names_every_fixture_and_the_messages_read():
    from synapse_cdm.evidence import digest

    pin = json.loads((SPEC / "oldi_pin.json").read_text(encoding="utf-8"))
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
    assert defined["count"] == len(MESSAGES) == 41
    assert defined["contents"] == {
        title: {
            "section": c.section,
            "role": c.role,
            "states": ["TITLE", "REFDATA"] + ["ARCID"] * c.names_flight + ["MSGREF"] * c.refers
            + list(c.items),
        }
        for title, c in MESSAGES.items()
    }


def test_no_published_document_is_in_the_fixture_set():
    assert sorted(p.name for p in SPEC.iterdir() if p.suffix != ".pdf" and p.is_file()) == [
        "build_fixtures.py", "oldi_pin.json", "oldi_terms.json",
    ]


# -- which messages, and what each becomes -------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_every_message_is_one_status_event(name):
    (event,) = packaged(octets(name))
    assert (event.object_type if hasattr(event, "object_type") else None) is None
    assert (event.event_type.value, event.severity.value) == ("STATUS_CHANGE", "INFO")
    assert event.geometry is None
    block = event.payload["oldi"]
    oldi.MessageBlock.model_validate(block)
    assert block["contract"] == oldi.CONTRACT and block["role"] == MESSAGES[block["title"]].role


@pytest.mark.parametrize("title", sorted(MESSAGES))
def test_every_message_of_the_edition_is_read(title):
    composition = MESSAGES[title]
    text = f"-TITLE {title} {NUMBER}"
    text += "-ARCID EXRCS41 " if composition.names_flight else ""
    text += ANSWERS if composition.refers else ""
    block = block_of(text)
    assert (block["title"], block["message_name"]) == (title, composition.name)
    assert block.get("missing_items", []) == [i.replace("|", " or ") for i in composition.items]


@pytest.mark.parametrize("title", oldi.NOT_IN_THE_EDITION)
def test_a_message_the_edition_no_longer_defines_is_refused_by_name(title):
    assert title in str(refused(f"-TITLE {title} {NUMBER}{FLIGHT}", "out-of-scope"))


def test_the_two_adapters_share_no_title():
    """Every co-ordination title that ADEXP lists is read here, or named as not in the edition."""
    plans = {*adexp.PLAN_TITLES, *adexp.STATUS_TITLES}
    assert not plans & set(MESSAGES)
    listed = {t for r, group in adexp.OUT_OF_SCOPE.items() if "co-ordination" in r for t in group}
    assert listed - set(MESSAGES) == set(oldi.NOT_IN_THE_EDITION)
    assert set(MESSAGES) - listed == {"BYP", "CCD", "FDM", "PST", "RST", "SFP", "SKN", "TFD"}


def test_a_proposal_never_reads_as_what_was_agreed():
    roles = {title: c.role for title, c in MESSAGES.items()}
    assert {t for t, r in roles.items() if r == "proposal"} == {"RAP", "RRV", "CDN", "TIP", "BYP"}
    assert {t for t, r in roles.items() if r == "request"} == {"ROF", "RST", "CRQ", "RRQ", "RTI"}
    assert {t for t, r in roles.items() if r == "answer"} == {"LAM", "CRP", "SBY", "ACP", "RJC"}
    assert roles["ACT"] == roles["REV"] == roles["PAC"] == "co-ordination"
    answer = block_of(octets("acp_acceptance"))
    assert answer["referenced_messages"] == [
        {"sender": "XZZU1", "receiver": "XZZU2", "sequence_number": "014"}
    ]
    assert "coordination" not in answer  # what was accepted is in the message it names


def test_a_transfer_is_a_point_or_a_gate_a_time_and_a_level():
    assert block_of(octets("abi_notification"))["coordination"] == {
        "point": "XZZAB", "time": "0815", "level": "F330",
    }
    assert block_of(octets("act_activation_at_a_gate"))["coordination"] == {
        "gate": "GATE1", "time": "0821", "level": "F290", "supplementary_level": "F250A",
    }


def test_the_change_of_frequency_carries_its_conditions():
    block = block_of(octets("cof_change_of_frequency"))
    assert block["release"] == "F" and block["cleared_level"] == {"level": "F270"}
    assert (block["assigned_heading"], block["assigned_speed"], block["speed_limit"]) == (
        "045", "N0430", "MIN",
    )
    assert (block["assigned_rate"], block["rate_limit"]) == ("C15", "EQL")
    assert block["directs"] == [{"start": "XZZAB", "end": "XZZAC"}]
    assert (block["frequency"], block["sector"]) == ("118005", "XZE1")


def test_the_four_fields_that_adexp_has_as_subfields_only():
    assert oldi.EXTRA_PRIMARY & codec.PRIMARY == set()
    assert block_of(octets("rls_release"))["released_level_lower"] == "F290"
    assert block_of(octets("skn_skip"))["unit"] == "XZZU1"
    text = f"-TITLE RLS {NUMBER}{FLIGHT}-RELEASE C -CRFL2 F350 -GID GATE1"
    block = block_of(text)
    assert (block["released_level_upper"], block["gate"]) == ("F350", "GATE1")
    assert codec.twin_of(text)["message"]["unrecognised"] == ["-CRFL2 F350 -GID GATE1"]


def test_the_logon_and_the_sector_plan_are_read_item_by_item():
    first, second = block_of(octets("lof_logon"))["logons"]
    assert first["transport_address"] == "0" * 36 + "11"
    assert [a["application"] for a in first["applications"]] == ["ADS", "CPDLC", "ATI"]
    assert "address" not in first["applications"][0]  # version 00: the application is not wanted
    assert "transport_address" not in second and second["field"] == "ATNLOGONB2"
    east, west = block_of(octets("sfp_sector_plan"))["sectorisation"]
    assert (east["sector"], west["sector"]) == ("XZE", "XZW")
    assert east["elementary_sectors"][1] == {
        "identifier": "XZE02", "level_block": ["F315", "F345"], "frequency": "118005",
    }


def test_a_trajectory_with_coordinates_is_carried_and_draws_no_plan():
    objects = translate(octets("bfd_trajectory"))
    block = objects[0].payload["oldi"]
    assert len(objects) == 1 and block["no_plan_object"] == "no-flight-identifier"
    assert [p["position"] for p in block["route_points"]] == [
        {"lat": 57.1, "lon": 21.4}, {"lat": 57.7, "lon": 23.4},
    ]


# -- composition ---------------------------------------------------------------------------------


def test_an_absent_mandatory_item_is_named_and_the_message_is_read():
    block = block_of(octets("act_items_missing"))
    assert block["missing_items"] == ["FLTTYP", "EQCST", "ROUTE or RTEPTS"]
    assert block["unrecognised"] == ["XZLOCAL"]
    assert "missing_items" not in block_of(octets("abi_notification"))


@pytest.mark.parametrize(
    ("text", "item"),
    [
        (f"-TITLE ACT {FLIGHT}", "REFDATA"),
        (f"-TITLE ACT {NUMBER}-ADEP XZZA -ADES XZZB", "ARCID"),
        (f"-TITLE REV {NUMBER}{FLIGHT}", "MSGREF"),
        (f"-TITLE ACP {NUMBER}", "MSGREF"),
    ],
)
def test_a_message_that_cannot_be_placed_is_refused(text, item):
    assert f"no {item}," in str(refused(text, "missing-item"))


# -- identity and time ---------------------------------------------------------------------------


def test_identity_is_the_message_number_and_never_the_call_sign():
    text = octets("act_activation_at_a_gate").decode("ascii")
    event = translate(text)[0]
    key = "XZZU1>XZZU2#002@2026-12-28T06:00:00.000Z"
    assert [s.external_id for s in event.source_ids] == [key]
    assert event.event_id == ids.derive("OLDI", key, kind="event")
    assert event.source.original_id == "XZZU1>XZZU2#002"
    assert translate(text.replace("EXRCS22", "EXRCS77"))[0].event_id == event.event_id
    assert translate(text.replace("-SEQNUM 002", "-SEQNUM 003"))[0].event_id != event.event_id


def test_a_number_that_comes_round_again_is_another_message():
    text = octets("act_activation_at_a_gate")
    later = AsOf("2026-12-28T18:00:00.000Z", "the delivery time of the test")
    assert translate(text)[0].event_id != translate(text, as_of=later)[0].event_id


def test_a_message_needs_the_callers_context():
    refused(octets("abi_notification"), "no-message-time", as_of=None)
    event = translate(octets("abi_notification"))[0]
    assert event.payload["oldi"]["message_time_basis"] == "caller"
    assert any("the delivery time of the test" in t for t in event.source.transformations)
    assert not any("20YY" in t for t in event.source.transformations)  # no year was read
    with pytest.raises(TypeError):
        OldiAdapter(as_of="2026-12-28T06:00:00.000Z")


def test_a_timestamp_beside_the_items_of_the_edition_is_the_message_time():
    event = translate(octets("tfd_termination"), as_of=None)[0]
    assert times.render(event.observed_at) == "2026-12-28T09:12:30.000Z"
    landing = event.payload["oldi"]["times"][-1]
    assert (landing["kind"], landing["at"]) == ("actual_arrival", "2026-12-28T09:12:00.000Z")
    assert codec.T_CENTURY in event.source.transformations


def test_received_at_comes_from_the_injected_clock_and_identity_is_stable():
    first, second = translate(octets("rls_release")), translate(octets("rls_release"))
    assert dumped(first) == dumped(second)
    assert first[0].received_at == FROZEN()


# -- what is kept --------------------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_the_event_holds_the_whole_message_and_types_every_field_it_knows(name):
    event = packaged(octets(name))[0]
    assert event.residual.data == load(name)
    assert "not_typed" not in event.payload["oldi"]


def test_a_known_field_with_no_place_in_the_block_is_named():
    block = block_of(f"-TITLE BFD {NUMBER}{FLIGHT}-SSRCODE A1234 -NAV SYNTHETIC")
    assert block["not_typed"] == ["NAV"]


def test_a_key_that_is_no_keyword_is_kept_and_never_read():
    twin = load("mac_abrogation")
    twin["note"] = {"ARCID": "EXRCS99"}
    twin["message"]["note"] = "beside the fields"
    event = translate(twin)[0]
    assert event.payload == translate(octets("mac_abrogation"))[0].payload
    assert event.residual.data["beside_message"] == {"note": {"ARCID": "EXRCS99"}}
    assert event.residual.data["message"]["note"] == "beside the fields"


def test_the_conformance_suite_finds_every_unknown_field_it_injects():
    adapter = OldiAdapter.fixture_instance(clock=FROZEN)
    verdict = suite.check_unknown_fields(adapter, FIXTURES, clock=FROZEN)
    assert (verdict["verdict"], verdict["details"]["documents_probed"]) == ("PASS", len(CASES)), verdict


# -- refusals ------------------------------------------------------------------------------------

REFUSAL_CODES = {
    "hop_not_in_the_edition": "out-of-scope",
    "ifpl_flight_plan": "unknown-title",
    "icao_format_of_earlier_editions": "not-a-message",
}
MALFORMED_CODES = {
    "a_line_of_two_messages": "repeated-field",
    "answer_to_nothing": "missing-item",
    "estimate_at_a_point_and_a_gate": "bad-structure",
    "estimate_at_minute_sixty": "bad-value",
    "estimate_at_no_place": "bad-structure",
    "estimate_stated_twice": "repeated-field",
    "estimate_without_a_time": "missing-subfield",
    "frequency_of_five_digits": "bad-value",
    "heading_of_zero": "bad-value",
    "level_without_its_unit": "bad-value",
    "message_number_of_two_digits": "bad-value",
    "message_number_without_a_receiver": "missing-subfield",
    "network_address_of_an_odd_length": "bad-value",
    "no_aircraft_identification": "missing-item",
    "no_message_number": "missing-item",
    "released_level_as_a_structure": "bad-value",
    "sector_without_its_levels": "bad-structure",
    "ssr_code_with_an_eight": "bad-value",
    "title_not_first": "no-title",
    "unit_name_of_nine_characters": "bad-value",
}


@pytest.mark.parametrize(("directory", "codes"), [(MALFORMED, MALFORMED_CODES), (REFUSALS, REFUSAL_CODES)])
def test_every_text_of_the_refusal_sets_is_refused_for_its_own_reason(directory, codes):
    names = [p.name for p in harness.select_fixtures(directory)]
    assert names == sorted(f"{name}.oldi" for name in codes)
    for name in names:
        refused((directory / name).read_bytes(), codes[name.removesuffix(".oldi")])


@pytest.mark.parametrize(
    ("fields", "code"),
    [
        ("-RELEASE X", "bad-value"),
        ("-CSTAT -STATID INI", "missing-subfield"),
        ("-RATE 15", "bad-value"),
        ("-TIMESEP -ARCID EXRCS32 -TIMEINT 60", "bad-value"),
        ("-ATNLOGON -CPCQVLTSP -AGAPPQUALIFIER 1 -AGAPPVERSION 01", "bad-value"),
        ("-ATNLOGONB2 -ADSQVLTSP -AGAPPQUALIFIER 0", "missing-subfield"),
        ("-ATNLOGON -CMLTSP " + "0" * 38 + " -ATNLOGON -CMLTSP " + "0" * 38, "repeated-field"),
        ("-UNITID X", "bad-value"),
    ],
)
def test_a_value_the_standards_do_not_admit_is_refused(fields, code):
    refused(f"-TITLE SDM {NUMBER}{FLIGHT}{fields}", code)


def test_detect_reads_the_title_only():
    adapter = OldiAdapter()
    assert adapter.detect(octets("lam_acknowledgement")) and adapter.detect(load("skn_skip"))
    assert not adapter.detect((REFUSALS / "ifpl_flight_plan.oldi").read_bytes())
    for other in (b"", b"{}", b"\xff\xfe", {}, {"message": 3}, None):
        assert adapter.detect(other) is False


def test_a_refusal_never_quotes_the_text_and_survives_pickling():
    refusal = refused(f"-TITLE COF {NUMBER}{FLIGHT}-FREQ SECRETVALUE", "bad-value")
    assert "SECRETVALUE" not in str(refusal)
    assert "XZSECRET" not in str(refused(f"-TITLE XZSECRET {NUMBER}", "unknown-title"))
    again = pickle.loads(pickle.dumps(refusal))
    assert (again.code, str(again)) == (refusal.code, str(refusal))


# -- bounds and the declaration ------------------------------------------------------------------


def test_a_twin_past_the_depth_bound_is_refused():
    deep: object = "x"
    for _ in range(codec.MAX_DEPTH + 1):
        deep = {"a": deep}
    with pytest.raises(InputTooDeep):
        translate({"message": {"TITLE": "LAM"}, "deep": deep})


def test_text_past_the_bounds_is_refused():
    with pytest.raises(InputTooLarge):
        translate(b" " * (codec.MAX_INPUT_BYTES + 1))
    refused("-TITLE LAM " + "-A " * codec.MAX_FIELDS, "too-many-fields")
    refused(42, "unsupported-input")
    refused({}, "bad-twin")


def test_the_declaration_states_its_caps_its_class_and_an_honest_claim():
    metadata = OldiAdapter.metadata
    limits = metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth, limits.max_objects) == (1024 * 1024, 16, 1)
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
    pin = json.loads((SPEC / "oldi_pin.json").read_text(encoding="utf-8"))
    refused_count = pin["out_of_repository_reading"]["result"]["refused"]
    assert f"{refused_count} of the edition's 91 examples" in next(
        x.summary for x in metadata.limitations if x.id == "published-examples-refused"
    )
