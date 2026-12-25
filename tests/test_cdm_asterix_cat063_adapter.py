"""ASTERIX CAT063 — octets worked out by hand first, then the fixtures, the refusals and egress.

The hand-written octets matter because the fixtures and the codec share one reading of the document:
a bit read wrong in both would round-trip and pass every golden. The octets below are computed in the
comments from EUROCONTROL-SPEC-0149-10 Edition 1.7 and not by the codec.
"""
import datetime as dt
import json
import pathlib
import types

import pytest

import synapse_cdm
from synapse_cdm import ids, times
from synapse_cdm.adapters import asterix_cat019, asterix_cat023, asterix_cat034
from synapse_cdm.adapters.asterix_cat062 import AsterixCat062Adapter
from synapse_cdm.adapters.asterix_cat063 import (STATION_SYSTEM, AsterixCat063Adapter,
                                                 Cat063ParseError)
from synapse_cdm.adapters.cat063_codec import CAT063, FORMS, populated
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.models import Entity, Event, Position

CLOCK = times.frozen_clock(dt.datetime(2026, 4, 29, 6, 15, 0, tzinfo=dt.timezone.utc))
FIXTURES = pathlib.Path(synapse_cdm.__file__).parent / "fixtures" / "cat063"
NAMES = sorted(p.stem for p in FIXTURES.glob("*.cat063"))


def _build_fixtures_module():
    """The generator, compiled from its source and never from cached bytecode."""
    path = FIXTURES / "spec" / "build_fixtures.py"
    module = types.ModuleType("cat063_build_fixtures")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def adapter(clock=CLOCK) -> AsterixCat063Adapter:
    return AsterixCat063Adapter(clock=clock)


def read(name: str) -> tuple[list[Entity], list[Event]]:
    objects = adapter().to_cdm((FIXTURES / f"{name}.cat063").read_bytes())
    return ([o for o in objects if isinstance(o, Entity)],
            [o for o in objects if isinstance(o, Event)])


def one(name: str) -> tuple[Entity, Event]:
    entities, events = read(name)
    assert len(entities) == len(events) == 1
    return entities[0], events[0]


# ================================================================= octets worked out by hand


def test_a_hand_written_report_is_about_the_sensor_and_not_the_sender():
    # CAT 0x3F, LEN 3 + 1 + 2 + 1 + 3 + 2 + 3 + 2 = 17. FSPEC FRN 1..6 = 1111 1100 = 0xFC.
    # SDPS 25/25, service 7, 06:00:00 = 21600 * 128 = 0x2A3000, sensor 25/26.
    # I063/060: CON 00, SSR NOGO (bit 5), MLT NOGO (bit 2), FX = 0001 0011 = 0x13;
    #   OXT (bit 6), TSV (bit 4), FX = 0010 1001 = 0x29;
    #   TTF#EP and TTF#VAL (bits 8, 7), SPO#EP (bit 6) = 1110 0000 = 0xE0.
    # I063/070: -2 ms = 0xFFFE.
    octets = bytes.fromhex("3F0011" "FC" "2525" "07" "2A3000" "2526" "1329E0" "FFFE")
    entity, event = adapter().to_cdm(octets)
    assert entity.source_ids[0].external_id == "2526"
    assert entity.attributes["data_source"]["sic"] == 0x25
    assert event.payload["reported_by"] == "2525" and event.payload["service_identification"] == 7
    status = entity.attributes["sensor_status"]
    assert status["connection"] == {"raw": 0, "text": "Operational"}
    assert status["go"] == {"PSR": True, "SSR": False, "Mode S": True, "ADS-B": True, "MLAT": False}
    assert [name for name, bit in status["system"].items() if bit["raw"]] == ["oxt", "tsv"]
    assert status["test_target"] == {"populated": True, "text": "Test Target Failure"}
    assert status["spoofing"] == {"populated": True, "text": "No spoofing detected"}
    assert entity.attributes["registration_biases"]["time_stamping_bias_ms"] == -2.0
    assert times.render(event.observed_at) == "2026-04-29T06:00:00.000Z"


