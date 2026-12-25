"""`netrid`, #51 in the ordinal table: InterUSS remote ID display data -> Entity, PlanObject.

One test per claim in the module's docstring and declaration, refusals included. Every expectation
is a literal written from the fixture's own document (`spec/build_fixtures.py`) or from the pinned
interface definition (`spec/netrid_pin.json`), never read back from the adapter. Every payload is
synthetic: ids that begin EX, positions inside CONTRIBUTING.md's Baltic rectangle.

Package-only: it reads the adapter, the packaged fixtures under `fixtures/netrid/` and runs the
packaged builder's `--check`, all through `synapse_cdm.__file__`.
"""

from __future__ import annotations

import copy
import datetime as _dt
import json
import pathlib
import pickle
import re

import pytest

import synapse_cdm
from synapse_cdm import harness, ids, times
from synapse_cdm.adapter import InputTooDeep, InputTooLarge, discover
from synapse_cdm.adapters import netrid as rid
from synapse_cdm.adapters.netrid import AsOf, NetridAdapter, NetridRefused
from synapse_cdm.enums import (
    Affiliation,
    EntityType,
    ObjectType,
    PositionSource,
    VerticalReference,
)
from synapse_cdm.manifest import ClaimStatus, LicenseClass, MaturityLevel, UnknownFields
from synapse_cdm.models import Entity, PlanObject
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "netrid"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
CLOCK = times.frozen_clock(times.FROZEN_NOW)
BUILD = support.load_builder(SPEC / "build_fixtures.py")
PIN = json.loads((SPEC / "netrid_pin.json").read_text())
#: The pairs: `<name>.netrid` (octets) beside `<name>.parsed.json`.
CASES = sorted(p.name.removesuffix(".netrid") for p in FIXTURES.glob("*.netrid"))
UTC = _dt.timezone.utc
AT = "2026-12-22T10:00:00Z"
CONTEXT = {"as_of": AsOf("2026-12-22T10:00:05Z", "the test's request"), "flight_id": "EX-RID-0077"}


def load(name: str):
    return json.loads((FIXTURES / f"{name}.parsed.json").read_text())


def octets(name: str) -> bytes:
    return (FIXTURES / f"{name}.netrid").read_bytes()


def run(raw, **context):
    return NetridAdapter(clock=CLOCK, **context).to_cdm(raw)


def packaged(raw):
    return NetridAdapter.fixture_instance(clock=CLOCK).to_cdm(raw)


def dump(objects):
    return [o.model_dump(mode="json") for o in objects]


def flight(number=1, time=AT, **members):
    return BUILD.flight(number, time, **members)


def one(**members):
    (entity,) = run({"flights": [flight(**members)]})
    return entity


def at(**members):
    """The Entity of a flight at one position with these other position members."""
    return one(most_recent_position={"lat": 57.0, "lng": 21.0, **members})


def refused(raw, code, **context):
    with pytest.raises(NetridRefused) as caught:
        run(raw, **context)
    assert caught.value.code == code
    return str(caught.value)


# ---------------------------------------------------------------- declaration and registration


def test_the_adapter_is_registered_under_its_name():
    assert discover()["netrid"] is NetridAdapter
    assert NetridAdapter.name == "netrid" and NetridAdapter.direction == "ingest"


def test_the_declaration_states_what_the_records_support():
    declared = NetridAdapter.metadata
    assert declared.license_class is LicenseClass.OPEN
    terms = json.loads((SPEC / "netrid_terms.json").read_text())
    assert terms["license_class_supported_by_these_readings"] == "OPEN"
    assert declared.maturity.level is MaturityLevel.L3
    assert declared.maturity.external_exercise is None
    assert declared.claim_status is ClaimStatus.VERIFIED and declared.claim_external_system is None
    assert declared.profiles == []
    assert declared.capabilities.unknown_fields is UnknownFields.PRESERVED
    assert declared.format.name == "InterUSS Remote ID Display Data Observation"
    assert PIN["definition"]["commit"].startswith("1d90915b74e6")
    assert declared.format.version == (
        "0.3.0 (interuss/automated_testing_interfaces commit 1d90915b74e6)"
    )


