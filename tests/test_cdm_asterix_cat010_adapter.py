"""The ASTERIX category 010 adapter, against octets and figures taken by hand from the document.

The document is EUROCONTROL SUR.ET1.ST05.2000-STD-07-01 Edition 1.1; every § below is its own. The
generator is a source of fixtures here and never of expected values: where a number is asserted it
was computed from the document's stated LSB.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import types

import pytest

import synapse_cdm
from synapse_cdm import times
from synapse_cdm.adapters import asterix_cat010 as cat010
from synapse_cdm.adapters import cat010_codec as codec
from synapse_cdm.adapters.asterix_cat010 import AsterixCat010Adapter, Cat010ParseError
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.models import Entity

FIXTURES = pathlib.Path(synapse_cdm.__file__).resolve().parent / "fixtures" / "cat010"
PIN = json.loads((FIXTURES / "spec" / "cat010_pin.json").read_text())

#: CAT 0A, LEN 10, FSPEC D0 (FRN 1, 2, 4), SAC 00 SIC 01, type 002, 06:00:00 at 1/128 s.
START_OF_UPDATE = bytes.fromhex("0a000ad0" "0001" "02" "2a3000")
#: FSPEC F8 (FRN 1 to 5); I010/020 = 21 04: Mode S multilateration, first extent, TOT = 10 (ground
#: vehicle); I010/041 = 2^29 and 2^28 units of 180/2^31 degrees, which are 45 and 22.5 degrees.
GROUND_VEHICLE = bytes.fromhex("0a0014f8" "0001" "01" "2104" "2a3000" "20000000" "10000000")

#: On the equator at the prime meridian, where a short geodesic is hand arithmetic: 1000 m north is
#: 1000 / (a(1-e^2)) radians of latitude and 1000 m east is 1000 / a radians of longitude.
SITE = (0.0, 0.0, 0.0)
NORTH_1000_M = math.degrees(1000 / 6335439.327)
EAST_1000_M = math.degrees(1000 / 6378137.0)


def _build_fixtures_module():
    """The generator compiled from its source, never from a cached `.pyc` (see
    `tests/test_cdm_generator_loading.py`)."""
    path = FIXTURES / "spec" / "build_fixtures.py"
    module = types.ModuleType("cat010_build_fixtures")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


GENERATOR = _build_fixtures_module()


def _adapter(clock=None, **kwargs):
    return AsterixCat010Adapter(clock=clock or times.frozen_clock(), **kwargs)


def _blocks():
    return sorted(FIXTURES.glob("*.cat010"))


def _fixture(name: str, **kwargs):
    return _adapter(**kwargs).to_cdm((FIXTURES / f"{name}.cat010").read_bytes())


def _target(items: dict, **kwargs):
    """The Entity and Event of one target report carrying `items`."""
    record = GENERATOR.record(1, {"I010/020": GENERATOR.report({"typ": 3}), **items})
    return _adapter(**kwargs).to_cdm(GENERATOR.block(record))


# ============================================================================== by hand


def test_a_service_message_is_the_sensor_and_its_status():
    entity, event = _adapter().to_cdm(START_OF_UPDATE)
    assert entity.entity_type is EntityType.SENSOR
    assert event.event_type is EventType.STATUS_CHANGE
    assert times.render(event.observed_at) == "2026-04-29T06:00:00.000Z"


def test_a_stated_ground_vehicle_is_a_platform_at_its_stated_position():
    entity, event = _adapter().to_cdm(GROUND_VEHICLE)
    assert entity.entity_type is EntityType.PLATFORM
    assert (entity.position.lat, entity.position.lon) == (45.0, 22.5)
    assert event.event_type is EventType.DETECTION
    assert _adapter().from_cdm([entity, event]) == GROUND_VEHICLE


# ============================================================================ the codec


@pytest.mark.parametrize("form,raw,value", [
    ("tod", 2764800, 21600.0),              # §5.2.11, 1/128 s
    ("rho", 1200, 1200.0),                  # §5.2.4, 1 m
    ("theta", 0x4000, 90.0),                # §5.2.4, 360/2^16 degrees
    ("latitude", 0xE0000000, -45.0),        # §5.2.5, 180/2^31 degrees, two's complement
    ("longitude", 0x80000000, -180.0),
    ("cartesian", 0xFFFF, -1.0),            # §5.2.6, 1 m
    ("flight_level", 0x3FFF, -0.25),        # §5.2.8, 1/4 FL over fourteen bits
    ("height", 0xFFFC, -25.0),              # §5.2.9, 6.25 ft
    ("ground_speed", 1 << 14, 1.0),         # §5.2.14, 2^-14 NM/s
    ("track_angle", 0xC000, 270.0),         # §5.2.14
    ("velocity", 0xFFF4, -3.0),             # §5.2.15, 0.25 m/s
    ("acceleration", 0xFE, -0.5),           # §5.2.16, 0.25 m/s2
    ("size", 38, 38.0),                     # §5.2.20, 1 m
    ("orientation", 32, 90.0),              # §5.2.20, 360/128 degrees
    ("presence_rho", 0xF4, -12.0),          # §5.2.21, 1 m
    ("presence_theta", 0x03, 0.45),         # §5.2.21, 0.15 degrees
    ("sigma", 14, 3.5),                     # §5.2.24, 0.25 m
    ("covariance", 0xFFF6, -2.5),           # §5.2.24, 0.25 m2
])
def test_every_scaled_form_reads_and_writes_the_documents_lsb(form, raw, value):
    assert codec.from_raw(form, raw) == pytest.approx(value, abs=1e-12)
    assert codec.to_raw(form, value) == raw


def test_every_form_has_a_row_above():
    rows = test_every_scaled_form_reads_and_writes_the_documents_lsb.pytestmark[0].args[1]
    assert {row[0] for row in rows} == set(codec.FORMS)


@pytest.mark.parametrize("form", sorted(codec.FORMS))
def test_a_value_outside_a_forms_range_is_refused_and_never_clamped(form):
    _bits, _signed, lsb, low, high, _unit, locus = codec.FORMS[form]
    for value in (low - lsb, high + lsb):
        with pytest.raises(codec.CodecError, match="would fabricate one") as refused:
            codec.snap(form, value)
        assert locus in str(refused.value)
    assert (codec.snap(form, low), codec.snap(form, high)) == pytest.approx((low, high))


def test_every_layout_sums_to_the_octets_the_document_states():
    GENERATOR.check_layouts()


def test_a_field_wider_than_its_bits_is_refused_and_never_masked():
    with pytest.raises(codec.CodecError, match="12 bit"):
        codec.encode_item("I010/161", {"spare": 0, "track_number": 4096})


def test_the_uap_and_the_message_types_are_the_ones_the_pin_records():
    recorded = {int(frn): item for frn, item in PIN["the_uap"]["by_frn"].items()}
    assert recorded.pop(codec.SPARE_FRN) == "Spare"
    assert cat010.UAP_BY_FRN == recorded
    defined = PIN["what_the_document_defines"]
    assert list(cat010.DATA_ITEMS) == defined["data_items"]
    assert len(cat010.DATA_ITEMS) == defined["count"] == 25
    assert {int(key): text for key, text in defined["message_types"].items()} == \
        cat010.MESSAGE_TYPE_TEXT
    for key, items in defined["mandatory_by_message_type"].items():
        column = cat010.TABLE_2[int(key)]
        assert sorted(item for item, rule in column.items() if rule == "M") == items


def test_table_2_column_by_column():
    """§5.2.1: twenty of a target report's items are optional and I010/550 is never in one; a service
    message has none of the target items, and only 002 may leave the status out."""
    assert sorted(i for i, rule in cat010.TABLE_2[1].items() if rule == "X") == ["I010/550"]
    assert sum(rule == "O" for rule in cat010.TABLE_2[1].values()) == 20
    assert {number: cat010.TABLE_2[number]["I010/550"] for number in (2, 3, 4)} == {
        2: "O", 3: "M", 4: "M"}
    for number in (2, 3, 4):
        assert sum(rule == "X" for rule in cat010.TABLE_2[number].values()) == 21


# ============================================================================= refusals


REFUSALS = {
    "wrong_category": "the CAT octet is 48, not 10",
    "length_disagrees_with_the_buffer": "LEN says 11 octets and the buffer holds 10",
    "missing_data_source": "missing I010/010",
    "target_report_missing_its_time_of_day": "missing I010/140",
    "spare_frn_set": "sets FRN 26, which Table 3 calls 'Spare'",
    "fspec_with_a_fifth_octet": "a fifth octet names nothing",
    "extent_past_the_third_part": "I010/020: part 3 sets FX",
    "mode_s_registers_repeated_zero_times": "I010/250 states REP = 0",
    "special_purpose_field_of_length_zero": "SP states a length of 0",
    "item_cut_off_by_the_end_of_the_block": "I010/041 needs 8 octet(s) and the block has 2 left",
    "latitude_past_the_pole": "I010/041 states a latitude of 90.0000000",
    "time_of_day_that_is_no_time_of_day": "I010/140 states 86400.0 s",
}


@pytest.mark.parametrize("path", sorted((FIXTURES / "refusals").glob("*.cat010")),
                         ids=lambda p: p.stem)
def test_each_refusal_names_what_was_wrong(path):
    with pytest.raises(Cat010ParseError) as refused:
        _adapter().to_cdm(path.read_bytes())
    assert REFUSALS[path.stem] in str(refused.value)


def test_the_refusal_directory_holds_exactly_the_reasons_listed():
    assert {p.stem for p in (FIXTURES / "refusals").glob("*.cat010")} == set(REFUSALS)


@pytest.mark.parametrize("payload", [b"", b"\x0a\x00", b"\x0a\x00\x03", {}, {"records": []}, "0a"])
def test_a_payload_with_no_record_is_refused(payload):
    with pytest.raises(Cat010ParseError):
        _adapter().to_cdm(payload)


def test_every_truncation_of_a_full_record_is_refused():
    """LEN corrected to the shorter buffer, so the refusal is the record's and not the header's."""
    whole = (FIXTURES / "every_item_a_target_report_may_carry.cat010").read_bytes()
    for size in range(3, len(whole)):
        with pytest.raises(Cat010ParseError):
            _adapter().to_cdm(whole[:1] + size.to_bytes(2, "big") + whole[3:size])


def _twin(change) -> dict:
    twin = json.loads((FIXTURES / "ground_vehicle_in_trouble.parsed.json").read_text())
    change(twin)
    return twin


@pytest.mark.parametrize("change,reason", [
    (lambda t: t["records"][0]["items"].pop("I010/140"), "KeyError"),
    (lambda t: t["records"][0]["items"]["I010/300"].update(vfi=256), "8 bit"),
    (lambda t: t["records"][0]["items"]["I010/300"].update(vfi=7), "arrived as 06"),
    (lambda t: t["records"][0].update(fspec="zz"), "hexadecimal"),
    (lambda t: t["records"][0].update(index=4), "disagrees with its records"),
    (lambda t: t["block"].update(length=9), "disagrees with its records"),
])
def test_a_parsed_twin_is_held_to_the_octets_rules(change, reason):
    with pytest.raises(ValueError, match=reason):
        _adapter().to_cdm(_twin(change))


# ============================================================================== the time


def test_a_time_after_receipt_belongs_to_the_day_before():
    _entity, event = _fixture("reported_before_midnight_and_received_after")
    assert times.render(event.observed_at) == "2026-04-28T23:59:59.992Z"
    assert "day before" in event.payload["observed_at_basis"]["date_from"]


def test_a_time_just_past_midnight_received_just_before_it_belongs_to_the_day_after():
    clock = lambda: dt.datetime(2026, 4, 29, 23, 59, 58, tzinfo=dt.timezone.utc)   # noqa: E731
    block = GENERATOR.block(GENERATOR.record(2, time=GENERATOR.tod(128)))
    _entity, event = _adapter(clock=clock).to_cdm(block)
    assert times.render(event.observed_at) == "2026-04-30T00:00:01.000Z"
    assert "day after" in event.payload["observed_at_basis"]["date_from"]


def test_the_clock_stands_in_only_where_nothing_makes_the_time_mandatory():
    _entity, event = _fixture("undefined_message_type_without_a_time")
    assert event.observed_at == event.received_at
    assert event.payload["observed_at_basis"]["item"] is None


# ========================================================================== the position


def test_a_stated_wgs84_position_wins_over_every_relative_one():
    stated = GENERATOR.fixtures()["every_item_a_target_report_may_carry"]
    without, with_site = (_adapter(**kwargs).to_cdm(stated)[0]
                          for kwargs in ({}, {"sensor_position": SITE}))
    assert without.position == with_site.position
    assert without.position.position_source is PositionSource.SENSOR
    assert without.position.alt_m is None


def test_an_ads_b_position_is_the_targets_own():
    entity, event = _fixture("ads_b_target_in_the_southern_and_western_hemispheres")
    assert entity.position.position_source is PositionSource.GNSS
    assert (entity.position.lat, entity.position.lon) == pytest.approx((-48.875, -123.375),
                                                                      abs=1e-7)
    assert event.event_type is EventType.TRACK_UPDATE


@pytest.mark.parametrize("name", ["primary_plot_polar_only", "magnetic_loop_start",
                                  "track_in_the_ground_plane", "track_in_the_sensor_plane"])
def test_a_relative_position_without_a_site_is_no_position(name):
    entity = _fixture(name)[0]
    assert entity.position is None
    assert "no sensor_position was injected" in entity.attributes["position_basis"]["reason"]


#: 3000 ft / 6.25 ft; 3000 ft is 914.4 m, and sqrt(1355^2 - 914.4^2) = 999.92 m.
HEIGHT_914_M = {"I010/091": {"height_raw": 480}}
GROUND_OF_1355 = math.sqrt(1355 ** 2 - 914.4 ** 2) / 1000


def test_a_ground_plane_vector_needs_no_height():
    entity, _event = _target({"I010/042": GENERATOR.cartesian(0, 1000),
                              "I010/170": GENERATOR.track({"tcc": 1})}, sensor_position=SITE)
    assert (entity.position.lat, entity.position.lon) == pytest.approx((NORTH_1000_M, 0), abs=1e-9)
    assert entity.attributes["position_basis"]["item"] == "I010/042"
    assert entity.attributes["position_basis"]["height_difference"] is None


def test_a_polar_plot_is_corrected_from_slant_to_ground_by_its_height():
    entity, _event = _target({"I010/040": GENERATOR.polar(1355, 90.0), **HEIGHT_914_M},
                             sensor_position=SITE)
    assert (entity.position.lat, entity.position.lon) == pytest.approx(
        (0, EAST_1000_M * GROUND_OF_1355), abs=1e-9)
    assert entity.attributes["position_basis"]["item"] == "I010/040"
    assert entity.position.position_source is PositionSource.SENSOR


def test_a_sensor_plane_vector_is_a_slant_range_too():
    entity, _event = _target({"I010/042": GENERATOR.cartesian(1355, 0),
                              "I010/170": GENERATOR.track({}), **HEIGHT_914_M},
                             sensor_position=SITE)
    assert entity.position.lon == pytest.approx(EAST_1000_M * GROUND_OF_1355, abs=1e-9)


def test_a_flight_level_stands_in_for_a_height_above_the_site():
    """FL 30 is 914.4 m; a site at 914.4 m leaves no difference, so the slant range is the ground
    range."""
    level = {"v": 0, "g": 0, "flight_level_raw": codec.to_raw("flight_level", 30)}
    polar = {"I010/040": GENERATOR.polar(1000, 0)}
    entity, _event = _target({**polar, "I010/090": level}, sensor_position=(0.0, 0.0, 914.4))
    assert entity.position.lat == pytest.approx(NORTH_1000_M, abs=1e-9)
    assert "PRESSURE altitude" in entity.attributes["position_basis"]["height_difference"]["from"]
    for flag in ("v", "g"):
        entity, _event = _target({**polar, "I010/090": {**level, flag: 1}}, sensor_position=SITE)
        assert entity.position is None


@pytest.mark.parametrize("items,reason", [
    ({"I010/040": {"rho_raw": 1000, "theta_raw": 0}}, "a height of zero is not assumed"),
    ({"I010/040": {"rho_raw": 900, "theta_raw": 0}, **HEIGHT_914_M}, "exceeds the slant range"),
    ({"I010/042": {"x_raw": 0, "y_raw": 1000}, **HEIGHT_914_M}, "TCC bit"),
])
def test_a_conversion_without_every_input_is_declined_by_name(items, reason):
    entity, _event = _target(items, sensor_position=SITE)
    assert entity.position is None
    assert reason in " ".join(entity.attributes["position_basis"]["declined"])


def test_a_record_with_no_position_says_so():
    entity, _event = _target({}, sensor_position=SITE)
    assert entity.position is None
    assert "no position in any" in entity.attributes["position_basis"]["reason"]


def test_an_extrapolated_position_is_an_estimate():
    first, second, moving, ended = _fixture("extrapolated_track_then_its_last_report")
    assert {first.position.position_source, second.position.position_source} == {
        PositionSource.ESTIMATED}
    assert (moving.event_type, ended.event_type) == (EventType.TRACK_UPDATE,
                                                     EventType.STATUS_CHANGE)
    assert second.valid_to is None


@pytest.mark.parametrize("site", [(91.0, 0.0, 0.0), (0.0, 181.0, 0.0), (0.0, 0.0),
                                  (0.0, 0.0, math.inf), (math.nan, 0.0, 0.0)])
def test_a_site_that_is_no_wgs84_position_is_refused(site):
    with pytest.raises(ValueError):
        _adapter(sensor_position=site)


# =============================================================================== motion


def test_both_velocity_forms_give_speed_and_course():
    polar = _fixture("aircraft_by_multilateration")[0].kinematics
    # 15/3600 NM/s is raw 68, and 68 * 2^-14 NM/s * 1852 m.
    assert polar.speed_mps == pytest.approx(68 / 16384 * 1852)
    assert polar.course_deg == 270.0
    cartesian = _fixture("track_in_the_ground_plane")[0].kinematics
    assert cartesian.speed_mps == 5.0
    assert cartesian.course_deg == pytest.approx(360 - math.degrees(math.atan2(3, 4)), abs=1e-6)


def test_a_target_at_rest_has_no_course():
    kinematics = _fixture("track_in_the_sensor_plane")[0].kinematics
    assert (kinematics.speed_mps, kinematics.course_deg) == (0.0, None)


def test_the_orientation_is_never_a_course():
    entity, _event = _target({"I010/270": GENERATOR.extended(
        "I010/270", {"length_raw": 38}, {"orientation_raw": 32})})
    assert entity.kinematics is None
    assert entity.attributes["items"]["target_size"]["orientation_deg"] == 90.0
    assert entity.attributes["items"]["target_size"]["width_m"] is None


# ================================================================ what and who it is


@pytest.mark.parametrize("name,expected", [
    ("aircraft_by_multilateration", EntityType.PLATFORM),
    ("helicopter_above_the_surface", EntityType.PLATFORM),
    ("ground_vehicle_in_trouble", EntityType.PLATFORM),
    ("vehicle_known_only_by_its_fleet", EntityType.PLATFORM),
    ("field_monitor", EntityType.FACILITY),
    ("ads_b_target_in_the_southern_and_western_hemispheres", EntityType.UNKNOWN),
    ("primary_plot_polar_only", EntityType.UNKNOWN),
    ("values_the_edition_does_not_define", EntityType.UNKNOWN),
    ("periodic_status_operational", EntityType.SENSOR),
])
def test_the_entity_type_is_what_the_record_states(name, expected):
    entity = _fixture(name)[0]
    assert entity.entity_type is expected
    assert entity.attributes["entity_type_basis"]


def test_an_address_gives_the_entity_id_the_other_address_adapters_give():
    from synapse_cdm import ids
    entity = _fixture("aircraft_by_multilateration")[0]
    assert entity.entity_id == ids.derive("ICAO24", "0029AB", kind="entity")


def test_an_address_that_names_no_target_merges_nothing():
    first, second, *_events = _fixture("addresses_that_name_no_target")
    assert first.entity_id != second.entity_id
    assert {o.source_ids[0].system for o in (first, second)} == {cat010.REPORT_SYSTEM}


def test_a_track_number_is_a_statement_and_never_an_identity():
    objects = _fixture("extrapolated_track_then_its_last_report")
    first, second = objects[:2]
    assert first.attributes["items"]["track_number"] == second.attributes["items"]["track_number"]
    assert first.entity_id != second.entity_id


def test_one_sensor_is_one_entity_and_not_the_asterix_familys():
    first, _target_a, _target_b, last, *_events = _fixture("one_update_cycle_of_two_sensors")
    again = _fixture("periodic_status_operational")[0]
    assert first.entity_id == again.entity_id != last.entity_id
    assert first.source_ids[0].system == cat010.STATION_SYSTEM != "ASTERIX_SAC_SIC"


def test_no_object_states_an_allegiance():
    for path in _blocks():
        for obj in _adapter().to_cdm(path.read_bytes()):
            if isinstance(obj, Entity):
                assert obj.affiliation is Affiliation.UNKNOWN, path.name


# ============================================================================ the events


@pytest.mark.parametrize("name,event_type,severity", [
    ("start_of_update_cycle", EventType.STATUS_CHANGE, Severity.INFO),
    ("periodic_status_operational", EventType.STATUS_CHANGE, Severity.INFO),
    ("event_triggered_status_nogo_with_every_fault", EventType.STATUS_CHANGE, Severity.CRITICAL),
    ("undefined_message_type_without_a_time", EventType.STATUS_CHANGE, Severity.ADVISORY),
    ("ground_vehicle_in_trouble", EventType.ALERT, Severity.WARNING),
    ("vehicle_known_only_by_its_fleet", EventType.DETECTION, Severity.INFO),
])
def test_the_event_and_its_severity(name, event_type, severity):
    event = _fixture(name)[-1]
    assert (event.event_type, event.severity) == (event_type, severity)
    assert event.related_entities == [_fixture(name)[0].entity_id]


@pytest.mark.parametrize("bits,severity", [
    ({"nogo": 1}, Severity.WARNING), ({"nogo": 2}, Severity.CRITICAL),
    ({"nogo": 3}, Severity.ADVISORY), ({"ovl": 1}, Severity.WARNING), ({"tsv": 1}, Severity.WARNING),
    ({"div": 1}, Severity.WARNING), ({"ttf": 1}, Severity.WARNING), ({"spare": 3}, Severity.INFO),
])
def test_each_status_bit_grades_the_message(bits, severity):
    block = GENERATOR.block(GENERATOR.record(3, {"I010/550": GENERATOR.status(**bits)}))
    assert _adapter().to_cdm(block)[1].severity is severity


def test_every_record_gives_its_entity_and_then_every_record_its_event():
    objects = _fixture("one_update_cycle_of_two_sensors")
    assert [isinstance(obj, Entity) for obj in objects] == [True] * 4 + [False] * 4
    for entity, event in zip(objects[:4], objects[4:]):
        assert event.related_entities == [entity.entity_id]
    assert len({event.event_id for event in objects[4:]}) == 4


# ============================================================ what is kept as it was sent


def test_a_value_the_edition_does_not_define_is_named_and_given_no_meaning():
    target, sensor, *_events = _fixture("values_the_edition_does_not_define")
    assert set(target.attributes["unresolved_raw"]) == {
        "I010/020 LOP", "I010/170 DOU", "I010/245 STI", "I010/280", "I010/300 VFI", "I010/310 MSG"}
    assert set(sensor.attributes["unresolved_raw"]) == {"I010/550 NOGO"}
    items = target.attributes["items"]
    assert items["vehicle_fleet"] is None and items["track_status"]["doubt"] is None
    # §5.2.3 prints TYP = 110 as "Not defined": the document's own words, so not unresolved.
    assert items["target_report"]["type"] == "Not defined"


def test_an_item_table_2_marks_never_present_is_kept_and_listed():
    entity = _fixture("an_item_table_2_marks_never_present")[0]
    assert entity.attributes["items_never_present_for_this_type"] == ["I010/550"]
    assert entity.attributes["items"]["system_status"]["operational_status"] == "Degraded"
    assert entity.residual.data["record"]["items"]["I010/550"]["nogo"] == 1


def test_the_sp_and_re_fields_are_opaque_and_whole():
    entity = _fixture("every_item_a_target_report_may_carry")[0]
    items = entity.attributes["items"]
    assert items["special_purpose_field"]["contents"] == "0badc0de"
    assert items["reserved_expansion_field"]["contents"] == "cafe"
    assert set(entity.residual.data["record"]["items"]) == set(cat010.FRN_BY_ITEM) - {"I010/550"}


def _spare_bits():
    """(item, part, field, width) for every spare group of §5.2."""
    for item, layout in codec.FIXED.items():
        yield from ((item, None, name, width) for name, width in layout if "spare" in name)
    for item, layouts in codec.EXTENDED.items():
        yield from ((item, index, name, width) for index, layout in enumerate(layouts)
                    for name, width in layout if "spare" in name)


@pytest.mark.parametrize("item,part,field,width", list(_spare_bits()))
def test_every_spare_bit_survives_the_round_trip(item, part, field, width):
    """One bit at a time, so a mask or a swap inside a group cannot cancel out."""
    for bit in range(width):
        fields = json.loads(json.dumps(GENERATOR.FULL_TARGET.get(item) or GENERATOR.status()))
        (fields if part is None else fields["parts"][part])[field] = 1 << bit
        items = {"I010/020": GENERATOR.report({"typ": 1}), item: fields}
        if item == "I010/550":
            items.pop("I010/020")
        block = GENERATOR.block(GENERATOR.record(3 if item == "I010/550" else 1, items))
        entity = _adapter().to_cdm(block)[0]
        assert entity.residual.data["record"]["items"][item] == fields
        assert _adapter().from_cdm([entity]) == block


# =============================================================================== egress


@pytest.mark.parametrize("path", _blocks(), ids=lambda p: p.stem)
def test_an_event_names_the_entity_that_carries_its_record(path):
    """The adapter declares a structured residual, so no object may come out without one."""
    objects = _adapter().to_cdm(path.read_bytes())
    entities = [o for o in objects if o.object_kind == "entity"]
    events = [o for o in objects if o.object_kind == "event"]
    assert len(events) == len(entities) > 0
    for event in events:
        data = event.residual.data
        assert set(data) == {"block", "record_index", "record_entity_id"}
        holders = [o for o in entities if str(o.entity_id) == data["record_entity_id"]
                   and o.residual.data["record"]["index"] == data["record_index"]]
        assert len(holders) == 1
        assert holders[0].residual.data["block"] == data["block"]
        assert event.related_entities == [holders[0].entity_id]



@pytest.mark.parametrize("path", _blocks(), ids=lambda p: p.stem)
def test_every_fixture_round_trips_byte_for_byte(path):
    """Each item is encoded from its fields, so a bit the decoder read and the encoder forgot fails."""
    raw = path.read_bytes()
    assert _adapter().from_cdm(_adapter().to_cdm(raw)) == raw


def test_the_fspec_goes_out_as_it_came_in():
    raw = (FIXTURES / "fspec_longer_than_it_needs_to_be.cat010").read_bytes()
    assert raw[3:6] == bytes.fromhex("d10100")
    assert _adapter().from_cdm(_adapter().to_cdm(raw)) == raw
    assert codec.write_fspec([1, 2, 4]) == bytes.fromhex("d0")


def test_blocks_can_be_joined_and_len_is_recomputed():
    objects = _fixture("start_of_update_cycle") + _fixture("ground_vehicle_in_trouble")
    joined = _adapter().from_cdm(objects)
    assert int.from_bytes(joined[1:3], "big") == len(joined)
    assert len(_adapter().to_cdm(joined)) == 4


def test_egress_refuses_what_did_not_come_from_this_category():
    entity, event = _adapter().to_cdm(START_OF_UPDATE)
    for objects, reason in (([event], "no Entity"),
                            ([entity.model_copy(update={"residual": None})], "did not come from"),
                            ([], "nothing to emit")):
        with pytest.raises(Cat010ParseError, match=reason):
            _adapter().from_cdm(objects)


def test_egress_refuses_fields_that_disagree_with_the_octets_beside_them():
    entity = _adapter().to_cdm(START_OF_UPDATE)[0].model_copy(deep=True)
    entity.residual.data["record"]["items"]["I010/010"]["sic"] = 2
    with pytest.raises(Cat010ParseError, match="disagree"):
        _adapter().from_cdm([entity])


def test_egress_refuses_more_than_one_block_can_hold():
    entity = _fixture("every_item_a_target_report_may_carry")[0]
    size = len((FIXTURES / "every_item_a_target_report_may_carry.cat010").read_bytes()) - 3
    with pytest.raises(Cat010ParseError, match="several blocks"):
        _adapter().from_cdm([entity] * (0xFFFF // size + 1))


# ============================================================================= the files


def test_the_twin_and_the_octets_give_the_same_objects():
    for path in _blocks():
        twin = json.loads(path.with_suffix(".parsed.json").read_text())
        assert _adapter().to_cdm(twin) == _adapter().to_cdm(path.read_bytes()), path.name


def test_the_generator_is_the_only_thing_that_writes_the_fixtures():
    planned = GENERATOR.planned()
    for path, octets in planned.items():
        assert path.read_bytes() == octets, path.name
    on_disk = {p for folder in (FIXTURES, FIXTURES / "refusals", FIXTURES / "malformed")
               for p in folder.iterdir() if p.is_file() and p.name != "README.md"}
    assert on_disk == set(planned)


def test_the_readme_names_every_fixture():
    readme = (FIXTURES / "README.md").read_text()
    assert [p.stem for p in _blocks() if f"`{p.stem}`" not in readme] == []


def test_every_object_says_it_is_synthetic():
    for path in _blocks():
        assert all(obj.source.synthetic for obj in _adapter().to_cdm(path.read_bytes())), path.name


def test_the_packaged_record_matches_the_adapter():
    metadata = AsterixCat010Adapter.metadata
    # The 3.10.0 release commit (2026-12-25) flips the evidence declaration it landed with.
    assert metadata.evidence.available is True
    assert PIN["adapter"]["name"] == AsterixCat010Adapter.name == "cat010"
    assert PIN["source"]["edition"] == "1.1" and metadata.format.version == "Edition 1.1"
    assert PIN["licence_terms"]["licence_class"] == metadata.license_class.value
    assert metadata.capabilities.limits.max_input_bytes == 0xFFFF
