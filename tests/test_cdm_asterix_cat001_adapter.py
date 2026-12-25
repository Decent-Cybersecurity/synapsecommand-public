"""ASTERIX CAT001 — octets worked out by hand first, then the fixtures, the refusals and egress.

The hand-written octets matter because the fixtures and the codec share one reading of the document:
a bit read wrong in both would round-trip and pass every golden. The octets below are computed in the
comments from EUROCONTROL-SPEC-0149-2a Edition 1.4 and not by the codec.
"""
import datetime as dt
import json
import pathlib
import types

import pytest

import synapse_cdm
from synapse_cdm import times
from synapse_cdm.adapters.asterix_cat001 import (REPORT_SYSTEM, AsterixCat001Adapter,
                                                 Cat001ParseError)
from synapse_cdm.adapters.asterix_cat048 import AsterixCat048Adapter
from synapse_cdm.adapters.cat001_codec import CAT001, ITEM_REFS, PROFILES, complete_time
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.models import Entity, Event, Kinematics, Position

UTC = dt.timezone.utc
CLOCK = times.frozen_clock(dt.datetime(2026, 4, 29, 6, 15, 0, tzinfo=UTC))
#: A made-up radar in the Gulf of Riga, 20 m above mean sea level.
SITE = (57.5, 22.5, 20.0)
FIXTURES = pathlib.Path(synapse_cdm.__file__).parent / "fixtures" / "cat001"
NAMES = sorted(p.stem for p in FIXTURES.glob("*.cat001"))


def _build_fixtures_module():
    """The generator, compiled from its source and never from cached bytecode."""
    path = FIXTURES / "spec" / "build_fixtures.py"
    module = types.ModuleType("cat001_build_fixtures")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def adapter(clock=CLOCK, **kwargs) -> AsterixCat001Adapter:
    return AsterixCat001Adapter(clock=clock, **kwargs)


def octets_of(name: str) -> bytes:
    return (FIXTURES / f"{name}.cat001").read_bytes()


def read(name: str, **kwargs) -> tuple[list[Entity], list[Event]]:
    objects = adapter(**kwargs).to_cdm(octets_of(name))
    return ([o for o in objects if isinstance(o, Entity)],
            [o for o in objects if isinstance(o, Event)])


def one(name: str, **kwargs) -> tuple[Entity, Event]:
    entities, events = read(name, **kwargs)
    assert len(entities) == len(events) == 1
    return entities[0], events[0]


# ================================================================= octets worked out by hand


def test_a_hand_written_plot_decodes_to_the_documents_own_numbers():
    # CAT 0x01, LEN 3 + 1 + 2 + 1 + 4 + 2 + 2 + 2 = 17. FSPEC FRN 1 to 5 and 7 = 1111 1010 = 0xFA.
    # I001/020: TYP 0, SIM 0, SSR/PSR 10, the rest 0 = 0010 0000 = 0x20.
    # RHO 48 NM * 128 = 6144 = 0x1800. THETA 90 / 360 * 65536 = 0x4000.
    # Mode 3/A 2354 octal = 010 011 101 100 = 0x4EC. FL350 * 4 = 1400 = 0x0578.
    # 06:14:50 = 22490 s = 43 * 512 + 474, and 474 * 128 = 60672 = 0xED00.
    octets = bytes.fromhex("010011" "FA" "2501" "20" "18004000" "04EC" "0578" "ED00")
    entity, event = adapter().to_cdm(octets)
    assert entity.attributes["report"] == event.payload["report"] == "plot"
    assert event.payload["reported_by"] == "2501"
    polar = entity.attributes["measured_position_polar"]
    assert (polar["rho_nm"], polar["theta_deg"]) == (48.0, 90.0)
    assert entity.attributes["mode_3a"] == {"code": "2354", "smoothed_by_a_local_tracker": False,
                                            "validated": True, "garbled": False}
    assert entity.attributes["mode_c"]["flight_level"] == 350.0
    assert times.render(event.observed_at) == "2026-04-29T06:14:50.000Z"
    assert (event.event_type, event.severity) == (EventType.DETECTION, Severity.INFO)
    assert octets_of("ssr_plot") == octets


