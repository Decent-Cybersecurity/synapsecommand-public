"""ASTERIX CAT020 — octets worked out by hand first, then the fixtures, the refusals and egress.

The hand-written octets matter because the fixtures and the codec share one reading of the document:
a scale wrong in both would round-trip and pass every golden. The octets below are computed in the
comments from EUROCONTROL-SPEC-0149-14 Edition 1.11 and not by the codec.
"""
import datetime as dt
import json
import pathlib
import types

import pytest

import synapse_cdm
from synapse_cdm import times
from synapse_cdm.adapters import cat020_codec
from synapse_cdm.adapters.asterix_cat020 import AsterixCat020Adapter, Cat020ParseError
from synapse_cdm.adapters.cat020_codec import CAT020, FORMS
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.models import Entity, Event

CLOCK = times.frozen_clock(dt.datetime(2026, 4, 29, 6, 15, 0, tzinfo=dt.timezone.utc))
FIXTURES = pathlib.Path(synapse_cdm.__file__).parent / "fixtures" / "cat020"
NAMES = sorted(p.stem for p in FIXTURES.glob("*.cat020"))


def _build_fixtures_module():
    """The generator, compiled from its source and never from cached bytecode."""
    path = FIXTURES / "spec" / "build_fixtures.py"
    module = types.ModuleType("cat020_build_fixtures")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def adapter(clock=CLOCK) -> AsterixCat020Adapter:
    return AsterixCat020Adapter(clock=clock)


def read(name: str) -> tuple[list[Entity], list[Event]]:
    objects = adapter().to_cdm((FIXTURES / f"{name}.cat020").read_bytes())
    return ([o for o in objects if isinstance(o, Entity)],
            [o for o in objects if isinstance(o, Event)])


def one(name: str) -> tuple[Entity, Event]:
    entities, events = read(name)
    assert len(entities) == len(events) == 1
    return entities[0], events[0]


# ================================================================= octets worked out by hand


def test_a_hand_written_block_puts_the_wgs84_position_on_the_entity():
    # CAT 0x14, LEN 3 + 1 + 2 + 1 + 3 + 8 = 18, FSPEC FRN 1,2,3,4 = 0xF0; SAC/SIC 25/25;
    # I020/020 MS = 0x40; 06:00:00 = 21600 * 128 = 2764800 = 0x2A3000;
    # 57.5 deg = 57.5 * 2^25 / 180 = 10718776.9 -> 0x00A38E39; 22.5 deg = 2^22 = 0x00400000.
    octets = bytes.fromhex("140012" "F0" "2525" "40" "2A3000" "00A38E39" "00400000")
    entity, event = adapter().to_cdm(octets)
    assert entity.position.lon == 22.5
    assert abs(entity.position.lat - 57.5) < 180 / 2 ** 25
    assert times.render(event.observed_at) == "2026-04-29T06:00:00.000Z"


def test_hand_written_heights_velocity_address_and_codes():
    # LEN 3 + 3 + 2 + 1 + 8 + 2 + 4 + 2 + 3 + 7 + 2 = 37 = 0x25.
    # FRN 1,2,4,8,9,10,12,13,15. Octet 1: FRN1 80, FRN2 40, FRN4 10, FX 01 = 0xD1. Octet 2: FRN8 80,
    # FRN9 40, FRN10 20, FRN12 08, FRN13 04, FX 01 = 0xED. Octet 3: FRN15 80.
    # Mode 3/A 2465 octal = 0x0535. Vx 30 m/s = 120 = 0x0078, Vy -40 m/s = -160 = 0xFF60.
    # FL -2.0 = -8 in fourteen bits = 0x3FF8. Height 1000 ft = 160 units of 6.25 = 0x00A0.
    # "EXRDR01 " in the ICAO six-bit alphabet: E 05, X 24, R 18, D 04, R 18, 0 48, 1 49, space 32
    #   = 000101 011000 010010 000100 010010 110000 110001 100000 = 0x158484 0x4B0C60.
    octets = bytes.fromhex("140025" "D1ED80" "2525" "40" "FFD6D6D7" "FF800000" "0535"
                           "0078FF60" "3FF8" "0029AB" "80" "1584844B0C60" "00A0")
    entity, _event = adapter().to_cdm(octets)
    assert entity.kinematics.speed_mps == 50.0
    assert entity.kinematics.course_deg is None
    assert entity.position.lon == -45.0
    assert entity.position.alt_m == pytest.approx(304.8)
    assert entity.attributes["flight_level"]["flight_level"] == -2.0
    assert entity.attributes["mode_3a_code"]["code"] == "2465"
    assert entity.attributes["target_identification"]["identification"] == "EXRDR01"
    assert [(s.system, s.external_id) for s in entity.source_ids] == [("ICAO24", "0029AB")]