def test_no_claim_is_made_about_the_standard_that_was_not_read():
    limits = {item.id: item.summary for item in NetridAdapter.metadata.limitations}
    assert "claims nothing about ASTM F3411" in limits["not-astm-f3411"]
    assert all(len(text) < 180 for text in limits.values())
    assert "ASTM F3411" in PIN["not_used"]
    assert "f3411" not in NetridAdapter.metadata.format.name.lower()
    assert "f3411" not in NetridAdapter.metadata.name.lower()


def test_egress_is_not_offered():
    with pytest.raises(NotImplementedError):
        NetridAdapter(clock=CLOCK).from_cdm([])


# ---------------------------------------------------------------- the tables and the pin


def test_the_tables_hold_exactly_the_pinned_members():
    schemas = PIN["row_sets"]["schemas"]
    assert set(schemas) == set(rid.MEMBERS) | {"GetDisplayDataResponse"}
    assert set(schemas["GetDisplayDataResponse"]["members"]) == set(rid.DISPLAY_MEMBERS)
    assert set(schemas["GetDetailsResponse"]["members"]) == set(rid.DETAILS_MEMBERS)
    for name, members in rid.MEMBERS.items():
        assert set(members) == set(schemas[name]["members"]), name
        assert list(rid.REQUIRED.get(name, ())) == schemas[name]["required"], name


@pytest.mark.parametrize("schema", sorted(rid.MEMBERS))
def test_each_member_is_read_as_the_pin_states_it(schema):
    for member, holds in rid.MEMBERS[schema].items():
        pinned = PIN["row_sets"]["schemas"][schema]["members"][member]
        kind = holds[0]
        if kind == "enum":
            assert list(rid.ENUMERATIONS[holds[1]]) == pinned["values"], member
        elif kind in ("object", "list"):
            assert (pinned["holds"], pinned["schema"]) == (kind, holds[1]), member
        elif kind == "text":
            assert pinned["holds"] == "string" and "values" not in pinned, member
        elif kind == "count":
            assert (pinned["holds"], pinned["minimum"]) == ("number", 1), member
        else:
            low, high = pinned.get("minimum"), pinned.get("maximum")
            if pinned.get("schema") == "Longitude":
                assert (low, high) == (180, -180), "A1 of the register: the bounds are exchanged"
                low, high = high, low
            assert pinned["holds"] == "number" and holds[1:3] == (low, high), member


def test_every_pinned_row_cites_a_line_and_every_open_reading_is_registered():
    for schema in PIN["row_sets"]["schemas"].values():
        for row in (schema, *schema["members"].values()):
            assert re.fullmatch(r"rid/v1/(observation|commons)\.yaml:\d+", row["locus"])
    register = PIN["ambiguity_register"]
    assert len(register) == 15
    assert all(set(entry) == {"question", "locus", "reading"} for entry in register.values())


# ---------------------------------------------------------------- fixtures, twins, goldens


def test_the_fixture_set_is_the_builders():
    assert CASES == sorted(BUILD.VALID)
    assert support.twin_problems(FIXTURES) == []
    assert support.provenance_problems(FIXTURES) == []


