"""ASTERIX CAT019 — octets worked out by hand first, then the fixtures, the refusals and egress.

The hand-written octets matter because the fixtures and the codec share one reading of the document:
a bit read wrong in both would round-trip and pass every golden. The octets below are computed in the
comments from SUR.ET1.ST05.2000-STD-18-02 Edition 1.3 and not by the codec.
"""
import datetime as dt
import json
import pathlib
import types

import pytest

import synapse_cdm
from synapse_cdm import ids, times
from synapse_cdm.adapters import asterix_cat023, asterix_cat034
from synapse_cdm.adapters.asterix_cat019 import (STATION_SYSTEM, AsterixCat019Adapter,
                                                 Cat019ParseError)
from synapse_cdm.adapters.asterix_cat020 import AsterixCat020Adapter, Cat020ParseError
from synapse_cdm.adapters.cat019_codec import CAT019, FORMS, TABLE_2, undulation
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.models import Entity, Event

CLOCK = times.frozen_clock(dt.datetime(2026, 4, 29, 6, 15, 0, tzinfo=dt.timezone.utc))
FIXTURES = pathlib.Path(synapse_cdm.__file__).parent / "fixtures" / "cat019"
NAMES = sorted(p.stem for p in FIXTURES.glob("*.cat019"))


def _build_fixtures_module():
    """The generator, compiled from its source and never from cached bytecode."""
    path = FIXTURES / "spec" / "build_fixtures.py"
    module = types.ModuleType("cat019_build_fixtures")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def adapter(clock=CLOCK) -> AsterixCat019Adapter:
    return AsterixCat019Adapter(clock=clock)


def read(name: str) -> tuple[list[Entity], list[Event]]:
    objects = adapter().to_cdm((FIXTURES / f"{name}.cat019").read_bytes())
    return ([o for o in objects if isinstance(o, Entity)],
            [o for o in objects if isinstance(o, Event)])


def one(name: str) -> tuple[Entity, Event]:
    entities, events = read(name)
    assert len(entities) == len(events) == 1
    return entities[0], events[0]


# ================================================================= octets worked out by hand


def test_a_hand_written_status_puts_the_reference_point_on_the_system():
    # CAT 0x13, LEN 3 + 2 + 2 + 1 + 3 + 1 + 8 + 2 + 1 = 23. FSPEC FRN 1,2,3,4 + FX = 0xF1, then
    # FRN 8,9,10 = 0xE0. SAC/SIC 25/25, type 002, 06:00:00 = 21600 * 128 = 0x2A3000.
    # I019/550: NOGO 01 'Degraded', TSV 1 'invalid' = 0101 0000 = 0x50.
    # 57.5 deg = 57.5 * 2^30 / 180 = 343000860.4 -> 0x1471C71C; 22.5 deg = 2^27 = 0x08000000.
    # 12.25 m = 49 * 0.25 = 0x0031; undulation 20 m = 0x14.
    octets = bytes.fromhex("130017" "F1E0" "2525" "02" "2A3000" "50" "1471C71C" "08000000"
                           "0031" "14")
    entity, event = adapter().to_cdm(octets)
    assert entity.position.lon == 22.5
    assert abs(entity.position.lat - 57.5) < 180 / 2 ** 30
    assert entity.position.alt_m == 32.25
    assert entity.position.position_source is PositionSource.MANUAL
    status = entity.attributes["system_status"]
    assert status["operational_release_status"] == {"raw": 1, "text": "Degraded"}
    assert (status["overload"], status["time_source_valid"], status["test_target_operative"]) == (
        False, False, True)
    assert times.render(event.observed_at) == "2026-04-29T06:00:00.000Z"
    assert "invalid" in event.payload["observed_at_basis"]["time_source"]


def test_hand_written_parts_are_read_by_the_documents_bits():
    # LEN 3 + 1 + 2 + 1 + 3 + 1 + 1 + 3 + 2 = 17. FSPEC FRN 1..7 = 0xFE.
    # I019/551: TP1 Exec Good 11, TP2 Standby Good 01, TP3 Exec Faulted 10, TP4 00 = 0xD8.
    # I019/552: REP 1, RS 7, receiver 1090 (bit 7), transmitter 1030 (bit 6), Good (bit 4) = 0x68.
    # I019/553: 1 Good 11, 2 Warning 01, FX 1 = 1100 0101 = 0xC5; 3 Faulted 10, 4 00 = 0x80.
    octets = bytes.fromhex("130011" "FE" "2525" "02" "2A3000" "00" "D8" "010768" "C580")
    attributes = adapter().to_cdm(octets)[0].attributes
    assert [(p["used"], p["role"], p["status"]) for p in attributes["tracking_processors"]] == [
        (True, "Exec", "Good"), (True, "Standby", "Good"), (True, "Exec", "Faulted"),
        (False, None, None)]
    assert attributes["remote_sensors"] == [{
        "rs_identification": 7, "receiver_1090_mhz": True, "transmitter_1030_mhz": True,
        "transmitter_1090_mhz": False, "status": "Good", "operational": "Offline"}]
    assert [t["text"] for t in attributes["reference_transponders"]] == [
        "Good", "Warning", "Faulted", None]
    assert attributes["unresolved_raw"]["I019/553 status 00"]["transponders"] == [4]