@pytest.mark.parametrize("form, raw, value", [
    ("latitude", 1 << 24, 90.0), ("longitude", (1 << 32) - (1 << 25), -180.0),
    ("cartesian", 0xFFFFFF, -0.5), ("flight_level", 1, 0.25), ("geometric_height", 0xFFFF, -6.25),
    ("measured_height", 2, 12.5), ("tod", 128, 1.0), ("velocity", 0x8000, -8192.0),
    ("acceleration", 0x7F, 31.75), ("dop", 6, 1.5), ("sigma_position", 12, 3.0),
    ("sigma_height", 18, 9.0),
])
def test_every_scale_is_the_documents_own(form, raw, value):
    assert FORMS[form].from_raw(raw) == value
    assert FORMS[form].to_raw(value) == raw


def test_every_form_has_a_row_in_the_scale_test():
    marks = test_every_scale_is_the_documents_own.pytestmark
    assert {row[0] for mark in marks for row in mark.args[1]} == set(FORMS)


def test_the_uap_is_table_3():
    assert [item.ref for item in CAT020.items] == [
        "I020/010", "I020/020", "I020/140", "I020/041", "I020/042", "I020/161", "I020/170",
        "I020/070", "I020/202", "I020/090", "I020/100", "I020/220", "I020/245", "I020/110",
        "I020/105", "I020/210", "I020/300", "I020/310", "I020/500", "I020/400", "I020/250",
        "I020/230", "I020/260", "I020/030", "I020/055", "I020/050", "RE", "SP"]
    assert [item.frn for item in CAT020.items] == list(range(1, 29))


def test_the_pin_record_and_the_codec_state_one_uap():
    pin = json.loads((FIXTURES / "spec" / "cat020_pin.json").read_text())
    assert pin["the_uap"]["order_by_frn"] == [item.ref for item in CAT020.items]
    assert sorted(pin["what_the_document_defines"]["data_items"]) == sorted(
        item.ref for item in CAT020.items if item.ref.startswith("I020/"))
    assert pin["the_uap"]["fspec_octets_maximum"] == CAT020.max_fspec_octets


def test_the_documents_own_worked_example_of_contributing_devices():
    """§5.2.25: REP = 2 and the octets 20 41 name devices 1, 7 and 14, counted from the right."""
    entity, _event = one("contributing_devices_of_the_note")
    assert entity.attributes["contributing_devices"]["device_numbers"] == [1, 7, 14]


# ================================================================================ the fixtures


@pytest.mark.parametrize("name", NAMES)
def test_every_fixture_round_trips_byte_exactly(name):
    octets = (FIXTURES / f"{name}.cat020").read_bytes()
    assert adapter().from_cdm(adapter().to_cdm(octets)) == octets


@pytest.mark.parametrize("name", NAMES)
def test_the_octets_and_their_parsed_twin_make_the_same_objects(name):
    twin = json.loads((FIXTURES / f"{name}.parsed.json").read_text())
    from_octets = adapter().to_cdm((FIXTURES / f"{name}.cat020").read_bytes())
    assert [o.model_dump() for o in adapter().to_cdm(twin)] == [o.model_dump() for o in from_octets]


def test_the_generator_is_the_only_thing_that_writes_the_octets():
    built = _build_fixtures_module()
    built.check_layouts()
    for directory, payloads in ((FIXTURES, built.fixtures()),
                                (FIXTURES / "refusals", built.refusals()),
                                (FIXTURES / "malformed", built.malformed())):
        assert {p.stem: p.read_bytes() for p in directory.glob("*.cat020")} == payloads


