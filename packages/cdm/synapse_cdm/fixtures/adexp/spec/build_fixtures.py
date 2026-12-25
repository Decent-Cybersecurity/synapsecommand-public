#!/usr/bin/env python3
"""Writes the synthetic ADEXP fixtures of `fixtures/adexp/` from the literals below: the harness
messages with their parsed twins, `malformed/`, `refusals/` and the three PROVENANCE.json records.
Every file is reproducible byte for byte and its provenance is this script.

    python build_fixtures.py            # write
    python build_fixtures.py --check    # compare with the committed files, write nothing
    python build_fixtures.py --pin      # rewrite the file table of spec/adexp_pin.json

`--check` ends with CURRENT (exit 0) or STALE and the names (exit 1). The goldens are not written
here: `python -m synapse_cdm.harness --adapter adexp --update-golden` writes them.

EVERYTHING IS SYNTHETIC and follows CONTRIBUTING.md, "Identifiers and places in observation
fixtures": aerodromes `XZZA` to `XZZD`, named points `XZZAA` to `XZZAF`, the ATS route `X901`, call
signs `EXRCS01` to `EXRCS12`, registrations of seven digits, the operator `XZZ`, unit addresses and
flight plan identifiers that open with `XZ`, and every position inside the Baltic rectangle. No
file is a copy of a published example.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from synapse_cdm.adapters import adexp_codec as codec

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "adexp"
PIN = "adexp/spec/adexp_pin.json"

ORIGIN = (
    "Written by spec/build_fixtures.py from the literals in that script, to the pinned "
    "EUROCONTROL-SPEC-107 Edition 4.0. No published example, no real flight, aircraft, operator, "
    "aerodrome or route is copied."
)


def party(sender: str, receiver: str, number: int, name: str = "REFDATA") -> str:
    return f"-{name} -SENDER -FAC {sender} -RECVR -FAC {receiver} -SEQNUM {number:03d}"


GEO = """-GEO -GEOID GEO01 -LATTD 570600N -LONGTD 0212400E
-GEO -GEOID GEO02 -LATTD 574200N -LONGTD 0232400E
-GEO -GEOID GEO03 -LATTD 581200N -LONGTD 0222100E"""

#: Every element of the list is a point the message gives coordinates.
DRAWN = """-BEGIN RTEPTS
  -PT -PTID GEO01 -FL F240 -ETO 261228071500 -PTRFL F330
  -PT -PTID GEO02 -FL F330 -ETO 261228073105 -PTSPEED N0450
  -PT -PTID GEO03 -FL A080 -ETO 261228074830 -PTMACH M078
-END RTEPTS"""

MESSAGES = {
    # The individual flight plan with every kind of item, one national field and no time of its own.
    "ifpl_plan": f"""-TITLE IFPL
-BEGIN ADDR -FAC XZZAZQZX -FAC XZZBZQZX -END ADDR
{party("XZZIFPS", "XZZAZQZX", 17)}
-IFPLID XZ00000001
-ARCID EXRCS01
-ADEP XZZA
-ADES XZZB
-ALTRNT1 XZZC
-ALTRNT2 XZZD
-EOBD 261228
-EOBT 0700
-FILTIM 280530
-ORIGINDT 2612280531
-ORIGIN -NETWORKTYPE AFTN -FAC XZZZXZZX
-SRC FPL
-FLTRUL I
-FLTTYP S
-ARCTYP A320
-NBARC 1
-WKTRC M
-CEQPT SDE2FGIJ1RWY
-SEQPT LB1
-PBN A1B1D1S2
-REG 0000001
-OPR XZZ
-RMK SYNTHETIC FLIGHT PLAN,
  NOT FOR OPERATIONAL USE
