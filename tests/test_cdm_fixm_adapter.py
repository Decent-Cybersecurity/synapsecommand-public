"""`fixm`: FF-ICE messages of FIXM -> Events and drawn ROUTE PlanObjects.

One test per claim in the module's docstring, refusals included. Every expectation is a literal
written from the fixture's own document (`spec/build_fixtures.py`) and never read back from the
adapter. Every payload is synthetic.

Package-only: it reads the adapter, the packaged fixtures under `fixtures/fixm/` and runs the
packaged builder's `--check`, all through `synapse_cdm.__file__`. The tests marked `normative` need
the pinned schema closure, which is outside this repository, and are BLOCKED without it.
"""

from __future__ import annotations

import copy
import datetime as _dt
import json
import pathlib
import pickle
import re
import xml.etree.ElementTree as ET

import pytest

import synapse_cdm
from synapse_cdm import harness, ids, suite, times
from synapse_cdm import normative_validation as nv
from synapse_cdm.adapter import InputTooDeep, InputTooLarge, discover
from synapse_cdm.adapters import fixm
from synapse_cdm.adapters.fixm import FixmAdapter, FixmRefused, twin_of
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.manifest import ClaimStatus, LicenseClass, LimitKind, UnknownFields
from synapse_cdm.normative_binding import BLOCKED_STATUS
from synapse_cdm.secure_xml import XmlRefused
from tests import normative_support
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "fixm"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
FROZEN = times.frozen_clock()
CASES = sorted(p.stem for p in FIXTURES.glob("*.xml"))
UTC = _dt.timezone.utc
GUFI_1 = "00000000-0000-4000-8000-000000000001"
XSD = "{http://www.w3.org/2001/XMLSchema}"

try:
    import lxml.etree  # noqa: F401
except ImportError:
    HAVE_LXML = False
else:
    HAVE_LXML = True

#: The wheel gate's bare environment has no validator. That is a BLOCKED reading, never a pass.
needs_validator = pytest.mark.skipif(
    not HAVE_LXML,
    reason=f"{BLOCKED_STATUS} at step 'validator': lxml is not installed "
    "(pip install 'synapse-cdm[validate]')",
)


def octets(name: str) -> bytes:
    return (FIXTURES / f"{name}.xml").read_bytes()


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.parsed.json").read_text(encoding="utf-8"))


def translate(document, **options):
    return FixmAdapter(clock=FROZEN, **options).to_cdm(document)


def event_of(document, **options):
    return translate(document, **options)[0]


def block_of(document, **options) -> dict:
    return event_of(document, **options).payload["fixm"]


def plans_of(document, **options):
    return translate(document, **options)[1:]


def dumped(objects):
    return [o.model_dump(mode="json") for o in objects]


def message_of(document: dict) -> dict:
    return document["ffice:FficeMessage"]


def flight_of(document: dict) -> dict:
    return message_of(document)["ffice:flight"]


def elements_of(document: dict, group: str = "desired") -> list[dict]:
    return flight_of(document)["fx:routeTrajectoryGroup"][f"fx:{group}"]["fx:element"]


def refused(document, code: str, **options) -> FixmRefused:
    with pytest.raises(FixmRefused) as caught:
        translate(document, **options)
    assert caught.value.code == code, str(caught.value)
    return caught.value


def edited(name: str, old: str, new: str) -> bytes:
    """A fixture's octets with one edit, which has to match exactly once."""
    text = octets(name).decode("utf-8")
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new).encode("utf-8")


# -- the gate ------------------------------------------------------------------------------------


def test_the_adapter_is_registered_and_claims_its_ordinal():
    cls = discover()["fixm"]
    assert cls is FixmAdapter
    assert (cls.name, cls.version, cls.direction, cls.system) == ("fixm", "1.0.0", "ingest", "FIXM")
    assert fixm.__doc__.splitlines()[0].startswith("`fixm`, #46 in the ordinal table: ")


def test_the_harness_passes_every_fixture_on_every_column():
    report = harness.run(FixmAdapter(clock=FROZEN), FIXTURES)
    assert report["failed"] == 0 and report["passed"] == 22
    for result in report["results"]:
        checks = result["checks"]
        for column in ("translate", "schema", "provenance", "golden"):
            assert checks[column] == "PASS", (result["fixture"], column, result["problems"])
        assert checks["roundtrip"] == "SKIP"  # ingest-only: inapplicable, never passed
        if result["fixture"].endswith(".parsed.json"):
            assert checks["lossless"] == "PASS", (result["fixture"], result["problems"])
            assert result["preservation"]["basis"] == "ledger"
            assert result["preservation"]["counts"]["LOST"] == 0
        else:
            assert checks["lossless"] == "SKIP"  # octets: the twin carries the column


def test_the_fixture_set_is_listed_synthetic_and_paired_with_its_twins():
    assert support.provenance_problems(FIXTURES) == []
    assert support.twin_problems(FIXTURES) == []
    assert len(CASES) == 11


