#!/usr/bin/env python3
"""Writes the synthetic digital selective calls of `fixtures/gmdss_dsc/` from the literals below: the
harness calls with their parsed twins, `malformed/`, `refusals/` and the three PROVENANCE.json records.
Every file is reproducible byte for byte and its provenance is this script.

    python build_fixtures.py            # write
    python build_fixtures.py --check    # compare with the committed files, write nothing
    python build_fixtures.py --pin      # rewrite the file table of spec/gmdss_dsc_pin.json

`--check` ends with CURRENT (exit 0) or STALE and the names (exit 1). The goldens are not written
here: `python -m synapse_cdm.harness --adapter gmdss_dsc --update-golden` writes them.

EVERYTHING IS SYNTHETIC and follows CONTRIBUTING.md, "Identifiers and places in observation
fixtures": ship stations `2990001xx`, the coast station `002990001`, the group `029900010` and the man
overboard device `972299001`, all on the maritime identification digits 299, which no administration
holds, and every position inside the Baltic rectangle. The error-check characters are computed here,
column by column, and not by the adapter. No recorded call is copied.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from synapse_cdm.adapters import gmdss_dsc

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "gmdss_dsc"
PIN = "gmdss_dsc/spec/gmdss_dsc_pin.json"

ORIGIN = (
    "Written by spec/build_fixtures.py from the literals in that script, to the pinned "
    "Recommendations ITU-R M.493-16 and M.821-1. No recorded call, no real vessel, station or "
    "casualty is copied."
)


def parity(symbols: str) -> str:
    """Section 10.2: for each of the seven information bits, one Y if the characters hold an odd
    number of them."""
    numbers = [int(symbol) for symbol in symbols.split()]
    columns = [sum(number // 2**bit % 2 for number in numbers) % 2 for bit in range(7)]
    return f"{sum(odd * 2**bit for bit, odd in enumerate(columns)):02d}"


def closed(symbols: str, eos: str) -> str:
    """The end of sequence, the check over what stands before it and the end, and the end twice."""
    return f"{symbols} {eos} {parity(f'{symbols} {eos}')} {eos} {eos}"


def call(specifier: str, *parts: str, eos: str = "127", expansion: str = "") -> str:
    text = f"{specifier} {closed(' '.join((specifier, *parts)), eos)}"
    return text + (f"\n{closed(expansion, eos)}" if expansion else "") + "\n"


SHIP, OTHER, THIRD = "29 90 00 10 10", "29 90 00 10 20", "29 90 00 10 30"
COAST, GROUP, DEVICE = "00 29 90 00 10", "02 99 00 01 00", "97 22 99 00 10"
UNKNOWN = NOTHING_5 = "126 126 126 126 126"
NOTHING_6 = f"{NOTHING_5} 126"
AREA = "05 80 21 01 02"  # north-west corner 58 N 021 E, one degree south, two degrees east
WEST_OF_KOLKA = "05 74 50 22 05"  # 57 45 N 022 05 E
GULF = "05 71 20 22 45"  # 57 12 N 022 45 E
AT_0815, NO_POSITION, NO_TIME = "08 15", "99 99 99 99 99", "88 88"
CHANNEL_16, CHANNEL_1006 = "90 00 16", "90 10 06"
KHZ_2182, KHZ_8291 = "02 18 20", "08 29 10"

CALLS = {
    # Table A1-4.1: distress alerts.
    "distress_alert_vhf": call("112", SHIP, "105", GULF, AT_0815, "100"),
    "distress_alert_position_not_included": call("112", SHIP, "107", NO_POSITION, NO_TIME, "100"),
    "distress_alert_expanded": call(
        "112", SHIP, "100", GULF, AT_0815, "109", expansion="100 34 56 67 89 101 01 12 00"
    ),
    "distress_alert_man_overboard": call("112", DEVICE, "110", NO_POSITION, NO_TIME, "126"),
    "distress_alert_unassigned_nature": call("112", SHIP, "111", GULF, AT_0815, "100"),
    "distress_alert_undefined_position": call("112", SHIP, "102", "45 71 20 22 45", "25 15", "100"),
    # Table A1-4.2: distress acknowledgements.
    "distress_acknowledgement": call(
        "116", "112", COAST, "110", SHIP, "105", GULF, AT_0815, "100"
    ),
    "distress_acknowledgement_radio_beacon": call(
        "116", "112", COAST, "110", OTHER, "112", WEST_OF_KOLKA, "07 40", "126"
    ),
    "distress_self_cancel": call("116", "112", SHIP, "110", SHIP, "107", GULF, AT_0815, "100"),
    # Table A1-4.3: distress alert relays.
    "distress_relay_individual": call(
        "120", COAST, "112", OTHER, "112", SHIP, "105", GULF, AT_0815, "100", eos="117"
    ),
    "distress_relay_area_unknown_ship": call(
        "102", AREA, "112", COAST, "112", UNKNOWN, "101", WEST_OF_KOLKA, "07 40", "109"
    ),
    "distress_relay_all_ships": call(
        "116", "112", COAST, "112", SHIP, "108", GULF, AT_0815, "100"
    ),
    # Table A1-4.4: distress alert relay acknowledgements.
    "distress_relay_acknowledgement": call(
        "120", OTHER, "112", COAST, "112", SHIP, "105", GULF, AT_0815, "100", eos="122"
    ),
    # Tables A1-4.5 to A1-4.7: urgency and safety.
    "urgency_all_ships": call("116", "110", SHIP, "100 126", CHANNEL_16, "126 126 126"),
    "urgency_medical_transport": call("102", AREA, "110", SHIP, "109 111", KHZ_2182, KHZ_2182),
    "safety_area_ten_hertz": call(
        "102", AREA, "108", COAST, "113 126", "40 83 76 50", "126 126 126 126"
    ),
    "safety_individual": call(
        "120", OTHER, "108", SHIP, "100 126", CHANNEL_1006, "126 126 126", eos="117"
    ),
    "safety_unable_to_comply": call(
        "120", SHIP, "108", OTHER, "104 102", CHANNEL_1006, "126 126 126", eos="122"
    ),
    "test_call": call("120", COAST, "108", SHIP, "118 126", NOTHING_6, eos="117"),
    "test_acknowledgement": call("120", SHIP, "108", COAST, "118 126", NOTHING_6, eos="122"),
    "position_request": call("120", SHIP, "108", COAST, "121 126", NOTHING_6, eos="117"),
    "position_acknowledgement": call(
        "120", COAST, "108", SHIP, "121 126", GULF, "126", AT_0815, eos="122",
        expansion="101 03 25 01",
    ),
    "position_not_agreed": call(
        "120", COAST, "108", THIRD, "121 126", NOTHING_6, NO_TIME, eos="122"
    ),
    "safety_group_departs_from_its_table": call(
        "114", GROUP, "108", COAST, "100 126", CHANNEL_16, "126 126 126"
    ),
    # Tables A1-4.8 to A1-4.9.2: routine calls and the automatic connection system.
    "routine_group": call("114", GROUP, "100", SHIP, "109 126", KHZ_8291, KHZ_8291),
    "routine_with_position": call(
        "120", COAST, "100", SHIP, "109 126", "55", WEST_OF_KOLKA, eos="117"
    ),
    "polling_call": call("120", SHIP, "100", COAST, "103 126", NOTHING_6, eos="117"),
    "automatic_connection_call": call(
        "120", OTHER, "106", SHIP, "109 122", KHZ_8291, KHZ_8291, eos="117"
    ),
}  # fmt: skip

_ALERT = CALLS["distress_alert_vhf"]
_EXPANDED = CALLS["distress_alert_expanded"]

# The same alert as `distress_alert_expanded`, whole, behind which the expansion sequence is damaged.
CALLS |= {
    "distress_alert_expansion_failed_check": _EXPANDED.replace(" 34 56 ", " 34 57 "),
    "distress_alert_expansion_without_its_end": _EXPANDED.rstrip()[:-4] + "\n",
    "distress_alert_expansion_without_a_specifier": call(
        "112", SHIP, "100", GULF, AT_0815, "109", expansion="34 56 67 89"
    ),
    "distress_alert_expansion_half_a_position": call(
        "112", SHIP, "100", GULF, AT_0815, "109", expansion="101 01 12 00 100 34 56"
    ),
}

MALFORMED = {
    "one_symbol_changed": _ALERT.replace(" 105 ", " 104 "),
    "check_character_changed": _ALERT.replace(f" {parity(f'112 {SHIP} 105 {GULF} {AT_0815} 100 127')} ", " 99 "),
    "format_specifier_once": _ALERT.removeprefix("112 "),
    "format_specifiers_that_differ": "116" + _ALERT.removeprefix("112"),
    "no_closing_end_of_sequence": _ALERT.rstrip()[:-4] + "\n",
    "cut_after_the_position": f"112 112 {SHIP} 105 {GULF}\n",
    "one_character_missing": call("112", SHIP, "105", GULF, "08", "100"),
    "one_character_too_many": call("112", SHIP, "105", GULF, AT_0815, "00", "100"),
    "ends_before_its_telecommand": call("116", "110", SHIP),
    "position_request_with_a_time": call("120", SHIP, "108", COAST, "121 126", NOTHING_6, AT_0815, eos="117"),
    "caller_with_a_command_symbol": call("112", "29 90 00 101 10", "105", GULF, AT_0815, "100"),
    "position_with_a_command_symbol": call("112", SHIP, "105", "05 71 20 22 126", AT_0815, "100"),
    "position_without_its_last_symbol": call("120", COAST, "108", SHIP, "121 126", GULF, "45", AT_0815, eos="122"),
    "symbol_number_128": _ALERT.replace(" 105 ", " 128 "),
    "symbol_number_of_one_digit": _ALERT.replace(" 00 ", " 0 "),
    "symbols_without_spaces": _ALERT.replace(" ", ""),
    "two_calls": _ALERT + _ALERT,
    "two_calls_and_an_expansion_between": _EXPANDED + _ALERT,
    "call_changed_before_a_whole_expansion": _EXPANDED.replace(" 05 71 ", " 05 70 "),
}  # fmt: skip

REFUSALS = {
    "automatic_service": call(
        "123", COAST, "100", SHIP, "100 126", CHANNEL_16, "106 00 00 00", eos="117"
    ),
    "vessel_traffic_area": call("103", AREA, "103", COAST, "118 126", NOTHING_6),
    "national_format_specifier": call("121", COAST, "100", SHIP, "118 126", NOTHING_6),
    "distress_category_with_telephony": call(
        "116", "112", COAST, "100", SHIP, "105", GULF, AT_0815, "100"
    ),
    "sentence_form": "$EXDSC,12,2990001010\r\n",
    "ten_element_characters": "BBBBYYYYBB BBBBYYYYBB YBYYYBBBYY\n",
}


def build() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for name, text in CALLS.items():
        files[f"{name}.dsc"] = text.encode("ascii")
        twin = gmdss_dsc.twin_of(text)
        files[f"{name}.parsed.json"] = (json.dumps(twin, indent=2) + "\n").encode("ascii")
    for directory, texts in (("malformed", MALFORMED), ("refusals", REFUSALS)):
        for name, text in texts.items():
            files[f"{directory}/{name}.dsc"] = text.encode("ascii")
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
