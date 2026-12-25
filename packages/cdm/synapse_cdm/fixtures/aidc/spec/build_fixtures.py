#!/usr/bin/env python3
"""Writes the synthetic AIDC fixtures of `fixtures/aidc/` from the literals below: the harness
messages with their parsed twins, `malformed/`, `refusals/` and the three PROVENANCE.json records.
Every file is reproducible byte for byte and its provenance is this script.

    python build_fixtures.py            # write
    python build_fixtures.py --check    # compare with the committed files, write nothing
    python build_fixtures.py --pin      # rewrite the file table of spec/aidc_pin.json

`--check` ends with CURRENT (exit 0) or STALE and the names (exit 1). The goldens are not written
here: `python -m synapse_cdm.harness --adapter aidc --update-golden` writes them.

EVERYTHING IS SYNTHETIC and follows CONTRIBUTING.md, "Identifiers and places in observation
fixtures": the units `XZZUZQZX` and `XZZVZQZX`, aerodromes `XZZA` to `XZZC`, named points `XZZAA` to
`XZZAE`, the ATS route `X901`, call signs `EXRCS51` to `EXRCS72`, registrations of seven digits, the
aircraft address `002951`, and every position inside the Baltic rectangle. No file is a copy of a
published example.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from synapse_cdm.adapters import aidc

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "aidc"
PIN = "aidc/spec/aidc_pin.json"

ORIGIN = (
    "Written by spec/build_fixtures.py from the literals in that script, to the pinned PAN ICD for "
    "AIDC, Version 1.0. No published example, no real flight, aircraft, unit, aerodrome or route is "
    "copied."
)
NORTH, SOUTH = "XZZUZQZX", "XZZVZQZX"


def sent(
    number: int, text: str, answers: str | None = None, sender: str = NORTH, crc: str | None = None,
    stamp: str | None = None, envelope: str = "",
) -> str:
    """A message with its header: the number, the reference, the time stamp and the checksum."""
    minute = number % 60
    header = f"2807{minute:02d} {sender} 2.{number:06d}-"
    header += f"3.{answers}-" if answers else ""
    header += f"4.{stamp or f'26122807{minute:02d}15'}-5.{crc or aidc.crc_of(text)}-"
    return f"{envelope}{header}\n{text}\n"


ROUTE = "N0450F350 XZZAA X901 XZZAB DCT XZZAC"

MESSAGES = {
    # Notification with every optional field, a truncated route and the full envelope.
    "abi_notification": sent(
        1,
        f"""(ABI-EXRCS51/A1234-XZZA-XZZAB/0815F350-XZZB
-8/IS
-9/B77W/H
-10/SDE2FGIJ1RWY/LB1D1
-15/{ROUTE} T
-18/PBN/A1L1 REG/0000051 OPR/XZZ RMK/SYNTHETIC)""",
        envelope=f"FF {SOUTH} XZZWZQZX\n",
    ),
    # Notification at a position in degrees, in a block, climbing into it, with a Mach number.
    "abi_block_level": sent(
        2, "(ABI-EXRCS52-XZZA-5706N02124E/0822F310F350F290A/GM084/W20L-XZZB-9/A359/H"
        "-15/M084F330 57N021E 5706N02124E XZZAC)"
    ),
    "cpl_current_flight_plan": sent(
        3,
        f"""(CPL-EXRCS53/A2345-IS
-B789/H-SDE2FGIJ1RWY/LB1
-XZZA-XZZAB/0841F370
-{ROUTE}
-XZZB
-PBN/A1L1 REG/0000053 RMK/SYNTHETIC FLIGHT)""",
    ),
    # Descending through the boundary with seconds in the estimate.
    "est_estimate": sent(4, "(EST-EXRCS54/A3456-XZZA-XZZAB/085530F310F330B/O30R-XZZB)"),
    "pac_preliminary_activate": sent(
        5, "(PAC-EXRCS55-XZZC-XZZAD/0903F330F110A-XZZB-8/IS-9/B738/M)"
    ),
    "mac_diverted": sent(6, "(MAC-EXRCS54/A3456-XZZA-XZZB-18/RMK/DIVERTED TO XZZC)"),
    # A proposal, the counter-proposal with a new destination, and the acceptance.
    "cdn_new_level": sent(7, "(CDN-EXRCS53/A2345-XZZA-XZZB-14/XZZAB/0843F390F370C/EM082)"),
    "cdn_new_destination": sent(
        101, f"(CDN-EXRCS53/A2345-XZZA-XZZB-14/XZZAB/0843F350\n-15/{ROUTE}-DEST/5742N02324E)",
        "XZZU000007", SOUTH,
    ),
    "acp_acceptance": sent(8, "(ACP-EXRCS53/A2345-XZZA-XZZB)", "XZZV000007"),
    "rej_rejection": sent(102, "(REJ-EXRCS52-XZZA-XZZB)", "XZZU000002", SOUTH),
    "pcm_profile": sent(
        9, "(PCM-EXRCS53/A2345-XZZA-XZZAC057030/0844F350-XZZB\n-10/SDE2FGIJ1RWY/LB1)"
    ),
    # Every element of a track update, and the zeros that cancel.
    "tru_track_update": sent(
        10,
        "(TRU-EXRCS53/A2345-XZZA-XZZB\n"
        "-RFL/F390F370C PRL/F340 HDG/045 CFL/F310F330F290A SPD/I0250 DCT/XZZAC OTD/W25E)",
    ),
    "tru_cancelled": sent(11, "(TRU-EXRCS53/A2345-XZZA-XZZB-SPD/0 OTD/0)"),
    "toc_transfer": sent(12, "(TOC-EXRCS53/A2345-XZZA-XZZB)"),
    "emg_emergency": sent(
        13, "(EMG-EXRCS56-RMK/SYNTHETIC EXERCISE - NOT AN EMERGENCY)", envelope=f"SS {SOUTH}\n"
    ),
    "mis_to_a_function": sent(14, "(MIS-/ASUP-RMK/SYNTHETIC TEXT FOR THE SUPERVISOR)"),
    "lam_acknowledgement": sent(103, "(LAM)", "XZZU000003", SOUTH),
    "lrm_error": sent(
        104, "(LRM-RMK/17/16/SYNTHETIC ERROR TEXT WITH A / IN IT)", "XZZU000005", SOUTH
    ),
    "fan_logon": sent(
        15,
        "(FAN-EXRCS53/A2345-XZZA-XZZB\n"
        "-SMI/FML FMH/EXRCS53 REG/00-00053 CODE/002951 FPO/5706N02124E FCO/ATC01 FCO/ADS01)",
    ),
    "fcn_connected": sent(
        105, "(FCN-EXRCS53/A2345-XZZA-XZZB-CPD/2 FREQ/118.005)", None, SOUTH
    ),
    # A report whose registration has a hyphen, and the zero that ends the reports.
    "ads_report": sent(16, "(ADS-EXRCS53/A2345-XZZA-XZZB\n-ADS/.00-0000530300000000000000)"),
    "ads_no_more": sent(17, "(ADS-EXRCS53/A2345-XZZA-XZZB-ADS/0)"),
}  # fmt: skip

_EST = "(EST-EXRCS72-XZZA-XZZAB/0815F350-XZZB)"

REFUSALS = {
    "text_without_a_header": _EST + "\n",
    "optional_data_field_1": f"280730 {NORTH} 1.XZ-2.000090-4.261228073015-5.{aidc.crc_of(_EST)}-\n{_EST}\n",
    "envelope_of_a_fixed_network": "\x01XZA0001 280730\r\n" + sent(90, _EST) + "\x03",
    "message_number_in_the_text": sent(90, "(ESTXZZU/XZZV090-EXRCS72-XZZA-XZZAB/0815F350-XZZB)"),
    "doc_4444_message": sent(90, "(DEP-EXRCS72-XZZA0815-XZZB)"),
}

MALFORMED = {
    "checksum_of_another_text": sent(90, _EST, crc="0000"),
    "no_time_stamp": f"280730 {NORTH} 2.000090-5.{aidc.crc_of(_EST)}-\n{_EST}\n",
    "time_stamp_of_month_thirteen": sent(90, _EST, stamp="261328073015"),
    "filing_time_of_day_zero": sent(90, _EST).replace("280730 ", "000730 ", 1),
    "no_closing_parenthesis": sent(90, _EST[:-1]),
    "two_messages": sent(90, "(LAM)(LAM)"),
    "estimate_without_a_destination": sent(90, "(EST-EXRCS72-XZZA-XZZAB/0815F350)"),
    "acknowledgement_with_a_flight": sent(90, "(LAM-EXRCS72)"),
    "notification_without_a_route": sent(90, _EST.replace("EST", "ABI")[:-1] + "-9/B738/M)"),
    "field_the_message_does_not_have": sent(90, "(CDN-EXRCS72-XZZA-XZZB-9/B738/M)"),
    "amended_field_twice": sent(90, "(CDN-EXRCS72-XZZA-XZZB-10/S-10/G)"),
    "destination_before_another_field": sent(90, "(CDN-EXRCS72-XZZA-XZZB-DEST/XZZC-10/S)"),
    "ssr_code_with_an_eight": sent(90, _EST.replace("EXRCS72", "EXRCS72/A1238")),
    "departure_with_a_time": sent(90, _EST.replace("XZZA-", "XZZA0700-")),
    "estimate_at_minute_sixty": sent(90, _EST.replace("0815", "0860")),
    "estimate_beyond_the_pole": sent(90, _EST.replace("XZZAB/", "9100N02124E/")),
    "degrees_with_minutes_on_one_side": sent(90, _EST.replace("XZZAB/", "57N02124E/")),
    "cruise_climb_into_a_block": sent(90, _EST.replace("F350", "F310F350F290C")),
    "offset_to_both_sides": sent(90, _EST.replace("F350", "F350/O30E")),
    "deviation_with_a_leading_zero": sent(90, _EST.replace("F350", "F350/W020L")),
    "deviation_before_the_mach_number": sent(90, _EST.replace("F350", "F350/W20L/GM084")),
    "route_without_a_speed": sent(90, "(CDN-EXRCS72-XZZA-XZZB-15/XZZAA X901 XZZAB)"),
    "track_update_out_of_order": sent(90, "(TRU-EXRCS72-XZZA-XZZB-HDG/045 RFL/F350)"),
    "track_update_with_nothing": sent(90, "(TRU-EXRCS72-XZZA-XZZB)"),
    "heading_of_zero": sent(90, "(TRU-EXRCS72-XZZA-XZZB-HDG/000)"),
    "logon_without_an_application": sent(
        90, "(FAN-EXRCS72-XZZA-XZZB-SMI/FML FMH/EXRCS72 REG/0000072)"
    ),
    "connection_status_of_three": sent(90, "(FCN-EXRCS72-XZZA-XZZB-CPD/3)"),
    "error_code_with_a_leading_zero": sent(90, "(LRM-RMK/017/16/SYNTHETIC)"),
    "remark_without_its_indicator": sent(90, "(MIS-EXRCS72-SYNTHETIC)"),
}  # fmt: skip


def build() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for name, text in MESSAGES.items():
        files[f"{name}.aidc"] = text.encode("ascii")
        twin = aidc.twin_of(text)
        files[f"{name}.parsed.json"] = (json.dumps(twin, indent=2) + "\n").encode("ascii")
    for directory, texts in (("malformed", MALFORMED), ("refusals", REFUSALS)):
        for name, text in texts.items():
            files[f"{directory}/{name}.aidc"] = text.encode("ascii")
    for directory in ("", "malformed/", "refusals/"):
        names = [
            rel[len(directory) :] for rel in files
            if rel.startswith(directory) and "/" not in rel[len(directory) :]
        ]
        record = provenance((NAME + "/" + directory).rstrip("/"), names)
        files[f"{directory}PROVENANCE.json"] = record.encode("ascii")
    return files


def provenance(directory: str, names: list[str]) -> str:
    record = {
        "schema_id": "synapse.fixture-provenance/v1",
        "directory": directory,
        "fixtures": [
            {
                "file": name,
                "synthetic": True,
                "classification": "PUBLIC",
                "operational_data": False,
                "personal_data": False,
                "origin": ORIGIN,
                "standard_ref": PIN,
            }
            for name in sorted(names)
            if name != "PROVENANCE.json"
        ],
    }
    return json.dumps(record, indent=2) + "\n"


def write_pin() -> None:
    from synapse_cdm.evidence import digest

    pin = HERE / f"{NAME}_pin.json"
    record = json.loads(pin.read_text(encoding="utf-8"))
    files = {}
    for rel in sorted(build()):
        sha256, size = digest(ROOT / rel)
        files[rel] = {"sha256": sha256, "bytes": size}
    record["files"], record["file_count"] = files, len(files)
    pin.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"pinned {len(files)} files")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="compare, write nothing")
    parser.add_argument("--pin", action="store_true", help="rewrite the pin record's file table")
    args = parser.parse_args(argv)
    if args.pin:
        write_pin()
        return 0
    files = build()
    if args.check:
        stale = [
            rel for rel, data in sorted(files.items())
            if not (ROOT / rel).is_file() or (ROOT / rel).read_bytes() != data
        ]
        print("CURRENT" if not stale else "STALE: " + ", ".join(stale))
        return 1 if stale else 0
    for rel, data in files.items():
        (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / rel).write_bytes(data)
    print(f"wrote {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
