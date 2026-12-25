#!/usr/bin/env python3
"""Writes the synthetic OLDI fixtures of `fixtures/oldi/` from the literals below: the harness
messages with their parsed twins, `malformed/`, `refusals/` and the three PROVENANCE.json records.
Every file is reproducible byte for byte and its provenance is this script.

    python build_fixtures.py            # write
    python build_fixtures.py --check    # compare with the committed files, write nothing
    python build_fixtures.py --pin      # rewrite the file table of spec/oldi_pin.json

`--check` ends with CURRENT (exit 0) or STALE and the names (exit 1). The goldens are not written
here: `python -m synapse_cdm.harness --adapter oldi --update-golden` writes them.

EVERYTHING IS SYNTHETIC and follows CONTRIBUTING.md, "Identifiers and places in observation
fixtures": units `XZZU1` to `XZZU3`, aerodromes `XZZA` and `XZZB`, named points `XZZAA` to `XZZAE`, the
ATS route `X901`, call signs `EXRCS21` to `EXRCS41`, the aircraft address `002921`, ATN addresses
that are zeros but for their last digits, and every position inside the Baltic rectangle. No file is
a copy of a published example.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from synapse_cdm.adapters import oldi

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "oldi"
PIN = "oldi/spec/oldi_pin.json"

ORIGIN = (
    "Written by spec/build_fixtures.py from the literals in that script, to the pinned "
    "EUROCONTROL-SPEC-106 Edition 6.0. No published example, no real flight, aircraft, unit, "
    "aerodrome or route is copied."
)


def party(number: int, name: str = "REFDATA", sender: str = "XZZU1", receiver: str = "XZZU2") -> str:
    return f"-{name} -SENDER -FAC {sender} -RECVR -FAC {receiver} -SEQNUM {number:03d}"


def back(number: int, answers: int | None = None) -> str:
    """A message of the accepting unit, and the one it answers."""
    own = party(number, sender="XZZU2", receiver="XZZU1")
    return own if answers is None else f"{own}\n{party(answers, 'MSGREF')}"


ROUTE = "-ROUTE N0450F330 XZZAA X901 XZZAB DCT XZZAC"
EQCST = "-BEGIN EQCST -EQPT W/EQ -EQPT Y/EQ -EQPT U/NO -SUREQPT S/EQ -END EQCST"
ENDS = "-ADEP XZZA -ADES XZZB"
CMLTSP = "0" * 36 + "11"

MESSAGES = {
    # Advance boundary information with every mandatory item and the agreed ones.
    "abi_notification": f"""-TITLE ABI
{party(1)}
-ARCID EXRCS21
-SSRCODE A1234
-ADEP XZZA
-COORDATA
  -PTID XZZAB
  -TO 0815
  -TFL F330
-ADES XZZB
-ARCTYP A320
-WKTRC M
-FLTTYP S
{EQCST}
{ROUTE}
-FLTRUL I
-ALTRNT1 XZZC
-ALTRNT2 XZZD
-PBN A1B1D1
""",
    # An activation at a gate, for a flight still climbing at the boundary.
    "act_activation_at_a_gate": f"""-TITLE ACT {party(2)} -ARCID EXRCS22 -SSRCODE A2345 {ENDS}
-COORDATA -GID GATE1 -TO 0821 -TFL F290 -SFL F250A -ARCTYP B738 -NBARC 1 -WKTRC M -FLTTYP N
{EQCST} {ROUTE} -SECTOR XZE1 -PREVSSRCODE A2001
""",
    # An activation that leaves mandatory items out, with a field of a bilateral agreement.
    "act_items_missing": f"""-TITLE ACT {party(3)} -ARCID EXRCS23 {ENDS}
-COORDATA -PTID XZZAB -TO 0830 -TFL F310 -ARCTYP A321 -XZLOCAL KEPT AS IT STANDS
""",
    # The time and the level have changed.
    "rev_revision": f"""-TITLE REV {party(4)} {party(2, "MSGREF")} -ARCID EXRCS22 {ENDS}
-COORDATA -GID GATE1 -TO 0826 -TFL F270 -SSRCODE A2346
""",
    "mac_abrogation": f"""-TITLE MAC {party(5)} {party(3, "MSGREF")} -ARCID EXRCS23 {ENDS}
-CSTAT -STATID INI -STATREASON CAN
""",
    # Before departure, asking the next unit for a code.
    "pac_before_departure": f"""-TITLE PAC {party(6)} -ARCID EXRCS24 -SSRCODE REQ {ENDS}
-ETOT 0905 -ARCTYP A320 -FLTTYP S {EQCST} {ROUTE} -EOBT 0850 -EOBD 261228 -RWYDEP 18L -SID XZZAA1A
""",
    "lam_acknowledgement": f"""-TITLE LAM {back(1, 2)}
