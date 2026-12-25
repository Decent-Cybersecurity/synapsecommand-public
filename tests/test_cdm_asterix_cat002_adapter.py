"""ASTERIX CAT002 — octets worked out by hand first, then the fixtures, the refusals and egress.

The hand-written octets matter because the fixtures and the codec share one reading of the document:
a bit read wrong in both would round-trip and pass every golden. The octets below are computed in the
comments from EUROCONTROL-SPEC-0149-2b Edition 1.2 and not by the codec.
"""
import datetime as dt
import json
import pathlib
import types

import pytest

import synapse_cdm
from synapse_cdm import ids, times
from synapse_cdm.adapters import asterix_cat034
from synapse_cdm.adapters.asterix_cat001 import AsterixCat001Adapter
from synapse_cdm.adapters.asterix_cat002 import (STATION_SYSTEM, AsterixCat002Adapter,
                                                 Cat002ParseError)
from synapse_cdm.adapters.cat002_codec import CAT002, MESSAGE_TYPE_TEXT, ONLY_IN
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.models import Entity, Event, Position

CLOCK = times.frozen_clock(dt.datetime(2026, 4, 29, 6, 15, 0, tzinfo=dt.timezone.utc))
FIXTURES = pathlib.Path(synapse_cdm.__file__).parent / "fixtures" / "cat002"
NAMES = sorted(p.stem for p in FIXTURES.glob("*.cat002"))


def _build_fixtures_module():
    """The generator, compiled from its source and never from cached bytecode."""
    path = FIXTURES / "spec" / "build_fixtures.py"
    module = types.ModuleType("cat002_build_fixtures")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def adapter(clock=CLOCK) -> AsterixCat002Adapter:
    return AsterixCat002Adapter(clock=clock)


def read(name: str) -> tuple[list[Entity], list[Event]]:
    objects = adapter().to_cdm((FIXTURES / f"{name}.cat002").read_bytes())
    return ([o for o in objects if isinstance(o, Entity)],
            [o for o in objects if isinstance(o, Event)])


def one(name: str) -> tuple[Entity, Event]:
    entities, events = read(name)
    assert len(entities) == len(events) == 1
    return entities[0], events[0]


# ================================================================= octets worked out by hand


def test_a_hand_written_north_marker_decodes_to_the_documents_own_numbers():
    # CAT 0x02, LEN 3 + 1 + 2 + 1 + 3 + 2 = 12. FSPEC FRN 1, 2, 4, 5 = 1101 1000 = 0xD8.
    # 06:00:00 = 21600 * 128 = 0x2A3000. A turn of 4 s = 512 / 128 = 0x0200.
    octets = bytes.fromhex("02000C" "D8" "2501" "01" "2A3000" "0200")
    entity, event = adapter().to_cdm(octets)
    assert entity.source_ids[0].external_id == "2501"
    assert event.payload["message_type_text"] == "North marker message"
    assert entity.attributes["antenna_rotation_period_s"] == 4.0
    assert times.render(event.observed_at) == "2026-04-29T06:00:00.000Z"
    assert "north" in event.payload["observed_at_basis"]["what_it_times"]
    assert event.severity is Severity.INFO
    assert (FIXTURES / "north_marker.cat002").read_bytes() == octets


def test_a_hand_written_sector_zero_message():
    # FSPEC FRN 1 to 5 + FX = 1111 1001 = 0xF9; FRN 8, 10, 11 = 1011 0000 = 0xB0.
    # Sector 0. 06:00:01 = 0x2A3080. A turn of 12 s = 0x0600.
    # Two counters: antenna 1, category 1, 210 = 0 00001 0011010010 = 0x04D2;
    # antenna 2, category 3, 1023 = 1 00011 1111111111 = 0x8FFF.
    # Range error -8 / 128 NM = 0xF8, azimuth error 4 units = 0x04. Warning 70 = 0x46 << 1 = 0x8C.
    # LEN 3 + 2 + 2 + 1 + 1 + 3 + 2 + 5 + 2 + 1 = 22 = 0x16.
    entity, event = adapter().to_cdm(bytes.fromhex(
        "020016" "F9B0" "2501" "02" "00" "2A3080" "0600" "02" "04D2" "8FFF" "F804" "8C"))
    out = entity.attributes
    assert event.payload["sector"] == {"raw": 0, "begins_at_deg": 0.0}
    assert out["plot_counts"] == [
        {"antenna": 1, "category": {"raw": 1, "text": "Sole primary plots"}, "count": 210},
        {"antenna": 2, "category": {"raw": 3, "text": "Combined plots"}, "count": 1023}]
    # 360 / 2^14 is the default unit NOTE 1 prints as 0.022 degrees.
    assert out["collimation_error"]["range_nm"] == -0.0625
    assert out["collimation_error"]["azimuth_deg_at_f_2"] == pytest.approx(4 * 0.02197265625)
    assert out["warning_error_conditions"] == [70]
    assert out["encoding_rule_disposition"]["present_and_not_allowed_here"] == []