def test_the_builder_reports_the_tree_current(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


@pytest.mark.parametrize("name", CASES)
def test_octets_and_the_parsed_twin_translate_to_the_same_objects(name):
    assert dump(packaged(octets(name))) == dump(packaged(load(name)))
    first = json.loads((GOLDEN / f"{name}.cdm.json").read_text())
    assert first == json.loads((GOLDEN / f"{name}.parsed.cdm.json").read_text())


def _coordinates(node):
    if isinstance(node, dict):
        if "lat" in node and "lng" in node:
            yield node["lat"], node["lng"]
        for value in node.values():
            yield from _coordinates(value)
    elif isinstance(node, list):
        for value in node:
            yield from _coordinates(value)


def test_every_identifier_is_invented_and_every_position_is_in_the_rectangle():
    seen = 0
    for name in CASES:
        document = load(name)
        for lat, lng in _coordinates(document):
            assert 56.0 <= lat <= 58.5 and 20.0 <= lng <= 24.5, (name, lat, lng)
            seen += 1
        for item in document.get("flights") or []:
            assert re.fullmatch(r"EX-RID-\d{4}", item["id"])
        if document.get("operator"):
            assert re.fullmatch(r"EXOPR\d{4}", document["operator"]["id"])
        if document.get("uas"):
            assert re.fullmatch(r"EX-UAS-\d{4}", document["uas"]["id"])
    assert seen == 21


@pytest.mark.parametrize("name", CASES)
def test_the_input_document_is_not_changed_and_the_output_does_not_share_it(name):
    document = load(name)
    before = copy.deepcopy(document)
    objects = packaged(document)
    assert document == before
    for item in objects:
        item.residual.data.clear()
    assert document == before


# ---------------------------------------------------------------- the display data response


def test_a_flight_is_one_entity_with_its_stated_readings():
    (entity,) = run(load("every_member_stated"))
    assert type(entity) is Entity and entity.entity_type is EntityType.PLATFORM
    assert (entity.position.lat, entity.position.lon, entity.position.alt_m) == (
        57.0512, 21.4033, 131.4,
    )
    assert entity.position.position_source is PositionSource.UNKNOWN
    assert entity.position.vertical.reference is VerticalReference.HAE
    assert entity.position.vertical.value == 131.4
    kinematics = entity.kinematics
    assert (kinematics.speed_mps, kinematics.course_deg, kinematics.climb_mps) == (
        11.25, 47.0, -1.5,
    )
    assert entity.status.state == "Airborne"
    assert entity.status.namespace == "InterUSS Remote ID Display Data Observation"
    assert entity.affiliation is Affiliation.UNKNOWN and entity.confidence is None
    assert entity.valid_from == _dt.datetime(2026, 12, 22, 9, 59, 58, 250000, UTC)
    assert entity.source.observed_at == entity.valid_from and entity.valid_to is None
    assert (entity.source.original_id, entity.source.record_index) == ("EX-RID-0001", 0)
    assert entity.attributes["reported"] == {
        "aircraft_type": "Helicopter",
        "timestamp_accuracy_s": 0.5,
        "speed_accuracy": "SA1mps",
        "horizontal_accuracy": "HA10m",
        "vertical_accuracy": "VA3m",
        "msl_altitude_m": 109.9,
        "msl_reference_datum": "EGM96",
        "height_m": 80.0,
        "height_reference": "TakeoffLocation",
        "recent_path_count": 2,
        "recent_position_count": 3,
    }


def test_flights_come_first_in_list_order_and_each_object_keeps_its_own_element():
    document = load("unnamed_members_and_no_timestamp")
    first, second, cluster = packaged(document)
    provider = {"provider": document["provider"]}
    assert first.residual.data == {"flights": [document["flights"][0]], **provider}
    assert second.residual.data == {"flights": [document["flights"][1]], **provider}
    assert cluster.residual.data == {"clusters": document["clusters"], **provider}
    assert [o.source.record_index for o in (first, second, cluster)] == [0, 1, 0]


def test_a_member_the_interface_does_not_name_is_kept_and_listed():
    first, *_ = packaged(load("unnamed_members_and_no_timestamp"))
    assert first.attributes["unknown_keys"] == [
        "current_state.wind_estimate", "most_recent_position.fix", "provider_note",
    ]


def test_the_entity_id_is_derived_from_the_flight_id():
    entity = one()
    assert entity.entity_id == ids.derive("NETRID", "EX-RID-0001", kind="entity")
    assert [(s.system, s.external_id) for s in entity.source_ids] == [("NETRID", "EX-RID-0001")]


def test_a_ground_obstacle_is_a_facility_and_every_other_type_a_platform():
    for kind in rid.ENUMERATIONS["UAType"]:
        expected = EntityType.FACILITY if kind == "GroundObstacle" else EntityType.PLATFORM
        assert one(aircraft_type=kind).entity_type is expected, kind


def test_an_emergency_is_a_status_and_raises_no_event():
    objects = run(load("special_values_and_emergency"))
    assert [type(o) for o in objects] == [Entity, Entity]
    assert objects[0].status.state == "Emergency"


def test_recent_paths_make_no_track_and_stay_in_the_residual():
    document = load("every_member_stated")
    (entity,) = run(document)
    paths = document["flights"][0]["recent_paths"]
    assert entity.residual.data["flights"][0]["recent_paths"] == paths


def test_a_response_without_flight_or_cluster_is_no_object():
    assert run({"flights": [], "clusters": []}) == []
    assert run({"flights": None}) == []


# ---------------------------------------------------------------- height


def test_alt_wins_and_is_the_only_height_that_fills_alt_m():
    entity = at(
        alt=10.0,
        msl_alt={"meters": 20.0, "reference_datum": "EGM96"},
        height={"distance": 30.0, "reference": "GroundLevel"},
    )
    assert (entity.position.alt_m, entity.position.vertical.value) == (10.0, 10.0)
    assert entity.position.vertical.reference is VerticalReference.HAE


@pytest.mark.parametrize("datum", ["EGM96", "EGM2008"])
def test_a_mean_sea_level_height_is_read_against_a_geoid_only(datum):
    entity = at(msl_alt={"meters": 20.0, "reference_datum": datum})
    assert entity.position.alt_m is None and entity.position.vertical.value == 20.0
    assert entity.position.vertical.reference is VerticalReference.MSL
    assert datum in entity.attributes["vertical_basis"]


@pytest.mark.parametrize(
    "members",
    [
        {"msl_alt": {"meters": 20.0, "reference_datum": "W84"}},
        {"msl_alt": {"meters": 20.0, "reference_datum": "Other"}},
        {"msl_alt": {"meters": 20.0}},
        {"msl_alt": {"reference_datum": "EGM96"}},
        {"height": {"distance": 30.0, "reference": "TakeoffLocation"}},
        {"height": {"distance": -1000, "reference": "GroundLevel"}},
        {},
    ],
)
def test_a_height_the_cdm_has_no_reference_for_is_not_mapped(members):
    entity = at(**members)
    assert entity.position.alt_m is None and entity.position.vertical is None
    assert entity.residual.data["flights"][0]["most_recent_position"] == {
        "lat": 57.0, "lng": 21.0, **members,
    }


def test_a_height_above_ground_is_a_height_above_ground():
    entity = at(height={"distance": 30.0, "reference": "GroundLevel"})
    assert entity.position.alt_m is None and entity.position.vertical.value == 30.0
    assert entity.position.vertical.reference is VerticalReference.AGL


def test_an_alt_of_minus_1000_is_a_reading():
    assert at(alt=-1000).position.alt_m == -1000


# ---------------------------------------------------------------- absent, null, zero, no value


def test_absent_null_and_zero_are_three_facts():
    null, absent, zero = run(load("null_absent_and_zero"))
    assert null.position is absent.position is null.kinematics is absent.kinematics is None
    assert null.status is absent.status is None
    assert null.attributes["null_fields"] == [
        "aircraft_type",
        "current_state.operational_status",
        "current_state.speed",
        "current_state.speed_accuracy",
        "current_state.timestamp_accuracy",
        "current_state.track",
        "current_state.vertical_speed",
        "most_recent_position",
        "recent_paths",
    ]
    assert absent.attributes["null_fields"] == zero.attributes["null_fields"] == []
    assert null.residual.data["flights"][0]["current_state"]["speed"] is None
    assert "speed" not in absent.residual.data["flights"][0]["current_state"]
    kinematics = zero.kinematics
    assert (kinematics.speed_mps, kinematics.course_deg, kinematics.climb_mps) == (0, 0, 0)
    assert zero.position.alt_m == 0 and zero.attributes["special_values"] == []
    assert zero.attributes["reported"]["timestamp_accuracy_s"] == 0


def test_a_declared_default_is_never_filled_in():
    reported = at(msl_alt={"reference_datum": "EGM96"}).attributes["reported"]
    assert reported["msl_altitude_m"] is None and reported["horizontal_accuracy"] is None
    assert reported["speed_accuracy"] is None and reported["aircraft_type"] is None


def test_the_four_numbers_read_as_no_value():
    first, second = run(load("special_values_and_emergency"))
    assert first.kinematics is None and first.position.vertical is None
    assert first.attributes["special_values"] == [
        "current_state.speed",
        "current_state.track",
        "current_state.vertical_speed",
        "most_recent_position.height.distance",
    ]
    state = first.residual.data["flights"][0]["current_state"]
    assert (state["speed"], state["track"], state["vertical_speed"]) == (255.0, 361, 63)
    kinematics = second.kinematics
    assert (kinematics.speed_mps, kinematics.course_deg, kinematics.climb_mps) == (3.0, None, 0.5)


@pytest.mark.parametrize(
    ("member", "value", "field"),
    [("speed", 254.25, "speed_mps"), ("vertical_speed", -63, "climb_mps"),
     ("track", 359.9, "course_deg")],
)
def test_the_numbers_beside_the_special_ones_are_readings(member, value, field):
    entity = one(current_state={member: value})
    assert getattr(entity.kinematics, field) == value
    assert entity.attributes["special_values"] == []


# ---------------------------------------------------------------- time


@pytest.mark.parametrize(
    ("text", "rendered"),
    [
        ("2026-12-22T12:00:00+02:00", "2026-12-22T10:00:00.000Z"),
        ("2026-12-22T05:30:00-04:30", "2026-12-22T10:00:00.000Z"),
        ("2026-12-22T10:00:00.5Z", "2026-12-22T10:00:00.500Z"),
        ("2026-12-22T10:00:00.123956+00:00", "2026-12-22T10:00:00.123Z"),
        ("2026-12-22T10:00:00.123956789Z", "2026-12-22T10:00:00.123Z"),
    ],
)
def test_a_timestamp_is_read_at_its_own_offset(text, rendered):
    (entity,) = dump(run({"flights": [flight(1, text)]}))
    assert entity["valid_from"] == entity["source"]["observed_at"] == rendered


@pytest.mark.parametrize(
    "text",
    [
        "2026-12-22T10:00:00", "2026-12-22", "2026-12-22 10:00:00Z", "2026-12-22T10:00Z",
        "2026-12-22T10:00:00z", "2026-12-22T24:00:00Z", "2026-13-01T00:00:00Z", "10:00:00Z",
        "2026-12-22T10:00:60Z", "2026-12-22T10:00:00Z\n", "0001-01-01T00:00:00+01:00", "", "1766397600",
    ],
)
def test_any_other_timestamp_is_refused(text):
    refused({"flights": [flight(1, text)]}, "bad-timestamp")


def test_a_flight_without_a_timestamp_takes_the_callers_instant_or_is_refused():
    document = {"flights": [flight(1, None)]}
    refused(document, "flight-without-a-timestamp")
    refused({"flights": [flight(1, None, current_state={"timestamp": None})]},
            "flight-without-a-timestamp")
    (entity,) = run(document, **CONTEXT)
    assert entity.valid_from == _dt.datetime(2026, 12, 22, 10, 0, 5, tzinfo=UTC)
    assert entity.source.observed_at is None
    assert "the test's request" in entity.attributes["valid_from_basis"]


def test_a_stated_timestamp_wins_over_the_callers_instant():
    (entity,) = run({"flights": [flight(1)]}, **CONTEXT)
    assert entity.valid_from == _dt.datetime(2026, 12, 22, 10, 0, tzinfo=UTC)


# ---------------------------------------------------------------- clusters


def test_a_cluster_is_an_annotation_and_never_an_entity():
    first, second = run(load("clusters_only"))
    assert type(first) is PlanObject and first.object_type is ObjectType.ANNOTATION
    assert first.geometry.model_dump(mode="json")["coordinates"] == [
        [[22.6, 57.6], [22.65, 57.6], [22.65, 57.62], [22.6, 57.62], [22.6, 57.6]]
    ]
    assert second.geometry.model_dump(mode="json")["coordinates"] == [
        [[22.8, 57.7], [22.83, 57.7], [22.83, 57.72], [22.8, 57.72], [22.8, 57.7]]
    ]
    assert first.validity is None and first.label is None
    assert first.object_id != second.object_id
    assert second.residual.data["clusters"][0]["corners"][0]["alt"] == 90.0
    assert first.residual.data["flights"] is None


@pytest.mark.parametrize(
    ("corners", "code"),
    [
        ([{"lat": 57.0, "lng": 21.0}] * 3, "wrong-corner-count"),
        ([{"lat": 57.0, "lng": 21.0}, {"lat": 57.0, "lng": 22.0}], "cluster-without-area"),
        ([{"lat": 57.0, "lng": 179.9}, {"lat": 57.1, "lng": -179.9}], "cluster-box-ambiguous"),
        ([{"lat": 57.0, "lng": -90}, {"lat": 57.1, "lng": 90}], "cluster-box-ambiguous"),
    ],
)
def test_a_box_that_cannot_be_drawn_is_refused(corners, code):
    cluster = {"corners": corners, "area_sqm": 1.0, "number_of_flights": 1}
    refused({"clusters": [cluster]}, code)


# ---------------------------------------------------------------- details and personal data


def test_a_details_response_needs_its_flight_and_an_instant():
    document = load("details_every_member_stated")
    for context in ({}, {"as_of": CONTEXT["as_of"]}, {"flight_id": "EX-RID-0077"}):
        refused(document, "details-without-context", **context)
    (entity,) = run(document, **CONTEXT)
    assert entity.entity_id == ids.derive("NETRID", "EX-RID-0077", kind="entity")
    assert entity.position is None and entity.kinematics is None and entity.status is None
    assert entity.source.original_id is None and entity.source.observed_at is None
    assert entity.residual.data == document


def test_details_share_the_entity_id_of_their_flight():
    (seen,) = run(load("every_member_stated"))
    (details,) = packaged(load("details_every_member_stated"))
    assert details.entity_id == seen.entity_id


def test_personal_data_is_in_the_residual_and_nowhere_else():
    document = load("details_every_member_stated")
    (entity,) = run(document, **CONTEXT)
    rendered = entity.model_dump(mode="json")
    assert rendered.pop("residual")["data"] == document
    text = json.dumps(rendered)
    for value in ("EXOPR", "EX-UAS", "57.0498", "21.3991", "51.4", "Takeoff", "Class2"):
        assert value not in text, value
    assert "personal data" in entity.attributes["personal_data_basis"]


@pytest.mark.parametrize(
    "document",
    [
        {"operator": {"id": "EXOPR0042", "location": {"lat": 57.123, "lng": 999.123}}},
        {"operator": {"id": ["EXOPR0042"]}},
        {"operator": {"id": "EXOPR0042", "altitude": {"altitude_type": "EXOPR0042"}}},
        {"uas": {"id": 42.0, "eu_classification": {"category": "EXOPR0042"}}},
    ],
)
def test_a_refusal_never_quotes_a_value(document):
    with pytest.raises(NetridRefused) as caught:
        run(document, **CONTEXT)
    for value in ("EXOPR0042", "57.123", "999.123", "42.0"):
        assert value not in str(caught.value)


# ---------------------------------------------------------------- refusals


REFUSED = {
    **{f"{n}.json": code for n, (code, _) in BUILD.MALFORMED_JSON.items()},
    **{f"{n}.netrid": code for n, (code, _) in BUILD.MALFORMED_OCTETS.items()},
}


def test_the_malformed_and_refusals_directories_are_the_builders():
    names = {p.name for p in MALFORMED.iterdir()} - {"PROVENANCE.json"}
    assert names == set(REFUSED) and len(names) == 30
    names = {p.name for p in REFUSALS.iterdir()} - {"PROVENANCE.json"}
    assert names == {f"{name}.json" for name in BUILD.REFUSED_JSON} and len(names) == 3


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_a_malformed_payload_is_refused_with_its_code_even_with_context(name):
    data = (MALFORMED / name).read_bytes()
    refused(data, REFUSED[name], **CONTEXT)


@pytest.mark.parametrize("name", sorted(BUILD.REFUSED_JSON))
def test_a_document_the_schema_admits_is_refused_by_the_adapters_own_reading(name):
    code, _document = BUILD.REFUSED_JSON[name]
    refused((REFUSALS / f"{name}.json").read_bytes(), code, **CONTEXT)


@pytest.mark.parametrize("raw", ['{"flights": []}', None, 7, [{"flights": []}], ("flights",)])
def test_other_input_types_are_refused(raw):
    refused(raw, "unsupported-input")


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 10**400, b"x", ("a",), {1: "a"}])
def test_a_parsed_object_with_a_value_json_cannot_state_is_refused(value):
    refused({"flights": [flight(1, extra=value)]}, "not-json-value")


