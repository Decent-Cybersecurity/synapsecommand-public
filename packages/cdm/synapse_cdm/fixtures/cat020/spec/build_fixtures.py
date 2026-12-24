#!/usr/bin/env python3
"""Build the CAT020 fixture set. THE SOURCE OF TRUTH FOR BOTH ARTEFACTS.

    python build_fixtures.py                      # from the directory this file is in
    python -m synapse_cdm.harness --adapter cat020 --update-golden   # then READ it

Edit this file, never the `.cat020` octets and never the `.parsed.json` twins: a record's FSPEC and
its block's LEN are both functions of the contents.

EVERYTHING IS SYNTHETIC
-----------------------
No recorded ASTERIX traffic, no real sensor and no real aircraft. SAC 0x25 is listed with an empty
country cell in the allocation tables pinned at `../../cat021/spec/sac_pin.json`; `../../cat048/
README.md` holds the evidence. Aircraft addresses come from the `0029xx` block the ADS-B, CAT021 and
CAT048 sets use, callsigns are exercise strings, and the positions are in the Gulf of Riga.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
FIXTURES = HERE.parent.parent
sys.path.insert(0, str(FIXTURES.parent.parent.parent))

from synapse_cdm.adapters.cat020_codec import CAT020, FORMS                 # noqa: E402
from synapse_cdm.adapters.cat048_codec import encode_six_bit                # noqa: E402

SAC, SIC, SIC_SECOND = 0x25, 0x25, 0x26
ADDRESS, ADDRESS_SECOND, ADDRESS_VEHICLE = 0x0029AB, 0x0029AC, 0x0029F1
IDENT, IDENT_VEHICLE = "EXRDR01", "EXFLW16"
TRACK_NUMBER = 199

TOD_0600 = 6 * 3600 * 128
TOD_0615 = TOD_0600 + 15 * 60 * 128
TOD_2359_50 = (24 * 3600 - 10) * 128

#: §5.2's own length for every item whose length is one number, in octets.
ITEM_OCTETS: dict[str, int] = {
    "I020/010": 2, "I020/041": 8, "I020/042": 6, "I020/050": 2, "I020/055": 1, "I020/070": 2,
    "I020/090": 2, "I020/100": 4, "I020/105": 2, "I020/110": 2, "I020/140": 3, "I020/161": 2,
    "I020/202": 4, "I020/210": 2, "I020/220": 3, "I020/230": 2, "I020/245": 7, "I020/260": 7,
    "I020/300": 1, "I020/310": 1,
}

# ------------------------------------------------------------------------- the item builders


def source(sic: int = SIC) -> dict:
    return {"sac": SAC, "sic": sic}


def descriptor(*technologies: str, first: tuple[str, ...] | None = None,
               cf: int | None = None, spare: int = 0) -> dict:
    out: dict = {name: int(name in technologies)
                 for name in ("ssr", "ms", "hf", "vdl4", "uat", "dme", "ot")}
    if first is not None or cf is not None:
        out["first_extension"] = {name: int(name in (first or ()))
                                  for name in ("rab", "spi", "chn", "gbs", "crt", "sim", "tst")}
    if cf is not None:
        out["second_extension"] = {"cf": cf, "spare_bits_6_2": spare}
    return out


def wgs84(lat: float, lon: float) -> dict:
    return {"latitude_raw": FORMS["latitude"].to_raw(lat),
            "longitude_raw": FORMS["longitude"].to_raw(lon)}


def cartesian(x: float, y: float) -> dict:
    return {"x_raw": FORMS["cartesian"].to_raw(x), "y_raw": FORMS["cartesian"].to_raw(y)}


def velocity(vx: float, vy: float) -> dict:
    return {"vx_raw": FORMS["velocity"].to_raw(vx), "vy_raw": FORMS["velocity"].to_raw(vy)}


def acceleration(ax: float, ay: float) -> dict:
    return {"ax_raw": FORMS["acceleration"].to_raw(ax), "ay_raw": FORMS["acceleration"].to_raw(ay)}


def mode_code(octal: str, *, v: int = 0, g: int = 0, smoothed: int = 0, spare: int = 0) -> dict:
    return {"v": v, "g": g, "l": smoothed, "spare_bit_13": spare, "code_raw": int(octal, 8)}


def flight_level(level: float, *, v: int = 0, g: int = 0) -> dict:
    return {"v": v, "g": g, "flight_level_raw": FORMS["flight_level"].to_raw(level)}


def height(name: str, feet: float) -> dict:
    return {f"{name}_raw": FORMS[name].to_raw(feet)}


def track_status(extent: tuple[int, int] | None = None, **flags: int) -> dict:
    out: dict = {name: 0 for name in ("cnf", "tre", "cst", "cdm", "mah", "sth")} | flags
    if extent is not None:
        out["first_extent"] = {"gho": extent[0], "spare_bits_7_2": extent[1]}
    return out


def identification(text: str, sti: int = 2, spare: int = 0) -> dict:
    return {"sti": sti, "spare_bits_54_49": spare,
            "identification_raw": encode_six_bit(text)}


def comms(**fields: int) -> dict:
    return {"com": 1, "stat": 0, "casevn": 0, "mssc": 1, "arc": 1, "aic": 1, "b1a": 0,
            "b1b": 0} | fields


def warnings(*codes: int) -> dict:
    return {"codes": [{"code": code} for code in codes]}


def explicit(contents: str) -> dict:
    """A Reserved Expansion or Special Purpose Field. Its length octet counts itself."""
    return {"length": 1 + len(contents) // 2, "contents": contents}


DOP = {"dop_x_raw": 6, "dop_y_raw": 5, "dop_xy_raw": 0xFFFE}
SDP = {"sigma_x_raw": 12, "sigma_y_raw": 14, "correlation_raw": 0xFFFF}
SDH = {"sigma_height_raw": 18}

# --------------------------------------------------------------------------- records and blocks


def record(items: dict, *, padding: int = 0) -> dict:
    """Items by reference -> a record in UAP order. `padding` adds FSPEC octets that set no FRN."""
    frns = sorted(CAT020.by_ref(ref).frn for ref in items)
    fspec = bytearray(CAT020.write_fspec(frns))
    for _ in range(padding):
        fspec[-1] |= 1
        fspec.append(0)
    return {"fspec": bytes(fspec).hex(), "items": items}


def block(*records: dict) -> bytes:
    return CAT020.build_block(list(records))


def raw_block(body: bytes, *, category: int = 20, length: int | None = None) -> bytes:
    """For the refusals: a block whose envelope or body the builder above would not write."""
    stated = len(body) + 3 if length is None else length
    return bytes([category]) + stated.to_bytes(2, "big") + body


def base(*technologies: str, **extra) -> dict:
    """The five items most records here share: source, descriptor, time and WGS-84 position."""
    return {"I020/010": source(), "I020/020": descriptor(*(technologies or ("ms",))),
            "I020/140": {"time_of_day_raw": TOD_0600}, "I020/041": wgs84(57.5, 22.5)} | extra


def airborne(**extra) -> dict:
    return base("ms") | {
        "I020/042": cartesian(12500.0, -8400.5), "I020/161": {"spare_bits_16_13": 0,
                                                              "track_number": TRACK_NUMBER},
        "I020/170": track_status(cdm=1), "I020/070": mode_code("2465"),
        "I020/202": velocity(120.0, 160.0), "I020/090": flight_level(310.0),
        "I020/220": {"address_raw": ADDRESS}, "I020/245": identification(IDENT),
        "I020/105": height("geometric_height", 31250.0), "I020/230": comms(),
    } | extra


def every_item() -> dict:
    """All 28 FRNs in one record, so every length rule in §5.2 is walked through once."""
    return airborne(**{
        "I020/020": descriptor("ssr", "ms", first=("gbs",), cf=0),
        "I020/100": {"v": 1, "g": 0, "spare_bits_30_29": 0, "mode_c_gray_raw": 0x2A5,
                     "spare_bits_16_13": 0, "low_quality_pulses_raw": 0x011},
        "I020/110": height("measured_height", 31000.0),
        "I020/210": acceleration(1.25, -0.5), "I020/300": {"vfi": 0},
        "I020/310": {"trb": 0, "msg": 1},
        "I020/500": {"dop": DOP, "sdp": SDP, "sdh": SDH},
        "I020/400": {"rep": 2, "units": "2041"},
        "I020/250": {"rep": 1, "registers": [{"data": "10203040506070", "bds1": 4, "bds2": 0}]},
        "I020/260": {"acas_ra": "00" * 7}, "I020/030": warnings(17),
        "I020/055": {"v": 0, "g": 0, "l": 0, "code_raw": 0b01011},
        "I020/050": mode_code("0037"),
        "RE": explicit("A1B2"), "SP": explicit("C3"),
    })


def fixtures() -> dict[str, bytes]:
    unaddressed = {"I020/010": source(), "I020/020": descriptor("ssr"),
                   "I020/140": {"time_of_day_raw": TOD_0600}}
    return {
        "airborne_mode_s_target": block(record(airborne())),
        "every_item_in_one_record": block(record(every_item())),
        "surface_vehicle_in_trouble": block(record(base("ms", **{
            "I020/020": descriptor("ms", first=("gbs",), cf=1),
            "I020/220": {"address_raw": ADDRESS_VEHICLE},
            "I020/245": identification(IDENT_VEHICLE, sti=0),
            "I020/202": velocity(-3.0, 4.0), "I020/300": {"vfi": 16},
            "I020/310": {"trb": 1, "msg": 4}, "I020/230": comms(stat=1)}))),
        # No I020/041: metres from a point another category states, so no Position at all.
        "cartesian_position_only": block(record(unaddressed | {
            "I020/042": cartesian(-2500.5, 1800.0), "I020/110": height("measured_height", 1250.0),
            "I020/105": height("geometric_height", 1500.0),
            "I020/161": {"spare_bits_16_13": 0, "track_number": TRACK_NUMBER}})),
        "no_target_address": block(record(base("ssr", **{
            "I020/161": {"spare_bits_16_13": 0, "track_number": TRACK_NUMBER},
            "I020/070": mode_code("2465", v=1, smoothed=1)}))),
        "non_ads_b_message_address": block(record(base("ms", **{
            "I020/020": descriptor("ms", first=(), cf=2), "I020/220": {"address_raw": ADDRESS},
            "I020/230": comms()}))),
        "address_kind_not_available": block(record(base("ms", **{
            "I020/020": descriptor("ms", first=(), cf=3), "I020/220": {"address_raw": ADDRESS},
            "I020/230": comms()}))),
        "coasted_track": block(record(airborne(**{"I020/170": track_status(cst=1, cnf=1)}))),
        "last_report_of_a_track": block(record(airborne(**{"I020/170": track_status(tre=1)}))),
        "smoothed_ghost_track": block(record(airborne(**{
            "I020/170": track_status(sth=1, mah=1, cdm=2, extent=(1, 0))}))),
        "standard_deviation_only": block(record(base("ms", **{
            "I020/220": {"address_raw": ADDRESS}, "I020/230": comms(),
            "I020/500": {"sdp": SDP}}))),
        # §5.2.25's worked example: devices 1, 7 and 14.
        "contributing_devices_of_the_note": block(record(base("ms", **{
            "I020/220": {"address_raw": ADDRESS}, "I020/230": comms(),
            "I020/400": {"rep": 2, "units": "2041"}}))),
        "registers_and_resolution_advisory": block(record(airborne(**{
            "I020/250": {"rep": 2, "registers": [
                {"data": "10203040506070", "bds1": 4, "bds2": 0},
                {"data": "80000000000001", "bds1": 3, "bds2": 1}]},
            "I020/260": {"acas_ra": "30800000000000"},
            "I020/230": comms(casevn=2, b1b=3)}))),
        "warning_series_with_an_undefined_code": block(record(airborne(**{
            "I020/030": warnings(1, 16, 4)}))),
        "undecodable_mode_c": block(record(base("ssr", **{
            "I020/100": {"v": 1, "g": 1, "spare_bits_30_29": 0, "mode_c_gray_raw": 0x801,
                         "spare_bits_16_13": 0, "low_quality_pulses_raw": 0x801}}))),
        "mode_1_and_mode_2_codes": block(record(base("ssr", **{
            "I020/055": {"v": 0, "g": 1, "l": 1, "code_raw": 0b11101},
            "I020/050": mode_code("0037", smoothed=1)}))),
        "alert_and_ident_are_not_severity": block(record(airborne(**{
            "I020/020": descriptor("ms", first=("spi",)), "I020/230": comms(stat=4)}))),
        "every_report_flag_set": block(record(airborne(**{"I020/020": descriptor(
            "ssr", "ms", "hf", "vdl4", "uat", "dme", "ot",
            first=("rab", "spi", "chn", "gbs", "crt", "sim", "tst"), cf=0)}))),
        "no_technology_bit": block(record(unaddressed | {"I020/020": descriptor()})),
        "values_the_tables_leave_undefined": block(record(airborne(**{
            "I020/170": track_status(cdm=3), "I020/230": comms(com=7, stat=6, casevn=3),
            # "EX", then code 27, which the alphabet leaves out, then "01".
            "I020/245": {"sti": 3, "spare_bits_54_49": 0,
                         "identification_raw": 0x1586F0C60820},
            "I020/300": {"vfi": 99}, "I020/310": {"trb": 0, "msg": 0}}))),
        "mode_s_multilateration_without_item_230": block(record(base("ms", **{
            "I020/220": {"address_raw": ADDRESS}}))),
        "flight_status_not_extracted": block(record(airborne(**{"I020/230": comms(stat=7)}))),
        "southern_and_western_limits": block(record(airborne(**{
            "I020/041": wgs84(-90.0, -180.0), "I020/090": flight_level(-3.25),
            "I020/105": height("geometric_height", -162.5),
            "I020/042": cartesian(-4194304.0, 4194303.5), "I020/202": velocity(-8192.0, 0.0),
            "I020/210": acceleration(-32.0, 31.75)}))),
        "no_time_of_day": block(record({
            ref: item for ref, item in airborne().items() if ref != "I020/140"})),
        "stamped_before_midnight": block(record(airborne(**{
            "I020/140": {"time_of_day_raw": TOD_2359_50}}))),
        "two_targets_one_block": block(
            record(airborne()),
            record(base("ms", **{
                "I020/010": source(SIC_SECOND), "I020/140": {"time_of_day_raw": TOD_0615},
                "I020/041": wgs84(57.25, 22.75), "I020/220": {"address_raw": ADDRESS_SECOND},
                "I020/230": comms(stat=1)}))),
        "spare_bits_nonzero": block(record(airborne(**{
            "I020/020": descriptor("ms", first=(), cf=0, spare=0b10101),
            "I020/161": {"spare_bits_16_13": 0b1010, "track_number": TRACK_NUMBER},
            "I020/170": track_status(extent=(0, 0b101010)),
            "I020/070": mode_code("2465", spare=1),
            "I020/245": identification(IDENT, spare=0b110011),
            "I020/100": {"v": 0, "g": 0, "spare_bits_30_29": 0b11, "mode_c_gray_raw": 0,
                         "spare_bits_16_13": 0b1001, "low_quality_pulses_raw": 0}}))),
        "fspec_longer_than_necessary": block(record(base("ssr", **{
            "I020/220": {"address_raw": ADDRESS}}), padding=1)),
        "reserved_and_special_fields_carried": block(record(airborne(**{
            "RE": explicit("80DEADBEEF"), "SP": explicit("")}))),
    }


def refusals() -> dict[str, bytes]:
    whole = block(record(airborne()))
    head = bytes([SAC, SIC])
    return {
        "wrong_category": raw_block(whole[3:], category=48),
        "length_disagrees_with_buffer": raw_block(whole[3:], length=len(whole) + 1),
        "no_record_in_the_block": raw_block(b""),
        # FSPEC FRN 2 alone, and FRN 1 alone.
        "missing_data_source_identifier": raw_block(bytes([0x40, 0x40])),
        "missing_target_report_descriptor": raw_block(bytes([0x80]) + head),
        "item_runs_past_the_block": whole[:1] + (len(whole) - 1).to_bytes(2, "big") + whole[3:-1],
        "fspec_of_a_fifth_octet": raw_block(bytes([0xC1, 1, 1, 1, 0]) + head + bytes([0x40])),
        "descriptor_with_a_third_extension": raw_block(
            bytes([0xC0]) + head + bytes([0x41, 0x01, 0x01, 0x00])),
        "latitude_beyond_the_pole": block(record(base("ms", **{"I020/041": {
            "latitude_raw": FORMS["latitude"].to_raw(90.0) + 1,
            "longitude_raw": FORMS["longitude"].to_raw(22.5)}}))),
        "longitude_of_exactly_180": block(record(base("ms", **{"I020/041": {
            "latitude_raw": FORMS["latitude"].to_raw(57.5), "longitude_raw": 1 << 25}}))),
        "time_of_day_of_a_whole_day": block(record(base("ms", **{
            "I020/140": {"time_of_day_raw": 24 * 3600 * 128}}))),
        "contributing_devices_repeated_zero_times": raw_block(
            bytes([0xC1, 0x01, 0x04]) + head + bytes([0x40, 0x00])),
        # FRN 19 is I020/500: a presence bit for a spare subfield, and no presence bit at all.
        "accuracy_with_a_spare_subfield": raw_block(
            bytes([0xC1, 0x01, 0x08]) + head + bytes([0x40, 0x10, 0x00, 0x00])),
        "accuracy_with_no_subfield": raw_block(
            bytes([0xC1, 0x01, 0x08]) + head + bytes([0x40, 0x00])),
        "reserved_field_of_length_zero": raw_block(
            bytes([0xC1, 0x01, 0x01, 0x04]) + head + bytes([0x40, 0x00])),
    }


def malformed() -> dict[str, bytes]:
    whole = block(record(airborne()))
    return {"truncated_payload": whole[:len(whole) // 2],
            "declared_length_longer_than_the_block": raw_block(whole[3:], length=0xFFFF)}


def check_layouts() -> None:
    """Every encoder emits the octet count §5.2 states for its item, in the fullest record here."""
    parsed = CAT020.parse_block(block(record(every_item())))["records"][0]["item_octets"]
    lengths = {ref: len(octets) // 2 for ref, octets in parsed.items()}
    wrong = {ref: (lengths[ref], stated) for ref, stated in ITEM_OCTETS.items()
             if lengths[ref] != stated}
    if wrong or len(lengths) != 28:
        raise AssertionError(f"encoder and §5.2 disagree on octets (emitted, stated): {wrong}; "
                             f"{len(lengths)} of 28 items present")


def main() -> None:
    check_layouts()
    for name, octets in fixtures().items():
        (FIXTURES / f"{name}.cat020").write_bytes(octets)
        (FIXTURES / f"{name}.parsed.json").write_text(
            json.dumps(CAT020.parse_block(octets), indent=2, sort_keys=True) + "\n")
    for directory, payloads in (("refusals", refusals()), ("malformed", malformed())):
        (FIXTURES / directory).mkdir(exist_ok=True)
        for name, octets in payloads.items():
            (FIXTURES / directory / f"{name}.cat020").write_bytes(octets)
    print(f"wrote {len(fixtures())} fixtures, {len(refusals())} refusals and "
          f"{len(malformed())} malformed payloads into {FIXTURES}")


if __name__ == "__main__":
    main()