def test_a_hand_written_blind_zone_activation():
    # FSPEC FRN 1, 2 + FX = 0xC1; FRN 9 = 0x40. 20 NM = 2560 = 0x0A00, 60 NM = 7680 = 0x1E00,
    # 90 degrees = 0x4000, 135 degrees = 0x6000. LEN 3 + 2 + 2 + 1 + 8 = 16 = 0x10.
    _entity, event = adapter().to_cdm(bytes.fromhex(
        "020010" "C140" "2501" "08" "0A00" "1E00" "4000" "6000"))
    window = event.payload["polar_window"]
    assert (window["rho_start_nm"], window["rho_end_nm"]) == (20.0, 60.0)
    assert (window["theta_start_deg"], window["theta_end_deg"]) == (90.0, 135.0)
    assert "now filters out" in window["meaning"]
    assert event.geometry is None and event.severity is Severity.INFO
    # No I002/030, so the receipt time, and the Event says whose it is.
    assert event.observed_at == event.received_at
    assert event.payload["observed_at_basis"]["item"] is None


def test_the_uap_is_table_2():
    assert [(item.frn, item.ref) for item in CAT002.items] == [
        (1, "I002/010"), (2, "I002/000"), (3, "I002/020"), (4, "I002/030"), (5, "I002/041"),
        (6, "I002/050"), (7, "I002/060"), (8, "I002/070"), (9, "I002/100"), (10, "I002/090"),
        (11, "I002/080"), (13, "SP"), (14, "RFS")]
    assert CAT002.spare_frns == (12,)


def test_the_pin_record_and_the_codec_state_one_uap_and_one_set_of_rules():
    pin = json.loads((FIXTURES / "spec" / "cat002_pin.json").read_text())
    by_frn = {item.frn: item.ref for item in CAT002.items}
    assert pin["the_uap"]["order_by_frn"] == [by_frn.get(n, "spare") for n in range(1, 15)]
    assert pin["the_uap"]["fspec_octets_maximum"] == CAT002.max_fspec_octets
    assert pin["the_encoding_rules"]["allowed_only_in"] == {
        ref: {"messages": kind, "locus": clause} for ref, (kind, clause) in ONLY_IN.items()}
    assert {int(k): v for k, v in pin["what_the_document_defines"]["message_types"].items()} \
        == MESSAGE_TYPE_TEXT


# ================================================================================ the fixtures


@pytest.mark.parametrize("name", NAMES)
def test_every_fixture_round_trips_byte_exactly(name):
    octets = (FIXTURES / f"{name}.cat002").read_bytes()
    assert adapter().from_cdm(adapter().to_cdm(octets)) == octets


@pytest.mark.parametrize("name", NAMES)
def test_the_octets_and_their_parsed_twin_make_the_same_objects(name):
    twin = json.loads((FIXTURES / f"{name}.parsed.json").read_text())
    from_octets = adapter().to_cdm((FIXTURES / f"{name}.cat002").read_bytes())
    assert [o.model_dump() for o in adapter().to_cdm(twin)] == [o.model_dump() for o in from_octets]


def test_the_generator_is_the_only_thing_that_writes_the_octets():
    built = _build_fixtures_module()
    built.check_layouts()
    for directory, payloads in ((FIXTURES, built.fixtures()),
                                (FIXTURES / "refusals", built.refusals()),
                                (FIXTURES / "malformed", built.malformed())):
        assert {p.stem: p.read_bytes() for p in directory.glob("*.cat002")} == payloads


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
            assert entity.position is None and entity.kinematics is None
            assert entity.valid_to is None and entity.source.synthetic is True
            assert event.event_type is EventType.STATUS_CHANGE and event.geometry is None
            assert event.related_entities == [entity.entity_id]


