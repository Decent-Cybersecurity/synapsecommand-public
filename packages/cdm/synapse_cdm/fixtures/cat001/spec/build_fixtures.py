#!/usr/bin/env python3
"""Build the CAT001 fixture set. THE SOURCE OF TRUTH FOR BOTH ARTEFACTS.

    python build_fixtures.py                      # from the directory this file is in
    python -m synapse_cdm.harness --adapter cat001 --update-golden   # then READ it

Edit this file, never the `.cat001` octets and never the `.parsed.json` twins: a record's FSPEC and
its block's LEN are both functions of the contents.

EVERYTHING IS SYNTHETIC
-----------------------
No recorded ASTERIX traffic, no real radar and no real flight. SAC 0x25 is listed with an empty
country cell in the allocation tables pinned at `../../cat021/spec/sac_pin.json`;
`../../cat048/README.md` holds the evidence.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
FIXTURES = HERE.parent.parent
sys.path.insert(0, str(FIXTURES.parent.parent.parent))

from synapse_cdm.adapters.cat001_codec import CAT001, FORMS, PROFILES, TIME_PERIOD_S  # noqa: E402

SAC, RADAR, RADAR_SECOND = 0x25, 0x01, 0x02

#: §5.2's own length for every item whose length is one number, in octets.
ITEM_OCTETS: dict[str, int] = {
    "I001/010": 2, "I001/040": 4, "I001/042": 4, "I001/050": 2, "I001/060": 2, "I001/070": 2,
    "I001/080": 2, "I001/090": 2, "I001/100": 4, "I001/120": 1, "I001/131": 1, "I001/141": 2,
    "I001/150": 1, "I001/161": 2, "I001/200": 4,
}

# ------------------------------------------------------------------------- the item builders


def raw(**values: float) -> dict:
    return {f"{name}_raw": FORMS[name].to_raw(value) for name, value in values.items()}


def station(sic: int = RADAR) -> dict:
    return {"sac": SAC, "sic": sic}


def at(hours: int, minutes: int, seconds: float) -> dict:
    """I001/141 for a UTC time of day: what is left of it after whole runs of 512 s."""
    return raw(truncated_time=(hours * 3600 + minutes * 60 + seconds) % TIME_PERIOD_S)


def report(typ: int, detection: int, **first) -> dict:
    return {"first_part": {"typ": typ, "sim": 0, "ssr_psr": detection, "ant": 0, "spi": 0,
                           "rab": 0} | first}


def extent(**fields) -> dict:
    return {"first_extent": {"tst": 0, "ds": 0, "me": 0, "mi": 0, "spare_3_2": 0} | fields}


def code(octal: str, **flags) -> dict:
    return {"v": 0, "g": 0, "l": 0, "spare_13": 0, "code": int(octal, 8)} | flags


def confidence(quality: int, spare: int = 0) -> dict:
    return {"spare_16_13": spare, "quality": quality}


def height(flight_level: float, **flags) -> dict:
    return {"v": 0, "g": 0} | raw(height=flight_level) | flags


def status(**first) -> dict:
    return {"first_part": {"con": 0, "rad": 1, "man": 0, "dou": 0, "rdpc": 0, "spare_3": 0,
                           "gho": 0} | first}


def last_report(spare: int = 0) -> dict:
    return status() | {"first_extent": {"tre": 1, "spare_7_2": spare}}


def special(contents: str) -> dict:
    return {"length": 1 + len(contents) // 2, "contents": contents}


def sequence(profile: str, *pairs: tuple[str, dict]) -> dict:
    """An RFS field holding the given items in the given order."""
    numbers = {item.ref: item.frn for item in PROFILES[profile].items}
    return {"fields": [{"frn": numbers[ref], "ref": ref, "item": item} for ref, item in pairs]}


# -------------------------------------------------------------------------- records and blocks


def record(items: dict, *, padding: int = 0) -> dict:
    profile = "track" if items["I001/020"]["first_part"]["typ"] else "plot"
    category = PROFILES[profile]
    fspec = category.write_fspec(sorted(category.by_ref(ref).frn for ref in items))
    for _ in range(padding):
        fspec = fspec[:-1] + bytes([fspec[-1] | 0x01, 0x00])
    return {"profile": profile, "fspec": fspec.hex(), "items": items}


def block(*records: dict) -> bytes:
    return CAT001.build_block(list(records))


def raw_block(body: bytes, *, category: int = 1, length: int | None = None) -> bytes:
    """Octets the encoder would refuse to write."""
    stated = len(body) + 3 if length is None else length
    return bytes([category]) + stated.to_bytes(2, "big") + body


def plot(detection: int = 2, **items) -> dict:
    """A plot 48 NM out on 090 degrees at 06:14:50, and then whatever `items` states or replaces."""
    return {"I001/010": station(), "I001/020": report(0, detection),
            "I001/040": raw(rho=48.0, theta=90.0), "I001/141": at(6, 14, 50)} | items


def ssr_plot(**items) -> dict:
    return plot(**{"I001/070": code("2354"), "I001/090": height(350.0)} | items)


def track(detection: int = 3, **items) -> dict:
    """A track with a number and a calculated position, and then whatever `items` states."""
    return {"I001/010": station(), "I001/020": report(1, detection),
            "I001/161": {"track_plot_number": 417}, "I001/042": raw(x=33.9375, y=-33.9375),
            "I001/141": at(6, 14, 50)} | items


def without(items: dict, *refs: str) -> dict:
    return {ref: item for ref, item in items.items() if ref not in refs}


# --------------------------------------------------------------------------------- the sets


def fixtures() -> dict[str, bytes]:
    full_track = track(**{
        "I001/040": raw(rho=48.0, theta=135.0),
        "I001/200": raw(speed=0.125, heading=270.0),
        "I001/070": code("2354"), "I001/090": height(350.0), "I001/130": {"values": [5, 96, 1]},
        "I001/131": raw(power=-71.0), "I001/120": raw(doppler=-0.0625),
        "I001/170": status(man=1), "I001/210": {"values": [112]}, "I001/050": code("0041"),
        "I001/080": confidence(0b100000000001), "I001/060": confidence(0b000000000100),
        "I001/100": {"v": 0, "g": 0, "spare_30_29": 0, "gray": 0b010100001010,
                     "spare_16_13": 0, "quality": 0b000001000000},
        "I001/030": {"values": [65]}, "SP": special("CAFE"),
        "I001/150": {"xa": 1, "spare_7": 0, "xc": 0, "spare_5_4": 0, "x2": 1, "spare_2_1": 0}})
    return {
        # ................................................................................. plots
        "ssr_plot": block(record(ssr_plot())),
        "primary_plot": block(record(plot(1, **{
            "I001/130": {"values": [18]}, "I001/120": raw(doppler=0.09375),
            "I001/131": raw(power=-88.0)}))),
        "combined_plot": block(record(ssr_plot(**{
            "I001/020": report(0, 3, ant=1, spi=1) | extent(mi=1)}))),
        "every_plot_item": block(record(ssr_plot(**{
            "I001/020": report(0, 3), "I001/130": {"values": [5, 96, 1]},
            "I001/050": code("0041"), "I001/120": raw(doppler=-0.0625),
            "I001/131": raw(power=-71.0), "I001/080": confidence(0b100000000001),
            "I001/100": {"v": 1, "g": 1, "spare_30_29": 0, "gray": 0b010100001010,
                         "spare_16_13": 0, "quality": 0b111111111111},
            "I001/060": confidence(0b000000000100), "I001/030": {"values": [1, 64]},
            "I001/150": {"xa": 0, "spare_7": 0, "xc": 1, "spare_5_4": 0, "x2": 0, "spare_2_1": 0},
            "SP": special("0102")}))),
        "plot_without_a_time": block(record(without(ssr_plot(), "I001/141"))),
        "plot_with_a_code_not_validated": block(record(ssr_plot(**{
            "I001/070": code("7777", v=1, g=1), "I001/090": height(350.0, v=1)}))),
        "simulated_test_target": block(record(ssr_plot(**{
            "I001/020": report(0, 2, sim=1) | extent(tst=1)}))),
        "fixed_transponder": block(record(ssr_plot(**{
            "I001/020": report(0, 2, rab=1), "I001/090": height(0.0)}))),
        "warnings_defined_and_not": block(record(plot(1, **{
            "I001/030": {"values": [6, 40, 82, 100]}}))),
        # One emergency statement each, and the same position in all four.
        "every_emergency_statement": block(*(record(ssr_plot(**{
            "I001/070": code(octal), "I001/020": report(0, 2) | extent(**bits)}))
            for octal, bits in (("7500", {"ds": 1}), ("7600", {"ds": 2}), ("7700", {"ds": 3}),
                                ("2354", {"me": 1})))),
        # ................................................................................ tracks
        "track_confirmed": block(record(track(**{
            "I001/040": raw(rho=48.0, theta=135.0), "I001/200": raw(speed=0.125, heading=270.0),
            "I001/070": code("2354"), "I001/090": height(350.0)}))),
        "track_with_smoothed_codes": block(record(track(0, **{
            "I001/070": code("2354", l=1), "I001/050": code("0041", l=1),
            "I001/170": status()}))),
        # §5.4.2.4 recommendation 3: with no detection the polar item is a calculated position.
        "track_not_detected_in_the_last_scan": block(record(without(track(0, **{
            "I001/040": raw(rho=48.0, theta=135.0), "I001/090": height(350.0)}), "I001/042"))),
        "track_in_every_doubt": block(record(track(1, **{
            "I001/170": status(con=1, rad=0, man=1, dou=1, rdpc=1, gho=1)}))),
        "track_cancelled": block(record(without(track(0, **{
            "I001/170": last_report()}), "I001/042"))),
        "every_track_item": block(record(full_track)),
        "track_values_at_the_field_limits": block(record(track(**{
            "I001/040": {"rho_raw": 0xFFFF, "theta_raw": 0xFFFF},
            "I001/042": {"x_raw": 0x8000, "y_raw": 0x7FFF},
            "I001/200": {"speed_raw": 0xFFFF, "heading_raw": 0xFFFF},
            "I001/090": {"v": 0, "g": 0, "height_raw": 0x3FD8},
            "I001/131": {"power_raw": 0x80}, "I001/120": {"doppler_raw": 0x80},
            "I001/161": {"track_plot_number": 0xFFFF}}))),
        # ............................................................................ the block
        "plot_and_track_in_one_block": block(record(ssr_plot()), record(full_track)),
        # §5.3.2.1: the source once for a sequence, and again when it changes.
        "source_stated_once_for_a_sequence": block(
            record(ssr_plot()), record(without(plot(1), "I001/010")),
            record(ssr_plot(**{"I001/010": station(RADAR_SECOND)})),
            record(without(track(), "I001/010"))),
        "items_in_a_random_sequence": block(
            record(plot(RFS=sequence("plot", ("I001/090", height(350.0)),
                                     ("I001/070", code("2354")), ("I001/030", {"values": [64]})))),
            # The first record's source arrives in the field too, and the second inherits it.
            record(without(ssr_plot(), "I001/010"))),
        "every_item_that_can_be_sequenced": block(record({
            "I001/020": report(0, 3), "RFS": sequence("plot", *(
                (ref, item) for ref, item in ssr_plot(**{
                    "I001/150": {"xa": 1, "spare_7": 0, "xc": 0, "spare_5_4": 0, "x2": 0,
                                 "spare_2_1": 0}}).items() if ref != "I001/020"))})),
        "random_sequence_of_no_fields": block(record(plot(1, RFS=sequence("plot")))),
        # Every spare bit of every item that has one.
        "spare_bits_nonzero": block(
            record(ssr_plot(**{
                "I001/020": report(0, 2) | extent(spare_3_2=0b11),
                "I001/070": code("2354", spare_13=1), "I001/050": code("0041", spare_13=1),
                "I001/080": confidence(1, 0b1111), "I001/060": confidence(1, 0b1111),
                "I001/100": {"v": 0, "g": 0, "spare_30_29": 0b11, "gray": 0b010100001010,
                             "spare_16_13": 0b1111, "quality": 1},
                "I001/150": {"xa": 1, "spare_7": 1, "xc": 0, "spare_5_4": 0b11, "x2": 0,
                             "spare_2_1": 0b11}})),
            record(track(**{"I001/170": status(spare_3=1) | {
                "first_extent": {"tre": 0, "spare_7_2": 0b111111}}}))),
        # A second FSPEC octet that states nothing: longer than necessary, and legal.
        "fspec_longer_than_necessary": block(record(ssr_plot(), padding=1)),
    }


def refusals() -> dict[str, bytes]:
    whole = block(record(ssr_plot()))
    source, polar = bytes([SAC, RADAR]), bytes([0x18, 0x00, 0x40, 0x00])
    primary, number = bytes([0x10]), bytes([0x01, 0xA1])
    return {
        "wrong_category": raw_block(whole[3:], category=48),
        "length_disagrees_with_buffer": raw_block(whole[3:], length=len(whole) + 1),
        "no_record_in_the_block": raw_block(b""),
        "missing_target_report_descriptor": raw_block(bytes([0xA0]) + source + polar),
        "descriptor_past_the_block": raw_block(bytes([0xE0]) + source),
        "descriptor_of_a_third_octet": raw_block(
            bytes([0xE0]) + source + bytes([0x21, 0x01, 0x00]) + polar),
        "first_record_without_a_source": block(record(without(ssr_plot(), "I001/010"))),
        "plot_without_a_measured_position": block(record(without(ssr_plot(), "I001/040"))),
        "track_without_a_number": block(record(without(track(), "I001/161"))),
        "track_without_a_position": block(record(without(track(), "I001/042"))),
        "item_runs_past_the_block": whole[:1] + (len(whole) - 1).to_bytes(2, "big") + whole[3:-1],
        "plot_fspec_of_a_fourth_octet": raw_block(
            bytes([0xE1, 0x01, 0x01, 0x80]) + source + primary + polar + bytes([0x80])),
        "track_fspec_of_a_fifth_octet": raw_block(
            bytes([0xF1, 0x01, 0x01, 0x01, 0x80]) + source + bytes([0x90]) + number + polar),
        "plot_spare_frn_16": raw_block(
            bytes([0xE1, 0x01, 0x40]) + source + primary + polar + bytes([0x00])),
        "track_frn_23": raw_block(
            bytes([0xF1, 0x01, 0x01, 0x40]) + source + bytes([0x90]) + number + polar
            + bytes([0x00])),
        "random_sequence_repeats_an_item": raw_block(
            bytes([0xE1, 0x01, 0x02]) + source + primary + polar
            + bytes([2, 4, 0, 1, 4, 0, 1])),
        "random_sequence_repeats_the_records_item": raw_block(
            bytes([0xE1, 0x01, 0x02]) + source + primary + polar + bytes([1, 3]) + polar),
        "random_sequence_inside_itself": raw_block(
            bytes([0xE1, 0x01, 0x02]) + source + primary + polar + bytes([1, 21, 0])),
        "random_sequence_holds_a_special_purpose_field": raw_block(
            bytes([0xE1, 0x01, 0x02]) + source + primary + polar + bytes([1, 20, 1])),
        "random_sequence_names_a_spare_number": raw_block(
            bytes([0xE1, 0x01, 0x02]) + source + primary + polar + bytes([1, 17, 0])),
        "random_sequence_shorter_than_its_count": raw_block(
            bytes([0xE1, 0x01, 0x02]) + source + primary + polar + bytes([2, 4, 0, 1])),
        "random_sequence_item_past_the_block": raw_block(
            bytes([0xE1, 0x01, 0x02]) + source + primary + polar + bytes([1, 4, 0])),
        "special_field_of_length_zero": raw_block(
            bytes([0xE1, 0x01, 0x04]) + source + primary + polar + bytes([0x00])),
    }


def malformed() -> dict[str, bytes]:
    whole = block(record(ssr_plot()))
    return {"truncated_payload": whole[:len(whole) // 2],
            "declared_length_longer_than_the_block": raw_block(whole[3:], length=0xFFFF)}


def check_layouts() -> None:
    """Every encoder emits the octet count §5.2 states for its item, in the fullest records here."""
    sets = fixtures()
    for name, profile in (("every_plot_item", "plot"), ("every_track_item", "track")):
        parsed = CAT001.parse_block(sets[name])["records"][0]["item_octets"]
        lengths = {ref: len(octets) // 2 for ref, octets in parsed.items()}
        wrong = {ref: (lengths[ref], stated) for ref, stated in ITEM_OCTETS.items()
                 if ref in lengths and lengths[ref] != stated}
        absent = {item.ref for item in PROFILES[profile].items} - set(lengths) - {"RFS"}
        if wrong or absent:
            raise AssertionError(f"{name}: encoder and §5.2 disagree on octets (emitted, stated): "
                                 f"{wrong}; not present: {sorted(absent)}")


def main() -> None:
    check_layouts()
    for name, octets in fixtures().items():
        (FIXTURES / f"{name}.cat001").write_bytes(octets)
        (FIXTURES / f"{name}.parsed.json").write_text(
            json.dumps(CAT001.parse_block(octets), indent=2, sort_keys=True) + "\n")
    for directory, payloads in (("refusals", refusals()), ("malformed", malformed())):
        (FIXTURES / directory).mkdir(exist_ok=True)
        for name, octets in payloads.items():
            (FIXTURES / directory / f"{name}.cat001").write_bytes(octets)
    print(f"wrote {len(fixtures())} fixtures, {len(refusals())} refusals and "
          f"{len(malformed())} malformed payloads into {FIXTURES}")


if __name__ == "__main__":
    main()