@pytest.mark.parametrize("form, raw, value", [
    ("latitude", 1 << 29, 90.0), ("longitude", 3 << 30, -180.0), ("height", 0xFFFF, -0.25),
    ("tod", 128, 1.0),
])
def test_every_scale_is_the_documents_own(form, raw, value):
    assert FORMS[form].from_raw(raw) == value
    assert FORMS[form].to_raw(value) == raw


def test_every_form_has_a_row_in_the_scale_test():
    marks = test_every_scale_is_the_documents_own.pytestmark
    assert {row[0] for mark in marks for row in mark.args[1]} == set(FORMS)


def test_the_uap_is_table_3():
    assert [(item.frn, item.ref) for item in CAT019.items] == [
        (1, "I019/010"), (2, "I019/000"), (3, "I019/140"), (4, "I019/550"), (5, "I019/551"),
        (6, "I019/552"), (7, "I019/553"), (8, "I019/600"), (9, "I019/610"), (10, "I019/620"),
        (13, "RE"), (14, "SP")]
    assert CAT019.spare_frns == (11, 12)


def test_the_pin_record_and_the_codec_state_one_uap_and_one_table_2():
    pin = json.loads((FIXTURES / "spec" / "cat019_pin.json").read_text())
    by_frn = {item.frn: item.ref for item in CAT019.items} | {n: "spare" for n in (11, 12)}
    assert pin["the_uap"]["order_by_frn"] == [by_frn[n] for n in range(1, 15)]
    assert sorted(pin["what_the_document_defines"]["data_items"]) == sorted(
        item.ref for item in CAT019.items if item.ref.startswith("I019/"))
    assert pin["the_uap"]["fspec_octets_maximum"] == CAT019.max_fspec_octets
    assert pin["table_2"] == {f"{key:03d}": column for key, column in TABLE_2.items()}


# ================================================================================ the fixtures


@pytest.mark.parametrize("name", NAMES)
def test_every_fixture_round_trips_byte_exactly(name):
    octets = (FIXTURES / f"{name}.cat019").read_bytes()
    assert adapter().from_cdm(adapter().to_cdm(octets)) == octets


@pytest.mark.parametrize("name", NAMES)
def test_the_octets_and_their_parsed_twin_make_the_same_objects(name):
    twin = json.loads((FIXTURES / f"{name}.parsed.json").read_text())
    from_octets = adapter().to_cdm((FIXTURES / f"{name}.cat019").read_bytes())
    assert [o.model_dump() for o in adapter().to_cdm(twin)] == [o.model_dump() for o in from_octets]


def test_the_generator_is_the_only_thing_that_writes_the_octets():
    built = _build_fixtures_module()
    built.check_layouts()
    for directory, payloads in ((FIXTURES, built.fixtures()),
                                (FIXTURES / "refusals", built.refusals()),
                                (FIXTURES / "malformed", built.malformed())):
        assert {p.stem: p.read_bytes() for p in directory.glob("*.cat019")} == payloads


def test_every_fixture_has_a_twin_and_two_goldens():
    assert NAMES
    for name in NAMES:
        assert (FIXTURES / f"{name}.parsed.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.cdm.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.parsed.cdm.json").is_file()


def test_every_record_is_a_sensor_and_a_status_change():
    for name in NAMES:
        entities, events = read(name)
        for entity, event in zip(entities, events, strict=True):
            assert entity.entity_type is EntityType.SENSOR
            assert entity.affiliation is Affiliation.UNKNOWN
            assert entity.kinematics is None and entity.confidence is None
            assert entity.valid_to is None and entity.source.synthetic is True
            assert event.event_type is EventType.STATUS_CHANGE and event.geometry is None
            assert event.related_entities == [entity.entity_id]


# ================================================================================ the identity


def test_a_sac_sic_pair_is_one_station_through_every_category():
    assert STATION_SYSTEM == asterix_cat034.STATION_SYSTEM == asterix_cat023.STATION_SYSTEM
    entity, _event = one("periodic_status")
    assert entity.entity_id == ids.derive(asterix_cat034.STATION_SYSTEM, "2525", kind="entity")


