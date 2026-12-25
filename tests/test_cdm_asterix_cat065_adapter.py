"""ASTERIX CAT065 — octets worked out by hand first, then the fixtures, the refusals and egress.

The hand-written octets matter because the fixtures and the codec share one reading of the document:
a bit read wrong in both would round-trip and pass every golden. The octets below are computed in the
comments from EUROCONTROL-SPEC-0149-15 Edition 1.6 and not by the codec.
"""
import datetime as dt
import json
import pathlib
import types

import pytest

import synapse_cdm
from synapse_cdm import ids, times
from synapse_cdm.adapters import asterix_cat063
from synapse_cdm.adapters.asterix_cat062 import AsterixCat062Adapter
from synapse_cdm.adapters.asterix_cat065 import (REPORT_SEVERITY, STATION_SYSTEM,
                                                 AsterixCat065Adapter, Cat065ParseError)
from synapse_cdm.adapters.cat065_codec import CAT065, ITEM_TABLE, REPORT_TEXT
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.models import Entity, Event, Position

CLOCK = times.frozen_clock(dt.datetime(2026, 4, 29, 6, 15, 0, tzinfo=dt.timezone.utc))
FIXTURES = pathlib.Path(synapse_cdm.__file__).parent / "fixtures" / "cat065"
NAMES = sorted(p.stem for p in FIXTURES.glob("*.cat065"))


def _build_fixtures_module():
    """The generator, compiled from its source and never from cached bytecode."""
    path = FIXTURES / "spec" / "build_fixtures.py"
    module = types.ModuleType("cat065_build_fixtures")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def adapter(clock=CLOCK) -> AsterixCat065Adapter:
    return AsterixCat065Adapter(clock=clock)


def read(name: str) -> tuple[list[Entity], list[Event]]:
    objects = adapter().to_cdm((FIXTURES / f"{name}.cat065").read_bytes())
    return ([o for o in objects if isinstance(o, Entity)],
            [o for o in objects if isinstance(o, Event)])


def one(name: str) -> tuple[Entity, Event]:
    entities, events = read(name)
    assert len(entities) == len(events) == 1
    return entities[0], events[0]


# ================================================================= octets worked out by hand


def test_a_hand_written_system_status_decodes_to_the_documents_own_numbers():
    # CAT 0x41, LEN 3 + 1 + 2 + 1 + 1 + 3 + 1 = 12. FSPEC FRN 1, 2, 3, 4, 6 = 1111 0100 = 0xF4.
    # System 25/35, type 001, service 9, 06:00:00 = 21600 * 128 = 0x2A3000.
    # I065/040: NOGO 01, OVL 1, TSV 0, PSS 10, STTN 1, spare 0 = 0110 1010 = 0x6A.
    entity, event = adapter().to_cdm(bytes.fromhex("41000C" "F4" "2535" "01" "09" "2A3000" "6A"))
    assert entity.source_ids[0].external_id == "2535"
    assert event.payload["service_identification"] == 9
    status = entity.attributes["system_status"]
    assert status["operational_release"] == {"raw": 1, "text": "degraded"}
    assert (status["overload"], status["time_source_invalid"]) == (True, False)
    assert status["processing_system_selected"] == {"raw": 2, "text": "SDPS-2 selected"}
    assert status["track_renumbering"]["raw"] == 1
    assert times.render(event.observed_at) == "2026-04-29T06:00:00.000Z"
    assert event.severity is Severity.INFO


def test_hand_written_batch_and_service_messages():
    # End of batch: FRN 1 to 5 = 1111 1000 = 0xF8, batch 3, 06:00:01.5 = 0x2A3000 + 192 = 0x2A30C0.
    # Service report: FRN 1 to 4 and 7 = 1111 0010 = 0xF2, REPORT 12. LEN 3 + 9 + 9 = 21.
    batch, report = adapter().to_cdm(bytes.fromhex(
        "410015" "F8" "2525" "02" "09" "2A30C0" "03" "F2" "2525" "03" "09" "2A30C0" "0C"))[2:]
    assert batch.payload["batch_number"] == 3 and batch.payload["service_report"] is None
    assert times.render(batch.observed_at) == "2026-04-29T06:00:01.500Z"
    assert report.payload["service_report"] == {
        "raw": 12, "text": "service continuity interrupted due to disconnection with adjacent unit"}
    assert report.severity is Severity.WARNING