@pytest.mark.parametrize("key", ["position", "most_recent_position"])
def test_a_position_in_current_state_is_refused_null_included(key):
    refused({"flights": [flight(1, current_state={key: None})]}, "position-in-current-state")


def test_one_bad_flight_refuses_the_whole_response():
    refused({"flights": [flight(1), {"id": ""}]}, "empty-id")


def test_a_refusal_survives_pickling():
    with pytest.raises(NetridRefused) as caught:
        run({})
    again = pickle.loads(pickle.dumps(caught.value))
    assert (again.code, str(again)) == (caught.value.code, str(caught.value))


@pytest.mark.parametrize("context", [{"as_of": AT}, {"flight_id": ""}, {"flight_id": 7}])
def test_a_context_of_the_wrong_type_is_refused_at_construction(context):
    with pytest.raises((TypeError, ValueError)):
        NetridAdapter(clock=CLOCK, **context)


# ---------------------------------------------------------------- bounds


def test_max_objects_admits_the_bound_and_refuses_one_past(monkeypatch):
    assert NetridAdapter.metadata.capabilities.limits.max_objects == rid.MAX_OBJECTS == 10_000
    monkeypatch.setattr(rid, "MAX_OBJECTS", 3)
    cluster = load("clusters_only")["clusters"][0]
    assert len(run({"flights": [flight(1), flight(2)], "clusters": [cluster]})) == 3
    # One past, and the extra element is not even an object: the count is refused before any read.
    refused({"flights": [flight(1), flight(2), 0], "clusters": [cluster]}, "too-many-objects")


def test_the_copies_of_the_shared_members_are_bounded(monkeypatch):
    monkeypatch.setattr(rid, "MAX_CARRIED_COPY_CHARS", 40)
    assert len(run({"flights": [flight(1), flight(2)], "note": "EX"})) == 2
    refused({"flights": [flight(1), flight(2)], "note": "EX" * 20}, "carried-copies-too-large")


def test_the_byte_and_depth_bounds_are_enforced_before_the_document_is_read():
    limits = NetridAdapter.metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth) == (16 * 1024 * 1024, 96)
    with pytest.raises(InputTooLarge):
        run(b" " * (16 * 1024 * 1024 + 1))
    deep = {"flights": [], "x": 0}
    node = deep
    for _ in range(100):
        node["x"] = {"x": 0}
        node = node["x"]
    with pytest.raises(InputTooDeep):
        run(deep)
    with pytest.raises(InputTooDeep):
        run(json.dumps(deep).encode())


# ---------------------------------------------------------------- the harness


def test_the_harness_passes_every_fixture():
    report = harness.run(NetridAdapter.fixture_instance(clock=CLOCK), FIXTURES)
    assert report["failed"] == 0 and report["passed"] == 2 * len(CASES) == 16