def test_the_builder_check_is_current_and_writes_nothing(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


#: CONTRIBUTING.md, "Identifiers and places in observation fixtures": what each element may state.
IDENTIFIERS = {
    "locationIndicator": r"XZZ[A-Z]",
    "aircraftIdentification": r"EXRCS\d\d",
    "registration": r"00000\d\d",
    "aircraftAddress": r"0029[0-9A-F]{2}",
    "designatorIcao": r"XZZ",
    "iataOperatorCode": r"XZZ",
    "routeDesignator": r"X9\d\d",
    "designator": r"XZZ[A-Z]{2}|XZ[A-Z]|XZ[A-Z]\d[A-Z]",
    "gufi": r"00000000-0000-4000-8000-0{10}\d\d",
    "gufiLegacy": r"00000000-0000-4000-8000-0{10}\d\d",
    "uniqueMessageIdentifier": r"00000000-0000-4000-8000-0{9}\d{3}",
}


@pytest.mark.parametrize("name", CASES)
def test_every_identifier_and_position_follows_the_convention(name):
    seen = 0
    for element in ET.fromstring(octets(name)).iter():
        pattern = IDENTIFIERS.get(element.tag.partition("}")[2])
        if pattern and element.text:
            assert re.fullmatch(pattern, element.text), (element.tag, element.text)
            seen += 1
    assert seen
    assert support.positions_outside_the_rectangle(dumped(translate(octets(name)))) == []


@pytest.mark.parametrize("name", CASES)
def test_the_parse_of_each_payload_is_its_twin_and_both_translate_to_one_result(name):
    assert twin_of(octets(name)) == load(name)
    assert dumped(translate(octets(name))) == dumped(translate(load(name)))
    assert json.loads((GOLDEN / f"{name}.cdm.json").read_text()) == json.loads(
        (GOLDEN / f"{name}.parsed.cdm.json").read_text()
    )


def test_the_pin_record_names_every_fixture_by_its_digest():
    from synapse_cdm.evidence import digest

    pin = json.loads((SPEC / "fixm_pin.json").read_text(encoding="utf-8"))
    on_disk = {
        p.relative_to(FIXTURES).as_posix()
        for directory in (FIXTURES, MALFORMED, REFUSALS)
        for p in directory.iterdir()
        if p.is_file() and p.name != "README.md"
    }
    assert set(pin["files"]) == on_disk and pin["file_count"] == len(on_disk)
    for name, record in pin["files"].items():
        assert digest(FIXTURES / name) == (record["sha256"], record["bytes"]), name
    assert pin["release"]["namespaces"] == {
        "base": fixm.BASE_NAMESPACE,
        "flight": fixm.FLIGHT_NAMESPACE,
        "ffice": fixm.FFICE_NAMESPACE,
        "bug_fix": fixm.BUGFIX_NAMESPACE,
    }
    assert pin["schema_file_count"] == len(pin["schema_files"]) > 100
    assert pin["row_sets"]["message_types"]["refused"] == list(fixm.OUT_OF_SCOPE)
    assert pin["row_sets"]["repeatable_elements"]["count"] == len(fixm.REPEATED)


def test_no_schema_or_published_document_is_in_the_fixture_set():
    assert sorted(p.name for p in SPEC.iterdir() if p.is_file()) == [
        "build_fixtures.py", "fixm_pin.json", "fixm_terms.json",
    ]
    assert not [p for p in FIXTURES.rglob("*") if p.suffix in (".xsd", ".zip", ".pdf")]


# -- what one message becomes ---------------------------------------------------------------------

#: fixture -> (event type, the message type, the route groups it states, the groups that are drawn)
RESULTS = {
    "filed_flight_plan": ("PLAN_INJECT", "FILED_FLIGHT_PLAN", ["desired"], ["desired"]),
    "filed_flight_plan_by_names": ("PLAN_INJECT", "FILED_FLIGHT_PLAN", ["desired"], []),
    "filing_status_agreed_route": (
        "STATUS_CHANGE", "FILING_STATUS", ["agreed", "negotiating"], ["agreed"],
    ),
    "flight_arrival": ("STATUS_CHANGE", "FLIGHT_ARRIVAL", [], []),
    "flight_cancellation": ("STATUS_CHANGE", "FLIGHT_CANCELLATION", [], []),
    "flight_data_response_emergency": (
        "STATUS_CHANGE", "FLIGHT_DATA_RESPONSE", ["current"], ["current"],
    ),
    "flight_departure": ("STATUS_CHANGE", "FLIGHT_DEPARTURE", [], []),
    "flight_plan_update": ("PLAN_INJECT", "FLIGHT_PLAN_UPDATE", [], []),
    "planning_status_negotiate": ("STATUS_CHANGE", "PLANNING_STATUS", ["negotiating"], []),
    "preliminary_flight_plan": (
        "PLAN_INJECT", "PRELIMINARY_FLIGHT_PLAN", ["desired"], ["desired"],
    ),
    "submission_response_without_flight": ("STATUS_CHANGE", "SUBMISSION_RESPONSE", [], []),
}


@pytest.mark.parametrize("name", CASES)
def test_each_message_is_one_event_and_one_plan_object_per_drawn_route(name):
    event_type, message_type, stated, drawn = RESULTS[name]
    objects = translate(octets(name))
    event, plans = objects[0], objects[1:]
    assert event.object_kind == "event" and event.event_type.value == event_type
    assert event.payload["fixm"]["contract"] == "fixm-flight/1"
    assert event.payload["fixm"]["message_type"] == message_type
    assert [r["group"] for r in event.payload["fixm"]["routes"]] == stated
    assert [p.object_kind for p in plans] == ["plan_object"] * len(drawn)
    assert [p.route.metadata["fixm"]["group"] for p in plans] == drawn
    assert {p.object_type.value for p in plans} <= {"ROUTE"}


@pytest.mark.parametrize("name", CASES)
def test_no_message_makes_an_aircraft_or_places_its_event(name):
    objects = translate(octets(name))
    assert {o.object_kind for o in objects} <= {"event", "plan_object"}
    assert objects[0].geometry is None


def test_ten_message_types_are_read_and_the_other_three_refused():
    read = {row[1] for row in RESULTS.values()}
    assert read == set(fixm.PLAN_MESSAGES) | set(fixm.STATUS_MESSAGES)
    assert len(read) == 10 and len(fixm.OUT_OF_SCOPE) == 3
    assert read | set(fixm.OUT_OF_SCOPE) == set(fixm.TEMPLATES.values())


def test_the_filed_plan_carries_what_it_states():
    block = block_of(octets("filed_flight_plan"))
    assert block["aircraft_identification"] == "EXRCS01"
    assert block["iata_flight_designator"] == {"flight_number": "1", "operator": "XZZ"}
    assert (block["flight_rules"], block["flight_rules_basis"], block["flight_type"]) == (
        "I", "fx:flightRulesCategory", "G",
    )
    assert block["special_handling"] == ["HUM", "STATE"]
    assert block["operator"] == "XZZ" and block["operator_flight_plan_version"] == 1
    assert block["originator"] == {"identifier": "XZZ", "identifier_domain": "FF-ICE"}
    assert block["aircraft"] == {
        "address": "002901",
        "registrations": ["0000001"],
        "types": [{"count": 1, "other": "SYNTHETIC EXERCISE TYPE"}],
        "wake_turbulence": "M",
    }
    assert block["departure"]["aerodrome"] == {"location_indicator": "XZZA"}
    assert block["arrival"] == {
        "destination": {"location_indicator": "XZZB"},
        "alternates": [{"location_indicator": "XZZC"}, {"location_indicator": "XZZD"}],
    }
    assert block["en_route_alternates"] == [{"location_indicator": "XZZD"}]


def test_a_flag_that_is_not_stated_is_absent_and_never_false():
    block = block_of(octets("filed_flight_plan"))
    assert "radio_communication_failure" not in block and "airfile" not in block["departure"]
    for point in block["routes"][0]["points"]:
        assert not {"route_truncated", "modified"} & set(point)
        assert ("constraints" in point) == (point["index"] == 3)
    assert block_of(octets("preliminary_flight_plan"))["departure"]["airfile"] is True


def test_a_status_keeps_its_value_its_reasons_and_what_it_answers():
    block = block_of(octets("filing_status_agreed_route"))
    assert block["statuses"] == [{
        "kind": "filing", "value": "ACCEPTABLE", "trajectory_purpose": "ATC_CHANGE",
        "explanations": ["LEVEL CAPPED AT FL200", "EXERCISE"],
    }]
    assert block["referenced_message_identifier"] == "00000000-0000-4000-8000-000000000104"
    assert block["respond_by"] == "2026-03-10T08:30:00.000Z"
    rejected = block_of(octets("submission_response_without_flight"))
    assert rejected["statuses"] == [
        {"kind": "submission", "value": "REJ", "explanations": ["SYNTAX"]}
    ]


# -- the route -----------------------------------------------------------------------------------


def test_a_route_whose_every_element_states_coordinates_is_drawn_as_stated():
    (plan,) = plans_of(octets("filed_flight_plan"))
    line = [[21.4, 57.1], [21.9, 57.25], [22.15, 57.32], [22.9, 57.55], [23.4, 57.7]]
    assert plan.model_dump(mode="json")["geometry"] == {"type": "LineString", "coordinates": line}
    assert plan.label == "EXRCS01 desired"
    waypoints = plan.route.waypoints
    assert [[w.position.lon, w.position.lat] for w in waypoints] == line
    assert [w.name for w in waypoints] == ["XZZA", "XZZAA", None, "XZN", "XZZB"]
    assert [w.sequence for w in waypoints] == [0, 1, 2, 3, 4]
    assert [times.render(w.eta) if w.eta else None for w in waypoints] == [
        "2026-03-10T09:10:00.000Z", "2026-03-10T09:19:00.000Z", "2026-03-10T09:23:30.000Z", None,
        "2026-03-10T09:52:00.000Z",
    ]
    assert {w.position.position_source.value for w in waypoints} == {"UNKNOWN"}
    assert [(leg.from_seq, leg.to_seq, leg.attributes) for leg in plan.route.legs] == [
        (0, 1, {"kind": "sid", "designator": "XZA1A"}),
        (1, 2, {"kind": "route", "designator": "X901"}),
        (2, 3, {"kind": "route", "designator": "X901"}),
        (3, 4, {"kind": "star", "designator": "XZB1B"}),
    ]


def test_the_plan_object_says_which_group_of_which_message_it_is():
    (plan,) = plans_of(octets("filed_flight_plan"))
    assert plan.route.metadata["fixm"] == {
        "contract": "fixm-route/1",
        "group": "desired",
        "message_type": "FILED_FLIGHT_PLAN",
        "unique_message_identifier": "00000000-0000-4000-8000-000000000101",
        "operator_flight_plan_version": 1,
        "gufi": GUFI_1,
        "aircraft_identification": "EXRCS01",
        "flight_rules": "I",
        "airac_reference": "2026-02-19Z",
        "cruising_speed": {"value": 310.0, "uom": "KT"},
        "cruising_level": {"kind": "flight_level", "value": 240.0, "uom": "FL"},
        "total_estimated_elapsed_time": "PT0H42M",
    }
    assert plan.validity.observed_at == _dt.datetime(2026, 3, 10, 7, 0, 0, 250_000, tzinfo=UTC)
    assert plan.validity.valid_from is None and plan.validity.valid_to is None
    (told,) = block_of(octets("filed_flight_plan"))["routes"]
    assert told["plan_object_id"] == str(plan.object_id)


def test_levels_are_flight_levels_or_altitudes_and_no_level_is_converted():
    def verticals(name):
        (plan,) = plans_of(octets(name))
        return [
            (w.position.vertical.value, w.position.vertical.unit.value,
             w.position.vertical.reference.value) if w.position.vertical else None
            for w in plan.route.waypoints
        ]

    assert verticals("filed_flight_plan") == [
        (40.0, "ft", "MSL"), (180.0, "FL", "FL"), (240.0, "FL", "FL"), None, (35.0, "ft", "MSL"),
    ]
    # Tens of metres on the standard pressure surface: no unit in the CDM, so the block states it.
    assert verticals("preliminary_flight_plan") == [None, None, None]
    points = block_of(octets("preliminary_flight_plan"))["routes"][0]["points"]
    assert {(p["level"]["value"], p["level"]["uom"]) for p in points} == {(1130.0, "SM")}


def test_a_metric_altitude_keeps_its_metres():
    document = load("filed_flight_plan")
    elements_of(document)[0]["fx:point4D"]["fx:level"]["fb:altitude"] = {"@uom": "M", "#text": "12"}
    (plan,) = plans_of(document)
    vertical = plan.route.waypoints[0].position.vertical
    assert (vertical.value, vertical.unit.value, vertical.reference.value) == (12.0, "m", "MSL")


def test_a_route_by_names_is_carried_as_filed_and_never_resolved():
    objects = translate(octets("filed_flight_plan_by_names"))
    assert len(objects) == 1
    (route,) = objects[0].payload["fixm"]["routes"]
    assert (route["no_plan_object"], route["no_plan_object_at"]) == ("no-coordinates", 0)
    assert "plan_object_id" not in route
    assert route["points"] == [
        {
            "index": 0,
            "start": {"kind": "aerodrome", "designator": "XZZA"},
            "to_next": {"kind": "other", "designator": "DIRECT"},
        },
        {
            "index": 1,
            "start": {"kind": "designated_point", "designator": "XZZAC"},
            "flight_rules_change": "VFR",
            "to_next": {"kind": "route", "designator": "X901"},
        },
        {
            "index": 2,
            "start": {
                "kind": "relative_point",
                "relative": {
                    "reference": "XZN",
                    "bearing": {"value": 45.0, "uom": "DEG"},
                    "zero_bearing": "MAGNETIC_NORTH",
                    "distance": {"value": 12.0, "uom": "NM"},
                },
            },
            "to_next": {"kind": "other", "designator": "UNSPECIFIED"},
        },
        {
            "index": 3,
            "start": {"kind": "aerodrome", "designator": "XZZC"},
            "route_truncated": True,
        },
    ]


def test_a_bearing_that_does_not_say_from_which_north_is_refused():
    document = load("filed_flight_plan_by_names")
    bearing = elements_of(document)[2]["fx:elementStartPoint"]["fb:relativePoint"]["fb:bearing"]
    bearing["@zeroBearingType"] = "TRUE_NORTH"
    point = block_of(document)["routes"][0]["points"][2]
    assert point["start"]["relative"]["zero_bearing"] == "TRUE_NORTH"
    del bearing["@zeroBearingType"]
    refused(document, "bad-enumeration")


def test_a_route_text_is_carried_verbatim_and_not_expanded():
    event, plan = translate(octets("flight_data_response_emergency"))
    text = "DCT XZZAA/N0180F120 IFR X901 XZN DCT XZZAF"
    assert event.payload["fixm"]["routes"][0]["route_text"] == text
    assert plan.route.metadata["fixm"]["route_text"] == text
    # The text names XZZAF; the elements do not, so the line has their two points.
    assert [w.name for w in plan.route.waypoints] == ["XZZAA", "XZN"]


@pytest.mark.parametrize("index", range(5))
def test_one_element_without_coordinates_leaves_the_whole_route_undrawn(index):
    document = load("filed_flight_plan")
    element = elements_of(document)[index]
    element.pop("fx:point4D", None)
    element.pop("fx:elementStartPoint", None)
    objects = translate(document)
    assert len(objects) == 1
    (route,) = objects[0].payload["fixm"]["routes"]
    assert (route["no_plan_object"], route["no_plan_object_at"]) == ("no-coordinates", index)
    assert len(route["points"]) == 5


def test_two_positions_that_differ_are_both_carried_and_neither_is_drawn():
    document = load("filed_flight_plan")
    elements_of(document)[1]["fx:point4D"]["fx:position"]["fb:pos"] = "57.26 21.9"
    objects = translate(document)
    assert len(objects) == 1
    (route,) = objects[0].payload["fixm"]["routes"]
    assert (route["no_plan_object"], route["no_plan_object_at"]) == ("two-positions", 1)
    point = route["points"][1]
    assert point["position"] == {"lat": 57.26, "lon": 21.9}
    assert point["start"]["position"] == {"lat": 57.25, "lon": 21.9}


def test_a_route_of_one_element_is_not_a_line():
    document = load("filed_flight_plan")
    del elements_of(document)[1:]
    (route,) = event_of(document).payload["fixm"]["routes"]
    assert route["no_plan_object"] == "too-few-elements" and "no_plan_object_at" not in route


def test_seqnum_is_the_sequence_when_every_element_states_an_increasing_one():
    (plan,) = plans_of(octets("preliminary_flight_plan"))
    assert plan.label == "EXRCS03 desired (preliminary)"
    assert [w.sequence for w in plan.route.waypoints] == [0, 10, 20]
    assert [(leg.from_seq, leg.to_seq) for leg in plan.route.legs] == [(0, 10), (10, 20)]
    assert [w.eta for w in plan.route.waypoints] == [None, None, None]
    points = block_of(octets("preliminary_flight_plan"))["routes"][0]["points"]
    assert [p["relative_time"] for p in points] == ["PT0S", "PT8M", "PT21M30S"]


@pytest.mark.parametrize(
    ("numbers", "at"),
    [(("0", None, "20"), 1), ((None, "10", "20"), 0), (("0", "20", "10"), 2), (("0", "10", "10"), 2)],
)
def test_a_sequence_that_contradicts_the_document_leaves_the_route_undrawn(numbers, at):
    document = load("preliminary_flight_plan")
    for element, number in zip(elements_of(document), numbers):
        element.pop("@seqNum")
        if number is not None:
            element["@seqNum"] = number
    objects = translate(document)
    assert len(objects) == 1
    (route,) = objects[0].payload["fixm"]["routes"]
    assert (route["no_plan_object"], route["no_plan_object_at"]) == ("sequence", at)


def test_a_negotiating_route_is_never_drawn_even_with_coordinates():
    event, agreed = translate(octets("filing_status_agreed_route"))
    first, second = event.payload["fixm"]["routes"]
    assert first["group"] == "agreed" and first["plan_object_id"] == str(agreed.object_id)
    assert second["group"] == "negotiating" and second["no_plan_object"] == "negotiating"
    assert all("position" in p or "position" in p["start"] for p in second["points"])
    changed = first["points"][2]
    assert (changed["modified"], changed["modified_reference"]) == (True, "4")


# -- identity --------------------------------------------------------------------------------------


def test_identity_is_the_gufi_and_never_the_call_sign():
    first = translate(octets("filed_flight_plan"))
    renamed = translate(edited("filed_flight_plan", ">EXRCS01<", ">EXRCS09<"))
    assert [o.source_ids for o in renamed] == [o.source_ids for o in first]
    assert renamed[0].event_id == first[0].event_id and renamed[1].object_id == first[1].object_id
    other = translate(
        edited("filed_flight_plan", GUFI_1, "00000000-0000-4000-8000-000000000009")
    )
    assert other[0].event_id != first[0].event_id and other[1].object_id != first[1].object_id


def test_the_ids_are_the_uuid5_of_the_documented_keys():
    event, plan = translate(octets("filed_flight_plan"))
    key = f"{GUFI_1}#00000000-0000-4000-8000-000000000101"
    assert event.event_id == ids.derive("FIXM", key, kind="event")
    assert [(s.system, s.external_id) for s in event.source_ids] == [
        ("FIXM", key), ("FIXM GUFI", GUFI_1),
    ]
    assert plan.object_id == ids.derive("FIXM", f"{GUFI_1}#desired", kind="plan_object")
    assert [(s.system, s.external_id) for s in plan.source_ids] == [
        ("FIXM", f"{GUFI_1}#desired"), ("FIXM GUFI", GUFI_1),
    ]


def test_every_message_about_one_flight_shares_its_gufi():
    names = (
        "filed_flight_plan", "flight_plan_update", "filing_status_agreed_route", "flight_departure",
        "flight_arrival",
    )
    events = [event_of(octets(name)) for name in names]
    assert {e.source_ids[1].external_id for e in events} == {GUFI_1}
    assert len({e.event_id for e in events}) == len(names)


def test_a_gufi_in_capitals_is_the_same_flight():
    lower = edited("filed_flight_plan", GUFI_1, "00000000-0000-4000-8000-0000000000ab")
    upper = edited("filed_flight_plan", GUFI_1, "00000000-0000-4000-8000-0000000000AB")
    assert event_of(lower).event_id == event_of(upper).event_id
    assert plans_of(lower)[0].object_id == plans_of(upper)[0].object_id


def test_two_providers_agree_two_routes_for_one_flight():
    one = plans_of(octets("filing_status_agreed_route"))[0]
    document = load("filing_status_agreed_route")
    message_of(document)["ffice:originator"]["fb:identifier"] = "XZZB"
    two = plans_of(document)[0]
    assert one.source_ids[0].external_id == f"{GUFI_1}#agreed#FF-ICE:XZZA"
    assert two.source_ids[0].external_id == f"{GUFI_1}#agreed#FF-ICE:XZZB"
    assert one.object_id != two.object_id


def test_a_message_without_an_identifier_of_its_own_is_keyed_on_its_type_and_time():
    document = load("flight_departure")
    del message_of(document)["ffice:uniqueMessageIdentifier"]
    event = event_of(document)
    assert event.source_ids[0].external_id == (
        f"{GUFI_1}#FLIGHT_DEPARTURE@2026-03-10T09:32:00.000Z"
    )


def test_a_response_that_names_no_flight_is_keyed_on_its_own_identifier():
    event = event_of(octets("submission_response_without_flight"))
    own = "00000000-0000-4000-8000-000000000107"
    assert [(s.system, s.external_id) for s in event.source_ids] == [("FIXM", own)]
    assert event.payload["fixm"]["flight_key"] == "uniqueMessageIdentifier"
    assert any("does not correlate" in note for note in event.source.transformations)


# -- times ---------------------------------------------------------------------------------------


def test_estimated_and_actual_times_stay_apart():
    departed = block_of(octets("flight_departure"))["departure"]
    assert departed["estimated_off_block_time"] == "2026-03-10T09:25:00.000Z"
    assert departed["actual"] == {
        "time": "2026-03-10T09:31:12.000Z", "type": "WHEELS_OFF",
        "position": {"lat": 57.1, "lon": 21.4},
    }
    updated = block_of(octets("flight_plan_update"))["departure"]
    assert updated["estimated_off_block_time"] == "2026-03-10T09:25:00.000Z"
    assert updated["estimated_off_block_time_previous"] == "2026-03-10T09:00:00.000Z"
    assert "actual" not in updated
    arrived = block_of(octets("flight_arrival"))["arrival"]
    assert arrived["actual"] == {"time": "2026-03-10T10:21:40.000Z", "type": "WHEELS_ON"}
    assert arrived["aerodrome"] == {"location_indicator": "XZZC"}
    assert arrived["destination"] == {"location_indicator": "XZZB"}


def test_the_position_of_an_actual_departure_places_nothing():
    objects = translate(octets("flight_departure"))
    assert len(objects) == 1 and objects[0].geometry is None


def test_a_message_without_a_timestamp_needs_the_callers_context():
    document = load("filed_flight_plan")
    del message_of(document)["ffice:timestamp"]
    refused(document, "no-message-time")
    context = AsOf(_dt.datetime(2026, 3, 10, 7, 1, tzinfo=UTC), "the broker's receipt time")
    event, plan = translate(document, as_of=context)
    assert event.observed_at == plan.validity.observed_at == context.instant
    assert "message_time" not in event.payload["fixm"]
    assert any("the broker's receipt time" in note for note in event.source.transformations)
    with pytest.raises(TypeError):
        FixmAdapter(as_of=context.instant)


def test_a_message_that_states_its_time_keeps_it():
    context = AsOf(_dt.datetime(2026, 12, 25, tzinfo=UTC), "a later instant")
    event = event_of(octets("filed_flight_plan"), as_of=context)
    assert event.observed_at == _dt.datetime(2026, 3, 10, 7, 0, 0, 250_000, tzinfo=UTC)
    assert not any("a later instant" in note for note in event.source.transformations)


def test_the_end_of_a_day_is_read_as_the_schema_writes_it():
    document = load("flight_departure")
    flight_of(document)["fx:departure"]["fx:estimatedOffBlockTime"] = "2026-03-10T24:00:00Z"
    assert block_of(document)["departure"]["estimated_off_block_time"] == "2026-03-11T00:00:00.000Z"
    flight_of(document)["fx:departure"]["fx:estimatedOffBlockTime"] = "2026-03-10T24:00:01Z"
    refused(document, "bad-time")


def test_received_at_comes_from_the_injected_clock_and_identity_is_stable():
    later = _dt.datetime(2026, 12, 25, tzinfo=UTC)
    first = translate(octets("filed_flight_plan"))
    second = FixmAdapter(clock=times.frozen_clock(later)).to_cdm(octets("filed_flight_plan"))
    assert second[0].received_at == later
    assert first[0].event_id == second[0].event_id and first[1].object_id == second[1].object_id


# -- nil items, severity, extensions ---------------------------------------------------------------


def test_what_a_nilled_item_means_depends_on_the_message():
    assert block_of(octets("flight_plan_update"))["nil_items"] == [
        {"path": "ffice:flight/fx:arrival/fx:destinationAerodromeAlternate[0]", "meaning": "delete"},
        {"path": "ffice:flight/fx:remarks", "meaning": "delete"},
        {"path": "ffice:flight/fx:specialHandling", "meaning": "delete"},
    ]
    assert block_of(octets("flight_data_response_emergency"))["nil_items"] == [
        {"path": "ffice:flight/fx:aircraft", "meaning": "not-available"},
    ]
    document = load("filing_status_agreed_route")
    flight_of(document)["fx:remarks"] = {"@xsi:nil": "true"}
    assert block_of(document)["nil_items"] == [
        {"path": "ffice:flight/fx:remarks", "meaning": "not-defined"},
    ]


def test_a_nilled_item_is_no_value():
    block = block_of(octets("flight_plan_update"))
    assert "remarks" not in block and block["arrival"]["alternates"] == []
    assert "aircraft" not in block_of(octets("flight_data_response_emergency"))


@pytest.mark.parametrize(
    ("phase", "severity"),
    [("INCERFA", "ADVISORY"), ("ALERFA", "WARNING"), ("DETRESFA", "CRITICAL"), (None, "WARNING")],
)
def test_an_emergency_phase_sets_the_severity(phase, severity):
    document = load("flight_data_response_emergency")
    emergency = flight_of(document)["fx:emergency"]
    if phase is None:
        del emergency["fx:phase"]
    else:
        emergency["fx:phase"] = phase
    event = event_of(document)
    assert event.severity.value == severity
    assert event.payload["fixm"]["emergency"].get("phase") == phase


def test_a_radio_communication_failure_alone_is_an_advisory():
    document = load("flight_data_response_emergency")
    del flight_of(document)["fx:emergency"]
    event = event_of(document)
    assert event.severity.value == "ADVISORY"
    assert event.payload["fixm"]["radio_communication_failure"] is True


def test_every_other_message_is_info():
    severities = {name: event_of(octets(name)).severity.value for name in CASES}
    assert severities.pop("flight_data_response_emergency") == "WARNING"
    assert set(severities.values()) == {"INFO"}


def test_the_rules_category_of_a_data_response_comes_from_the_bug_fix_extension():
    block = block_of(octets("flight_data_response_emergency"))
    assert (block["flight_rules"], block["flight_rules_basis"]) == ("Z", "bug-fix extension")


# -- what is kept verbatim -------------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_the_event_holds_the_whole_message_and_each_plan_its_group(name):
    document = load(name)
    event, *plans = translate(document)
    assert event.residual.data == {"message": message_of(document)}
    for plan in plans:
        group = plan.route.metadata["fixm"]["group"]
        stated = flight_of(document)["fx:routeTrajectoryGroup"][f"fx:{group}"]
        assert plan.residual.data == {"group": stated}


@pytest.mark.parametrize("name", CASES)
def test_a_key_beside_the_root_of_a_twin_is_kept_and_never_read(name):
    document = load(name)
    plain = translate(load(name))
    document["note"] = {"ffice:type": "FLIGHT_ARRIVAL"}
    found = translate(document)
    assert FixmAdapter().detect(document) is True
    assert found[0].residual.data.pop("beside_root") == {"note": document["note"]}
    assert dumped(found) == dumped(plain)


def test_an_unknown_element_inside_the_message_is_kept():
    document = load("flight_departure")
    flight_of(document)["fx:somethingNew"] = {"fx:value": "synthetic"}
    event = event_of(document)
    kept = event.residual.data["message"]["ffice:flight"]["fx:somethingNew"]
    assert kept == {"fx:value": "synthetic"}


def test_the_conformance_suite_finds_every_unknown_field_it_injects():
    verdict = suite.check_unknown_fields(FixmAdapter(clock=FROZEN), FIXTURES, clock=FROZEN)
    assert (verdict["verdict"], verdict["details"]["documents_probed"]) == ("PASS", len(CASES)), verdict


# -- refusals ------------------------------------------------------------------------------------

MALFORMED_CODES = {
    "another_reference_system.xml": "unsupported-crs",
    "date_that_does_not_exist.xml": "bad-time",
    "entity_declaration.xml": "dtd",
    "gufi_and_legacy_gufi.xml": "bad-structure",
    "gufi_not_a_uuid.xml": "bad-identifier",
    "latitude_out_of_range.xml": "bad-position",
    "level_without_unit.xml": "no-unit",
    "nil_with_content.xml": "nil-with-content",
    "no_flight.xml": "no-flight",
    "no_identity.xml": "no-identity",
    "no_timestamp.xml": "no-message-time",
    "position_with_one_number.xml": "bad-position",
    "speed_not_a_number.xml": "bad-number",
    "time_without_zone.xml": "bad-time",
    "truncated.xml": "malformed",
    "two_off_block_times.xml": "bad-structure",
    "type_contradicts_template.xml": "contradiction",
    "unknown_emergency_phase.xml": "bad-enumeration",
    "unknown_filing_status.xml": "bad-enumeration",
}

REFUSAL_CODES = {
    "basic_message.xml": "unsupported-application",
    "core_flight.xml": "unsupported-application",
    "ffice_message_1_0.xml": "unsupported-version",
    "flight_data_request.xml": "out-of-scope-message",
    "trial_request.xml": "out-of-scope-message",
    "trial_response.xml": "out-of-scope-message",
}


@pytest.mark.parametrize(
    ("directory", "codes"), [(MALFORMED, MALFORMED_CODES), (REFUSALS, REFUSAL_CODES)]
)
def test_every_document_of_the_refusal_sets_is_refused_for_its_own_reason(directory, codes):
    assert [p.name for p in harness.select_fixtures(directory)] == sorted(codes)
    for name, code in codes.items():
        with pytest.raises((FixmRefused, XmlRefused)) as caught:
            translate((directory / name).read_bytes())
        found = caught.value
        assert (found.code if isinstance(found, FixmRefused) else found.kind) == code, name


def test_the_type_may_be_stated_by_the_template_or_by_the_element_or_by_both():
    document = load("flight_departure")
    del message_of(document)["ffice:type"]
    block = block_of(document)
    assert (block["message_type"], block["message_type_basis"]) == ("FLIGHT_DEPARTURE", "xsi:type")
    document = load("flight_departure")
    del message_of(document)["@xsi:type"]
    block = block_of(document)
    assert (block["message_type"], block["message_type_basis"]) == ("FLIGHT_DEPARTURE", "ffice:type")
    del message_of(document)["ffice:type"]
    refused(document, "no-message-type")


def test_a_template_the_release_does_not_have_is_refused():
    document = load("flight_departure")
    message_of(document)["@xsi:type"] = "ffice:FficeXX_FficeMessageType"
    refused(document, "unknown-template")


@pytest.mark.parametrize(
    ("edit", "code"),
    [
        (lambda f: f.__setitem__("fx:flightType", "Q"), "bad-enumeration"),
        (lambda f: f["fx:flightIdentification"]["fx:gufi"].__setitem__("#text", "x"), "bad-identifier"),
        (lambda f: f.__setitem__("fx:departure", "text"), "bad-structure"),
        (lambda f: f["fx:routeTrajectoryGroup"]["fx:desired"]["fx:routeInformation"].__setitem__(
            "fx:totalEstimatedElapsedTime", "42 minutes"), "bad-duration"),
        (lambda f: f["fx:routeTrajectoryGroup"]["fx:desired"]["fx:element"][1]["fx:point4D"]
            ["fx:position"].__setitem__("fb:pos", "57.25 181.0"), "bad-position"),
    ],
)
def test_a_value_the_schema_does_not_admit_is_refused_and_not_carried_as_a_value(edit, code):
    document = load("filed_flight_plan")
    edit(flight_of(document))
    refused(document, code)


def test_detect_reads_the_root_only():
    adapter = FixmAdapter()
    for name in CASES:
        assert adapter.detect(octets(name)) is True and adapter.detect(load(name)) is True
    for name in ("basic_message.xml", "core_flight.xml", "ffice_message_1_0.xml"):
        assert adapter.detect((REFUSALS / name).read_bytes()) is False
    assert adapter.detect(b"not xml") is False
    # A trial request is an FF-ICE message: its root is known, and `to_cdm` refuses it by name.
    assert adapter.detect((REFUSALS / "trial_request.xml").read_bytes()) is True


def test_a_second_element_beside_the_root_is_refused_and_not_kept_as_a_note():
    document = load("flight_departure")
    document["fx:Flight"] = copy.deepcopy(flight_of(document))
    refused(document, "bad-twin")
    assert FixmAdapter().detect(document) is False


def test_a_refusal_never_quotes_the_payload_and_survives_pickling():
    document = load("filed_flight_plan")
    elements_of(document)[1]["fx:point4D"]["fx:level"]["fb:flightLevel"]["#text"] = "secret-value"
    refusal = refused(document, "bad-number")
    assert "secret-value" not in str(refusal)
    again = pickle.loads(pickle.dumps(refusal))
    assert (again.code, str(again)) == (refusal.code, str(refusal))


def test_input_that_is_not_a_document_or_a_twin_is_refused():
    refused(42, "unsupported-input")
    refused({}, "bad-twin")
    refused({"ffice:FficeMessage": "text"}, "bad-structure")


# -- bounds and the declaration ------------------------------------------------------------------


def test_octets_past_the_input_bound_are_refused_before_a_parser_exists():
    with pytest.raises(InputTooLarge):
        translate(b" " * (fixm.MAX_INPUT_BYTES + 1))


def test_a_document_past_the_depth_bound_is_refused():
    nested = "<a>" * fixm.MAX_DEPTH + "</a>" * fixm.MAX_DEPTH
    with pytest.raises(XmlRefused):
        translate(edited("flight_departure", "</ffice:flight>", f"{nested}</ffice:flight>"))
    document = load("flight_departure")
    deep: object = "x"
    for _ in range(fixm.MAX_DEPTH + 1):
        deep = {"a": deep}
    flight_of(document)["fx:extension"] = [deep]
    with pytest.raises(InputTooDeep):
        translate(document)


def plan_with_a_level_range() -> bytes:
    """The filed plan with a range in its level constraint, the deepest structure of a route. No
    fixture states one: its golden would pass the 16 levels a shipped JSON file is held to."""
    level = '<fb:flightLevel uom="FL">{}</fb:flightLevel>'
    lower, upper = level.format(200), level.format(240)
    return edited(
        "filed_flight_plan",
        lower,
        f"<fb:range><fb:lowerBound>{lower}</fb:lowerBound>"
        f"<fb:upperBound>{upper}</fb:upperBound></fb:range>",
    )


def test_a_level_range_is_counted_as_a_constraint_and_kept_verbatim():
    event, plan = translate(plan_with_a_level_range())
    assert event.payload["fixm"]["routes"][0]["points"][3]["constraints"] == 1
    flight = event.residual.data["message"]["ffice:flight"]
    held = flight["fx:routeTrajectoryGroup"]["fx:desired"]["fx:element"][3]["fx:constraint"][0]
    bounds = held["fx:level"]["fx:level"]["fb:range"]
    assert [bounds[f"fb:{end}Bound"]["fb:flightLevel"]["#text"] for end in ("lower", "upper")] == [
        "200", "240",
    ]
    assert plan.residual.data["group"]["fx:element"][3]["fx:constraint"][0] == held


def test_the_deepest_structure_of_a_route_is_as_deep_as_the_declaration_says():
    def depth(element) -> int:
        return 1 + max((depth(child) for child in element), default=0)

    assert depth(ET.fromstring(plan_with_a_level_range())) == 11
    assert max(depth(ET.fromstring(octets(name))) for name in CASES) < 11
    source = FixmAdapter.metadata.capabilities.limits.declared_because["max_depth"].source
    assert "sits 11 elements deep" in source


def test_a_message_makes_at_most_four_objects():
    document = load("filing_status_agreed_route")
    groups = flight_of(document)["fx:routeTrajectoryGroup"]
    groups["fx:desired"] = copy.deepcopy(groups["fx:agreed"])
    groups["fx:current"] = copy.deepcopy(groups["fx:agreed"])
    event, *plans = translate(document)
    assert [p.route.metadata["fixm"]["group"] for p in plans] == ["desired", "agreed", "current"]
    assert [r["group"] for r in event.payload["fixm"]["routes"]] == [
        "desired", "agreed", "current", "negotiating",
    ]
    assert 1 + len(plans) == fixm.MAX_OBJECTS == 4
    groups["fx:agreed"] = [groups["fx:agreed"], copy.deepcopy(groups["fx:agreed"])]
    refused(document, "bad-structure")


def test_the_declaration_states_its_caps_its_class_and_an_honest_claim():
    metadata = FixmAdapter.metadata
    limits = metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth, limits.max_objects) == (
        16 * 1024 * 1024, 64, 4,
    )
    here = pathlib.Path(__file__).resolve().parent
    for name in ("max_input_bytes", "max_depth", "max_objects"):
        assert limits.declared_because[name].kind is LimitKind.IMPLEMENTATION_CAP
        module, function = limits.declared_because[name].test.split("::")
        assert f"def {function}(" in (here / pathlib.Path(module).name).read_text()
    assert metadata.license_class is LicenseClass.OPEN
    # The 3.11.0 release commit (2026-12-25) flips the evidence declaration it landed with.
    assert metadata.evidence.available is True
    assert metadata.claim_status is ClaimStatus.VERIFIED
    assert metadata.capabilities.unknown_fields is UnknownFields.PRESERVED
    assert {
        "ff-ice-message-only", "message-types-in-scope", "route-drawn-only-from-stated-coordinates",
        "antimeridian-not-split", "negotiating-route-not-drawn", "no-aircraft-entity",
        "message-time-required", "identity-without-a-gufi", "updates-not-merged",
        "constraints-in-the-residual", "metric-flight-level", "template-rules-not-run",
        "synthetic-fixtures-only", "evidence-availability",
    } == {limitation.id for limitation in metadata.limitations}


