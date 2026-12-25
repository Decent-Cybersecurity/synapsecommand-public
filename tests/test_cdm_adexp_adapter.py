"""The `adexp` adapter (#48) and `adexp_codec`, the ADEXP reader it shares with `oldi`.

The document is EUROCONTROL-SPEC-107, Edition 4.0 (`fixtures/adexp/spec/adexp_pin.json`). It has no
machine-readable form, so these tests hold the reader to what the pin record says the document
defines, and the adapter to decisions D91 to D94 and D99 of docs/adapter-expansion-implementation.md.
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib
import pickle
import re

import pytest

import synapse_cdm
from synapse_cdm import harness, ids, suite, times
from synapse_cdm.adapter import InputTooDeep, InputTooLarge, discover
from synapse_cdm.adapters import adexp
from synapse_cdm.adapters import adexp_codec as codec
from synapse_cdm.adapters.adexp import AdexpAdapter
from synapse_cdm.adapters.adexp_codec import AdexpRefused, twin_of
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.manifest import ClaimStatus, LicenseClass, LimitKind, UnknownFields
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "adexp"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
FROZEN = times.frozen_clock()
CASES = sorted(p.stem for p in FIXTURES.glob("*.adexp"))
UTC = _dt.timezone.utc
AS_OF = AsOf("2026-12-28T06:00:00.000Z", "the delivery time of the test")
HEAD = "-TITLE ICNL -IFPLID XZ00000099 -TIMESTAMP 261228060000 "


def octets(name: str) -> bytes:
    return (FIXTURES / f"{name}.adexp").read_bytes()


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.parsed.json").read_text(encoding="utf-8"))


def translate(document, as_of=AS_OF):
    return AdexpAdapter(clock=FROZEN, as_of=as_of).to_cdm(document)


def packaged(document):
    return AdexpAdapter.fixture_instance(clock=FROZEN).to_cdm(document)


def block_of(document, **options) -> dict:
    return translate(document, **options)[0].payload["adexp"]


def dumped(objects):
    return [o.model_dump(mode="json") for o in objects]


def refused(document, code: str, **options) -> AdexpRefused:
    with pytest.raises(AdexpRefused) as caught:
        translate(document, **options)
    assert caught.value.code == code, str(caught.value)
    return caught.value


def edited(name: str, old: str, new: str) -> bytes:
    text = octets(name).decode("ascii")
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new).encode("ascii")


# -- the gate ------------------------------------------------------------------------------------


def test_the_adapter_is_registered_and_claims_its_ordinal():
    cls = discover()["adexp"]
    assert cls is AdexpAdapter
    assert (cls.name, cls.version, cls.direction, cls.system) == (
        "adexp", "1.0.0", "ingest", "ADEXP",
    )
    assert adexp.__doc__.splitlines()[0].startswith("`adexp`, #48 in the ordinal table: ")


def test_the_harness_passes_every_fixture_on_every_column():
    report = harness.run(AdexpAdapter.fixture_instance(clock=FROZEN), FIXTURES)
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
    assert len(CASES) == 13


def test_the_builder_check_is_current_and_writes_nothing(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


#: CONTRIBUTING.md, "Identifiers and places in observation fixtures": what each field may state.
IDENTIFIERS = {
    r"-(?:ADEP|ADES|ADESOLD|ADID|ALTRNT[12]) (\w+)": r"XZZ[A-Z]|ZZZZ",
    r"-ARCID (\w+)": r"EXRCS\d\d",
    r"-REG (\w+)": r"00000\d\d",
    r"-ARCADDR (\w+)": r"0029[0-9A-F]{2}",
    r"-OPR (\w+)": r"XZZ",
    r"-IFPLID (\w+)": r"XZ000000\d\d",
    r"-FAC (\w+)": r"XZZ\w*",
    r"-PTID (\w+)": r"XZZ[A-Z]{2}|GEO\d\d|REF\d\d",
    r"-(?:SID|STAR) (\w+)": r"XZZ[A-Z]{2}\d[A-Z]",
    r"-REGUL (\w+)": r"XZZ[AB]R28M?",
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


def test_the_pin_record_names_every_fixture_and_the_tables_of_the_reader():
    from synapse_cdm.evidence import digest

    pin = json.loads((SPEC / "adexp_pin.json").read_text(encoding="utf-8"))
    on_disk = {
        p.relative_to(FIXTURES).as_posix()
        for directory in (FIXTURES, MALFORMED, REFUSALS)
        for p in directory.iterdir()
        if p.is_file() and p.name != "README.md"
    }
    assert set(pin["files"]) == on_disk and pin["file_count"] == len(on_disk)
    for name, record in pin["files"].items():
        assert digest(FIXTURES / name) == (record["sha256"], record["bytes"]), name
    defined = pin["what_the_document_defines"]
    assert defined["primary_fields"]["total"] == len(codec.PRIMARY) == 284
    assert defined["structured_fields"] == len(codec.STRUCTURED)
    assert defined["list_fields"] == len(codec.LISTS)
    titles = defined["message_titles"]
    assert titles["read_as_plans"] == list(adexp.PLAN_TITLES)
    assert titles["read_as_statuses"] == list(adexp.STATUS_TITLES)
    every = [*adexp.PLAN_TITLES, *adexp.STATUS_TITLES]
    every += [t for group in titles["refused"].values() for t in group]
    assert len(every) == len(set(every)) == titles["count"] == 87


def test_no_published_document_is_in_the_fixture_set():
    assert sorted(p.name for p in SPEC.iterdir() if p.suffix != ".pdf" and p.is_file()) == [
        "adexp_pin.json", "adexp_terms.json", "build_fixtures.py",
    ]


# -- the reader ----------------------------------------------------------------------------------


def test_every_subfield_the_tables_name_is_a_keyword_of_the_standard():
    subfields = {
        name.rstrip("*")
        for table in (codec.STRUCTURED, codec.LISTS)
        for names in table.values()
        for name in names
    }
    known = codec.SUB_BASIC | codec.PRIMARY_BASIC | set(codec.STRUCTURED) | set(codec.LISTS)
    assert subfields <= known
    assert codec.SUB_BASIC <= subfields
    assert not set(codec.STRUCTURED) & set(codec.LISTS)


def test_the_tables_nest_less_deep_than_the_declared_bound():
    def deep(name: str) -> int:
        """The containers under one field."""
        if name in codec.LISTS:
            return 1 + max(1 + deep(sub) for sub in codec.LISTS[name])
        if name in codec.STRUCTURED:
            return 1 + max(
                deep(sub.rstrip("*")) + sub.endswith("*") for sub in codec.STRUCTURED[name]
            )
        return 0

    deepest = 2 + max(
        deep(name) + (name not in codec.LISTS) for name in codec.PRIMARY - codec.EMBEDDED
    )
    assert deepest == 10 < codec.MAX_DEPTH


def test_lines_and_runs_of_separators_carry_nothing():
    text = octets("sam_slot").decode("ascii")
    one_line = " ".join(text.split())
    spread = re.sub(r" -", "\r\n\r\n- ", one_line)
    assert dumped(translate(one_line)) == dumped(translate(spread)) == dumped(translate(text))


def test_the_order_of_the_other_fields_carries_nothing():
    first, *rest = re.split(r"(?=-(?!FL|TO))", " ".join(octets("icnl_cancellation").decode().split()))
    parts = [first, *rest]
    title = next(p for p in parts if p.startswith("-TITLE"))
    others = [p for p in parts if p and p != title]
    assert dumped(translate(title + " " + " ".join(others[::-1]))) == dumped(
        translate(octets("icnl_cancellation"))
    )


def test_an_unknown_field_is_parked_to_the_next_known_primary_field():
    twin = twin_of(HEAD + "-XZFIELD ONE -PTID XZZAA -XZOTHER TWO -EOBT 0700")
    assert twin["message"]["unrecognised"] == ["-XZFIELD ONE -PTID XZZAA -XZOTHER TWO"]
    assert twin["message"]["EOBT"] == "0700"
    block = block_of(HEAD + "-XZFIELD ONE -PTID XZZAA -XZOTHER TWO -EOBT 0700")
    assert block["unrecognised"] == ["XZFIELD"]


def test_an_unknown_list_is_parked_to_its_end_with_the_lists_inside_it():
    listed = "-BEGIN XZL -ARCID EXRCS50 -BEGIN XZM -EOBT 9999 -END XZM -XZZ 1 -END XZL"
    twin = twin_of(HEAD + listed + " -EOBT 0700")
    assert twin["message"]["unrecognised"] == [listed]
    assert "ARCID" not in twin["message"]


def test_a_known_field_with_an_unknown_keyword_in_it_is_parked_whole():
    text = HEAD + "-GEO -GEOID GEO01 -XZDATUM X -LATTD 570000N -LONGTD 0210000E -EOBT 0700"
    twin = twin_of(text)
    assert twin["message"]["unrecognised"] == [
        "-GEO -GEOID GEO01 -XZDATUM X -LATTD 570000N -LONGTD 0210000E"
    ]
    assert "GEO" not in twin["message"]
    listed = "-BEGIN RTEPTS -PT -PTID XZZAA -XZKEY 1 -PT -PTID XZZAB -END RTEPTS"
    assert twin_of(HEAD + listed)["message"]["unrecognised"] == [listed]


def test_an_embedded_message_ends_the_reading():
    block = block_of(octets("rej_answer"))
    assert block["embedded"] == "OLDMSG" and "aircraft_identification" not in block
    held = translate(octets("rej_answer"))[0].residual.data["message"]["embedded"]
    assert held.startswith("-OLDMSG (FPL-EXRCS12-IS") and held.endswith("-XZZB0055)")
    block = block_of(HEAD + "-BEGIN IFPDLIST -BEGIN IFPDLONG -TITLE IFPL -ARCID EXRCS77")
    assert block["embedded"] == "IFPDLIST" and "aircraft_identification" not in block


@pytest.mark.parametrize("name", CASES)
def test_a_twin_is_accepted_only_when_its_own_text_gives_it(name):
    twin = load(name)
    assert codec.checked_twin(twin) == (twin["message"], {})
    twin["message"]["EOBT"] = "0700 -ARCID EXRCS66"
    refused(twin, "bad-twin")


@pytest.mark.parametrize(
    "message",
    [
        {"TITLE": 7},
        {"TITLE": "ICNL", "RTEPTS": "XZZAA"},
        {"TITLE": "ICNL", "XZNATIONAL": "1"},
        {"TITLE": "ICNL", "unrecognised": "text"},
        {"TITLE": "ICNL", "unrecognised": ["-EOBT 0700"]},
        {"TITLE": "ICNL", "embedded": 3},
        {"TITLE": "ICNL", "embedded": "-EOBT 0700"},
    ],
)
def test_a_twin_of_another_shape_is_refused(message):
    refused({"message": message}, "bad-twin")


def test_a_twin_with_text_for_subfields_is_refused_as_the_text_is():
    refused({"message": {"TITLE": "ICNL", "GEO": "GEO01"}}, "bad-structure")


def test_the_annex_forms_of_a_position_are_read_to_decimal_degrees():
    text = HEAD + "-GEO -GEOID GEO123 -LATTD 565959S -LONGTD 1794500W"
    (point,) = block_of(text)["named_points"]
    assert point == {"name": "GEO123", "position": {"lat": -56.9997222, "lon": -179.75}}


# -- what one message becomes ---------------------------------------------------------------------

#: fixture -> (event type, where the time is from, why there is no plan object or None when drawn)
RESULTS = {
    "apr_position": ("STATUS_CHANGE", "TIMESTAMP", ""),
    "dpi_planning": ("STATUS_CHANGE", "TIMESTAMP", ""),
    "fls_suspension": ("STATUS_CHANGE", "SEQUENCEDATA", ""),
    "fsa_activation": ("STATUS_CHANGE", "TIMESTAMP", None),
    "fum_update": ("STATUS_CHANGE", "TIMESTAMP", ""),
    "iarr_arrival": ("STATUS_CHANGE", "TIMESTAMP", ""),
    "ichg_change": ("PLAN_INJECT", "caller", ""),
    "icnl_cancellation": ("STATUS_CHANGE", "TIMESTAMP", ""),
    "idla_delay": ("STATUS_CHANGE", "caller", ""),
    "ifpl_plan": ("PLAN_INJECT", "caller", None),
    "ifpl_plan_by_names": ("PLAN_INJECT", "caller", "aerodrome-in-route"),
    "rej_answer": ("STATUS_CHANGE", "TIMESTAMP", ""),
    "sam_slot": ("STATUS_CHANGE", "TIMESTAMP", ""),
}


@pytest.mark.parametrize("name", CASES)
def test_each_message_is_one_event_and_one_plan_object_for_a_drawn_route(name):
    event_type, basis, reason = RESULTS[name]
    event, *plans = translate(octets(name))
    block = event.payload["adexp"]
    assert (event.event_type, block["message_time_basis"]) == (event_type, basis)
    assert event.severity == "INFO" and event.geometry is None
    assert len(plans) == (1 if reason is None else 0)
    assert block.get("no_plan_object") == (reason or None)
    adexp.MessageBlock.model_validate(block)
    for plan in plans:
        assert plan.object_kind == "plan_object" and plan.object_type == "ROUTE"
        assert block["plan_object_id"] == str(plan.object_id)
        adexp.PlanBlock.model_validate(plan.route.metadata["adexp"])


@pytest.mark.parametrize("title", [*adexp.PLAN_TITLES, *adexp.STATUS_TITLES])
def test_every_title_in_scope_is_read(title):
    event = translate(HEAD.replace("ICNL", title))[0]
    expected = "PLAN_INJECT" if title in adexp.PLAN_TITLES else "STATUS_CHANGE"
    assert (event.event_type, event.payload["adexp"]["title"]) == (expected, title)


@pytest.mark.parametrize(
    "title", [title for group in adexp.OUT_OF_SCOPE.values() for title in group]
)
def test_every_other_title_of_the_edition_is_refused_by_name(title):
    assert title in str(refused(HEAD.replace("ICNL", title), "out-of-scope"))


def test_the_plan_is_drawn_at_the_coordinates_the_message_states():
    event, plan = translate(octets("ifpl_plan"))
    assert plan.geometry.coordinates == [[21.4, 57.1], [23.4, 57.7], [22.35, 58.2]]
    waypoints = plan.route.waypoints
    assert [w.name for w in waypoints] == ["GEO01", "GEO02", "GEO03"]
    assert [w.eta for w in waypoints] == [
        _dt.datetime(2026, 12, 28, 7, 15, tzinfo=UTC),
        _dt.datetime(2026, 12, 28, 7, 31, 5, tzinfo=UTC),
        _dt.datetime(2026, 12, 28, 7, 48, 30, tzinfo=UTC),
    ]
    assert {w.position.position_source for w in waypoints} == {"UNKNOWN"}
    # F is a flight level; what an altitude in A is measured from is not stated, so it stays text.
    assert [w.position.vertical and w.position.vertical.value for w in waypoints] == [
        240.0, 330.0, None,
    ]
    assert plan.route.metadata["adexp"]["route_points"][2]["level"] == "A080"
    assert plan.route.legs == []
    assert plan.residual.data == {"RTEPTS": event.residual.data["message"]["RTEPTS"]}
    assert event.payload["adexp"]["route_text"] == "N0450F330 XZZAA X901 XZZAB DCT XZZAC"


@pytest.mark.parametrize(
    ("old", "new", "reason", "at"),
    [
        ("-PT -PTID GEO02", "-PT -PTID XZZAB", "no-coordinates", 1),
        ("-PT -PTID GEO03", "-AD -ADID XZZB", "aerodrome-in-route", 2),
        ("-PT -PTID GEO02 -FL", "-VEC -RELDIST 40 -FL", "vector-in-route", 1),
    ],
)
def test_one_point_without_coordinates_leaves_the_whole_route_undrawn(old, new, reason, at):
    document = edited("ifpl_plan", old, new)
    if "VEC" in new:
        document = document.replace(b" -PTSPEED N0450", b"")
    event, *plans = translate(document)
    block = event.payload["adexp"]
    assert plans == [] and "plan_object_id" not in block
    assert (block["no_plan_object"], block["no_plan_object_at"]) == (reason, at)


def test_a_route_without_a_flight_identifier_or_a_second_point_is_not_drawn():
    unnamed = edited("fsa_activation", "-IFPLID XZ00000005", "")
    assert block_of(unnamed)["no_plan_object"] == "no-flight-identifier"
    one = HEAD + "-BEGIN RTEPTS -PT -PTID XZZAA -END RTEPTS"
    assert block_of(one)["no_plan_object"] == "too-few-points"
    assert "no_plan_object" not in block_of(HEAD)


def test_a_message_makes_at_most_two_objects():
    assert len(translate(octets("ifpl_plan"))) == adexp.MAX_OBJECTS == 2
    listed = "-BEGIN RTEPTS -PT -PTID XZZAA -END RTEPTS "
    refused(HEAD + listed * 2, "repeated-field")


def test_no_message_makes_an_aircraft():
    for name in CASES:
        assert {o.object_kind for o in packaged(octets(name))} <= {"event", "plan_object"}


def test_the_named_points_are_carried_and_never_computed():
    block = block_of(octets("ifpl_plan_by_names"))
    assert block["named_points"] == [
        {
            "name": "REF01", "reference_point": "XZZAC", "bearing_magnetic": "045",
            "distance_nm": "12",
        }
    ]
    assert block["destination"] == {
        "indicator": "ZZZZ", "name": "FICTIONAL FIELD", "point": "REF01",
    }
    assert [p.get("position") for p in block["route_points"]] == [None] * 4
    assert block["route_points"][1]["level_block"] == ["F090", "F110"]
    assert block["not_typed"] == ["RTEPTS.PTSTAY"]


# -- identity and time ---------------------------------------------------------------------------


def test_identity_is_the_flight_plan_identifier_and_never_the_call_sign():
    plan, change = translate(octets("ifpl_plan"))[0], translate(octets("ichg_change"))[0]
    shared = {"system": "IFPS IFPLID", "external_id": "XZ00000001"}
    for event in (plan, change):
        assert shared in [s.model_dump() for s in event.source_ids]
        assert not [s for s in event.source_ids if "EXRCS" in s.external_id]
    assert plan.event_id != change.event_id
    renamed = translate(edited("ifpl_plan", "-ARCID EXRCS01", "-ARCID EXRCS55"))
    assert renamed[1].object_id == translate(octets("ifpl_plan"))[1].object_id


def test_the_ids_are_the_uuid5_of_the_documented_keys():
    event, plan = translate(octets("fsa_activation"))
    key = "XZ00000005#XZZAZQZX>XZZIFPS#101@2026-12-28T07:02:10.000Z"
    assert event.source_ids[0].external_id == key
    assert event.event_id == ids.derive("ADEXP", key, kind="event")
    assert plan.object_id == ids.derive("ADEXP", "XZ00000005#route", kind="plan_object")
    slot = translate(octets("sam_slot"))[0]
    assert slot.source_ids[0].external_id == "XZ00000003#SAM@2026-12-28T06:15:30.000Z"


def test_a_later_message_replaces_the_route_of_the_flight():
    first = translate(octets("ifpl_plan"))[1]
    later = translate(
        edited("fsa_activation", "-IFPLID XZ00000005", "-IFPLID XZ00000001")
    )[1]
    assert first.object_id == later.object_id
    assert first.validity.observed_at < later.validity.observed_at


def test_a_message_without_a_time_needs_the_callers_context():
    refusal = refused(octets("ifpl_plan"), "no-message-time", as_of=None)
    assert "as_of" in str(refusal)
    event = translate(octets("ifpl_plan"))[0]
    assert event.observed_at == AS_OF.instant
    assert any(AS_OF.basis in t for t in event.source.transformations)
    assert "message_time" not in event.payload["adexp"]
    with pytest.raises(TypeError):
        AdexpAdapter(as_of="2026-12-28T06:00:00.000Z")


def test_a_message_that_states_its_time_keeps_it():
    assert translate(octets("sam_slot"), as_of=None)[0].observed_at == _dt.datetime(
        2026, 12, 28, 6, 15, 30, tzinfo=UTC
    )
    assert translate(octets("fls_suspension"), as_of=None)[0].observed_at == _dt.datetime(
        2026, 12, 28, 8, 30, tzinfo=UTC
    )


def test_a_time_is_an_instant_only_when_the_message_states_its_day():
    times_ = {t["kind"]: t for t in block_of(octets("sam_slot"))["times"]}
    assert times_["calculated_take_off"]["at"] == "2026-12-28T08:42:00.000Z"
    times_ = {t["kind"]: t for t in block_of(octets("fls_suspension"))["times"]}
    assert times_["respond_by"] == {"kind": "respond_by", "time": "0900"}
    assert times_["new_calculated_take_off"] == {"kind": "new_calculated_take_off", "time": "1015"}
    assert block_of(octets("ifpl_plan"))["filing_time"] == "280530"


def test_received_at_comes_from_the_injected_clock_and_identity_is_stable():
    first, second = translate(octets("sam_slot")), translate(octets("sam_slot"))
    assert dumped(first) == dumped(second)
    assert first[0].received_at == FROZEN()


# -- what is kept ---------------------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_the_event_holds_the_whole_message(name):
    assert packaged(octets(name))[0].residual.data == load(name)


@pytest.mark.parametrize("name", CASES)
def test_every_stated_field_is_typed_or_named(name):
    """A keyword of the message is read into the block, or `not_typed` or `unrecognised` has it."""
    message = twin_of(octets(name))["message"]
    reader = codec.Reader(message)
    codec.items_of(message, reader)
    adapter_reads = {
        "TITLE", "IFPLID", "REFDATA", "MSGREF", "TIMESTAMP", "SEQUENCEDATA", "FILTIM", "ORIGINDT",
        "ORIGIN", "SRC",
    }
    block = block_of(octets(name))
    left = set(message) - reader.read - adapter_reads - {"unrecognised", "embedded"}
    assert left == {field for field in block.get("not_typed", []) if "." not in field}


def test_a_key_that_is_no_keyword_is_kept_and_never_read():
    twin = load("sam_slot")
    twin["note"] = {"ARCID": "EXRCS99"}
    twin["message"]["note"] = "beside the fields"
    event = translate(twin)[0]
    assert event.payload == translate(octets("sam_slot"))[0].payload
    assert event.residual.data["beside_message"] == {"note": {"ARCID": "EXRCS99"}}
    assert event.residual.data["message"]["note"] == "beside the fields"


def test_the_conformance_suite_finds_every_unknown_field_it_injects():
    adapter = AdexpAdapter.fixture_instance(clock=FROZEN)
    verdict = suite.check_unknown_fields(adapter, FIXTURES, clock=FROZEN)
    assert (verdict["verdict"], verdict["details"]["documents_probed"]) == ("PASS", len(CASES)), verdict


# -- refusals ------------------------------------------------------------------------------------

MALFORMED_CODES = {
    "day_that_does_not_exist": "bad-date",
    "end_without_begin": "bad-list",
    "estimate_without_a_level": "missing-subfield",
    "field_stated_twice": "repeated-field",
    "hour_twenty_four": "bad-value",
    "identifier_too_short": "bad-value",
    "keyword_glued_to_its_value": "bad-field",
    "keyword_in_lower_case": "bad-field",
    "latitude_beyond_the_pole": "bad-position",
    "level_without_its_unit": "bad-value",
    "list_ended_by_another_name": "bad-list",
    "list_without_end": "bad-list",
    "longitude_with_sixty_minutes": "bad-position",
    "no_identity": "no-identity",
    "structured_field_with_text": "bad-structure",
    "subfield_stated_twice": "repeated-field",
    "tab_as_a_separator": "bad-character",
    "text_before_the_first_field": "not-a-message",
    "title_not_first": "no-title",
    "two_points_of_one_name": "repeated-field",
    "unknown_title": "unknown-title",
}


@pytest.mark.parametrize("directory", [MALFORMED, REFUSALS])
def test_every_text_of_the_refusal_sets_is_refused_for_its_own_reason(directory):
    names = [p.name for p in harness.select_fixtures(directory)]
    if directory is MALFORMED:
        assert names == sorted(f"{name}.adexp" for name in MALFORMED_CODES)
    for name in names:
        code = MALFORMED_CODES.get(name.removesuffix(".adexp"), "out-of-scope")
        refused((directory / name).read_bytes(), code)
    assert len(names) == (21 if directory is MALFORMED else 7)


@pytest.mark.parametrize(
    ("fields", "code"),
    [
        ("-SSRCODE A1238", "bad-value"),
        ("-FLTRUL VFR", "bad-value"),
        ("-RFL 330", "bad-value"),
        ("-SPEED 0450", "bad-value"),
        ("-TTOT 0760", "bad-value"),
        ("-CTOD 261301 -CTOT 0700", "bad-date"),
        ("-DCT XZZAA", "bad-value"),
        ("-DEPZ -GEOID GEO01 -REFID REF01", "bad-structure"),
        ("-POSITION -PTID XZZAA -ADID XZZA -TO 0700", "bad-structure"),
        ("-GEO -GEOID GEO01 -LATTD 570000N", "missing-subfield"),
        ("-GEO -GEOID GEO01 -LATTD 900001N -LONGTD 0210000E", "bad-position"),
        ("-GEO -GEOID GEO01 -LATTD 570000N -LONGTD 1800001E", "bad-position"),
        ("-FLBAND -FL F100 -FL F200 -REF -REFID REF01 -PTID XZZAA -BRNG 45 -DISTNC 3", "bad-value"),
        ("-BEGIN EQCST -EQPT W -END EQCST", "bad-value"),
        ("-MSGREF -SENDER -FAC XZZA -SEQNUM 001", "missing-subfield"),
        ("-BEGIN RTEPTS -PT -PTID XZZAA -FLBLOCK -FL F100 -END RTEPTS", "bad-structure"),
    ],
)
def test_a_value_the_standard_does_not_admit_is_refused(fields, code):
    refused(HEAD + fields, code)


def test_detect_reads_the_title_only():
    adapter = AdexpAdapter()
    assert adapter.detect(octets("ifpl_plan")) and adapter.detect(load("sam_slot"))
    assert not adapter.detect((REFUSALS / "act_coordination.adexp").read_bytes())
    for other in (b"", b"{}", b"\xff\xfe", {}, {"message": 3}, None):
        assert adapter.detect(other) is False


def test_a_refusal_never_quotes_the_text_and_survives_pickling():
    refusal = refused(HEAD + "-ARCADDR SECRETVALUE", "bad-value")
    assert "SECRETVALUE" not in str(refusal)
    assert "XZSECRET" not in str(refused(HEAD.replace("ICNL", "XZSECRET"), "unknown-title"))
    again = pickle.loads(pickle.dumps(refusal))
    assert (again.code, str(again)) == (refusal.code, str(refusal))


def test_input_that_is_not_a_text_or_a_twin_is_refused():
    refused(42, "unsupported-input")
    refused({}, "bad-twin")
    refused(b"", "not-a-message")
    refused("-TITLE ICNL \xe9", "bad-character")
    refused(b"-TITLE ICNL \xe9", "bad-character")


# -- bounds and the declaration ------------------------------------------------------------------


def test_text_past_the_bounds_is_refused():
    with pytest.raises(InputTooLarge):
        translate(b" " * (codec.MAX_INPUT_BYTES + 1))
    refused(HEAD + "-A " * codec.MAX_FIELDS, "too-many-fields")
    deep: object = "x"
    for _ in range(codec.MAX_DEPTH + 1):
        deep = {"a": deep}
    with pytest.raises(InputTooDeep):
        translate({"message": {"TITLE": "ICNL"}, "deep": deep})


def test_the_declaration_states_its_caps_its_class_and_an_honest_claim():
    metadata = AdexpAdapter.metadata
    limits = metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth, limits.max_objects) == (1024 * 1024, 16, 2)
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
    assert "24 of the 87" in next(
        x.summary for x in metadata.limitations if x.id == "titles-in-scope"
    )