def test_a_hand_written_track_decodes_by_the_other_profile():
    # FSPEC FRN 1, 2, 3, 5, 6, 7 + FX = 1110 1111 = 0xEF; FRN 8, 9, 13 = 1100 0100 = 0xC4.
    # I001/020: TYP 1, SIM 0, SSR/PSR 11, ANT/SPI/RAB 0, FX 1 = 1011 0001 = 0xB1, then
    # TST 0, DS 11, ME 0, MI 1, spare 0, FX 0 = 0110 1000 = 0x68. Number 417 = 0x01A1.
    # X 33.9375 * 64 = 2172 = 0x087C, Y = -2172 = 0xF784. 0.125 NM/s * 2^14 = 2048 = 0x0800,
    # heading 270 = 0xC000. 7700 octal = 0xFC0. FL100 = 400 = 0x0190.
    # I001/170: RAD 1, MAN 1, RDPC 1, FX 1 = 0110 1001 = 0x69, then TRE = 0x80. LEN = 27 = 0x1B.
    entity, event = adapter(sensor_position=SITE).to_cdm(bytes.fromhex(
        "01001B" "EFC4" "2501" "B168" "01A1" "087CF784" "0800C000" "0FC0" "0190" "ED00" "6980"))
    assert event.payload["report"] == "track" and event.payload["track_plot_number"] == 417
    plane = entity.attributes["calculated_position_cartesian"]
    assert (plane["x_nm_at_f_0"], plane["y_nm_at_f_0"]) == (33.9375, -33.9375)
    assert entity.kinematics == Kinematics(speed_mps=231.5)
    assert entity.attributes["calculated_velocity"]["heading_deg"] == 270.0
    status = entity.attributes["track_status"]
    assert (status["confirmed"], status["manoeuvring"], status["processing_chain"],
            status["last_report"]) == (True, True, 2, True)
    assert entity.attributes["target_report"]["military_identification"] is True
    assert event.payload["severity_basis"]["raised_by"] == ["Emergency (code 7700)"]
    assert (event.event_type, event.severity) == (EventType.ALERT, Severity.CRITICAL)
    # I001/042 is there and I001/040 is not, and only the second can be converted.
    assert entity.position is None


def test_the_remaining_items_by_hand():
    # FSPEC FRN 1, 2, 3, 6 + FX = 1110 0101 = 0xE5; FRN 9, 10, 11, 12, 14 + FX = 0111 1011 = 0x7B;
    # FRN 15 = 1000 0000 = 0x80.
    # I001/030 is FRN 14 (values 1 and 64: 0x03 with FX, then 0x80). I001/130 is FRN 6 (value 5).
    # I001/120 -16 * 2^-8 NM/s = 0xF0. I001/131 -71 dBm = 0xB9. I001/080: A4 and D1 = 0x0801.
    # I001/100: Gray 0101 0000 1010 = 0x50A, confidence bits 12 and 1 (C1, D4) = 0x801.
    # I001/150: XC is bit 6 = 0x20. LEN 3 + 3 + 2 + 1 + 4 + 1 + 1 + 1 + 2 + 4 + 2 + 1 = 25 = 0x19.
    entity, _event = adapter().to_cdm(bytes.fromhex(
        "010019" "E57B80" "2501" "30" "18004000" "0A" "F0" "B9" "0801" "050A0801" "0380" "20"))
    out = entity.attributes
    assert out["radar_plot_characteristics"]["raw"] == [5]
    assert out["radial_doppler_speed"]["nm_per_s_at_f_6"] == -0.0625
    assert out["received_power_dbm"] == -71.0
    assert out["mode_3a_low_quality_pulses"] == ["A4", "D1"]
    assert out["mode_c_gray"]["code"] == "010100001010"
    assert out["mode_c_gray"]["low_quality_pulses"] == ["C1", "D4"]
    assert out["warning_error_conditions"] == [
        {"raw": 1, "text": "garbled reply"},
        {"raw": 64, "text": "possible wrong code in Mode-3/A"}]
    assert out["x_pulse_received_in"] == ["Mode-C"]


def test_the_two_profiles_are_tables_2_and_3():
    def order(name):
        return [(item.frn, item.ref.removeprefix("I001/")) for item in PROFILES[name].items]
    assert order("plot") == [
        (1, "010"), (2, "020"), (3, "040"), (4, "070"), (5, "090"), (6, "130"), (7, "141"),
        (8, "050"), (9, "120"), (10, "131"), (11, "080"), (12, "100"), (13, "060"), (14, "030"),
        (15, "150"), (20, "SP"), (21, "RFS")]
    assert order("track") == [
        (1, "010"), (2, "020"), (3, "161"), (4, "040"), (5, "042"), (6, "200"), (7, "070"),
        (8, "090"), (9, "141"), (10, "130"), (11, "131"), (12, "120"), (13, "170"), (14, "210"),
        (15, "050"), (16, "080"), (17, "100"), (18, "060"), (19, "030"), (22, "150"), (20, "SP"),
        (21, "RFS")]