def test_every_fixture_has_a_twin_and_two_goldens():
    assert NAMES
    for name in NAMES:
        assert (FIXTURES / f"{name}.parsed.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.cdm.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.parsed.cdm.json").is_file()


def test_affiliation_severity_and_confidence_are_never_raised():
    for name in NAMES:
        entities, events = read(name)
        for entity in entities:
            assert entity.affiliation is Affiliation.UNKNOWN
            assert entity.confidence is None and entity.valid_to is None
            assert entity.source.synthetic is True
        assert {event.severity for event in events} == {Severity.INFO}


# ================================================================================ the position


def test_a_cartesian_position_is_parked_and_never_projected():
    entity, _event = one("cartesian_position_only")
    assert entity.position is None
    parked = entity.attributes["cartesian_position"]
    assert (parked["x_metres"], parked["y_metres"]) == (-2500.5, 1800.0)
    assert "MLT System Reference Point" in parked["cartesian_basis"]
    assert entity.attributes["geometric_height"]["feet"] == 1500.0


@pytest.mark.parametrize("name, source", [
    ("airborne_mode_s_target", PositionSource.SENSOR),
    ("smoothed_ghost_track", PositionSource.ESTIMATED),
    ("coasted_track", PositionSource.ESTIMATED),
])
def test_the_position_source_follows_the_track_status(name, source):
    entity, _event = one(name)
    assert entity.position.position_source is source


def test_the_limits_of_the_range_are_inside_it():
    entity, _event = one("southern_and_western_limits")
    assert (entity.position.lat, entity.position.lon) == (-90.0, -180.0)
    assert entity.position.alt_m == pytest.approx(-162.5 * 0.3048)
    assert entity.attributes["velocity_basis"]["grid_bearing_deg"] == 270.0


def test_the_accuracy_item_stays_in_attributes():
    entity, _event = one("every_item_in_one_record")
    assert entity.position.accuracy_m is None
    figures = entity.attributes["position_accuracy"]
    assert figures["dop"] == {"x": 1.5, "y": 1.25, "xy_raw": 0xFFFE}
    assert figures["standard_deviation"]["correlation_raw"] == 0xFFFF
    assert figures["standard_deviation_of_geometric_height_metres"] == 9.0
    only, _event = one("standard_deviation_only")
    assert "dop" not in only.attributes["position_accuracy"]


# ================================================================================ the identity


def test_one_airframe_is_one_entity_across_the_surveillance_adapters():
    from synapse_cdm import ids
    entity, event = one("airborne_mode_s_target")
    assert entity.entity_id == ids.derive("ICAO24", "0029AB", kind="entity")
    assert event.related_entities == [entity.entity_id]


@pytest.mark.parametrize("name, system", [
    ("surface_vehicle_in_trouble", "ADSB_NONICAO"), ("non_ads_b_message_address", "ADSB_NONICAO"),
    ("address_kind_not_available", "ICAO24"), ("no_target_address", "CAT020_REPORT"),
])
def test_the_address_is_filed_by_what_the_record_says_it_is(name, system):
    entity, _event = one(name)
    assert [s.system for s in entity.source_ids] == [system]


def test_the_track_number_never_names_a_target():
    entity, _event = one("no_target_address")
    assert entity.attributes["track_number"]["track_number"] == 199
    assert "199" not in entity.source_ids[0].external_id.split("|")


def test_a_duplicated_address_carries_the_sources_warning():
    entity, _event = one("warning_series_with_an_undefined_code")
    assert "Duplicated or Illegal" in entity.attributes["identity_basis"]["caveat"]
    assert entity.attributes["unresolved_raw"]["I020/030"]["raw"] == [4]


# =================================================================== the event, time and severity


@pytest.mark.parametrize("name, event_type", [
    ("airborne_mode_s_target", EventType.DETECTION), ("coasted_track", EventType.TRACK_UPDATE),
    ("last_report_of_a_track", EventType.STATUS_CHANGE),
])
def test_the_event_type_is_the_track_status(name, event_type):
    _entity, event = one(name)
    assert event.event_type is event_type


