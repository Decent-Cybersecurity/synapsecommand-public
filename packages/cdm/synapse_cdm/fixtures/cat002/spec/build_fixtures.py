#!/usr/bin/env python3
"""Build the CAT002 fixture set. THE SOURCE OF TRUTH FOR BOTH ARTEFACTS.

    python build_fixtures.py                      # from the directory this file is in
    python -m synapse_cdm.harness --adapter cat002 --update-golden   # then READ it

Edit this file, never the `.cat002` octets and never the `.parsed.json` twins: a record's FSPEC and
its block's LEN are both functions of the contents.

EVERYTHING IS SYNTHETIC
-----------------------
No recorded ASTERIX traffic and no real radar. SAC 0x25 is listed with an empty country cell in the
allocation tables pinned at `../../cat021/spec/sac_pin.json`; `../../cat048/README.md` holds the
evidence.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
FIXTURES = HERE.parent.parent
sys.path.insert(0, str(FIXTURES.parent.parent.parent))

from synapse_cdm.adapters.cat002_codec import CAT002, FORMS  # noqa: E402

SAC, RADAR, RADAR_SECOND = 0x25, 0x01, 0x02

#: 06:00:00 UTC in 1/128 s.
TOD_0600 = 6 * 3600 * 128

#: §5.2's own length for every item whose length is one number, in octets.
ITEM_OCTETS: dict[str, int] = {
    "I002/000": 1, "I002/010": 2, "I002/020": 1, "I002/030": 3, "I002/041": 2, "I002/090": 2,
    "I002/100": 8,
}

# ------------------------------------------------------------------------- the item builders


def raw(**values: float) -> dict:
    return {f"{name}_raw": FORMS[name].to_raw(value) for name, value in values.items()}


def at(seconds: float) -> dict:
    """I002/030 that many seconds after 06:00:00."""
    return {"time_of_day_raw": TOD_0600 + round(seconds * 128)}


def count(ident: int, counter: int, aerial: int = 0) -> dict:
    return {"aerial": aerial, "ident": ident, "counter": counter}


def window(rho_start: float, rho_end: float, theta_start: float, theta_end: float) -> dict:
    return raw(rho_start=rho_start, rho_end=rho_end, theta_start=theta_start, theta_end=theta_end)


def sequence(*pairs: tuple[str, dict]) -> dict:
    """An RFS field holding the given items in the given order."""
    return {"fields": [{"frn": CAT002.by_ref(ref).frn, "ref": ref, "item": item}
                       for ref, item in pairs]}


# -------------------------------------------------------------------------- records and blocks


def record(items: dict, *, padding: int = 0) -> dict:
    fspec = CAT002.write_fspec(sorted(CAT002.by_ref(ref).frn for ref in items))
    for _ in range(padding):
        fspec = fspec[:-1] + bytes([fspec[-1] | 0x01, 0x00])
    return {"fspec": fspec.hex(), "items": items}


def block(*records: dict) -> bytes:
    return CAT002.build_block(list(records))


def raw_block(body: bytes, *, category: int = 2, length: int | None = None) -> bytes:
    """Octets the encoder would refuse to write."""
    stated = len(body) + 3 if length is None else length
    return bytes([category]) + stated.to_bytes(2, "big") + body


def message(message_type: int, **items) -> dict:
    """A source, a type and a time, and then whatever `items` states or replaces."""
    return {"I002/010": {"sac": SAC, "sic": RADAR}, "I002/000": {"message_type": message_type},
            "I002/030": at(0)} | items


def sector(number: int, **items) -> dict:
    return message(2, **{"I002/020": {"sector_raw": number}} | items)


def without(items: dict, *refs: str) -> dict:
    return {ref: item for ref, item in items.items() if ref not in refs}


# --------------------------------------------------------------------------------- the sets


def fixtures() -> dict[str, bytes]:
    blind = window(20.0, 60.0, 90.0, 135.0)
    fullest = {
        "I002/041": raw(rotation_period=12.0), "I002/050": {"values": [64, 3]},
        "I002/060": {"values": [17]},
        "I002/070": {"counters": [count(1, 210), count(2, 640), count(3, 1023, aerial=1)]},
        "I002/090": raw(range_error=-0.0625, azimuth_error=0.087890625),
        "I002/080": {"values": [70]}}
    return {
        "north_marker": block(record(message(1, **{"I002/041": raw(rotation_period=4.0)}))),
        "south_marker": block(record(message(3))),
        "sector_crossing": block(record(sector(64))),
        "sector_zero_with_every_count": block(record(sector(0, **fullest))),
        "one_antenna_turn": block(
            record(message(1)), *(record(sector(n * 64, **{"I002/030": at(n)})) for n in range(4)),
            record(message(3, **{"I002/030": at(2)}))),
        "blind_zone_filtering_on": block(record(message(8, **{"I002/100": blind}))),
        # The window is compulsory only when the filtering starts.
        "blind_zone_filtering_off": block(record(message(9)), record(message(9, **{
            "I002/030": at(1), "I002/100": blind}))),
        "marker_without_a_time": block(record(without(message(1), "I002/030"))),
        "message_type_not_defined": block(record(message(4, **{"I002/080": {"values": [2]}})),
                                          record(message(200))),
        "plot_category_not_defined": block(record(message(1, **{
            "I002/070": {"counters": [count(1, 0), count(0, 5), count(31, 7)]}}))),
        "warnings_none_reserved_and_application": block(
            record(message(1, **{"I002/080": {"values": [0]}})),
            record(message(3, **{"I002/080": {"values": [5, 64, 127]}}))),
        # Each restricted item in a message §5.3.2 keeps it out of.
        "items_in_the_wrong_message": block(
            record(message(9, **{"I002/020": {"sector_raw": 7}} | fullest)),
            record(sector(64, **fullest))),
        "items_in_a_random_sequence": block(record(without(message(
            2, RFS=sequence(("I002/030", at(3)), ("I002/020", {"sector_raw": 32}),
                            ("I002/010", {"sac": SAC, "sic": RADAR}))), "I002/010", "I002/030"))),
        "every_item_in_one_record": block(record(sector(0, **fullest, **{
            "I002/100": blind, "SP": {"length": 3, "contents": "cafe"}, "RFS": sequence()}))),
        "values_at_the_field_limits": block(record(sector(0, **{
            "I002/041": {"rotation_period_raw": 0xFFFF},
            "I002/090": {"range_error_raw": 0x80, "azimuth_error_raw": 0x7F},
            "I002/100": {"rho_start_raw": 0, "rho_end_raw": 0xFFFF, "theta_start_raw": 0xFFFF,
                         "theta_end_raw": 0}}))),
        "two_radars_one_block": block(record(message(1)), record(message(1, **{
            "I002/010": {"sac": SAC, "sic": RADAR_SECOND}}))),
        "stamped_before_midnight": block(record(message(1, **{
            "I002/030": {"time_of_day_raw": (24 * 3600 - 10) * 128}}))),
        # A second FSPEC octet that states nothing: longer than necessary, and legal.
        "fspec_longer_than_necessary": block(record(message(1), padding=1)),
    }


def refusals() -> dict[str, bytes]:
    whole = block(record(message(1)))
    head = bytes([SAC, RADAR, 0x01])
    return {
        "wrong_category": raw_block(whole[3:], category=34),
        "length_disagrees_with_buffer": raw_block(whole[3:], length=len(whole) + 1),
        "no_record_in_the_block": raw_block(b""),
        "missing_data_source_identifier": block(record(without(message(1), "I002/010"))),
        "missing_message_type": block(record(without(message(1), "I002/000"))),
        "sector_crossing_without_a_sector": block(record(message(2))),
        "filtering_activated_without_a_window": block(record(message(8))),
        "item_runs_past_the_block": whole[:1] + (len(whole) - 1).to_bytes(2, "big") + whole[3:-1],
        "fspec_of_a_third_octet": raw_block(bytes([0xC1, 0x01, 0x80]) + head),
        "spare_frn_12": raw_block(bytes([0xC1, 0x08]) + head + bytes([0x00])),
        "plot_counts_of_no_counters": raw_block(bytes([0xC1, 0x80]) + head + bytes([0x00])),
        "time_of_day_of_a_whole_day": block(record(message(1, **{
            "I002/030": {"time_of_day_raw": 24 * 3600 * 128}}))),
        "random_sequence_repeats_the_records_item": raw_block(
            bytes([0xC1, 0x02]) + head + bytes([1, 2, 3])),
        "random_sequence_names_a_spare_number": raw_block(
            bytes([0xC1, 0x02]) + head + bytes([1, 12, 0])),
        "special_field_of_length_zero": raw_block(bytes([0xC1, 0x04]) + head + bytes([0x00])),
    }


def malformed() -> dict[str, bytes]:
    whole = block(record(message(1)))
    return {"truncated_payload": whole[:len(whole) // 2],
            "declared_length_longer_than_the_block": raw_block(whole[3:], length=0xFFFF)}


def check_layouts() -> None:
    """Every encoder emits the octet count §5.2 states for its item, in the fullest record here."""
    parsed = CAT002.parse_block(fixtures()["every_item_in_one_record"])["records"][0]["item_octets"]
    lengths = {ref: len(octets) // 2 for ref, octets in parsed.items()}
    wrong = {ref: (lengths[ref], stated) for ref, stated in ITEM_OCTETS.items()
             if lengths[ref] != stated}
    absent = {item.ref for item in CAT002.items} - set(lengths)
    if wrong or absent:
        raise AssertionError(f"encoder and §5.2 disagree on octets (emitted, stated): {wrong}; "
                             f"not in the fullest record: {sorted(absent)}")


def main() -> None:
    check_layouts()
    for name, octets in fixtures().items():
        (FIXTURES / f"{name}.cat002").write_bytes(octets)
        (FIXTURES / f"{name}.parsed.json").write_text(
            json.dumps(CAT002.parse_block(octets), indent=2, sort_keys=True) + "\n")
    for directory, payloads in (("refusals", refusals()), ("malformed", malformed())):
        (FIXTURES / directory).mkdir(exist_ok=True)
        for name, octets in payloads.items():
            (FIXTURES / directory / f"{name}.cat002").write_bytes(octets)
    print(f"wrote {len(fixtures())} fixtures, {len(refusals())} refusals and "
          f"{len(malformed())} malformed payloads into {FIXTURES}")


if __name__ == "__main__":
    main()