def test_the_pin_record_and_the_codec_state_one_pair_of_profiles():
    pin = json.loads((FIXTURES / "spec" / "cat001_pin.json").read_text())
    for name, category in PROFILES.items():
        stated = pin["the_uap"][name]
        by_frn = {item.frn: item.ref for item in category.items}
        assert stated["order_by_frn"] == [by_frn.get(n, "spare")
                                          for n in range(1, stated["frn_count"] + 1)]
        assert stated["fspec_octets_maximum"] == category.max_fspec_octets
    assert pin["what_the_document_defines"]["data_items"] == list(ITEM_REFS)


# ================================================================================ the fixtures


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("site", [None, SITE])
def test_every_fixture_round_trips_byte_exactly(name, site):
    octets = octets_of(name)
    made = adapter(sensor_position=site).to_cdm(octets)
    # Written by an adapter that was given no site: the octets do not depend on it.
    assert adapter().from_cdm(made) == octets


@pytest.mark.parametrize("name", NAMES)
def test_the_octets_and_their_parsed_twin_make_the_same_objects(name):
    twin = json.loads((FIXTURES / f"{name}.parsed.json").read_text())
    from_octets = adapter().to_cdm(octets_of(name))
    assert [o.model_dump() for o in adapter().to_cdm(twin)] == [o.model_dump() for o in from_octets]


def test_the_generator_is_the_only_thing_that_writes_the_octets():
    built = _build_fixtures_module()
    built.check_layouts()
    for directory, payloads in ((FIXTURES, built.fixtures()),
                                (FIXTURES / "refusals", built.refusals()),
                                (FIXTURES / "malformed", built.malformed())):
        assert {p.stem: p.read_bytes() for p in directory.glob("*.cat001")} == payloads


def test_every_fixture_has_a_twin_and_two_goldens():
    assert NAMES
    for name in NAMES:
        assert (FIXTURES / f"{name}.parsed.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.cdm.json").is_file()
        assert (FIXTURES / "golden" / f"{name}.parsed.cdm.json").is_file()


def test_every_record_is_one_unidentified_report():
    for name in NAMES:
        entities, events = read(name)
        assert len({e.entity_id for e in entities}) == len(entities)
        for index, (entity, event) in enumerate(zip(entities, events, strict=True)):
            assert entity.affiliation is Affiliation.UNKNOWN
            assert entity.source_ids[0].system == REPORT_SYSTEM
            assert entity.valid_to is None and entity.source.synthetic is True
            assert entity.source.record_index == event.source.record_index == index
            assert event.related_entities == [entity.entity_id]


# ================================================================================ the position


def test_without_a_site_the_measurement_is_carried_and_nothing_is_placed():
    entity, _event = one("ssr_plot")
    assert entity.position is None
    assert "no sensor_position was injected" in entity.attributes["position_basis"]["reason"]


def test_a_position_due_north_against_the_length_of_a_meridian_degree():
    # 60 NM = 111120 m on bearing 0 from 57.5 N at sea level, target at FL0, so ground = slant.
    # A degree of WGS-84 meridian centred on 58 N is 111132.95 - 559.82 cos 116 + 1.18 cos 232
    # = 111377.6 m, so the target is 0.99769 degrees north. RHO 60 * 128 = 0x1E00.
    entity, _event = adapter(sensor_position=(57.5, 22.5, 0.0)).to_cdm(bytes.fromhex(
        "01000D" "E8" "2501" "20" "1E000000" "0000"))
    assert entity.position.lat == pytest.approx(58.49769, abs=2e-5)
    assert entity.position.lon == pytest.approx(22.5, abs=1e-9)
    assert entity.position.position_source is PositionSource.ESTIMATED
    assert entity.position.alt_m is None and entity.position.accuracy_m is None


def test_the_range_is_read_as_slant():
    # 48 NM = 88896 m; FL350 = 10668 m and the site is at 20 m; sqrt(88896^2 - 10648^2) = 88256.0.
    entity, _event = one("ssr_plot", sensor_position=SITE)
    basis = entity.attributes["position_basis"]
    assert basis["ground_range_m"] == pytest.approx(88256.0, abs=0.1)
    assert basis["range_reading"].startswith("SLANT, a reading")
    assert "Part 2b" in basis["azimuth_reading"]
    assert entity.position.lon > SITE[1]