-SPEED N0450 XZZAA
-RFL F330 XZZAA
-RFL F350 XZZAB
-ROUTE N0450F330 XZZAA X901 XZZAB DCT XZZAC
-ATSRT X901 XZZAA XZZAB
{GEO}
{DRAWN}
-TTLEET 0055
-XZNATIONAL KEPT AS IT STANDS
-SID XZZAA1A
-STAR XZZAC2B
-RWYDEP 18L
""",
    # The same kind of message by names: nothing gives them a position. Line breaks fall anywhere.
    "ifpl_plan_by_names": f"""- TITLE
IFPL
{party("XZZIFPS", "XZZAZQZX", 18)}
-IFPLID XZ00000002 -ARCID EXRCS02 -ADEP XZZA -ADES ZZZZ
-DESTZ -ADNAME FICTIONAL FIELD -REFID REF01
-EOBD 261228 -EOBT 0910 -FLTRUL Y -FLTTYP G
-ARCTYP ZZZZ -TYPZ FICTIONAL TWIN -NBARC 2 -WKTRC L -CEQPT N -SEQPT N
-STS HUM NONRVSM
-REF -REFID REF01 -PTID XZZAC -BRNG 045 -DISTNC 12
-CHGRUL VFR XZZAB
-BEGIN RTEPTS
-AD -ADID XZZA -FL A003 -ETO 261228091000
-PT -PTID XZZAA -FLBLOCK -FL F090 -FL F110
-ETO 261228092000 -PTRULCHG VFR
-PT -PTID REF01 -FL F095 -SFL F085B -TO 0941 -PTSTAY 0010
-VEC -RELDIST 85 -FL F020 -ETO 261228095500
-END RTEPTS
-BEGIN EQCST -EQPT W/NO -EQPT Y/EQ -SUREQPT S/EQ/E -END EQCST
""",
    # A change that states only what changed, and the message it answers.
    "ichg_change": f"""-TITLE ICHG
{party("XZZIFPS", "XZZAZQZX", 19)}
{party("XZZIFPS", "XZZAZQZX", 17, "MSGREF")}
-IFPLID XZ00000001 -ARCID EXRCS01 -ADEP XZZA -ADES XZZB
-EOBDOLD 261228 -EOBTOLD 0700 -NEWEOBD 261228 -NEWEOBT 0745
-ADESOLD XZZC -NEWRTE N0440F310 XZZAA DCT XZZAC -NBARC 1
-RENAME -RENID REN01 -PTID XZZAA
""",
    # A slot: a calculated take-off with its day, and the regulations behind it.
    "sam_slot": """-TITLE SAM -IFPLID XZ00000003 -ARCID EXRCS03 -ADEP XZZA -ADES XZZB
-EOBD 261228 -EOBT 0800 -CTOD 261228 -CTOT 0842 -REGUL XZZAR28M -REGUL XZZBR28
-TTO -PTID XZZAB -TO 0910 -FL F330 -REGCAUSE CE 81 -TAXITIME 0015
-COMMENT SYNTHETIC SLOT -COMMENT SECOND COMMENT -TIMESTAMP 261228061530
""",
    # A suspension with no day for its last time, and a message of its own time.
    "fls_suspension": """-TITLE FLS -IFPLID XZ00000004 -ARCID EXRCS04 -ADEP XZZA -ADES XZZB
-EOBD 261228 -EOBT 0930 -RESPBY 0900 -NEWCTOT 1015 -REASON VOLCANIC -DELAY 0045
-SEQUENCEDATA -TXTIME 261228083000 -NUM 004
""",
    # An activation by a control unit, with a drawn route and its estimate.
    "fsa_activation": f"""-TITLE FSA
{party("XZZAZQZX", "XZZIFPS", 101)}
-IFPLID XZ00000005 -ARCID EXRCS05 -ARCADDR 002905 -SSRCODE A1234
-ADEP XZZA -ADES XZZB -ARCTYP B738 -TIMESTAMP 261228070210
-ATOT 0701 -AOBD 261228 -AOBT 0650 -SPEED K0830 -RFL S1130
-ESTDATA -PTID GEO01 -ETO 261228071500 -FL F240 -SFL F200A
{GEO}
{DRAWN}
""",
    # A progress report of the flow manager.
    "fum_update": """-TITLE FUM -IFPLID XZ00000006 -ARCID EXRCS06 -ADEP XZZA -ADES XZZB