# ================================================================================ the identity


def test_the_station_is_the_entity_category_034_makes_of_the_same_pair():
    assert STATION_SYSTEM == asterix_cat034.STATION_SYSTEM
    entity, _event = one("north_marker")
    assert entity.entity_id == ids.derive(STATION_SYSTEM, "2501", kind="entity")
    # CAT 0x22, FSPEC FRN 1, 2, 3 = 0xE0, the same pair, type 001, 06:00:00. LEN 3+1+2+1+3 = 10.
    successor = asterix_cat034.AsterixCat034Adapter(clock=CLOCK).to_cdm(
        bytes.fromhex("22000A" "E0" "2501" "01" "2A3000"))
    assert successor[0].entity_id == entity.entity_id


def test_messages_that_differ_in_one_stated_value_are_different_events():
    built = _build_fixtures_module()
    blocks = [built.block(built.record(items)) for items in (
        built.message(1), built.message(3), built.sector(0), built.sector(1),
        built.message(8, **{"I002/100": built.window(1, 2, 0, 90)}),
        built.message(8, **{"I002/100": built.window(1, 2, 0, 180)}))]
    assert len({adapter().to_cdm(octets)[1].event_id for octets in blocks}) == len(blocks)


def test_records_make_the_entities_first_and_keep_their_own_index():
    entities, events = read("one_antenna_turn")
    assert [e.source.record_index for e in entities + events] == [*range(6), *range(6)]
    assert len({e.entity_id for e in entities}) == 1
    assert [e.payload["sector"]["begins_at_deg"] for e in events[1:5]] == [0.0, 90.0, 180.0, 270.0]
    entities, _events = read("two_radars_one_block")
    assert entities[0].entity_id != entities[1].entity_id


# ================================================================================ the rules


def test_a_message_type_not_defined_is_advisory_and_no_rule_is_applied():
    entities, events = read("message_type_not_defined")
    assert [e.severity for e in events] == [Severity.ADVISORY, Severity.ADVISORY]
    for entity in entities:
        assert entity.attributes["encoding_rule_disposition"] is None
        assert "I002/000 Message Type" in entity.attributes["unresolved_raw"]


def test_no_defined_message_raises_severity():
    seen = {e.payload["message_type"]: e.severity for name in NAMES for e in read(name)[1]}
    assert {seen[number] for number in MESSAGE_TYPE_TEXT} == {Severity.INFO}


def test_an_item_in_a_message_that_may_not_carry_it_is_carried_and_named():
    entities, _events = read("items_in_the_wrong_message")
    named = [[row["item"] for row in e.attributes["encoding_rule_disposition"][
        "present_and_not_allowed_here"]] for e in entities]
    # A stop of filtering may carry none of them. A crossing of sector 64 may carry its number, the
    # two station words and the warnings, and not what belongs to sector 0.
    assert named == [["I002/020", "I002/041", "I002/050", "I002/060", "I002/070", "I002/090",
                      "I002/080"], ["I002/041", "I002/070", "I002/090"]]
    assert entities[1].attributes["antenna_rotation_period_s"] == 12.0


def test_items_in_the_random_sequence_mean_what_they_mean_in_order():
    entity, event = one("items_in_a_random_sequence")
    assert entity.attributes["items_in_the_random_field_sequence"] == [
        "I002/030", "I002/020", "I002/010"]
    assert entity.source_ids[0].external_id == "2501"
    assert event.payload["sector"]["raw"] == 32
    assert times.render(event.observed_at) == "2026-04-29T06:00:03.000Z"


def test_a_warning_is_carried_and_raises_nothing():
    entities, events = read("warnings_none_reserved_and_application")
    assert [e.payload["severity_basis"]["carried_and_not_raised"] for e in events] == [
        [], ["I002/080 value 5", "I002/080 value 64", "I002/080 value 127"]]
    assert "I002/080 Warning/Error Conditions" not in entities[0].attributes["unresolved_raw"]
    assert entities[1].attributes["unresolved_raw"][
        "I002/080 Warning/Error Conditions"]["raw"] == [5, 64, 127]


def test_a_plot_category_the_document_leaves_out_is_kept_raw():
    out = one("plot_category_not_defined")[0].attributes
    assert [c["category"]["text"] for c in out["plot_counts"]] == ["Sole primary plots", None, None]
    assert out["unresolved_raw"]["I002/070 IDENT"]["raw"] == [0, 31]