def test_the_position_is_the_one_category_048_gives_for_the_same_measurement():
    source = next(p for p in sorted((FIXTURES.parent / "cat048").glob("*.parsed.json"))
                  if _usable_in_048(json.loads(p.read_text())))
    twin = json.loads(source.read_text())
    items = twin["records"][0]["items"]
    built = _build_fixtures_module()
    ours = built.block(built.record(built.plot(**{
        # 1/128 NM here and 1/256 NM there, so the range is handed over as a distance.
        "I001/040": built.raw(rho=items["I048/040"]["rho_nm"],
                              theta=items["I048/040"]["theta_deg"]),
        "I001/090": built.height(items["I048/090"]["flight_level"])})))
    theirs = AsterixCat048Adapter(clock=CLOCK, sensor_position=SITE).to_cdm(twin)
    expected = next(o for o in theirs if isinstance(o, Entity)).position
    assert expected is not None
    assert adapter(sensor_position=SITE).to_cdm(ours)[0].position == expected


def _usable_in_048(twin: dict) -> bool:
    items = twin["records"][0]["items"]
    height = items.get("I048/090") or {}
    return ("I048/040" in items and "I048/110" not in items and height.get("flight_level")
            and not height.get("v") and not height.get("g"))


@pytest.mark.parametrize("name, reason", [
    ("primary_plot", "carries no I001/090"),
    ("plot_with_a_code_not_validated", "not validated or is garbled"),
    ("track_with_smoothed_codes", "no I001/040"),
])
def test_a_position_needs_a_measurement_and_a_usable_height(name, reason):
    entity, _event = one(name, sensor_position=SITE)
    assert entity.position is None
    assert reason in entity.attributes["position_basis"]["reason"]


def test_a_target_above_its_own_slant_range_is_not_placed():
    # RHO 1 NM = 1852 m and FL350 = 10668 m.
    entity, _event = adapter(sensor_position=SITE).to_cdm(bytes.fromhex(
        "01000D" "E8" "2501" "20" "00800000" "0578"))
    assert entity.position is None
    assert "geometry is impossible" in entity.attributes["position_basis"]["reason"]


def test_a_polar_position_with_no_detection_is_named_as_calculated():
    entity, event = one("track_not_detected_in_the_last_scan", sensor_position=SITE)
    assert entity.position is not None
    assert "calculated position" in entity.attributes["position_basis"]["extrapolated"]
    assert event.event_type is EventType.TRACK_UPDATE


@pytest.mark.parametrize("site", [(57.5, 22.5), (91.0, 22.5, 0.0), (57.5, 181.0, 0.0)])
def test_a_site_that_is_no_place_is_refused(site):
    with pytest.raises(ValueError, match="sensor_position"):
        adapter(sensor_position=site)


# ================================================================================ the time


@pytest.mark.parametrize("raw, received, expected", [
    # 23:59:50 = 86390 s = 168 * 512 + 374, read five seconds after midnight.
    (374 * 128, (2026, 4, 30, 0, 0, 5), (2026, 4, 29, 23, 59, 50)),
    # The count restarts at midnight, so a second after it the value is 1 and not 385.
    (1 * 128, (2026, 4, 29, 23, 59, 58), (2026, 4, 30, 0, 0, 1)),
    # The last run of the day is 384 s long: 400 s is in no part of it.
    (400 * 128, (2026, 4, 29, 23, 59, 59), (2026, 4, 30, 0, 6, 40)),
    # 256 s from two instants: the earlier one.
    (0, (2026, 4, 29, 0, 4, 16), (2026, 4, 29, 0, 0, 0)),
])
def test_a_truncated_time_is_completed_to_the_nearest_instant(raw, received, expected):
    instant, basis = complete_time(raw, dt.datetime(*received, tzinfo=UTC))
    assert instant == dt.datetime(*expected, tzinfo=UTC)
    assert basis["truncated_time_raw"] == raw


def test_the_completion_agrees_with_trying_every_instant():
    day = dt.datetime(2026, 4, 29, tzinfo=UTC)
    for at in (*range(0, 1200, 37), *range(43000, 43600, 41), *range(85200, 86400, 29)):
        received = day + dt.timedelta(seconds=at)
        for raw in range(0, 65536, 8191):
            tried = [day + dt.timedelta(days=days, seconds=run * 512 + raw / 128)
                     for days in (-1, 0, 1) for run in range(169) if run * 512 + raw / 128 < 86400]
            nearest = min(tried, key=lambda t: (abs(t - received), t))
            assert complete_time(raw, received)[0] == nearest