-TIMESTAMP 261228072000 -EVENTCLASS MSG -EVENT TOM -FLTSTATE AA -MODELTYP ACT
-TTOT 0712 -ELDT 261228081245 -STAR XZZAC1A -APPTYP ILS -RWYARR 36
-CDMSTATUS ACTUALOFFBLOCK -IFP MODESASP -IFP RVSMVIOLATION
""",
    # Departure planning from an aerodrome.
    "dpi_planning": """-TITLE DPI -DPISTATUS TARGET -IFPLID XZ00000007 -ARCID EXRCS07 -ADEP XZZA
-ADES XZZB -EOBD 261228 -EOBT 1100 -TAXITIME 0012 -TTOT 1114 -SOBD 261228 -SOBT 1055
-SID XZZAB3C -RWYDEP 36R -TIMESTAMP 261228101500
""",
    # An operator's position report: no flight plan identifier, so its own reference is the key.
    "apr_position": f"""-TITLE APR
{party("XZZOPS", "XZZIFPS", 7)}
-ARCID EXRCS08 -REG 0000008 -ADEP XZZA -ADES XZZB -EOBD 261228 -EOBT 0600
-ADD 261228 -ATD 0612 -EDA 261228 -ETA 0735 -TIMESTAMP 261228064530
-POSITION -PTID GEO01 -STO 064512 -FL F330
-GEO -GEOID GEO01 -LATTD 565959N -LONGTD 0203001E
""",
    # The delay, cancellation and arrival of a filed flight.
    "idla_delay": """-TITLE IDLA -IFPLID XZ00000009 -ARCID EXRCS09 -ADEP XZZA -ADES XZZB
-EOBD 261228 -EOBT 1220 -SPLP TBN -SPLE 0400
""",
    "icnl_cancellation": """-TITLE ICNL -IFPLID XZ00000010 -ARCID EXRCS10 -ADEP XZZA -ADES XZZB
-EOBD 261228 -EOBT 1330 -TIMESTAMP 261228100000
""",
    "iarr_arrival": """-TITLE IARR -IFPLID XZ00000011 -ARCID EXRCS11 -ADEP XZZA -ADES XZZC