# -- against the pinned schema -------------------------------------------------------------------


def held_schemas() -> dict[str, ET.Element]:
    """Every schema file of the held closure, by its path in the record."""
    base = normative_support.resource("fixm").directory / "schemas"
    return {
        p.relative_to(base).as_posix(): ET.parse(p).getroot() for p in sorted(base.rglob("*.xsd"))
    }


@pytest.mark.normative
@needs_validator
@pytest.mark.parametrize("name", CASES)
def test_every_harness_fixture_is_valid_against_the_pinned_schema(name):
    result = normative_support.verdict("fixm", octets(name))
    assert result.outcome is nv.Outcome.VALID, result.describe()


@pytest.mark.normative
@needs_validator
def test_the_plan_with_a_level_range_is_valid():
    result = normative_support.verdict("fixm", plan_with_a_level_range())
    assert result.outcome is nv.Outcome.VALID, result.describe()


@pytest.mark.normative
@needs_validator
def test_the_messages_of_the_release_that_are_not_read_are_valid():
    for name in ("trial_request.xml", "trial_response.xml", "flight_data_request.xml"):
        result = normative_support.verdict("fixm", (REFUSALS / name).read_bytes())
        assert result.outcome is nv.Outcome.VALID, (name, result.describe())


@pytest.mark.normative
@needs_validator
def test_the_schema_refuses_what_it_can_and_the_adapter_refuses_the_rest():
    """Both halves are stated, so neither the schema nor this module is credited with the other's
    refusal."""
    adapter_alone = {"latitude_out_of_range.xml", "no_identity.xml", "no_timestamp.xml"}
    for name in MALFORMED_CODES:
        if name == "entity_declaration.xml":
            continue  # a DTD is refused before either reads the document
        result = normative_support.verdict("fixm", (MALFORMED / name).read_bytes())
        expected = nv.Outcome.VALID if name in adapter_alone else nv.Outcome.INVALID
        assert result.outcome is expected, (name, result.describe())