def test_a_record_without_a_time_says_whose_clock_it_has():
    _entity, event = one("plot_without_a_time")
    assert event.observed_at == event.received_at
    assert event.payload["observed_at_basis"]["item"] is None


# ==================================================================== sources and the sequence


def test_a_record_without_a_source_belongs_to_the_one_before_it():
    entities, events = read("source_stated_once_for_a_sequence")
    assert [e.payload["reported_by"] for e in events] == ["2501", "2501", "2502", "2502"]
    assert [e.attributes["data_source"]["stated_by_record"] for e in entities] == [0, 0, 2, 2]


def test_egress_refuses_an_order_that_would_change_whose_report_it_is():
    entities, _events = read("source_stated_once_for_a_sequence")
    assert adapter().from_cdm(entities) == octets_of("source_stated_once_for_a_sequence")
    with pytest.raises(Cat001ParseError, match="in the order they were read"):
        adapter().from_cdm([entities[2], entities[1]])
    with pytest.raises(Cat001ParseError, match="record 0 is missing I001/010"):
        adapter().from_cdm([entities[1]])


def test_items_in_the_random_sequence_mean_what_they_mean_in_order():
    entities, _events = read("items_in_a_random_sequence", sensor_position=SITE)
    ordered, _event = one("ssr_plot", sensor_position=SITE)
    first = entities[0]
    assert first.attributes["items_in_the_random_field_sequence"] == [
        "I001/090", "I001/070", "I001/030"]
    assert first.position == ordered.position
    assert first.attributes["mode_3a"] == ordered.attributes["mode_3a"]
    # A source and a compulsory position inside the field satisfy the rules that ask for them.
    entity, event = one("every_item_that_can_be_sequenced", sensor_position=SITE)
    assert event.payload["reported_by"] == "2501" and entity.position == ordered.position


def test_one_block_holds_both_profiles():
    _entities, events = read("plot_and_track_in_one_block")
    assert [e.payload["report"] for e in events] == ["plot", "track"]


# ================================================================================ the meaning


def test_the_four_emergency_statements_are_critical_and_nothing_else_is():
    entities, events = read("every_emergency_statement")
    assert [e.payload["severity_basis"]["raised_by"] for e in events] == [
        ["Unlawful interference (code 7500)"], ["Radio-communication failure (code 7600)"],
        ["Emergency (code 7700)"], ["Military emergency"]]
    assert {(e.event_type, e.severity) for e in events} == {(EventType.ALERT, Severity.CRITICAL)}
    others = [e for name in NAMES if name != "every_emergency_statement" for e in read(name)[1]]
    assert {e.severity for e in others} == {Severity.INFO}


def test_an_identification_pulse_is_carried_and_not_raised():
    entity, event = one("combined_plot")
    assert entity.attributes["target_report"]["special_position_identification"] is True
    assert event.payload["severity_basis"]["carried_and_not_raised"]


@pytest.mark.parametrize("name, expected", [
    ("ssr_plot", EntityType.PLATFORM), ("combined_plot", EntityType.PLATFORM),
    ("primary_plot", EntityType.UNKNOWN), ("fixed_transponder", EntityType.UNKNOWN),
    ("track_with_smoothed_codes", EntityType.PLATFORM),
    ("track_in_every_doubt", EntityType.UNKNOWN)])
def test_a_platform_is_what_a_transponder_answered_from(name, expected):
    assert one(name)[0].entity_type is expected


def test_the_last_report_of_a_track_is_a_status_change_and_needs_no_position():
    entity, event = one("track_cancelled")
    assert event.event_type is EventType.STATUS_CHANGE and entity.position is None
    assert entity.attributes["track_status"]["last_report"] is True


def test_a_simulated_and_a_test_target_say_so_beside_the_event():
    _entity, event = one("simulated_test_target")
    assert (event.payload["simulated"], event.payload["test_target"]) == (True, True)


def test_a_smoothed_code_states_no_validity():
    code = one("track_with_smoothed_codes")[0].attributes["mode_3a"]
    assert code == {"code": "2354", "smoothed_by_a_local_tracker": True}