def test_the_uap_is_table_1():
    assert [(item.frn, item.ref) for item in CAT065.items] == [
        (1, "I065/010"), (2, "I065/000"), (3, "I065/015"), (4, "I065/030"), (5, "I065/020"),
        (6, "I065/040"), (7, "I065/050"), (13, "RE"), (14, "SP")]
    assert CAT065.spare_frns == (8, 9, 10, 11, 12)


def test_the_pin_record_and_the_codec_state_one_uap_and_one_item_table():
    pin = json.loads((FIXTURES / "spec" / "cat065_pin.json").read_text())
    by_frn = {item.frn: item.ref for item in CAT065.items}
    assert pin["the_uap"]["order_by_frn"] == [by_frn.get(n, "spare") for n in range(1, 15)]
    assert pin["the_uap"]["fspec_octets_maximum"] == CAT065.max_fspec_octets
    for number, column in ITEM_TABLE.items():
        stated = pin["the_item_table"][f"{number:03d}"]
        assert stated == {rule: sorted(ref for ref, value in column.items() if value == rule)
                          for rule in "MX"}


# ================================================================================ the fixtures


@pytest.mark.parametrize("name", NAMES)
def test_every_fixture_round_trips_byte_exactly(name):
    octets = (FIXTURES / f"{name}.cat065").read_bytes()
    assert adapter().from_cdm(adapter().to_cdm(octets)) == octets


@pytest.mark.parametrize("name", NAMES)
def test_the_octets_and_their_parsed_twin_make_the_same_objects(name):
    twin = json.loads((FIXTURES / f"{name}.parsed.json").read_text())
    from_octets = adapter().to_cdm((FIXTURES / f"{name}.cat065").read_bytes())
    assert [o.model_dump() for o in adapter().to_cdm(twin)] == [o.model_dump() for o in from_octets]


def test_the_generator_is_the_only_thing_that_writes_the_octets():
    built = _build_fixtures_module()
    built.check_layouts()
    for directory, payloads in ((FIXTURES, built.fixtures()),
                                (FIXTURES / "refusals", built.refusals()),
                                (FIXTURES / "malformed", built.malformed())):
        assert {p.stem: p.read_bytes() for p in directory.glob("*.cat065")} == payloads


def test_every_fixture_has_a_twin_and_two_goldens():
    assert NAMES
    for name in NAMES:
        assert (FIXTURES / f"{name}.parsed.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.cdm.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.parsed.cdm.json").is_file()


def test_every_record_is_a_system_of_unknown_type_and_a_status_change():
    for name in NAMES:
        entities, events = read(name)
        for entity, event in zip(entities, events, strict=True):
            assert entity.entity_type is EntityType.UNKNOWN
            assert entity.affiliation is Affiliation.UNKNOWN
            assert entity.position is None and entity.kinematics is None
            assert entity.valid_to is None and entity.source.synthetic is True
            assert event.event_type is EventType.STATUS_CHANGE and event.geometry is None
            assert event.related_entities == [entity.entity_id]


# ================================================================================ the identity


def test_the_system_has_the_identifier_category_063_names_its_sender_by():
    assert STATION_SYSTEM == asterix_cat063.STATION_SYSTEM
    entity, _event = one("system_operational")
    assert entity.entity_id == ids.derive(STATION_SYSTEM, "2525", kind="entity")
    report = asterix_cat063.AsterixCat063Adapter(clock=CLOCK).to_cdm(
        (FIXTURES.parent / "cat063" / "sensor_in_service.cat063").read_bytes())
    assert report[1].payload["reported_by"] == entity.source_ids[0].external_id