def test_hand_written_biases_are_twos_complement_in_the_documents_units():
    # LEN 3 + 2 + 2 + 3 + 2 + 4 + 2 + 4 + 2 + 2 = 26. FSPEC FRN 1,3,4,7 + FX = 1011 0011 = 0xB3,
    # then FRN 8..11 = 1111 0000 = 0xF0.
    # SSR gain 100 * 10^-5 = 0x0064, bias -128 / 128 NM = 0xFF80, azimuth 0x4000 = 90 deg.
    # PSR gain -1 * 10^-5 = 0xFFFF, bias 64 / 128 NM = 0x0040, azimuth 0xC000 = -90 deg,
    # elevation 0x2000 = 45 deg.
    octets = bytes.fromhex("3F001A" "B3F0" "2525" "2A3000" "2526" "0064FF80" "4000" "FFFF0040"
                           "C000" "2000")
    biases = dict(adapter().to_cdm(octets)[0].attributes["registration_biases"])
    assert biases.pop("basis")
    assert biases == {
        "ssr_range_gain": pytest.approx(0.001), "ssr_range_bias_nm": -1.0,
        "ssr_azimuth_bias_deg": 90.0, "psr_range_gain": pytest.approx(-0.00001),
        "psr_range_bias_nm": 0.5, "psr_azimuth_bias_deg": -90.0, "psr_elevation_bias_deg": 45.0}


@pytest.mark.parametrize("form, raw, value", [
    ("tod", 128, 1.0), ("time_stamping_bias", 0xFFFF, -1.0), ("ssr_range_gain", 100, 0.001),
    ("ssr_range_bias", 0xFF80, -1.0), ("ssr_azimuth_bias", 0x8000, -180.0),
    ("psr_range_gain", 100, 0.001), ("psr_range_bias", 128, 1.0),
    ("psr_azimuth_bias", 0x4000, 90.0), ("psr_elevation_bias", 0xC000, -90.0),
])
def test_every_scale_is_the_documents_own(form, raw, value):
    assert FORMS[form].from_raw(raw) == pytest.approx(value, abs=1e-15)
    assert FORMS[form].to_raw(value) == raw


def test_every_form_has_a_row_in_the_scale_test():
    marks = test_every_scale_is_the_documents_own.pytestmark
    assert {row[0] for mark in marks for row in mark.args[1]} == set(FORMS)


def test_the_uap_is_table_1():
    assert [(item.frn, item.ref) for item in CAT063.items] == [
        (1, "I063/010"), (2, "I063/015"), (3, "I063/030"), (4, "I063/050"), (5, "I063/060"),
        (6, "I063/070"), (7, "I063/080"), (8, "I063/081"), (9, "I063/090"), (10, "I063/091"),
        (11, "I063/092"), (13, "RE"), (14, "SP")]
    assert CAT063.spare_frns == (12,)


def test_the_pin_record_and_the_codec_state_one_uap():
    pin = json.loads((FIXTURES / "spec" / "cat063_pin.json").read_text())
    by_frn = {item.frn: item.ref for item in CAT063.items} | {12: "spare"}
    assert pin["the_uap"]["order_by_frn"] == [by_frn[n] for n in range(1, 15)]
    assert sorted(pin["what_the_document_defines"]["data_items"]) == sorted(
        item.ref for item in CAT063.items if item.ref.startswith("I063/"))
    assert pin["the_uap"]["fspec_octets_maximum"] == CAT063.max_fspec_octets


# ================================================================================ the fixtures


@pytest.mark.parametrize("name", NAMES)
def test_every_fixture_round_trips_byte_exactly(name):
    octets = (FIXTURES / f"{name}.cat063").read_bytes()
    assert adapter().from_cdm(adapter().to_cdm(octets)) == octets


@pytest.mark.parametrize("name", NAMES)
def test_the_octets_and_their_parsed_twin_make_the_same_objects(name):
    twin = json.loads((FIXTURES / f"{name}.parsed.json").read_text())
    from_octets = adapter().to_cdm((FIXTURES / f"{name}.cat063").read_bytes())
    assert [o.model_dump() for o in adapter().to_cdm(twin)] == [o.model_dump() for o in from_octets]


def test_the_generator_is_the_only_thing_that_writes_the_octets():
    built = _build_fixtures_module()
    built.check_layouts()
    for directory, payloads in ((FIXTURES, built.fixtures()),
                                (FIXTURES / "refusals", built.refusals()),
                                (FIXTURES / "malformed", built.malformed())):
        assert {p.stem: p.read_bytes() for p in directory.glob("*.cat063")} == payloads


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