@pytest.mark.parametrize("name, named", [
    ("alert_and_ident_are_not_severity", ["I020/230 STAT = 4", "I020/020 SPI"]),
    ("registers_and_resolution_advisory", ["I020/260"]),
    ("surface_vehicle_in_trouble", ["I020/310 TRB"]),
])
def test_every_statement_that_could_raise_severity_is_named(name, named):
    _entity, event = one(name)
    declined = event.payload["severity_basis"]["declined"]
    assert len(declined) == len(named)
    assert all(text.startswith(start) for text, start in zip(declined, named))


def test_an_absent_time_uses_the_injected_clock_and_says_so():
    entity, event = one("no_time_of_day")
    assert event.observed_at == event.received_at == CLOCK()
    assert event.payload["observed_at_basis"]["item"] is None
    assert any(field.startswith("I020/140") for field in entity.attributes["unavailable_fields"])


def test_a_time_before_midnight_belongs_to_the_previous_day():
    _entity, event = one("stamped_before_midnight")
    assert times.render(event.observed_at) == "2026-04-28T23:59:50.000Z"
    assert "ROLLOVER" in event.payload["observed_at_basis"]["date_from"]


def test_a_clock_just_before_midnight_puts_an_early_time_on_the_next_day():
    clock = times.frozen_clock(dt.datetime(2026, 4, 29, 23, 0, 0, tzinfo=dt.timezone.utc))
    octets = (FIXTURES / "airborne_mode_s_target.cat020").read_bytes()
    event = adapter(clock).to_cdm(octets)[1]
    assert times.render(event.observed_at) == "2026-04-30T06:00:00.000Z"


def test_two_records_make_the_entities_first_and_keep_their_own_index():
    entities, events = read("two_targets_one_block")
    assert [e.source.record_index for e in entities + events] == [0, 1, 0, 1]
    assert entities[0].entity_id != entities[1].entity_id
    assert [e.related_entities[0] for e in events] == [e.entity_id for e in entities]


# ===================================================================== values with no reading


def test_values_outside_the_tables_are_kept_raw_and_named():
    entity, _event = one("values_the_tables_leave_undefined")
    unresolved = entity.attributes["unresolved_raw"]
    assert {key: entry["raw"] for key, entry in unresolved.items()
            if key != "I020/245 characters"} == {
        "I020/170 CDM": 3, "I020/230 COM": 7, "I020/230 STAT": 6, "I020/230 CASEVN": 3,
        "I020/245 STI": 3, "I020/300 VFI": 99, "I020/310 MSG": 0}
    assert entity.attributes["target_identification"]["identification"] == "EX#01"


def test_an_undecodable_mode_c_reply_never_becomes_an_altitude():
    entity, _event = one("undecodable_mode_c")
    assert entity.attributes["unresolved_raw"]["I020/100 Mode-C reply"]["gray_raw"] == 0x801
    assert entity.position.alt_m is None and "flight_level" not in entity.attributes


def test_no_technology_bit_leaves_the_type_unknown():
    entity, _event = one("no_technology_bit")
    assert entity.entity_type is EntityType.UNKNOWN
    assert one("airborne_mode_s_target")[0].entity_type is EntityType.PLATFORM


@pytest.mark.parametrize("name", ["mode_s_multilateration_without_item_230",
                                  "flight_status_not_extracted"])
def test_a_missing_flight_status_is_listed_as_unavailable(name):
    entity, _event = one(name)
    assert any(f.startswith("I020/230") for f in entity.attributes["unavailable_fields"])


def test_spare_bits_are_kept_in_the_residual():
    entity, _event = one("spare_bits_nonzero")
    items = entity.residual.data["record"]["items"]
    assert items["I020/161"]["spare_bits_16_13"] == 0b1010
    assert items["I020/020"]["second_extension"]["spare_bits_6_2"] == 0b10101
    assert items["I020/100"]["spare_bits_30_29"] == 0b11