def test_two_messages_of_one_system_at_one_instant_are_two_events():
    entities, events = read("two_messages_at_one_instant")
    assert len({e.entity_id for e in entities}) == 1
    assert len({e.event_id for e in events}) == 2
    # The same two messages in blocks of their own, where both are record 0.
    first = adapter().to_cdm((FIXTURES / "start_of_update_cycle.cat019").read_bytes())[1]
    second = adapter().to_cdm((FIXTURES / "event_triggered_degraded.cat019").read_bytes())[1]
    assert first.observed_at == second.observed_at and first.event_id != second.event_id


def test_two_records_make_the_entities_first_and_keep_their_own_index():
    entities, events = read("two_systems_one_block")
    assert [e.source.record_index for e in entities + events] == [0, 1, 0, 1]
    assert entities[0].entity_id != entities[1].entity_id


# ================================================================================ the position


@pytest.mark.parametrize("name, alt_m", [
    ("periodic_status", 32.25), ("southern_and_western_limits", -8065.0),
    ("reference_point_without_height", None), ("height_without_undulation", None),
    ("undulation_with_bit_8_set", None),
])
def test_the_altitude_needs_the_height_and_a_readable_undulation(name, alt_m):
    entity, _event = one(name)
    assert entity.position is not None and entity.position.alt_m == alt_m


def test_an_undulation_with_bit_8_set_is_carried_and_not_read():
    assert [undulation(raw) for raw in (0, 127, 128, 255)] == [0, 127, None, None]
    entity, _event = one("undulation_with_bit_8_set")
    assert entity.attributes["unresolved_raw"]["I019/620 WGS-84 Undulation"]["raw"] == 0xE0
    assert entity.attributes["position_basis"]["height_above_mean_sea_level_m"] == 12.25


def test_a_height_without_a_reference_point_has_no_position():
    entity, _event = one("height_and_no_reference_point")
    assert entity.position is None
    assert entity.attributes["position_basis"]["height_above_mean_sea_level_m"] == 12.25


def test_a_reference_point_is_never_held_for_the_next_record():
    first, second = read("two_systems_one_block")[0]
    assert first.position is not None and second.position is None
    instance = adapter()
    instance.to_cdm((FIXTURES / "periodic_status.cat019").read_bytes())
    later = instance.to_cdm((FIXTURES / "start_of_update_cycle.cat019").read_bytes())[0]
    assert later.position is None


# ================================================================== message types and Table 2


def test_an_undefined_message_type_is_advisory_and_every_other_is_info():
    for name in NAMES:
        severities = {event.severity for event in read(name)[1]}
        assert severities == {Severity.ADVISORY if name == "undefined_message_type"
                              else Severity.INFO}, name
    entity, event = one("undefined_message_type")
    assert event.payload["message_type"] == 9 and event.payload["message_type_text"] is None
    assert entity.attributes["unresolved_raw"]["I019/000 Message Type"]["raw"] == 9
    assert entity.attributes["table_2_disposition"] is None


def test_every_status_bit_is_named_and_raises_nothing():
    _entity, event = one("nogo_and_every_status_bit")
    assert event.severity is Severity.INFO
    assert [text.split(" =")[0] for text in
            event.payload["severity_basis"]["carried_and_not_raised"]] == [
        "NOGO", "OVL", "TSV", "TTF"]


def test_an_item_table_2_says_is_never_present_is_carried_and_named():
    entity, _event = one("reference_point_in_an_event_message")
    assert entity.position is not None
    assert entity.attributes["table_2_disposition"]["present_and_never_present_by_the_table"] == [
        "I019/600", "I019/610", "I019/620"]
    assert one("periodic_status")[0].attributes["table_2_disposition"][
        "present_and_never_present_by_the_table"] == []


def test_an_undefined_release_status_is_kept_raw_and_named():
    entity, _event = one("release_status_undefined")
    assert entity.attributes["system_status"]["operational_release_status"] == {
        "raw": 3, "text": None}
    assert entity.attributes["unresolved_raw"]["I019/550 NOGO"]["raw"] == 3


def test_an_absent_time_uses_the_injected_clock_and_says_so():
    entity, event = one("no_time_of_day")
    assert event.observed_at == event.received_at == CLOCK()
    assert event.payload["observed_at_basis"]["item"] is None
    assert any(field.startswith("I019/140") for field in entity.attributes["unavailable_fields"])


def test_a_time_before_midnight_belongs_to_the_previous_day():
    _entity, event = one("stamped_before_midnight")
    assert times.render(event.observed_at) == "2026-04-28T23:59:50.000Z"
    assert "ROLLOVER" in event.payload["observed_at_basis"]["date_from"]