def test_a_reported_sensor_is_the_station_that_reports_on_itself():
    assert STATION_SYSTEM == asterix_cat034.STATION_SYSTEM == asterix_cat023.STATION_SYSTEM \
        == asterix_cat019.STATION_SYSTEM
    entity, _event = one("sensor_in_service")
    assert entity.entity_id == ids.derive(asterix_cat034.STATION_SYSTEM, "2526", kind="entity")


def test_two_systems_reporting_on_one_sensor_are_two_events_about_one_entity():
    entities, events = read("one_sensor_reported_by_two_systems")
    assert len({e.entity_id for e in entities}) == 1
    assert [e.payload["reported_by"] for e in events] == ["2525", "2535"]
    # The same two reports in blocks of their own, where both are record 0.
    records = [entity.residual.data["record"] for entity in entities]
    alone = [adapter().to_cdm(CAT063.build_block([record]))[1] for record in records]
    assert alone[0].observed_at == alone[1].observed_at and alone[0].event_id != alone[1].event_id


def test_two_records_make_the_entities_first_and_keep_their_own_index():
    entities, events = read("two_sensors_one_block")
    assert [e.source.record_index for e in entities + events] == [0, 1, 0, 1]
    assert entities[0].entity_id != entities[1].entity_id


# ================================================================================ the status


@pytest.mark.parametrize("name, con, relevant", [
    ("sensor_in_service", "Operational", True), ("degraded_with_ssr_nogo", "Degraded", False),
    ("initialization", "Initialization", False),
    ("not_currently_connected", "Not currently connected", False),
])
def test_the_sensors_own_bits_are_relevant_only_while_it_is_operational(name, con, relevant):
    status = one(name)[0].attributes["sensor_status"]
    assert status["connection"]["text"] == con
    assert status["sensor_statements_relevant"] is relevant


def test_only_a_spoofing_indication_from_an_operational_sensor_raises_severity():
    raised = {name for name in NAMES for event in read(name)[1]
              if event.severity is not Severity.INFO}
    assert raised == {"spoofing_from_an_operational_sensor"}
    _entity, event = one("spoofing_from_an_operational_sensor")
    assert event.severity is Severity.WARNING and event.event_type is EventType.STATUS_CHANGE
    assert event.payload["severity_basis"]["raised_by"]["item"] == "I063/060 SPO"
    _entity, event = one("spoofing_while_degraded")
    assert event.payload["severity_basis"]["raised_by"] is None
    assert event.payload["severity_basis"]["carried_and_not_raised"][-1].startswith("SPO = 1")


def test_every_status_bit_is_named_and_raises_nothing():
    _entity, event = one("every_status_bit")
    assert [text.split(" =")[0] for text in
            event.payload["severity_basis"]["carried_and_not_raised"]] == [
        "PSR", "SSR", "MDS", "ADS", "MLT", "OPS", "ODP", "OXT", "MSC", "TSV", "NPW", "TTF"]


def test_a_value_beside_a_clear_populated_bit_is_kept_and_not_read():
    assert [populated(1, 0), populated(1, 1), populated(0, 1)] == [0, 1, None]
    entity, event = one("values_that_are_not_populated")
    assert entity.attributes["sensor_status"]["spoofing"] == {"populated": False, "text": None}
    assert entity.attributes["sensor_status"]["test_target"] == {"populated": False, "text": None}
    assert event.severity is Severity.INFO
    second = entity.residual.data["record"]["items"]["I063/060"]["second_extension"]
    assert (second["ttf_value"], second["spo_value"]) == (1, 1)


def test_an_absent_status_is_unavailable_and_not_good():
    entity, event = one("mandatory_items_only")
    assert "sensor_status" not in entity.attributes
    assert any(f.startswith("I063/060") for f in entity.attributes["unavailable_fields"])
    assert "no I063/060" in event.payload["severity_basis"]["basis"]


def test_a_time_before_midnight_belongs_to_the_previous_day():
    _entity, event = one("stamped_before_midnight")
    assert times.render(event.observed_at) == "2026-04-28T23:59:50.000Z"
    assert "ROLLOVER" in event.payload["observed_at_basis"]["date_from"]