""",
    # The trajectory with coordinates: read in full, and drawn as no plan.
    "bfd_trajectory": f"""-TITLE BFD {party(7)} -ARCID EXRCS25 -SSRCODE A3456 {ENDS} -ARCTYP A332
-GEO -GEOID GEO01 -LATTD 570600N -LONGTD 0212400E
-GEO -GEOID GEO02 -LATTD 574200N -LONGTD 0232400E
-REF -REFID REF01 -PTID XZZAC -BRNG 090 -DISTNC 15
-BEGIN RTEPTS
  -PT -PTID GEO01 -FL F290 -ETO 261228081000
  -PT -PTID GEO02 -FL F330 -ETO 261228082500 -PTRFL F350 -PTSPEED N0460
-END RTEPTS
-DCT XZZAA REF01 -RFL F350 -SPEED N0460 -SECTOR XZE1
""",
    # The landing, stated with its day, and with a time of the message itself.
    "tfd_termination": f"""-TITLE TFD {party(8)} {party(7, "MSGREF")} -ARCID EXRCS25 {ENDS}
-EOBD 261228 -EOBT 0655 -ADA 261228 -ATA 0912 -TIMESTAMP 261228091230
""",
    # The change of frequency, with what the flight is cleared to do.
    "cof_change_of_frequency": f"""-TITLE COF {party(9)} -ARCID EXRCS22 -RELEASE F -CFL -FL F270 -AHEAD 045
-DCT XZZAB XZZAC -ASPEED N0430 -SPEEDLIMIT MIN -RATE C15 -RATELIMIT EQL -FREQ 118005 -SECTOR XZE1
""",
    # The logon of both generations of the data link.
    "lof_logon": f"""-TITLE LOF {party(10)} -ARCID EXRCS26 {ENDS} -AF ATN -ARCADDR 002921
-ATNLOGON -CMLTSP {CMLTSP}
  -ADSQVLTSP -AGAPPQUALIFIER 0 -AGAPPVERSION 00
  -CPCQVLTSP -AGAPPQUALIFIER 22 -AGAPPVERSION 01 -CPDLCADDRESS {"0" * 34 + "22"}
  -ATIQV -AGAPPQUALIFIER 3 -AGAPPVERSION 00
-ATNLOGONB2
  -ADSQVLTSP -AGAPPQUALIFIER 0 -AGAPPVERSION 01 -ADSADDRESS {"0" * 36 + "33"}
  -CPCQVLTSP -AGAPPQUALIFIER 22 -AGAPPVERSION 02 -CPDLCADDRESS {"0" * 36 + "44"}
""",
    # A flight pointed out at its position.
    "pnt_point": f"""-TITLE PNT {party(11)} -ARCID EXRCS27 {ENDS} -SECTOR XZE1 -PNTSECTOR XZW1
-POSITION -PTID XZZAD -TO 0840 -FL F310 -SSRCODE A4567 -ARCTYP B77W
""",
    # Sectors and their frequencies: no flight at all.
    "sfp_sector_plan": f"""-TITLE SFP {party(12)}
-BEGIN SECLIST
  -ASEC -SECTOR XZE
    -BEGIN ESLIST
      -ESEC -SECID XZE01 -FLBLOCK -FL F245 -FL F315 -FREQ 118005
      -ESEC -SECID XZE02 -FLBLOCK -FL F315 -FL F345 -FREQ 118005
    -END ESLIST
  -ASEC -SECTOR XZW
    -BEGIN ESLIST
      -ESEC -SECID XZW01 -FLBLOCK -FL F245 -FL F660 -FREQ 118010
    -END ESLIST
-END SECLIST
""",
    # Time to lose before the metering fix.
    "ama_time_to_lose": f"""-TITLE AMA {back(2)} -ARCID EXRCS28 {ENDS} -MFX XZZAC -TOM 085230
-TTL 0430 -ASPEED M078 -APPLIPT XZZAB -ARRSEQNUMBER 07 -COP XZZAB -AMANTIME 083600
""",
    # The departure clearance that answers a request.
    "crp_clearance": f"""-TITLE CRP {back(3, 13)} -ARCID EXRCS29 {ENDS} -SSRCODE A5001 -SID XZZAA1A
-CFL -FL F090 -EOBT 0930
""",
    # Transfer conditions proposed to the other controller, and the answer.
    "rap_proposal": f"""-TITLE RAP {party(14)} -ARCID EXRCS30 -SSRCODE A5002 {ENDS}
-COORDATA -PTID XZZAB -TO 0855 -TFL F350 -ARCTYP A320 -FLTTYP S {EQCST} {ROUTE}
-DCT XZZAA XZZAC -REASON MANUAL
""",
    "acp_acceptance": f"""-TITLE ACP {back(4, 14)}
""",
    # A release for descent, down to a limit.
    "rls_release": f"""-TITLE RLS {party(15)} {party(5, "MSGREF", "XZZU2", "XZZU1")} -ARCID EXRCS30
