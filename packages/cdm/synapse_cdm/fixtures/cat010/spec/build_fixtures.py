#!/usr/bin/env python3
"""Build the CAT010 fixture set: the octets, the parsed twins and the provenance records.

    python build_fixtures.py            # write them
    python build_fixtures.py --check    # compare them with the directory and write nothing
    python -m synapse_cdm.harness --adapter cat010 --update-golden   # then READ it

Edit this file, never the `.cat010` octets and never the `.parsed.json` twins: a record's FSPEC and
its block's LEN are both functions of the contents, so a hand-edited byte is a mis-parse waiting to
happen.

EVERYTHING IS SYNTHETIC
-----------------------
No recorded traffic, no real airport and no real sensor. The SAC is 0, which §4.5.3 of the pinned
document fixes for a local data flow, and a SIC is a number the airport chooses. Target addresses
come from the `0029xx` block the ADS-B and CAT021 sets use, which is in no administration's range.
Positions are in the Gulf of Riga, off Ventspils, and one is in the South Pacific for its signs.

THE LAYOUT SUMS AGAINST THE DOCUMENT'S OWN OCTET COUNTS
-------------------------------------------------------
`ITEM_OCTETS` states each item's length as §5.2 gives it and `check_layouts()` holds the codec's
encoder to it.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
FIXTURES = HERE.parent.parent
sys.path.insert(0, str(FIXTURES.parent.parent.parent))

from synapse_cdm.adapters import asterix_cat010 as cat010          # noqa: E402
from synapse_cdm.adapters import cat010_codec as codec             # noqa: E402

PIN = "cat010/spec/cat010_pin.json"
SAC = 0
SIC = 0x10
#: The address the ADS-B, CAT021 and CAT048 sets also use: one airframe, one entity_id.
ADDRESS = 0x0029AB
ADDRESS_VEHICLE = 0x0029B0
ADDRESS_HELICOPTER = 0x0029B1
#: 06:00:00, fifteen minutes before the frozen clock the harness injects.
TOD_0600 = 6 * 3600 * 128


def six_bit(text: str) -> int:
    """Eight characters in the six-bit alphabet of I010/245 (ICAO Annex 10's)."""
    raw = 0
    for char in text.ljust(8):
        raw = (raw << 6) | (ord(char) - 64 if char.isalpha() else ord(char))
    return raw


def tod(raw: int = TOD_0600) -> dict:
    return {"time_of_day_raw": raw}


def wgs84(lat: float, lon: float) -> dict:
    return {"latitude_raw": codec.to_raw("latitude", lat),
            "longitude_raw": codec.to_raw("longitude", lon)}


def cartesian(x: float, y: float) -> dict:
    return {"x_raw": codec.to_raw("cartesian", x), "y_raw": codec.to_raw("cartesian", y)}


def polar(rho: float, theta: float) -> dict:
    return {"rho_raw": codec.to_raw("rho", rho), "theta_raw": codec.to_raw("theta", theta)}


def extended(item: str, *parts: dict) -> dict:
    """An item with extents; a field not named in a part is 0."""
    return {"parts": [{name: part.get(name, 0) for name, _width in layout}
                      for part, layout in zip(parts, codec.EXTENDED[item])]}


def report(*parts: dict) -> dict:
    return extended("I010/020", *parts)


def track(*parts: dict) -> dict:
    return extended("I010/170", *parts)


def status(**bits: int) -> dict:
    return {name: bits.get(name, 0) for name, _width in codec.FIXED["I010/550"]}


def explicit(contents: str) -> dict:
    return {"length": len(contents) // 2 + 1, "contents": contents}


def identification(text: str, sti: int = 0, spare: int = 0) -> dict:
    return {"sti": sti, "spare": spare, "identification_raw": six_bit(text)}


def record(message_type: int, items: dict | None = None, *, time: dict | None = None,
           sic: int = SIC, fspec: str | None = None, without: tuple[str, ...] = ()) -> dict:
    """One record. `fspec` replaces the shortest FSPEC; `without` drops an item."""
    fields = {"I010/010": {"sac": SAC, "sic": sic}, "I010/000": {"message_type": message_type},
              "I010/140": time or tod(), **(items or {})}
    fields = {item: value for item, value in fields.items() if item not in without}
    frns = sorted(cat010.FRN_BY_ITEM[item] for item in fields)
    return {"fspec": fspec or codec.write_fspec(frns).hex(), "items": fields}


def block(*records: dict) -> bytes:
    return cat010.build_block(list(records))


# ==================================================================== what is translated

#: Every item Table 2 allows in a target report, every part of the three items with extents, and
#: SP and RE.
FULL_TARGET = {
    "I010/020": report({"typ": 1, "dcr": 1, "chn": 1, "gbs": 1}, {"lop": 1, "tot": 1}, {"spi": 1}),
    "I010/041": wgs84(57.39, 21.56),
    "I010/040": polar(1200, 45.0),
    "I010/042": cartesian(848, 849),
    "I010/200": {"ground_speed_raw": codec.to_raw("ground_speed", 12 / 3600),
                 "track_angle_raw": codec.to_raw("track_angle", 90.0)},
    "I010/202": {"vx_raw": codec.to_raw("velocity", 6.25), "vy_raw": codec.to_raw("velocity", 0)},
    "I010/161": {"spare": 0, "track_number": 1201},
    "I010/170": track({"mah": 1, "tcc": 1, "sth": 1}, {"tom": 1, "dou": 2, "mrs": 1}, {"gho": 1}),
    "I010/060": {"v": 0, "g": 0, "l": 1, "spare": 0, "code_raw": 0o2045},
    "I010/220": {"address_raw": ADDRESS},
    "I010/245": identification("TEST010"),
    "I010/250": {"rep": 2, "registers": [
        {"data": "10203040506070", "bds1": 4, "bds2": 0},
        {"data": "a1a2a3a4a5a6a7", "bds1": 6, "bds2": 5}]},
    "I010/300": {"vfi": 16},
    "I010/090": {"v": 0, "g": 0, "flight_level_raw": codec.to_raw("flight_level", 0.25)},
    "I010/091": {"height_raw": codec.to_raw("height", 25.0)},
    "I010/270": extended("I010/270", {"length_raw": 38}, {"orientation_raw": 32},
                         {"width_raw": 34}),
    "I010/310": {"trb": 0, "msg": 2},
    "I010/500": {"sigma_x_raw": codec.to_raw("sigma", 3.5), "sigma_y_raw": codec.to_raw(
        "sigma", 4.25), "covariance_raw": codec.to_raw("covariance", -2.5)},
    "I010/280": {"rep": 2, "presences": [
        {"drho_raw": codec.to_raw("presence_rho", -12), "dtheta_raw": codec.to_raw(
            "presence_theta", 0.45)},
        {"drho_raw": codec.to_raw("presence_rho", 9), "dtheta_raw": codec.to_raw(
            "presence_theta", -0.3)}]},
    "I010/131": {"pam": 200},
    "I010/210": {"ax_raw": codec.to_raw("acceleration", 1.25), "ay_raw": codec.to_raw(
        "acceleration", -0.5)},
    "SP": explicit("0badc0de"),
    "RE": explicit("cafe"),
}


def fixtures() -> dict[str, bytes]:
    """Every translatable block, by name."""
    out: dict[str, bytes] = {}

    # ---- service messages
    out["start_of_update_cycle"] = block(record(2))
    out["periodic_status_operational"] = block(record(3, {"I010/550": status()}))
    out["event_triggered_status_nogo_with_every_fault"] = block(record(4, {
        "I010/550": status(nogo=2, ovl=1, tsv=1, div=1, ttf=1)}))
    out["undefined_message_type_without_a_time"] = block(record(5, without=("I010/140",)))

    # ---- who the target is
    out["aircraft_by_multilateration"] = block(record(1, {
        "I010/020": report({"typ": 1, "gbs": 1}, {"tot": 1}),
        "I010/041": wgs84(57.391, 21.562), "I010/220": {"address_raw": ADDRESS},
        "I010/245": identification("TEST010"),
        "I010/060": {"v": 0, "g": 0, "l": 0, "spare": 0, "code_raw": 0o2045},
        "I010/161": {"spare": 0, "track_number": 7}, "I010/170": track({"tcc": 1}),
        "I010/200": {"ground_speed_raw": codec.to_raw("ground_speed", 15 / 3600),
                     "track_angle_raw": codec.to_raw("track_angle", 270.0)}}))
    out["ads_b_target_in_the_southern_and_western_hemispheres"] = block(record(1, {
        "I010/020": report({"typ": 2}), "I010/041": wgs84(-48.875, -123.375),
        "I010/220": {"address_raw": ADDRESS}}))
    out["ground_vehicle_in_trouble"] = block(record(1, {
        "I010/020": report({"typ": 1}, {"tot": 2}), "I010/041": wgs84(57.3895, 21.5585),
        "I010/220": {"address_raw": ADDRESS_VEHICLE}, "I010/300": {"vfi": 6},
        "I010/310": {"trb": 1, "msg": 3}}))
    out["vehicle_known_only_by_its_fleet"] = block(record(1, {
        "I010/020": report({"typ": 5}), "I010/041": wgs84(57.3893, 21.5581),
        "I010/300": {"vfi": 7}, "I010/310": {"trb": 0, "msg": 4}}))
    out["helicopter_above_the_surface"] = block(record(1, {
        "I010/020": report({"typ": 0}, {"tot": 3}), "I010/041": wgs84(57.3902, 21.5612),
        "I010/220": {"address_raw": ADDRESS_HELICOPTER},
        "I010/091": {"height_raw": codec.to_raw("height", 150.0)}}))
    out["field_monitor"] = block(record(1, {
        "I010/020": report({"typ": 1}, {"tst": 1, "rab": 1}), "I010/041": wgs84(57.3888, 21.559)}))
    out["addresses_that_name_no_target"] = block(
        record(1, {"I010/020": report({"typ": 1}), "I010/041": wgs84(57.3891, 21.5601),
                   "I010/220": {"address_raw": 0}}),
        record(1, {"I010/020": report({"typ": 1}), "I010/041": wgs84(57.3891, 21.5601),
                   "I010/220": {"address_raw": 0xFFFFFF}}))

    # ---- where it is: positions that need a site
    out["primary_plot_polar_only"] = block(record(1, {
        "I010/020": report({"typ": 3}), "I010/040": polar(845, 211.5), "I010/131": {"pam": 87},
        "I010/280": {"rep": 0, "presences": []}}))
    out["magnetic_loop_start"] = block(record(1, {
        "I010/020": report({"typ": 4}, {"lop": 1}), "I010/042": cartesian(310, -1290)}))
    out["track_in_the_ground_plane"] = block(record(1, {
        "I010/020": report({"typ": 3}), "I010/042": cartesian(-420, 1015),
        "I010/202": {"vx_raw": codec.to_raw("velocity", -3), "vy_raw": codec.to_raw(
            "velocity", 4)},
        "I010/161": {"spare": 0, "track_number": 1202}, "I010/170": track({"tcc": 1, "sth": 1})}))
    out["track_in_the_sensor_plane"] = block(record(1, {
        "I010/020": report({"typ": 3}), "I010/042": cartesian(-420, 1015),
        "I010/202": {"vx_raw": 0, "vy_raw": 0},
        "I010/161": {"spare": 0, "track_number": 1203}, "I010/170": track({}),
        "I010/090": {"v": 0, "g": 0, "flight_level_raw": codec.to_raw("flight_level", 1.0)}}))

    # ---- what happened to it
    out["extrapolated_track_then_its_last_report"] = block(
        record(1, {"I010/020": report({"typ": 3}), "I010/041": wgs84(57.3899, 21.5571),
                   "I010/161": {"spare": 0, "track_number": 1204},
                   "I010/170": track({"cst": 3}, {"tom": 2, "dou": 6})}),
        record(1, {"I010/020": report({"typ": 3}), "I010/041": wgs84(57.3899, 21.5571),
                   "I010/161": {"spare": 0, "track_number": 1204},
                   "I010/170": track({"tre": 1, "cst": 3})}, time=tod(TOD_0600 + 128)))

    # ---- the wire
    out["every_item_a_target_report_may_carry"] = block(record(1, FULL_TARGET))
    out["an_item_table_2_marks_never_present"] = block(
        record(1, {"I010/020": report({"typ": 3}), "I010/550": status(nogo=1)}))
    out["spare_bits_set"] = block(
        record(1, {"I010/020": report({"typ": 1}, {}, {"spare": 0x2A}),
                   "I010/060": {"v": 1, "g": 1, "l": 0, "spare": 1, "code_raw": 0o7777},
                   "I010/161": {"spare": 0xA, "track_number": 4095},
                   "I010/170": track({"cnf": 1}, {}, {"spare": 0x15}),
                   "I010/245": identification("", sti=1, spare=0x2A)}),
        record(3, {"I010/550": status(spare=3)}))
    out["values_the_edition_does_not_define"] = block(
        record(1, {"I010/020": report({"typ": 6}, {"lop": 3}), "I010/170": track({}, {"dou": 7}),
                   "I010/245": identification("", sti=3), "I010/300": {"vfi": 17},
                   "I010/310": {"trb": 0, "msg": 0},
                   "I010/280": {"rep": 1, "presences": [{"drho_raw": 0x80, "dtheta_raw": 0x80}]}}),
        record(4, {"I010/550": status(nogo=3)}))
    out["fspec_longer_than_it_needs_to_be"] = block(record(2, fspec="d10100"))
    out["reported_before_midnight_and_received_after"] = block(
        record(2, time=tod(codec.SECONDS_PER_DAY * 128 - 1)))
    out["one_update_cycle_of_two_sensors"] = block(
        record(2),
        record(1, {"I010/020": report({"typ": 3}), "I010/041": wgs84(57.3896, 21.5594)}),
        record(1, {"I010/020": report({"typ": 1}, {"tot": 1}), "I010/041": wgs84(57.391, 21.562),
                   "I010/220": {"address_raw": ADDRESS}}, sic=SIC + 1),
        record(3, {"I010/550": status(nogo=1, div=1)}, sic=SIC + 1))
    return out


# ====================================================================== what is refused


def refusals() -> dict[str, bytes]:
    """Every block whose refusal is the expected output, by the reason it is refused."""
    target = {"I010/020": report({"typ": 1})}
    whole = block(record(2))

    def raw(body: str) -> bytes:
        octets = bytes.fromhex(body)
        return bytes([10]) + (len(octets) + 3).to_bytes(2, "big") + octets

    head = "0010" "01" "20" "2a3000"
    return {
        "wrong_category": bytes([48]) + whole[1:],
        "length_disagrees_with_the_buffer": whole[:1] + b"\x00\x0b" + whole[3:],
        "missing_data_source": raw("50" "02" "2a3000"),
        "target_report_missing_its_time_of_day": block(record(1, target, without=("I010/140",))),
        "spare_frn_set": raw("d1010108" "0010" "02" "2a3000"),
        "fspec_with_a_fifth_octet": raw("d101010101" "0010" "02" "2a3000"),
        "extent_past_the_third_part": raw("f0" "0010" "01" "21010100" "2a3000"),
        "mode_s_registers_repeated_zero_times": raw("f10180" + head + "00"),
        "special_purpose_field_of_length_zero": raw("f1010104" + head + "00"),
        "item_cut_off_by_the_end_of_the_block": raw("f8" + head + "28cd"),
        "latitude_past_the_pole": block(record(1, {**target, "I010/041": {
            "latitude_raw": 0x40000001, "longitude_raw": 0}})),
        "time_of_day_that_is_no_time_of_day": block(record(
            2, time=tod(codec.SECONDS_PER_DAY * 128))),
    }


def malformed() -> dict[str, bytes]:
    whole = fixtures()["aircraft_by_multilateration"]
    return {
        "truncated_payload": whole[:-5],
        "declared_length_longer_than_the_block": whole[:1] + b"\xff\xff" + whole[3:],
    }


# ============================================================================= the check

#: §5.2's Format line for each item of fixed length. The others are held shape by shape below.
ITEM_OCTETS: dict[str, int] = {
    "I010/000": 1, "I010/010": 2, "I010/040": 4, "I010/041": 8, "I010/042": 4, "I010/060": 2,
    "I010/090": 2, "I010/091": 2, "I010/131": 1, "I010/140": 3, "I010/161": 2, "I010/200": 4,
    "I010/202": 4, "I010/210": 2, "I010/220": 3, "I010/245": 7, "I010/300": 1, "I010/310": 1,
    "I010/500": 4, "I010/550": 1,
}


def check_layouts() -> None:
    """The encoder emits exactly the octets §5.2 states for each item."""
    shapes = [(item, {name: 0 for name, _width in codec.FIXED[item]}, octets)
              for item, octets in ITEM_OCTETS.items()]
    shapes += [(item, extended(item, *({},) * parts), parts)
               for item in codec.EXTENDED for parts in (1, 2, 3)]
    shapes += [("I010/250", {"rep": n, "registers": [
        {"data": "00" * 7, "bds1": 0, "bds2": 0}] * n}, 1 + 8 * n) for n in (1, 2)]
    shapes += [("I010/280", {"rep": n, "presences": [
        {"drho_raw": 0, "dtheta_raw": 0}] * n}, 1 + 2 * n) for n in (0, 1, 2)]
    shapes += [(item, explicit("00" * n), 1 + n) for item in ("SP", "RE") for n in (0, 3)]
    wrong = [f"{item}: {octets} octet(s) stated, {len(codec.encode_item(item, fields))} emitted"
             for item, fields, octets in shapes
             if len(codec.encode_item(item, fields)) != octets]
    unchecked = set(cat010.FRN_BY_ITEM) - {item for item, _fields, _octets in shapes}
    if wrong or unchecked:
        raise AssertionError(f"layouts: {wrong}; items with no stated length: {sorted(unchecked)}")


# ============================================================================= the files


def provenance(directory: str, names: list[str], what: str) -> bytes:
    return (json.dumps({
        "schema_id": "synapse.fixture-provenance/v1",
        "directory": directory,
        "fixtures": [{
            "classification": "PUBLIC", "file": name, "operational_data": False,
            "origin": f"{what}, built from field values by cat010/spec/build_fixtures.py, the only "
                      "thing that writes this directory. No recorded traffic is behind it.",
            "personal_data": False, "standard_ref": PIN, "synthetic": True,
        } for name in sorted(names)],
    }, indent=2, sort_keys=True) + "\n").encode("utf-8")


def planned() -> dict[pathlib.Path, bytes]:
    files: dict[pathlib.Path, bytes] = {}
    for name, octets in fixtures().items():
        files[FIXTURES / f"{name}.cat010"] = octets
        files[FIXTURES / f"{name}.parsed.json"] = (
            json.dumps(cat010.parse_block(octets), indent=2, sort_keys=True) + "\n").encode()
    for folder, blocks in (("refusals", refusals()), ("malformed", malformed())):
        files.update({FIXTURES / folder / f"{name}.cat010": octets
                      for name, octets in blocks.items()})
    for folder, what in ((FIXTURES, "Synthetic CAT010 data block"),
                         (FIXTURES / "refusals", "Synthetic CAT010 data block the adapter refuses"),
                         (FIXTURES / "malformed", "Synthetic malformed CAT010 payload")):
        label = "cat010" if folder == FIXTURES else f"cat010/{folder.name}"
        files[folder / "PROVENANCE.json"] = provenance(
            label, [path.name for path in files if path.parent == folder], what)
    return files


def main(argv: list[str]) -> int:
    check_layouts()
    files = planned()
    if "--check" in argv:
        stale = [path.name for path, octets in files.items()
                 if not path.exists() or path.read_bytes() != octets]
        print("CURRENT" if not stale else f"STALE: {', '.join(stale)}")
        return 1 if stale else 0
    for path, octets in files.items():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(octets)
    print(f"wrote {len(files)} files: {len(fixtures())} blocks with their twins, "
          f"{len(refusals())} refusals, {len(malformed())} malformed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