def test_the_reserved_fields_are_carried_and_not_read():
    entity, _event = one("reserved_and_special_fields_carried")
    assert entity.attributes["reserved_expansion_field"]["contents"] == "80deadbeef"
    assert entity.attributes["special_purpose_field"]["contents"] == ""


# ================================================================================ the refusals

REFUSED = {
    "wrong_category": "speaks category 020 only",
    "length_disagrees_with_buffer": "LEN states 53 octets and the buffer holds 52",
    "no_record_in_the_block": "holds no record",
    "missing_data_source_identifier": "is missing I020/010",
    "missing_target_report_descriptor": "is missing I020/020",
    "item_runs_past_the_block": "I020/230 needs 2 octet(s) and the block has 1 left",
    "fspec_of_a_fifth_octet": "there is no FRN 29",
    "descriptor_with_a_third_extension": "I020/020: octet 3 sets its FX bit",
    "latitude_beyond_the_pole": "I020/041 states a latitude",
    "longitude_of_exactly_180": "I020/041 states a longitude of 180.0",
    "time_of_day_of_a_whole_day": "I020/140 states 11059200 units",
    "contributing_devices_repeated_zero_times": "I020/400: REP is 0",
    "accuracy_with_a_spare_subfield": "I020/500: the primary subfield 0x10",
    "accuracy_with_no_subfield": "I020/500: the primary subfield sets no presence bit",
    "reserved_field_of_length_zero": "RE: a length of 0",
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_each_refusal_names_what_was_wrong(name):
    with pytest.raises(Cat020ParseError) as caught:
        adapter().to_cdm((FIXTURES / "refusals" / f"{name}.cat020").read_bytes())
    assert REFUSED[name] in str(caught.value)


def test_the_refusal_directory_holds_exactly_the_named_refusals():
    assert {p.stem for p in (FIXTURES / "refusals").glob("*.cat020")} == set(REFUSED)


def test_an_edited_twin_is_refused():
    twin = json.loads((FIXTURES / "airborne_mode_s_target.parsed.json").read_text())
    twin["records"][0]["items"]["I020/220"]["address"] = "FFFFFF"
    with pytest.raises(Cat020ParseError, match="does not agree with the octets"):
        adapter().to_cdm(twin)
    twin = json.loads((FIXTURES / "airborne_mode_s_target.parsed.json").read_text())
    twin["records"][0]["items"]["I020/220"]["address_raw"] = 0xFFFFFF
    with pytest.raises(Cat020ParseError, match="re-encoding I020/220"):
        adapter().to_cdm(twin)
    with pytest.raises(Cat020ParseError, match="not a reading"):
        adapter().to_cdm({"block": {}})


def test_egress_refuses_what_it_did_not_make():
    entity, event = one("airborne_mode_s_target")
    with pytest.raises(Cat020ParseError, match="no Entity among them"):
        adapter().from_cdm([event])
    foreign = entity.model_copy(update={
        "source": entity.source.model_copy(update={"adapter": "cat048"})})
    with pytest.raises(Cat020ParseError, match="did not come from this adapter"):
        adapter().from_cdm([foreign])
    bare = entity.model_copy(update={"residual": None})
    with pytest.raises(Cat020ParseError, match="no longer carries its record"):
        adapter().from_cdm([bare])


def test_egress_refuses_a_position_changed_after_it_was_read():
    entity, _event = one("airborne_mode_s_target")
    moved = entity.model_copy(update={
        "position": entity.position.model_copy(update={"lat": 58.0})})
    with pytest.raises(Cat020ParseError, match="was changed after it was read"):
        adapter().from_cdm([moved])


def test_the_vocabularies_leave_the_documents_gaps_open():
    assert set(cat020_codec.WARNING_ERROR_TEXT) == {0, 1, 3, 10, 11, 12, 15, 16, 17, 18}
    assert 6 not in cat020_codec.STAT_TEXT and 3 not in cat020_codec.STI_TEXT
    assert set(cat020_codec.VEHICLE_FLEET_TEXT) == set(range(17))
    assert set(cat020_codec.VEHICLE_MESSAGE_TEXT) == set(range(1, 6))