-RELEASE D -CRFL1 F290
""",
    # The oceanic conditions, with a separation in time.
    "ocm_oceanic": f"""-TITLE OCM {back(6)} -ARCID EXRCS31 -ARCTYP B789 {ENDS} -ASPEED M085
-COORDATA -PTID XZZAE -TO 1010 -TFL F370 {ROUTE} -NBT 1005 -NLT 1020
-TIMESEP -ARCID EXRCS32 -TIMEINT 10
""",
    # The unit in the middle is skipped.
    "skn_skip": f"""-TITLE SKN {party(1, sender="XZZU2", receiver="XZZU3")} -ARCID EXRCS33 {ENDS}
-FREQ 118015 -SKFREQ 118020 -SECTOR XZE1 -SKSEC XZM1 -UNITID XZZU1
""",
}  # fmt: skip

_CO = f"{party(90)} -ARCID EXRCS41 {ENDS}"

REFUSALS = {
    "hop_not_in_the_edition": f"-TITLE HOP {_CO}\n",
    "ifpl_flight_plan": "-TITLE IFPL -IFPLID XZ00000090 -ARCID EXRCS41 -ADEP XZZA -ADES XZZB\n",
    "icao_format_of_earlier_editions": "(ACTXZZU1/XZZU2090-EXRCS41/A1234-XZZA-XZZAB/0815F330-XZZB)\n",
}

MALFORMED = {
    "no_message_number": f"-TITLE ACT -ARCID EXRCS41 {ENDS}\n",
    "no_aircraft_identification": f"-TITLE ACT {party(90)} {ENDS}\n",
    "answer_to_nothing": f"-TITLE LAM {party(90)}\n",
    "unit_name_of_nine_characters": f"-TITLE ACT {party(90, sender='XZZUNIT01')} -ARCID EXRCS41\n",
    "message_number_of_two_digits": "-TITLE LAM -REFDATA -SENDER -FAC XZZU1 -RECVR -FAC XZZU2"
    f" -SEQNUM 90 {party(89, 'MSGREF')}\n",
    "message_number_without_a_receiver": "-TITLE LAM -REFDATA -SENDER -FAC XZZU1 -SEQNUM 090"
    f" {party(89, 'MSGREF')}\n",
    "estimate_at_no_place": f"-TITLE ACT {_CO} -COORDATA -TO 0815 -TFL F330\n",
    "estimate_at_a_point_and_a_gate": f"-TITLE ACT {_CO} -COORDATA -PTID XZZAB -GID GATE1 -TO 0815"
    " -TFL F330\n",
    "estimate_without_a_time": f"-TITLE ACT {_CO} -COORDATA -PTID XZZAB -TFL F330\n",
    "estimate_at_minute_sixty": f"-TITLE ACT {_CO} -COORDATA -PTID XZZAB -TO 0860 -TFL F330\n",
    "level_without_its_unit": f"-TITLE ACT {_CO} -COORDATA -PTID XZZAB -TO 0815 -TFL 330\n",
    "ssr_code_with_an_eight": f"-TITLE ACT {_CO} -SSRCODE A1238\n",
    "heading_of_zero": f"-TITLE COF {_CO} -AHEAD 000\n",
    "frequency_of_five_digits": f"-TITLE FDM {_CO} -FREQ 11800\n",
    "released_level_as_a_structure": f"-TITLE RLS {_CO} -RELEASE D -CRFL1 -FL F290\n",
    "network_address_of_an_odd_length": f"-TITLE LOF {_CO} -ATNLOGON -CMLTSP {'0' * 37}\n",
    "sector_without_its_levels": f"-TITLE SFP {party(90)} -BEGIN SECLIST -ASEC -SECTOR XZE"
    " -BEGIN ESLIST -ESEC -SECID XZE01 -FREQ 118005 -END ESLIST -END SECLIST\n",
    "estimate_stated_twice": f"-TITLE ACT {_CO} -COORDATA -PTID XZZAB -TO 0815 -TFL F330"
    " -COORDATA -PTID XZZAC -TO 0825 -TFL F330\n",
    "title_not_first": f"{party(90)} -TITLE LAM {party(89, 'MSGREF')}\n",
    "a_line_of_two_messages": f"-TITLE LAM {party(90)} {party(89, 'MSGREF')} -TITLE LAM\n",
}  # fmt: skip


def build() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for name, text in MESSAGES.items():
        files[f"{name}.oldi"] = text.encode("ascii")
        twin = oldi.twin_of(text)
        files[f"{name}.parsed.json"] = (json.dumps(twin, indent=2) + "\n").encode("ascii")
    for directory, texts in (("malformed", MALFORMED), ("refusals", REFUSALS)):
        for name, text in texts.items():
            files[f"{directory}/{name}.oldi"] = text.encode("ascii")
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