def test_a_stop_of_filtering_needs_no_window():
    _entities, events = read("blind_zone_filtering_off")
    assert events[0].payload["polar_window"] is None
    assert "has stopped" in events[1].payload["polar_window"]["meaning"]


def test_a_time_before_midnight_belongs_to_the_previous_day():
    _entity, event = one("stamped_before_midnight")
    assert times.render(event.observed_at) == "2026-04-28T23:59:50.000Z"


# ================================================================================ the refusals

REFUSED = {
    "wrong_category": "speaks category 002 only",
    "length_disagrees_with_buffer": "LEN states 11 octets and the buffer holds 10",
    "no_record_in_the_block": "holds no record",
    "missing_data_source_identifier": "is missing I002/010",
    "missing_message_type": "is missing I002/000",
    "sector_crossing_without_a_sector": "is missing I002/020",
    "filtering_activated_without_a_window": "is missing I002/100",
    "item_runs_past_the_block": "I002/030 needs 3 octet(s) and the block has 2 left",
    "fspec_of_a_third_octet": "there is no FRN 15",
    "spare_frn_12": "the FSPEC sets FRN 12, which §5.3.1 Table 2 prints as spare",
    "plot_counts_of_no_counters": "I002/070: REP is 0",
    "time_of_day_of_a_whole_day": "I002/030 states 11059200 units",
    "random_sequence_repeats_the_records_item": "in the record's own sequence and in its RFS field",
    "random_sequence_names_a_spare_number": "names FRN 12",
    "special_field_of_length_zero": "SP: a length of 0",
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_each_refusal_names_what_was_wrong(name):
    with pytest.raises(Cat002ParseError) as caught:
        adapter().to_cdm((FIXTURES / "refusals" / f"{name}.cat002").read_bytes())
    assert REFUSED[name] in str(caught.value)


def test_the_refusal_directory_holds_exactly_the_named_refusals():
    assert {p.stem for p in (FIXTURES / "refusals").glob("*.cat002")} == set(REFUSED)


def test_a_target_report_reads_the_same_before_and_after_a_service_message():
    # §5.3.2.5 would let these times complete that category's. They are another payload.
    report = (FIXTURES.parent / "cat001" / "plot_without_a_time.cat001").read_bytes()
    instance = AsterixCat001Adapter(clock=CLOCK)
    before = [o.model_dump() for o in instance.to_cdm(report)]
    message = (FIXTURES / "every_item_in_one_record.cat002").read_bytes()
    adapter().to_cdm(message)
    with pytest.raises(ValueError, match="category 001 only"):
        instance.to_cdm(message)
    assert [o.model_dump() for o in instance.to_cdm(report)] == before


def test_an_edited_twin_is_refused():
    text = (FIXTURES / "north_marker.parsed.json").read_text()
    twin = json.loads(text)
    twin["records"][0]["items"]["I002/010"]["owner"] = "somebody"
    with pytest.raises(Cat002ParseError, match="does not agree with the octets"):
        adapter().to_cdm(twin)
    twin = json.loads(text)
    twin["records"][0]["items"]["I002/010"]["sic"] = 0x28
    with pytest.raises(Cat002ParseError, match="re-encoding I002/010"):
        adapter().to_cdm(twin)
    with pytest.raises(Cat002ParseError, match="not a reading"):
        adapter().to_cdm({"block": {}})


def test_egress_refuses_what_it_did_not_make():
    entity, event = one("north_marker")
    with pytest.raises(Cat002ParseError, match="no Entity among them"):
        adapter().from_cdm([event])
    foreign = entity.model_copy(update={
        "source": entity.source.model_copy(update={"adapter": "cat034"})})
    with pytest.raises(Cat002ParseError, match="did not come from this adapter"):
        adapter().from_cdm([foreign])
    with pytest.raises(Cat002ParseError, match="no longer carries its record"):
        adapter().from_cdm([entity.model_copy(update={"residual": None})])
    placed = entity.model_copy(update={"position": Position(
        lat=57.5, lon=22.5, position_source=PositionSource.MANUAL)})
    with pytest.raises(Cat002ParseError, match="has no item for one"):
        adapter().from_cdm([placed])