-ADESOLD XZZB -EOBD 261228 -EOBT 0400 -ADA 261228 -ATA 0522 -TIMESTAMP 261228052500
""",
    # A refused plan returned with its errors and the message itself, which has hyphens of its own.
    "rej_answer": f"""-TITLE REJ
{party("XZZIFPS", "XZZOPS", 44)}
-MSGTYP IFPL -FILTIM 280455 -TIMESTAMP 261228045510
-ERROR EFPM: SYNTHETIC ERROR ONE -ERROR ROUTE: SYNTHETIC ERROR TWO
-BEGIN XZLIST -XZITEM 1 -XZITEM 2 -END XZLIST
-OLDMSG (FPL-EXRCS12-IS
-A320/M-SDE2FGIJ1RWY/LB1
-XZZA0700
-N0450F330 XZZAA DCT XZZAB
-XZZB0055)
""",
}  # fmt: skip

_CO = party("XZZAZQZX", "XZZBZQZX", 3)
_ID = "-IFPLID XZ00000090 -ARCID EXRCS90 -ADEP XZZA -ADES XZZB"

REFUSALS = {
    "act_coordination": f"-TITLE ACT {_CO} -ARCID EXRCS90 -ADEP XZZA -ADES XZZB\n",
    "aup_airspace_use": f"-TITLE AUP {_CO} -VALFROM 2612280600 -VALUNTIL 2612290600\n",
    "cam_code_assignment": f"-TITLE CAM {_CO} -ARCID EXRCS90 -SSRCODE A1234\n",
    "err_error": f"-TITLE ERR {_CO} -REASON SYNTHETIC\n",
    "iafp_proposal": f"-TITLE IAFP {_ID} -TIMESTAMP 261228060000\n",
    "irpl_repetitive_plan": f"-TITLE IRPL {_CO} -ARCID EXRCS90 -DAYS 1234500\n",
    "rrp_rerouting_proposal": f"-TITLE RRP {_ID} -TIMESTAMP 261228060000\n",
}

_TIMED = _ID + " -TIMESTAMP 261228060000"

MALFORMED = {
    "title_not_first": f"{_TIMED} -TITLE ICNL\n",
    "text_before_the_first_field": f"XZ -TITLE ICNL {_TIMED}\n",
    "tab_as_a_separator": f"-TITLE\tICNL {_TIMED}\n",
    "keyword_in_lower_case": f"-TITLE ICNL {_TIMED} -remark SYNTHETIC\n",
    "keyword_glued_to_its_value": f"-TITLE ICNL {_TIMED} -EOBT:0700\n",
    "unknown_title": f"-TITLE XZTITLE {_TIMED}\n",
    "list_without_end": f"-TITLE IFPL {_TIMED} -BEGIN RTEPTS -PT -PTID XZZAA\n",
    "list_ended_by_another_name": f"-TITLE IFPL {_TIMED} -BEGIN RTEPTS -PT -PTID XZZAA -END ADDR\n",
    "end_without_begin": f"-TITLE IFPL {_TIMED} -END RTEPTS\n",
    "structured_field_with_text": f"-TITLE IFPL {_TIMED} -GEO GEO01\n",
    "subfield_stated_twice": f"-TITLE IFPL {_TIMED} -GEO -GEOID GEO01 -GEOID GEO02\n",
    "field_stated_twice": f"-TITLE ICNL {_TIMED} -ARCID EXRCS91\n",
    "two_points_of_one_name": f"-TITLE IFPL {_TIMED} -RENAME -RENID REN01 -PTID XZZAA"
    " -RENAME -RENID REN01 -PTID XZZAB\n",
    "latitude_beyond_the_pole": f"-TITLE IFPL {_TIMED} -GEO -GEOID GEO01 -LATTD 910000N"
    " -LONGTD 0212400E\n",
    "longitude_with_sixty_minutes": f"-TITLE IFPL {_TIMED} -GEO -GEOID GEO01 -LATTD 570000N"
    " -LONGTD 0216000E\n",
    "day_that_does_not_exist": f"-TITLE ICNL {_TIMED} -EOBD 260230\n",
    "hour_twenty_four": f"-TITLE ICNL {_TIMED} -EOBT 2400\n",
    "identifier_too_short": "-TITLE ICNL -IFPLID XZ001 -TIMESTAMP 261228060000\n",
    "no_identity": "-TITLE ICNL -ARCID EXRCS90 -TIMESTAMP 261228060000\n",
    "estimate_without_a_level": f"-TITLE FSA {_TIMED} -ESTDATA -PTID XZZAA -ETO 261228071500\n",
    "level_without_its_unit": f"-TITLE FSA {_TIMED} -ESTDATA -PTID XZZAA -ETO 261228071500"
    " -FL 330\n",
}  # fmt: skip


def build() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for name, text in MESSAGES.items():
        files[f"{name}.adexp"] = text.encode("ascii")
        twin = codec.twin_of(text)
        files[f"{name}.parsed.json"] = (json.dumps(twin, indent=2) + "\n").encode("ascii")
    for directory, texts in (("malformed", MALFORMED), ("refusals", REFUSALS)):
        for name, text in texts.items():
            files[f"{directory}/{name}.adexp"] = text.encode("ascii")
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