def test_messages_that_differ_in_one_stated_value_are_different_events():
    module = _build_fixtures_module()
    blocks = [module.block(module.record(items)) for items in (
        module.end_of_batch(0), module.end_of_batch(1), module.service_report(1),
        module.service_report(2),
        module.service_report(2, **{"I065/015": {"service_identification": 5}}))]
    assert len({adapter().to_cdm(octets)[1].event_id for octets in blocks}) == len(blocks)


def test_records_make_the_entities_first_and_keep_their_own_index():
    entities, events = read("three_batches_one_block")
    assert [e.source.record_index for e in entities + events] == [0, 1, 2, 0, 1, 2]
    assert len({e.entity_id for e in entities}) == 1
    entities, _events = read("two_systems_one_block")
    assert entities[0].entity_id != entities[1].entity_id


# ================================================================================ the severity


def test_every_defined_report_has_one_severity_and_no_other_value_has():
    assert set(REPORT_SEVERITY) == set(REPORT_TEXT) == set(range(1, 17))
    events = read("every_defined_report")[1]
    assert [e.payload["service_report"]["raw"] for e in events] == list(range(1, 17))
    assert [e.severity for e in events] == [REPORT_SEVERITY[n][0] for n in range(1, 17)]


def test_only_a_service_nobody_chose_to_stop_is_critical():
    critical = {n for n, (severity, _reason) in REPORT_SEVERITY.items()
                if severity is Severity.CRITICAL}
    assert {n: REPORT_TEXT[n] for n in critical} == {
        5: "service interrupted due to contingency", 16: "main and backup radar, if any, failed"}
    assert {REPORT_SEVERITY[n][0] for n in (2, 9, 10, 13, 15)} == {Severity.INFO}
    assert REPORT_SEVERITY[14][0] is Severity.ADVISORY


@pytest.mark.parametrize("name, carried", [
    ("system_operational", []),
    ("system_degraded_and_overloaded", ["NOGO = 1, 'degraded'", "OVL = 1, 'Overload'"]),
    ("system_not_currently_connected", ["NOGO = 2, 'not currently connected'"]),
    ("system_status_unknown_with_an_invalid_clock",
     ["NOGO = 3, 'unknown'", "TSV = 1, 'Invalid Time Source'"]),
])
def test_the_systems_own_status_is_carried_and_raises_nothing(name, carried):
    _entity, event = one(name)
    assert event.severity is Severity.INFO
    assert event.payload["severity_basis"]["carried_and_not_raised"] == carried


def test_an_invalid_time_source_is_named_beside_the_time_it_stamped():
    _entity, event = one("system_status_unknown_with_an_invalid_clock")
    assert "Invalid Time Source" in event.payload["observed_at_basis"]["time_source"]


@pytest.mark.parametrize("name, key", [
    ("report_not_defined", "I065/050 REPORT"),
    ("message_type_not_defined", "I065/000 Message Type")])
def test_a_value_the_edition_leaves_out_is_advisory_and_kept_raw(name, key):
    entity, event = one(name)
    assert event.severity is Severity.ADVISORY
    assert key in entity.attributes["unresolved_raw"]


# ============================================================================== the item table


def test_an_undefined_message_type_applies_no_column_and_falls_back_on_the_receipt_time():
    entity, event = one("message_type_not_defined")
    assert entity.attributes["item_table_disposition"] is None
    assert event.observed_at == event.received_at


def test_an_item_the_table_says_is_never_present_is_carried_and_named():
    entity, _event = one("item_the_table_says_is_never_present")
    assert entity.attributes["item_table_disposition"] == {
        "message_type": 1, "present_and_never_present_by_the_table": ["I065/020"]}
    assert entity.attributes["batch_number"]["raw"] == 7


def test_the_toggle_bit_claims_nothing():
    renumbering = one("track_renumbering_bit_set")[0].attributes["system_status"]
    assert renumbering["track_renumbering"]["raw"] == 1
    assert "One record cannot show a change" in renumbering["track_renumbering"]["basis"]


def test_a_time_before_midnight_belongs_to_the_previous_day():
    _entity, event = one("stamped_before_midnight")
    assert times.render(event.observed_at) == "2026-04-28T23:59:50.000Z"