def test_spare_bits_are_kept_in_the_residual():
    status = one("spare_bits_nonzero")[0].residual.data["record"]["items"]["I063/060"]
    assert status["first_extension"]["spare_2"] == 1
    assert status["second_extension"]["spare_4_2"] == 0b111


def test_the_reserved_fields_are_carried_and_not_read():
    entity, _event = one("reserved_and_special_fields_carried")
    assert entity.attributes["reserved_expansion_field"]["contents"] == "80deadbeef"
    assert entity.attributes["special_purpose_field"]["contents"] == ""


# ================================================================================ the refusals

REFUSED = {
    "wrong_category": "speaks category 063 only",
    "length_disagrees_with_buffer": "LEN states 33 octets and the buffer holds 32",
    "no_record_in_the_block": "holds no record",
    "missing_data_source_identifier": "is missing I063/010",
    "missing_time_of_message": "is missing I063/030",
    "missing_sensor_identifier": "is missing I063/050",
    "item_runs_past_the_block": "I063/092 needs 2 octet(s) and the block has 1 left",
    "fspec_of_a_third_octet": "there is no FRN 15",
    "spare_frn_12": "the FSPEC sets FRN 12, which §5.3 Table 1 prints as spare",
    "status_of_a_fourth_octet": "I063/060: octet 3 sets its FX bit",
    "status_chain_past_the_block": "I063/060: the FX chain runs past the end",
    "time_of_day_of_a_whole_day": "I063/030 states 11059200 units",
    "reserved_field_of_length_zero": "RE: a length of 0",
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_each_refusal_names_what_was_wrong(name):
    with pytest.raises(Cat063ParseError) as caught:
        adapter().to_cdm((FIXTURES / "refusals" / f"{name}.cat063").read_bytes())
    assert REFUSED[name] in str(caught.value)


def test_the_refusal_directory_holds_exactly_the_named_refusals():
    assert {p.stem for p in (FIXTURES / "refusals").glob("*.cat063")} == set(REFUSED)


def test_the_track_adapter_does_not_read_a_status_block_and_keeps_nothing_from_it():
    instance = AsterixCat062Adapter(clock=CLOCK)
    track = sorted((FIXTURES.parent / "cat062").glob("*.cat062"))[0].read_bytes()
    before = [o.model_dump() for o in instance.to_cdm(track)]
    with pytest.raises(ValueError, match="62|062"):
        instance.to_cdm((FIXTURES / "sensor_in_service.cat063").read_bytes())
    adapter().to_cdm((FIXTURES / "sensor_in_service.cat063").read_bytes())
    assert [o.model_dump() for o in instance.to_cdm(track)] == before


def test_an_edited_twin_is_refused():
    text = (FIXTURES / "sensor_in_service.parsed.json").read_text()
    twin = json.loads(text)
    twin["records"][0]["items"]["I063/050"]["owner"] = "somebody"
    with pytest.raises(Cat063ParseError, match="does not agree with the octets"):
        adapter().to_cdm(twin)
    twin = json.loads(text)
    twin["records"][0]["items"]["I063/050"]["sic"] = 0x28
    with pytest.raises(Cat063ParseError, match="re-encoding I063/050"):
        adapter().to_cdm(twin)
    with pytest.raises(Cat063ParseError, match="not a reading"):
        adapter().to_cdm({"block": {}})


def test_egress_refuses_what_it_did_not_make():
    entity, event = one("sensor_in_service")
    with pytest.raises(Cat063ParseError, match="no Entity among them"):
        adapter().from_cdm([event])
    foreign = entity.model_copy(update={
        "source": entity.source.model_copy(update={"adapter": "cat034"})})
    with pytest.raises(Cat063ParseError, match="did not come from this adapter"):
        adapter().from_cdm([foreign])
    bare = entity.model_copy(update={"residual": None})
    with pytest.raises(Cat063ParseError, match="no longer carries its record"):
        adapter().from_cdm([bare])
    placed = entity.model_copy(update={"position": Position(
        lat=57.5, lon=22.5, position_source=PositionSource.MANUAL)})
    with pytest.raises(Cat063ParseError, match="has no item for one"):
        adapter().from_cdm([placed])