def test_a_warning_the_document_gives_no_text_is_kept_raw():
    out = one("warnings_defined_and_not")[0].attributes
    assert [w["text"] for w in out["warning_error_conditions"]] == [
        "angels", None, "low quality PSR plot", None]
    assert out["unresolved_raw"]["I001/030 Warning/Error Conditions"]["raw"] == [40, 100]


# ================================================================================ the refusals

REFUSED = {
    "wrong_category": "speaks category 001 only",
    "length_disagrees_with_buffer": "LEN states 18 octets and the buffer holds 17",
    "no_record_in_the_block": "holds no record",
    "missing_target_report_descriptor": "does not set FRN 2",
    "descriptor_past_the_block": "I001/020 is past the end of the block",
    "descriptor_of_a_third_octet": "§5.2.2 defines 2 octet(s)",
    "first_record_without_a_source": "record 0 is missing I001/010",
    "plot_without_a_measured_position": "is a plot without I001/040",
    "track_without_a_number": "is a track without I001/161",
    "track_without_a_position": "neither I001/040 nor I001/042",
    "item_runs_past_the_block": "I001/141 needs 2 octet(s) and the block has 1 left",
    "plot_fspec_of_a_fourth_octet": "there is no FRN 22",
    "track_fspec_of_a_fifth_octet": "there is no FRN 29",
    "plot_spare_frn_16": "sets FRN 16, which §5.3.1 Table 2 prints as spare",
    "track_frn_23": "sets FRN 23",
    "random_sequence_repeats_an_item": "I001/070 is in the field twice",
    "random_sequence_repeats_the_records_item": "in the record's own sequence and in its RFS field",
    "random_sequence_inside_itself": "names FRN 21",
    "random_sequence_holds_a_special_purpose_field": "names FRN 20",
    "random_sequence_names_a_spare_number": "names FRN 17",
    "random_sequence_shorter_than_its_count": "field 2 of 2 is past the end",
    "random_sequence_item_past_the_block": "I001/070 runs past the end",
    "special_field_of_length_zero": "SP: a length of 0",
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_each_refusal_names_what_was_wrong(name):
    with pytest.raises(Cat001ParseError) as caught:
        adapter().to_cdm((FIXTURES / "refusals" / f"{name}.cat001").read_bytes())
    assert REFUSED[name] in str(caught.value)


def test_the_refusal_directory_holds_exactly_the_named_refusals():
    assert {p.stem for p in (FIXTURES / "refusals").glob("*.cat001")} == set(REFUSED)


def test_an_edited_twin_is_refused():
    text = (FIXTURES / "ssr_plot.parsed.json").read_text()
    twin = json.loads(text)
    twin["records"][0]["items"]["I001/010"]["owner"] = "somebody"
    with pytest.raises(Cat001ParseError, match="does not agree with the octets"):
        adapter().to_cdm(twin)
    twin = json.loads(text)
    twin["records"][0]["items"]["I001/010"]["sic"] = 0x28
    with pytest.raises(Cat001ParseError):
        adapter().to_cdm(twin)
    twin = json.loads(text)
    twin["records"][0]["profile"] = "track"
    with pytest.raises(Cat001ParseError):
        adapter().to_cdm(twin)
    with pytest.raises(Cat001ParseError, match="not a reading"):
        adapter().to_cdm({"block": {}})


def test_egress_refuses_what_it_did_not_make():
    entity, event = one("track_confirmed", sensor_position=SITE)
    with pytest.raises(Cat001ParseError, match="no Entity among them"):
        adapter().from_cdm([event])
    foreign = entity.model_copy(update={
        "source": entity.source.model_copy(update={"adapter": "cat048"})})
    with pytest.raises(Cat001ParseError, match="did not come from this adapter"):
        adapter().from_cdm([foreign])
    with pytest.raises(Cat001ParseError, match="no longer carries its record"):
        adapter().from_cdm([entity.model_copy(update={"residual": None})])
    for change in ({"position": Position(lat=57.5, lon=22.5,
                                         position_source=PositionSource.MANUAL)},
                   {"position": None}, {"kinematics": Kinematics(speed_mps=1.0)}):
        with pytest.raises(Cat001ParseError, match="its own record does not give"):
            adapter().from_cdm([entity.model_copy(update=change)])


def test_a_held_record_of_the_wrong_kind_is_not_written():
    record = CAT001.parse_block(octets_of("ssr_plot"))["records"][0]
    with pytest.raises(Cat001ParseError):
        CAT001.build_block([{**record, "profile": "track"}])