def test_the_spare_bit_and_the_reserved_fields_are_carried():
    record = one("spare_bit_nonzero")[0].residual.data["record"]
    assert record["items"]["I065/040"]["spare_1"] == 1
    entity, _event = one("every_item_in_one_record")
    assert entity.attributes["reserved_expansion_field"]["contents"] == "80deadbeef"
    assert entity.attributes["special_purpose_field"]["contents"] == "0102"


# ================================================================================ the refusals

REFUSED = {
    "wrong_category": "speaks category 065 only",
    "length_disagrees_with_buffer": "LEN states 13 octets and the buffer holds 12",
    "no_record_in_the_block": "holds no record",
    "missing_data_source_identifier": "is missing I065/010",
    "missing_message_type": "is missing I065/000",
    "missing_service_identification": "makes I065/015 mandatory",
    "missing_time_of_message": "makes I065/030 mandatory",
    "system_status_without_a_status": "makes I065/040 mandatory",
    "end_of_batch_without_a_batch_number": "makes I065/020 mandatory",
    "service_report_without_a_report": "makes I065/050 mandatory",
    "item_runs_past_the_block": "I065/040 needs 1 octet(s) and the block has 0 left",
    "fspec_of_a_third_octet": "there is no FRN 15",
    "spare_frn_8": "the FSPEC sets FRN 8, which §5.3 Table 1 prints as spare",
    "time_of_day_of_a_whole_day": "I065/030 states 11059200 units",
    "reserved_field_of_length_zero": "RE: a length of 0",
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_each_refusal_names_what_was_wrong(name):
    with pytest.raises(Cat065ParseError) as caught:
        adapter().to_cdm((FIXTURES / "refusals" / f"{name}.cat065").read_bytes())
    assert REFUSED[name] in str(caught.value)


def test_the_refusal_directory_holds_exactly_the_named_refusals():
    assert {p.stem for p in (FIXTURES / "refusals").glob("*.cat065")} == set(REFUSED)


def test_a_track_block_reads_the_same_before_and_after_a_status_block():
    # The refusal `asterix_cat062.py` states: no reference point is learned from this category.
    track = sorted((FIXTURES.parent / "cat062").glob("*.cat062"))[0].read_bytes()
    instance = AsterixCat062Adapter(clock=CLOCK)
    before = [o.model_dump() for o in instance.to_cdm(track)]
    status = (FIXTURES / "every_item_in_one_record.cat065").read_bytes()
    adapter().to_cdm(status)
    with pytest.raises(ValueError, match="62"):
        instance.to_cdm(status)
    assert [o.model_dump() for o in instance.to_cdm(track)] == before


def test_an_edited_twin_is_refused():
    text = (FIXTURES / "system_operational.parsed.json").read_text()
    twin = json.loads(text)
    twin["records"][0]["items"]["I065/010"]["owner"] = "somebody"
    with pytest.raises(Cat065ParseError, match="does not agree with the octets"):
        adapter().to_cdm(twin)
    twin = json.loads(text)
    twin["records"][0]["items"]["I065/010"]["sic"] = 0x28
    with pytest.raises(Cat065ParseError, match="re-encoding I065/010"):
        adapter().to_cdm(twin)
    with pytest.raises(Cat065ParseError, match="not a reading"):
        adapter().to_cdm({"block": {}})


def test_egress_refuses_what_it_did_not_make():
    entity, event = one("system_operational")
    with pytest.raises(Cat065ParseError, match="no Entity among them"):
        adapter().from_cdm([event])
    foreign = entity.model_copy(update={
        "source": entity.source.model_copy(update={"adapter": "cat063"})})
    with pytest.raises(Cat065ParseError, match="did not come from this adapter"):
        adapter().from_cdm([foreign])
    bare = entity.model_copy(update={"residual": None})
    with pytest.raises(Cat065ParseError, match="no longer carries its record"):
        adapter().from_cdm([bare])
    placed = entity.model_copy(update={"position": Position(
        lat=57.5, lon=22.5, position_source=PositionSource.MANUAL)})
    with pytest.raises(Cat065ParseError, match="has no item for one"):
        adapter().from_cdm([placed])
