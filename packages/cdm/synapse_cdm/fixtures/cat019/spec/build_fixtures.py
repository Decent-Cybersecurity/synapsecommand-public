#!/usr/bin/env python3
"""Build the CAT019 fixture set. THE SOURCE OF TRUTH FOR BOTH ARTEFACTS.

    python build_fixtures.py                      # from the directory this file is in
    python -m synapse_cdm.harness --adapter cat019 --update-golden   # then READ it

Edit this file, never the `.cat019` octets and never the `.parsed.json` twins: a record's FSPEC and
its block's LEN are both functions of the contents.

EVERYTHING IS SYNTHETIC
-----------------------
No recorded ASTERIX traffic and no real system. SAC 0x25 is listed with an empty country cell in the
allocation tables pinned at `../../cat021/spec/sac_pin.json`; `../../cat048/README.md` holds the
evidence. The reference point is in the Gulf of Riga, where no multilateration system stands.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
FIXTURES = HERE.parent.parent
sys.path.insert(0, str(FIXTURES.parent.parent.parent))

from synapse_cdm.adapters.cat019_codec import CAT019, FORMS                 # noqa: E402

SAC, SIC, SIC_SECOND = 0x25, 0x25, 0x26
CYCLE, PERIODIC, EVENT = 1, 2, 3

TOD_0600 = 6 * 3600 * 128
TOD_0615 = TOD_0600 + 15 * 60 * 128
TOD_2359_50 = (24 * 3600 - 10) * 128

#: §5.2's own length for every item whose length is one number, in octets.
ITEM_OCTETS: dict[str, int] = {
    "I019/000": 1, "I019/010": 2, "I019/140": 3, "I019/550": 1, "I019/551": 1, "I019/600": 8,
    "I019/610": 2, "I019/620": 1,
}

# ------------------------------------------------------------------------- the item builders


def source(sic: int = SIC) -> dict:
    return {"sac": SAC, "sic": sic}


def status(nogo: int = 0, *, ovl: int = 0, tsv: int = 0, ttf: int = 0, spare: int = 0) -> dict:
    return {"nogo": nogo, "ovl": ovl, "tsv": tsv, "ttf": ttf, "spare_3_1": spare}


def processors(*pairs: tuple[int, int]) -> dict:
    """(exec, good) for TP 1 to TP 4."""
    return {"processors": [{"exec": e, "good": g} for e, g in pairs]}


def sensor(number: int, *, rx: int = 1, tx1030: int = 0, tx1090: int = 0, good: int = 1,
           online: int = 1, spare: tuple[int, int, int] = (0, 0, 0)) -> dict:
    return {"rs_identification": number, "spare_8": spare[0], "receiver_1090": rx,
            "transmitter_1030": tx1030, "transmitter_1090": tx1090, "good": good,
            "online": online, "spare_2": spare[1], "spare_1": spare[2]}


def sensors(*groups: dict) -> dict:
    return {"rep": len(groups), "sensors": list(groups)}


def transponders(*pairs: tuple[int, int], spare: tuple[int, int] = (0, 0)) -> dict:
    return {"octets": [{"first": a, "spare_6_5": spare[0], "second": b, "spare_2": spare[1]}
                       for a, b in pairs]}


def point(lat: float, lon: float) -> dict:
    return {"latitude_raw": FORMS["latitude"].to_raw(lat),
            "longitude_raw": FORMS["longitude"].to_raw(lon)}


def height(metres: float) -> dict:
    return {"height_raw": FORMS["height"].to_raw(metres)}


def explicit(contents: str) -> dict:
    return {"length": 1 + len(contents) // 2, "contents": contents}


# -------------------------------------------------------------------------- records and blocks


def record(items: dict, *, padding: int = 0) -> dict:
    fspec = CAT019.write_fspec(sorted(CAT019.by_ref(ref).frn for ref in items))
    for _ in range(padding):
        fspec = fspec[:-1] + bytes([fspec[-1] | 0x01, 0x00])
    return {"fspec": fspec.hex(), "items": items}


def block(*records: dict) -> bytes:
    return CAT019.build_block(list(records))


def raw_block(body: bytes, *, category: int = 19, length: int | None = None) -> bytes:
    """Octets the encoder would refuse to write."""
    stated = len(body) + 3 if length is None else length
    return bytes([category]) + stated.to_bytes(2, "big") + body


def message(message_type: int, **items) -> dict:
    """The mandatory items of Table 2, and then whatever `items` states or replaces."""
    out = {"I019/010": source(), "I019/000": {"message_type": message_type},
           "I019/140": {"time_of_day_raw": TOD_0600}}
    if message_type in (PERIODIC, EVENT):
        out["I019/550"] = status()
    return out | items


def periodic(**items) -> dict:
    """A periodic status with every part of the system stated."""
    return message(PERIODIC, **{
        "I019/551": processors((1, 1), (0, 1), (0, 0), (0, 0)),
        "I019/552": sensors(sensor(1, tx1030=1, tx1090=1), sensor(2), sensor(3, good=0, online=0)),
        "I019/553": transponders((3, 1)),
        "I019/600": point(57.5, 22.5), "I019/610": height(12.25),
        "I019/620": {"undulation_raw": 20}} | items)


def every_item() -> dict:
    return periodic(**{"RE": explicit("80DEADBEEF"), "SP": explicit("0102")})


# --------------------------------------------------------------------------------- the sets


def fixtures() -> dict[str, bytes]:
    return {
        "periodic_status": block(record(periodic())),
        "every_item_in_one_record": block(record(every_item())),
        "start_of_update_cycle": block(record(message(CYCLE))),
        "event_triggered_degraded": block(record(message(EVENT, **{
            "I019/550": status(1), "I019/552": sensors(sensor(3, good=0, online=0))}))),
        "nogo_and_every_status_bit": block(record(message(EVENT, **{
            "I019/550": status(2, ovl=1, tsv=1, ttf=1)}))),
        "release_status_undefined": block(record(message(PERIODIC, **{"I019/550": status(3)}))),
        "processor_not_used_in_the_system": block(record(message(PERIODIC, **{
            "I019/551": processors((1, 0), (0, 1), (1, 1), (0, 0))}))),
        "five_reference_transponders": block(record(message(PERIODIC, **{
            "I019/553": transponders((3, 2), (1, 3), (3, 0))}))),
        "reference_point_without_height": block(record(message(PERIODIC, **{
            "I019/600": point(57.5, 22.5)}))),
        "height_without_undulation": block(record(message(PERIODIC, **{
            "I019/600": point(57.5, 22.5), "I019/610": height(-3.75)}))),
        "undulation_with_bit_8_set": block(record(periodic(**{
            "I019/620": {"undulation_raw": 0xE0}}))),
        "height_and_no_reference_point": block(record(message(PERIODIC, **{
            "I019/610": height(12.25), "I019/620": {"undulation_raw": 20}}))),
        "southern_and_western_limits": block(record(periodic(**{
            "I019/600": point(-90.0, -180.0), "I019/610": height(-8192.0),
            "I019/620": {"undulation_raw": 127}}))),
        "reference_point_in_an_event_message": block(record(message(EVENT, **{
            "I019/600": point(57.5, 22.5), "I019/610": height(12.25),
            "I019/620": {"undulation_raw": 20}}))),
        "undefined_message_type": block(record(message(9))),
        "no_time_of_day": block(record({
            ref: item for ref, item in periodic().items() if ref != "I019/140"})),
        "stamped_before_midnight": block(record(message(CYCLE, **{
            "I019/140": {"time_of_day_raw": TOD_2359_50}}))),
        "two_systems_one_block": block(
            record(periodic()),
            record(message(EVENT, **{"I019/010": source(SIC_SECOND), "I019/550": status(1),
                                     "I019/140": {"time_of_day_raw": TOD_0615}}))),
        "two_messages_at_one_instant": block(
            record(message(CYCLE)), record(message(EVENT, **{"I019/550": status(ovl=1)}))),
        "zero_items_an_encoder_should_omit": block(record(message(PERIODIC, **{
            "I019/551": processors((0, 0), (0, 0), (0, 0), (0, 0)),
            "I019/552": sensors(sensor(0, rx=0, good=0, online=0)),
            "I019/553": transponders((0, 0))}))),
        # Every spare bit set, in every item that has one.
        "spare_bits_nonzero": block(record(message(PERIODIC, **{
            "I019/550": status(spare=0b111),
            "I019/552": sensors(sensor(1, spare=(1, 1, 1))),
            "I019/553": transponders((3, 3), spare=(0b11, 1))}))),
        # A second FSPEC octet that states nothing: longer than necessary, and legal.
        "fspec_longer_than_necessary": block(record(message(CYCLE), padding=1)),
        "reserved_and_special_fields_carried": block(record(message(CYCLE, **{
            "RE": explicit("80DEADBEEF"), "SP": explicit("")}))),
    }


def refusals() -> dict[str, bytes]:
    whole = block(record(periodic()))
    head = bytes([SAC, SIC])
    return {
        "wrong_category": raw_block(whole[3:], category=34),
        "length_disagrees_with_buffer": raw_block(whole[3:], length=len(whole) + 1),
        "no_record_in_the_block": raw_block(b""),
        "missing_data_source_identifier": raw_block(bytes([0x40, 0x01])),
        "missing_message_type": raw_block(bytes([0x80]) + head),
        "periodic_status_without_a_status": block(record({
            ref: item for ref, item in periodic().items() if ref != "I019/550"})),
        "event_status_without_a_status": block(record({
            ref: item for ref, item in message(EVENT).items() if ref != "I019/550"})),
        "item_runs_past_the_block": whole[:1] + (len(whole) - 1).to_bytes(2, "big") + whole[3:-1],
        "fspec_of_a_third_octet": raw_block(bytes([0xC1, 0x01, 0x00]) + head + bytes([0x01])),
        "spare_frn_11": raw_block(bytes([0xC1, 0x10]) + head + bytes([0x01])),
        "spare_frn_12": raw_block(bytes([0xC1, 0x08]) + head + bytes([0x01])),
        "latitude_beyond_the_pole": block(record(message(CYCLE, **{"I019/600": {
            "latitude_raw": FORMS["latitude"].to_raw(90.0) + 1,
            "longitude_raw": FORMS["longitude"].to_raw(22.5)}}))),
        "longitude_of_exactly_180": block(record(message(CYCLE, **{"I019/600": {
            "latitude_raw": FORMS["latitude"].to_raw(57.5), "longitude_raw": 1 << 30}}))),
        "time_of_day_of_a_whole_day": block(record(message(CYCLE, **{
            "I019/140": {"time_of_day_raw": 24 * 3600 * 128}}))),
        "remote_sensors_repeated_zero_times": raw_block(
            bytes([0xC4]) + head + bytes([0x01, 0x00])),
        "transponder_chain_past_the_block": raw_block(
            bytes([0xC2]) + head + bytes([0x01, 0xC1])),
        "reserved_field_of_length_zero": raw_block(
            bytes([0xC1, 0x04]) + head + bytes([0x01, 0x00])),
    }


def malformed() -> dict[str, bytes]:
    whole = block(record(periodic()))
    return {"truncated_payload": whole[:len(whole) // 2],
            "declared_length_longer_than_the_block": raw_block(whole[3:], length=0xFFFF)}


def check_layouts() -> None:
    """Every encoder emits the octet count §5.2 states for its item, in the fullest record here."""
    parsed = CAT019.parse_block(block(record(every_item())))["records"][0]["item_octets"]
    lengths = {ref: len(octets) // 2 for ref, octets in parsed.items()}
    wrong = {ref: (lengths[ref], stated) for ref, stated in ITEM_OCTETS.items()
             if lengths[ref] != stated}
    if wrong or len(lengths) != len(CAT019.items):
        raise AssertionError(f"encoder and §5.2 disagree on octets (emitted, stated): {wrong}; "
                             f"{len(lengths)} of {len(CAT019.items)} items present")


def main() -> None:
    check_layouts()
    for name, octets in fixtures().items():
        (FIXTURES / f"{name}.cat019").write_bytes(octets)
        (FIXTURES / f"{name}.parsed.json").write_text(
            json.dumps(CAT019.parse_block(octets), indent=2, sort_keys=True) + "\n")
    for directory, payloads in (("refusals", refusals()), ("malformed", malformed())):
        (FIXTURES / directory).mkdir(exist_ok=True)
        for name, octets in payloads.items():
            (FIXTURES / directory / f"{name}.cat019").write_bytes(octets)
    print(f"wrote {len(fixtures())} fixtures, {len(refusals())} refusals and "
          f"{len(malformed())} malformed payloads into {FIXTURES}")


if __name__ == "__main__":
    main()
