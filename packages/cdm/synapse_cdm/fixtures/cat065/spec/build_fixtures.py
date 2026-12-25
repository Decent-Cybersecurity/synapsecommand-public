#!/usr/bin/env python3
"""Build the CAT065 fixture set. THE SOURCE OF TRUTH FOR BOTH ARTEFACTS.

    python build_fixtures.py                      # from the directory this file is in
    python -m synapse_cdm.harness --adapter cat065 --update-golden   # then READ it

Edit this file, never the `.cat065` octets and never the `.parsed.json` twins: a record's FSPEC and
its block's LEN are both functions of the contents.

EVERYTHING IS SYNTHETIC
-----------------------
No recorded ASTERIX traffic and no real processing system. SAC 0x25 is listed with an empty country
cell in the allocation tables pinned at `../../cat021/spec/sac_pin.json`; `../../cat048/README.md`
holds the evidence.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
FIXTURES = HERE.parent.parent
sys.path.insert(0, str(FIXTURES.parent.parent.parent))

from synapse_cdm.adapters.cat065_codec import CAT065, REPORT_TEXT           # noqa: E402

SAC, SDPS, SDPS_SECOND = 0x25, 0x25, 0x35

TOD_0600 = 6 * 3600 * 128
TOD_2359_50 = (24 * 3600 - 10) * 128

#: §5.2's own length for every item whose length is one number, in octets.
ITEM_OCTETS: dict[str, int] = {
    "I065/010": 2, "I065/000": 1, "I065/015": 1, "I065/030": 3, "I065/020": 1, "I065/040": 1,
    "I065/050": 1,
}

# ------------------------------------------------------------------------- the item builders


def status(**fields) -> dict:
    return {"nogo": 0, "ovl": 0, "tsv": 0, "pss": 0, "sttn": 0, "spare_1": 0} | fields


def explicit(contents: str) -> dict:
    return {"length": 1 + len(contents) // 2, "contents": contents}


# -------------------------------------------------------------------------- records and blocks


def record(items: dict, *, padding: int = 0) -> dict:
    fspec = CAT065.write_fspec(sorted(CAT065.by_ref(ref).frn for ref in items))
    for _ in range(padding):
        fspec = fspec[:-1] + bytes([fspec[-1] | 0x01, 0x00])
    return {"fspec": fspec.hex(), "items": items}


def block(*records: dict) -> bytes:
    return CAT065.build_block(list(records))


def raw_block(body: bytes, *, category: int = 65, length: int | None = None) -> bytes:
    """Octets the encoder would refuse to write."""
    stated = len(body) + 3 if length is None else length
    return bytes([category]) + stated.to_bytes(2, "big") + body


def message(message_type: int, **items) -> dict:
    """The four items every message has, and then whatever `items` states or replaces."""
    return {"I065/010": {"sac": SAC, "sic": SDPS}, "I065/000": {"message_type": message_type},
            "I065/015": {"service_identification": 4},
            "I065/030": {"time_of_day_raw": TOD_0600}} | items


def sdps_status(**fields) -> dict:
    return message(1, **{"I065/040": status(**fields)})


def end_of_batch(number: int, **items) -> dict:
    return message(2, **{"I065/020": {"batch_number": number}} | items)


def service_report(value: int, **items) -> dict:
    return message(3, **{"I065/050": {"report": value}} | items)


# --------------------------------------------------------------------------------- the sets


def fixtures() -> dict[str, bytes]:
    return {
        "system_operational": block(record(sdps_status(pss=1))),
        "system_degraded_and_overloaded": block(record(sdps_status(nogo=1, ovl=1, pss=2))),
        "system_not_currently_connected": block(record(sdps_status(nogo=2, pss=3))),
        "system_status_unknown_with_an_invalid_clock": block(record(sdps_status(nogo=3, tsv=1))),
        "track_renumbering_bit_set": block(record(sdps_status(sttn=1))),
        "end_of_batch": block(record(end_of_batch(0))),
        "three_batches_one_block": block(*(record(end_of_batch(n, **{
            "I065/030": {"time_of_day_raw": TOD_0600 + n * 128}})) for n in range(3))),
        "service_degradation": block(record(service_report(1))),
        "service_interrupted_by_contingency": block(record(service_report(5))),
        "main_and_backup_radar_failed": block(record(service_report(16))),
        # Every value §5.2.7 defines, one record each and one second apart.
        "every_defined_report": block(*(record(service_report(value, **{
            "I065/030": {"time_of_day_raw": TOD_0600 + value * 128}})) for value in REPORT_TEXT)),
        "report_not_defined": block(record(service_report(17))),
        "message_type_not_defined": block(record({
            "I065/010": {"sac": SAC, "sic": SDPS}, "I065/000": {"message_type": 9}})),
        # A batch number the table says a system status never carries.
        "item_the_table_says_is_never_present": block(record(
            sdps_status() | {"I065/020": {"batch_number": 7}})),
        "every_item_in_one_record": block(record(sdps_status() | {
            "I065/020": {"batch_number": 7}, "I065/050": {"report": 2},
            "RE": explicit("80DEADBEEF"), "SP": explicit("0102")})),
        "two_systems_one_block": block(
            record(sdps_status(pss=1)),
            record(sdps_status(nogo=2) | {"I065/010": {"sac": SAC, "sic": SDPS_SECOND}})),
        "stamped_before_midnight": block(record(service_report(9, **{
            "I065/030": {"time_of_day_raw": TOD_2359_50}}))),
        "spare_bit_nonzero": block(record(sdps_status(spare_1=1))),
        # A second FSPEC octet that states nothing: longer than necessary, and legal.
        "fspec_longer_than_necessary": block(record(end_of_batch(1), padding=1)),
    }


def refusals() -> dict[str, bytes]:
    whole = block(record(sdps_status(pss=1)))
    sender, kind, service = bytes([SAC, SDPS]), bytes([1]), bytes([4])
    time = TOD_0600.to_bytes(3, "big")

    def without(items: dict, ref: str) -> bytes:
        return block(record({name: value for name, value in items.items() if name != ref}))

    return {
        "wrong_category": raw_block(whole[3:], category=63),
        "length_disagrees_with_buffer": raw_block(whole[3:], length=len(whole) + 1),
        "no_record_in_the_block": raw_block(b""),
        "missing_data_source_identifier": raw_block(
            bytes([0x74]) + kind + service + time + bytes([0x00])),
        "missing_message_type": raw_block(
            bytes([0xB4]) + sender + service + time + bytes([0x00])),
        "missing_service_identification": without(sdps_status(), "I065/015"),
        "missing_time_of_message": without(sdps_status(), "I065/030"),
        "system_status_without_a_status": without(sdps_status(), "I065/040"),
        "end_of_batch_without_a_batch_number": without(end_of_batch(0), "I065/020"),
        "service_report_without_a_report": without(service_report(1), "I065/050"),
        "item_runs_past_the_block": whole[:1] + (len(whole) - 1).to_bytes(2, "big") + whole[3:-1],
        "fspec_of_a_third_octet": raw_block(
            bytes([0xF5, 0x01, 0x00]) + sender + kind + service + time + bytes([0x00])),
        "spare_frn_8": raw_block(
            bytes([0xF5, 0x80]) + sender + kind + service + time + bytes([0x00, 0x00])),
        "time_of_day_of_a_whole_day": block(record(sdps_status() | {
            "I065/030": {"time_of_day_raw": 24 * 3600 * 128}})),
        "reserved_field_of_length_zero": raw_block(
            bytes([0xF5, 0x04]) + sender + kind + service + time + bytes([0x00, 0x00])),
    }


def malformed() -> dict[str, bytes]:
    whole = block(record(sdps_status(pss=1)))
    return {"truncated_payload": whole[:len(whole) // 2],
            "declared_length_longer_than_the_block": raw_block(whole[3:], length=0xFFFF)}


def check_layouts() -> None:
    """Every encoder emits the octet count §5.2 states for its item, in the fullest record here."""
    parsed = CAT065.parse_block(fixtures()["every_item_in_one_record"])["records"][0]["item_octets"]
    lengths = {ref: len(octets) // 2 for ref, octets in parsed.items()}
    wrong = {ref: (lengths[ref], stated) for ref, stated in ITEM_OCTETS.items()
             if lengths[ref] != stated}
    if wrong or len(lengths) != len(CAT065.items):
        raise AssertionError(f"encoder and §5.2 disagree on octets (emitted, stated): {wrong}; "
                             f"{len(lengths)} of {len(CAT065.items)} items present")


def main() -> None:
    check_layouts()
    for name, octets in fixtures().items():
        (FIXTURES / f"{name}.cat065").write_bytes(octets)
        (FIXTURES / f"{name}.parsed.json").write_text(
            json.dumps(CAT065.parse_block(octets), indent=2, sort_keys=True) + "\n")
    for directory, payloads in (("refusals", refusals()), ("malformed", malformed())):
        (FIXTURES / directory).mkdir(exist_ok=True)
        for name, octets in payloads.items():
            (FIXTURES / directory / f"{name}.cat065").write_bytes(octets)
    print(f"wrote {len(fixtures())} fixtures, {len(refusals())} refusals and "
          f"{len(malformed())} malformed payloads into {FIXTURES}")


if __name__ == "__main__":
    main()