def test_spare_bits_are_kept_in_the_residual():
    items = one("spare_bits_nonzero")[0].residual.data["record"]["items"]
    assert items["I019/550"]["spare_3_1"] == 0b111
    assert [items["I019/552"]["sensors"][0][k] for k in ("spare_8", "spare_2", "spare_1")] == [
        1, 1, 1]
    assert items["I019/553"]["octets"][0] == {
        "first": 3, "spare_6_5": 0b11, "second": 3, "spare_2": 1}


def test_the_reserved_fields_are_carried_and_not_read():
    entity, _event = one("reserved_and_special_fields_carried")
    assert entity.attributes["reserved_expansion_field"]["contents"] == "80deadbeef"
    assert entity.attributes["special_purpose_field"]["contents"] == ""


# ================================================================================ the refusals

REFUSED = {
    "wrong_category": "speaks category 019 only",
    "length_disagrees_with_buffer": "LEN states 33 octets and the buffer holds 32",
    "no_record_in_the_block": "holds no record",
    "missing_data_source_identifier": "is missing I019/010",
    "missing_message_type": "is missing I019/000",
    "periodic_status_without_a_status": "002 (Periodic Status Message) and Table 2 of §5.2.1 makes "
                                        "I019/550 mandatory",
    "event_status_without_a_status": "003 (Event-triggered Status Message) and Table 2 of §5.2.1 "
                                     "makes I019/550 mandatory",
    "item_runs_past_the_block": "I019/620 needs 1 octet(s) and the block has 0 left",
    "fspec_of_a_third_octet": "there is no FRN 15",
    "spare_frn_11": "the FSPEC sets FRN 11, which §5.3.1 Table 3 prints as spare",
    "spare_frn_12": "the FSPEC sets FRN 12, which §5.3.1 Table 3 prints as spare",
    "latitude_beyond_the_pole": "I019/600 states a latitude",
    "longitude_of_exactly_180": "I019/600 states a longitude of 180.0",
    "time_of_day_of_a_whole_day": "I019/140 states 11059200 units",
    "remote_sensors_repeated_zero_times": "I019/552: REP is 0",
    "transponder_chain_past_the_block": "I019/553: the FX chain runs past the end",
    "reserved_field_of_length_zero": "RE: a length of 0",
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_each_refusal_names_what_was_wrong(name):
    with pytest.raises(Cat019ParseError) as caught:
        adapter().to_cdm((FIXTURES / "refusals" / f"{name}.cat019").read_bytes())
    assert REFUSED[name] in str(caught.value)


def test_the_refusal_directory_holds_exactly_the_named_refusals():
    assert {p.stem for p in (FIXTURES / "refusals").glob("*.cat019")} == set(REFUSED)


def test_neither_category_reads_the_others_block():
    status = (FIXTURES / "periodic_status.cat019").read_bytes()
    with pytest.raises(Cat020ParseError, match="speaks category 020 only"):
        AsterixCat020Adapter(clock=CLOCK).to_cdm(status)
    target = (FIXTURES.parent / "cat020" / "airborne_mode_s_target.cat020").read_bytes()
    with pytest.raises(Cat019ParseError, match="speaks category 019 only"):
        adapter().to_cdm(target)


def test_an_edited_twin_is_refused():
    text = (FIXTURES / "periodic_status.parsed.json").read_text()
    twin = json.loads(text)
    twin["records"][0]["items"]["I019/010"]["owner"] = "somebody"
    with pytest.raises(Cat019ParseError, match="does not agree with the octets"):
        adapter().to_cdm(twin)
    twin = json.loads(text)
    twin["records"][0]["items"]["I019/010"]["sic"] = 0x26
    with pytest.raises(Cat019ParseError, match="re-encoding I019/010"):
        adapter().to_cdm(twin)
    with pytest.raises(Cat019ParseError, match="not a reading"):
        adapter().to_cdm({"block": {}})


def test_egress_refuses_what_it_did_not_make():
    entity, event = one("periodic_status")
    with pytest.raises(Cat019ParseError, match="no Entity among them"):
        adapter().from_cdm([event])
    foreign = entity.model_copy(update={
        "source": entity.source.model_copy(update={"adapter": "cat034"})})
    with pytest.raises(Cat019ParseError, match="did not come from this adapter"):
        adapter().from_cdm([foreign])
    bare = entity.model_copy(update={"residual": None})
    with pytest.raises(Cat019ParseError, match="no longer carries its record"):
        adapter().from_cdm([bare])


def test_egress_refuses_a_position_changed_after_it_was_read():
    entity, _event = one("periodic_status")
    moved = entity.model_copy(update={
        "position": entity.position.model_copy(update={"lat": 58.0})})
    with pytest.raises(Cat019ParseError, match="states a position that its own record does not"):
        adapter().from_cdm([moved])
