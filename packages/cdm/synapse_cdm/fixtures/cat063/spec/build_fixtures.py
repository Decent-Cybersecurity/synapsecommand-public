#!/usr/bin/env python3
"""Build the CAT063 fixture set. THE SOURCE OF TRUTH FOR BOTH ARTEFACTS.

    python build_fixtures.py                      # from the directory this file is in
    python -m synapse_cdm.harness --adapter cat063 --update-golden   # then READ it

Edit this file, never the `.cat063` octets and never the `.parsed.json` twins: a record's FSPEC and
its block's LEN are both functions of the contents.

EVERYTHING IS SYNTHETIC
-----------------------
No recorded ASTERIX traffic, no real processing system and no real sensor. SAC 0x25 is listed with an
empty country cell in the allocation tables pinned at `../../cat021/spec/sac_pin.json`;
`../../cat048/README.md` holds the evidence.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
FIXTURES = HERE.parent.parent
sys.path.insert(0, str(FIXTURES.parent.parent.parent))

from synapse_cdm.adapters.cat063_codec import CAT063, FORMS                 # noqa: E402

SAC, SDPS, SDPS_SECOND, SENSOR, SENSOR_SECOND = 0x25, 0x25, 0x35, 0x26, 0x27

TOD_0600 = 6 * 3600 * 128
TOD_0615 = TOD_0600 + 15 * 60 * 128
TOD_2359_50 = (24 * 3600 - 10) * 128

#: §5.2's own length for every item whose length is one number, in octets.
ITEM_OCTETS: dict[str, int] = {
    "I063/010": 2, "I063/015": 1, "I063/030": 3, "I063/050": 2, "I063/070": 2, "I063/080": 4,
    "I063/081": 2, "I063/090": 4, "I063/091": 2, "I063/092": 2,
}

# ------------------------------------------------------------------------- the item builders


def system(sic: int) -> dict:
    return {"sac": SAC, "sic": sic}


def first(con: int = 0, **nogo) -> dict:
    return {"con": con, "psr": 0, "ssr": 0, "mds": 0, "ads": 0, "mlt": 0} | nogo


def extension(**bits) -> dict:
    return {"ops": 0, "odp": 0, "oxt": 0, "msc": 0, "tsv": 0, "npw": 0, "spare_2": 0} | bits


def second(ttf: tuple[int, int] = (1, 0), spo: tuple[int, int] = (1, 0), spare: int = 0) -> dict:
    """(populated, value) for TTF and for SPO."""
    return {"ttf_populated": ttf[0], "ttf_value": ttf[1], "spo_populated": spo[0],
            "spo_value": spo[1], "spare_4_2": spare}


def status(*parts: dict) -> dict:
    return dict(zip(("first_part", "first_extension", "second_extension"), parts))


def words(**values: float) -> dict:
    return {f"{name}_raw": FORMS[name].to_raw(value) for name, value in values.items()}


def explicit(contents: str) -> dict:
    return {"length": 1 + len(contents) // 2, "contents": contents}


# -------------------------------------------------------------------------- records and blocks


def record(items: dict, *, padding: int = 0) -> dict:
    fspec = CAT063.write_fspec(sorted(CAT063.by_ref(ref).frn for ref in items))
    for _ in range(padding):
        fspec = fspec[:-1] + bytes([fspec[-1] | 0x01, 0x00])
    return {"fspec": fspec.hex(), "items": items}


def block(*records: dict) -> bytes:
    return CAT063.build_block(list(records))


def raw_block(body: bytes, *, category: int = 63, length: int | None = None) -> bytes:
    """Octets the encoder would refuse to write."""
    stated = len(body) + 3 if length is None else length
    return bytes([category]) + stated.to_bytes(2, "big") + body


def report(**items) -> dict:
    """The three items every record has, and then whatever `items` states or replaces."""
    return {"I063/010": system(SDPS), "I063/030": {"time_of_day_raw": TOD_0600},
            "I063/050": system(SENSOR)} | items


def full(**items) -> dict:
    """A combined radar in service, with every status octet and every bias."""
    return report(**{
        "I063/015": {"service_identification": 1},
        "I063/060": status(first(), extension(), second()),
        "I063/070": words(time_stamping_bias=-25.0),
        "I063/080": words(ssr_range_gain=0.0005, ssr_range_bias=0.0625),
        "I063/081": words(ssr_azimuth_bias=-0.10986328125),
        "I063/090": words(psr_range_gain=-0.0002, psr_range_bias=-0.03125),
        "I063/091": words(psr_azimuth_bias=0.0439453125),
        "I063/092": words(psr_elevation_bias=0.02197265625)} | items)


# --------------------------------------------------------------------------------- the sets


def fixtures() -> dict[str, bytes]:
    return {
        "sensor_in_service": block(record(full())),
        "every_item_in_one_record": block(record(full(**{
            "RE": explicit("80DEADBEEF"), "SP": explicit("0102")}))),
        "mandatory_items_only": block(record(report())),
        "status_of_one_octet": block(record(report(**{"I063/060": status(first())}))),
        "degraded_with_ssr_nogo": block(record(report(**{
            "I063/060": status(first(1, ssr=1), extension())}))),
        "initialization": block(record(report(**{"I063/060": status(first(2))}))),
        "not_currently_connected": block(record(report(**{
            "I063/060": status(first(3, psr=1, ssr=1, mds=1, ads=1, mlt=1))}))),
        "every_status_bit": block(record(report(**{"I063/060": status(
            first(0, psr=1, ssr=1, mds=1, ads=1, mlt=1),
            extension(ops=1, odp=1, oxt=1, msc=1, tsv=1, npw=1),
            second((1, 1), (1, 0)))}))),
        "spoofing_from_an_operational_sensor": block(record(report(**{
            "I063/060": status(first(), extension(), second((1, 0), (1, 1)))}))),
        "spoofing_while_degraded": block(record(report(**{
            "I063/060": status(first(1), extension(), second((1, 0), (1, 1)))}))),
        # Both values set beside a clear populated bit: the source states neither.
        "values_that_are_not_populated": block(record(report(**{
            "I063/060": status(first(), extension(), second((0, 1), (0, 1)))}))),
        "biases_at_the_field_limits": block(record(report(**{
            "I063/070": words(time_stamping_bias=-32768.0),
            "I063/080": {"ssr_range_gain_raw": 0x8000, "ssr_range_bias_raw": 0x7FFF},
            "I063/081": words(ssr_azimuth_bias=-180.0),
            "I063/090": {"psr_range_gain_raw": 0x7FFF, "psr_range_bias_raw": 0x8000},
            "I063/091": {"psr_azimuth_bias_raw": 0x7FFF},
            "I063/092": words(psr_elevation_bias=-180.0)}))),
        "two_sensors_one_block": block(
            record(full()),
            record(report(**{"I063/050": system(SENSOR_SECOND), "I063/060": status(first(3)),
                             "I063/030": {"time_of_day_raw": TOD_0615}}))),
        "one_sensor_reported_by_two_systems": block(
            record(report(**{"I063/060": status(first())})),
            record(report(**{"I063/010": system(SDPS_SECOND), "I063/060": status(first(3))}))),
        "stamped_before_midnight": block(record(report(**{
            "I063/030": {"time_of_day_raw": TOD_2359_50}}))),
        # Every spare bit set, in both octets that have one.
        "spare_bits_nonzero": block(record(report(**{"I063/060": status(
            first(), extension(spare_2=1), second(spare=0b111))}))),
        # A second FSPEC octet that states nothing: longer than necessary, and legal.
        "fspec_longer_than_necessary": block(record(report(), padding=1)),
        # §4.1: a report on another processing system needs the Reserved Expansion Field.
        "reserved_and_special_fields_carried": block(record(report(**{
            "I063/050": system(SDPS_SECOND), "RE": explicit("80DEADBEEF"), "SP": explicit("")}))),
    }


def refusals() -> dict[str, bytes]:
    whole = block(record(full()))
    sender, time, sensor = bytes([SAC, SDPS]), TOD_0600.to_bytes(3, "big"), bytes([SAC, SENSOR])
    return {
        "wrong_category": raw_block(whole[3:], category=62),
        "length_disagrees_with_buffer": raw_block(whole[3:], length=len(whole) + 1),
        "no_record_in_the_block": raw_block(b""),
        "missing_data_source_identifier": raw_block(bytes([0x30]) + time + sensor),
        "missing_time_of_message": raw_block(bytes([0x90]) + sender + sensor),
        "missing_sensor_identifier": raw_block(bytes([0xA0]) + sender + time),
        "item_runs_past_the_block": whole[:1] + (len(whole) - 1).to_bytes(2, "big") + whole[3:-1],
        "fspec_of_a_third_octet": raw_block(bytes([0xB1, 0x01, 0x00]) + sender + time + sensor),
        "spare_frn_12": raw_block(bytes([0xB1, 0x08]) + sender + time + sensor),
        "status_of_a_fourth_octet": raw_block(
            bytes([0xB8]) + sender + time + sensor + bytes([0x01, 0x01, 0x01, 0x00])),
        "status_chain_past_the_block": raw_block(
            bytes([0xB8]) + sender + time + sensor + bytes([0x01])),
        "time_of_day_of_a_whole_day": block(record(report(**{
            "I063/030": {"time_of_day_raw": 24 * 3600 * 128}}))),
        "reserved_field_of_length_zero": raw_block(
            bytes([0xB1, 0x04]) + sender + time + sensor + bytes([0x00])),
    }


def malformed() -> dict[str, bytes]:
    whole = block(record(full()))
    return {"truncated_payload": whole[:len(whole) // 2],
            "declared_length_longer_than_the_block": raw_block(whole[3:], length=0xFFFF)}


def check_layouts() -> None:
    """Every encoder emits the octet count §5.2 states for its item, in the fullest record here."""
    parsed = CAT063.parse_block(fixtures()["every_item_in_one_record"])["records"][0]["item_octets"]
    lengths = {ref: len(octets) // 2 for ref, octets in parsed.items()}
    wrong = {ref: (lengths[ref], stated) for ref, stated in ITEM_OCTETS.items()
             if lengths[ref] != stated}
    if wrong or len(lengths) != len(CAT063.items):
        raise AssertionError(f"encoder and §5.2 disagree on octets (emitted, stated): {wrong}; "
                             f"{len(lengths)} of {len(CAT063.items)} items present")


def main() -> None:
    check_layouts()
    for name, octets in fixtures().items():
        (FIXTURES / f"{name}.cat063").write_bytes(octets)
        (FIXTURES / f"{name}.parsed.json").write_text(
            json.dumps(CAT063.parse_block(octets), indent=2, sort_keys=True) + "\n")
    for directory, payloads in (("refusals", refusals()), ("malformed", malformed())):
        (FIXTURES / directory).mkdir(exist_ok=True)
        for name, octets in payloads.items():
            (FIXTURES / directory / f"{name}.cat063").write_bytes(octets)
    print(f"wrote {len(fixtures())} fixtures, {len(refusals())} refusals and "
          f"{len(malformed())} malformed payloads into {FIXTURES}")


if __name__ == "__main__":
    main()