@pytest.mark.normative
@needs_validator
def test_the_schema_refuses_a_filed_plan_without_a_mandatory_element():
    text = octets("filed_flight_plan").decode("utf-8")
    cut = re.sub(r"\n\s*<fx:aircraft>.*?</fx:aircraft>", "", text, count=1, flags=re.DOTALL)
    assert cut != text
    assert normative_support.verdict("fixm", cut).outcome is nv.Outcome.INVALID


@pytest.mark.normative
@needs_validator
def test_the_repeated_names_are_the_ones_the_schemas_let_repeat():
    """Every element of the core, the application and the bug-fix extension with maxOccurs above 1.
    A name that repeats in one type and not in another would make a twin ambiguous: there is none
    but `extension`, which is always a list."""
    prefixes = {
        fixm.FFICE_NAMESPACE: "ffice", fixm.FLIGHT_NAMESPACE: "fx", fixm.BASE_NAMESPACE: "fb",
        fixm.BUGFIX_NAMESPACE: "fficebugfix",
    }
    repeats, single = set(), set()
    for rel, root in held_schemas().items():
        if "fficetemplates" in rel:
            continue  # restrictions of the types read here
        prefix = prefixes.get(root.get("targetNamespace", ""))
        if prefix is None:
            continue
        for element in root.iter(f"{XSD}element"):
            name = element.get("name")
            if name is None:
                continue
            many = element.get("maxOccurs", "1") != "1"
            (repeats if many else single).add(f"{prefix}:{name}")
    assert repeats == set(fixm.REPEATED)
    assert not (repeats & single)


@pytest.mark.normative
@needs_validator
def test_the_message_types_and_their_templates_are_the_schemas_own():
    listed, templates = set(), {}
    for rel, root in held_schemas().items():
        for simple in root.iter(f"{XSD}simpleType"):
            values = [e.get("value") for e in simple.iter(f"{XSD}enumeration")]
            if rel.endswith("fficemessage/FficeMessage.xsd") and simple.get("name") == "MessageTypeType":
                listed = set(values)
        for complex_type in root.iter(f"{XSD}complexType"):
            name = complex_type.get("name", "")
            if not re.fullmatch(r"Ffice[A-Z]+_FficeMessageType", name):
                continue
            for element in complex_type.iter(f"{XSD}element"):
                if element.get("name") == "type":
                    templates[name] = element.get("type", "").partition(":")[2]
    kinds = {}
    for root in held_schemas().values():
        for simple in root.iter(f"{XSD}simpleType"):
            if simple.get("name") in templates.values():
                kinds[simple.get("name")] = [
                    e.get("value") for e in simple.iter(f"{XSD}enumeration")
                ]
    assert {name: kinds[kind] for name, kind in templates.items()} == {
        name: [message] for name, message in fixm.TEMPLATES.items()
    }
    assert listed == set(fixm.TEMPLATES.values()) and len(listed) == 13
