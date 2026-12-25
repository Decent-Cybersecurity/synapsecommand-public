#!/usr/bin/env python3
"""Writes the synthetic AIXM 4.5 fixtures of `fixtures/aixm45/` from the literals below: the harness
documents with their parsed twins, `malformed/`, `refusals/` and the three PROVENANCE.json records.
Every file is reproducible byte for byte and its provenance is this script.

    python build_fixtures.py            # write
    python build_fixtures.py --check    # compare with the committed files, write nothing
    python build_fixtures.py --pin      # rewrite the file table of spec/aixm45_pin.json

`--check` ends with CURRENT (exit 0) or STALE and the names (exit 1). The goldens are not written
here: `python -m synapse_cdm.harness --adapter aixm45 --update-golden` writes them.

EVERYTHING IS SYNTHETIC and follows CONTRIBUTING.md, "Identifiers and places in observation
fixtures": aerodromes `XZZA` and `XZZB`, airspaces `XZZA1` to `XZZA9`, the point `XZZAA`, navigation
aids `XZA` to `XZG`, the authority `XZZ EXERCISE AUTHORITY`, and every position inside the Baltic
rectangle. No file is a copy of a published example. Every harness document validates against the
pinned schema closure (`tests/test_cdm_aixm45_adapter.py`, where the environment holds it).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "aixm45"
PIN = "aixm45/spec/aixm45_pin.json"

ORIGIN = (
    "Written by spec/build_fixtures.py from the literals in that script, to the pinned AIXM 4.5 "
    "schema. No published example and no real airspace, aerodrome, navigation aid, obstacle or "
    "authority is copied."
)
ORG = "XZZ EXERCISE AUTHORITY"


# ------------------------------------------------------------------------------------ the pieces


def tag(name: str, *content: str, **attributes: str) -> str:
    """One element. Its content is text or elements."""
    stated = "".join(f' {key}="{value}"' for key, value in attributes.items())
    parts = [part for part in content if part]
    if not parts:
        return f"<{name}{stated}/>"
    if parts[0].startswith("<"):
        inner = "\n".join(f"  {line}" for part in parts for line in part.split("\n"))
        return f"<{name}{stated}>\n{inner}\n</{name}>"
    return f"<{name}{stated}>{parts[0]}</{name}>"


def items(**values: str) -> str:
    """Text elements in the order given."""
    return "\n".join(tag(name, value) for name, value in values.items())


def document(what: str, root: str, *content: str, **attributes: str) -> str:
    stated = {
        "version": "4.5-r2",
        "origin": "XZZ EXERCISE",
        "created": "2026-02-20T08:30:00Z",
        "effective": "2026-03-19T00:00:00Z",
        **attributes,
    }
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f"<!-- SYNTHETIC: {what} -->\n" + tag(root, *content, **stated) + "\n"
    )


def snapshot(what: str, *features: str, **attributes: str) -> str:
    return document(what, "AIXM-Snapshot", *features, **attributes)


def ase_uid(name: str, code_type: str, code_id: str, **attributes: str) -> str:
    return tag(name, items(codeType=code_type, codeId=code_id), **attributes)


def limit(which: str, code: str, value: str, uom: str) -> str:
    return items(**{
        f"codeDistVer{which}": code, f"valDistVer{which}": value, f"uomDistVer{which}": uom
    })


def vertex(path: str, lat: str, long: str, *arc: str, datum: str = "WGE", before: str = "") -> str:
    return tag(
        "Avx", before, items(codeType=path, geoLat=lat, geoLong=long, codeDatum=datum), *arc
    )


def border(code_type: str, code_id: str, *content: str) -> str:
    return tag("Abd", tag("AbdUid", ase_uid("AseUid", code_type, code_id)), *content)


def ahp_uid(code_id: str, name: str = "AhpUid") -> str:
    return tag(name, items(codeId=code_id))


def rwy_uid(code_id: str, designator: str) -> str:
    return tag("RwyUid", ahp_uid(code_id), items(txtDesig=designator))


def rdn_uid(code_id: str, runway: str, designator: str, **attributes: str) -> str:
    return tag("RdnUid", rwy_uid(code_id, runway), items(txtDesig=designator), **attributes)


def org() -> str:
    return tag("OrgUid", items(txtName=ORG))


def aid_uid(name: str, code_id: str, lat: str, long: str, **attributes: str) -> str:
    return tag(name, items(codeId=code_id, geoLat=lat, geoLong=long), **attributes)


def site(lat: str, long: str, elevation: str) -> str:
    return items(
        geoLat=lat, geoLong=long, codeDatum="WGE", valElev=elevation, uomDistVer="FT"
    )


# ------------------------------------------------------------------------------- the snapshots


def airspace() -> str:
    """A restricted area that is active on weekday mornings, and a terminal area without a ceiling."""
    return snapshot(
        "two airspaces with their borders, both drawn",
        tag(
            "Ase",
            ase_uid("AseUid", "R", "XZZA1", mid="4500001"),
            items(txtName="EXERCISE AREA ONE", codeActivity="EXERCISE", codeMil="MIL"),
            limit("Upper", "STD", "195", "FL"),
            limit("Lower", "HEI", "0", "FT"),
            tag(
                "Att",
                items(codeWorkHr="TIMSH"),
                tag("Timsh", items(
                    codeTimeRef="UTCW", dateValidWef="01-03", dateValidTil="31-10", codeDay="MOFRI",
                    timeWef="06:00", codeEventTil="SS", timeRelEventTil="-30", codeCombTil="E",
                )),
                items(txtRmkWorkHr="Activated by the exercise authority."),
            ),
        ),
        border(
            "R", "XZZA1",
            vertex("GRC", "570000N", "0213000E"),
            vertex("GRC", "570000.5N", "0221500.25E"),
            vertex("RHL", "5724N", "02215E"),
            vertex("GRC", "57.4N", "021.5E"),
        ),
        tag(
            "Ase",
            ase_uid("AseUid", "TMA", "XZZA2"),
            items(txtName="EXERCISE TMA", codeClass="D"),
            limit("Upper", "STD", "999", "FL"),
            limit("Lower", "ALT", "1500", "FT"),
            limit("Mnm", "HEI", "1000", "FT"),
        ),
        border(
            "TMA", "XZZA2",
            vertex("GRC", "573000N", "0223000E"),
            vertex("GRC", "580000N", "0223000E"),
            vertex("GRC", "580000N", "0233000E"),
            vertex("GRC", "573000N", "0223000E"),
        ),
    )


def borders_not_drawn() -> str:
    """One border for each reason a fixture inside the rectangle can state."""
    gbr = tag("GbrUid", items(txtName="EXERCISE BORDER"))
    corner = ("572000N", "0230000E")
    return snapshot(
        "five borders that are typed and not drawn, and a limit without a counterpart",
        tag(
            "Ase",
            ase_uid("AseUid", "D", "XZZA3"),
            limit("Upper", "QNH", "2500", "FT"),
            limit("Lower", "STD", "60", "SM"),
        ),
        border("D", "XZZA3", tag("Circle", items(
            geoLatCen="571500N", geoLongCen="0214500E", codeDatum="WGE", valRadius="5", uomRadius="NM",
        ))),
        border(
            "D", "XZZA4",
            vertex("GRC", "571000N", "0230000E"),
            vertex("CWA", "571000N", "0232000E", items(
                geoLatArc="571000N", geoLongArc="0231000E", valRadiusArc="5.4", uomRadiusArc="NM",
            )),
            vertex("GRC", *corner),
        ),
        border(
            "D", "XZZA5",
            vertex("GRC", "565000N", "0230000E"),
            vertex("FNT", "565000N", "0232000E", before=gbr),
            vertex("GRC", *corner),
        ),
        border(
            "D", "XZZA6",
            vertex("GRC", "563000N", "0230000E"),
            vertex("OTHER", "563000N", "0232000E"),
            vertex("GRC", "564000N", "0230000E"),
        ),
        border(
            "D", "XZZA7",
            vertex("GRC", "563000N", "0220000E", datum="EUS"),
            vertex("GRC", "563000N", "0222000E", datum="EUS"),
            vertex("GRC", "564000N", "0220000E", datum="EUS"),
        ),
    )


def derived_and_corridor() -> str:
    return snapshot(
        "an extent taken from another airspace, one made of parts, and a corridor",
        tag(
            "Adg", tag("AdgUid", ase_uid("AseUid", "CTR", "XZZA8")),
            ase_uid("AseUidSameExtent", "D", "XZZA3"),
        ),
        tag(
            "Adg", tag("AdgUid", ase_uid("AseUid", "CTA", "XZZA9")),
            ase_uid("AseUidBase", "TMA", "XZZA2"),
            items(codeOpr="UNION"), ase_uid("AseUidComponent", "R", "XZZA1"),
            items(codeOpr="SUBTR"), ase_uid("AseUidComponent", "D", "XZZA3"),
        ),
        tag(
            "Acr", tag("AcrUid", ase_uid("AseUid", "AWY", "X901")),
            items(valWidth="10", uomWidth="NM"),
            vertex(
                "GRC", "564500N", "0210000E",
                before=aid_uid("VorUidSpn", "XZA", "564500N", "0210000E"),
            ),
            vertex("END", "574500N", "0240000E"),
        ),
    )


def aerodromes() -> str:
    return snapshot(
        "an aerodrome with a closed runway, and a heliport that states no datum",
        tag(
            "Ahp", tag("AhpUid", items(codeId="XZZA"), mid="4500010"), org(),
            items(
                txtName="EXERCISE AERODROME", codeIcao="XZZA", codeIata="XZA", codeType="AD",
                geoLat="565500N", geoLong="0235800E", codeDatum="WGE",
                valGeoAccuracy="30", uomGeoAccuracy="M", valElev="36", valGeoidUndulation="70",
                uomDistVer="FT", txtNameCitySer="EXERCISE CITY", valMagVar="8.5", dateMagVar="2025",
                valMagVarChg="0.2", valTransitionAlt="5000", uomTransitionAlt="FT",
            ),
            tag("Aht", items(codeWorkHr="H24")),
        ),
        tag(
            "Rwy", rwy_uid("XZZA", "09/27"),
            items(
                valLen="2550", valWid="45", uomDimRwy="M", codeComposition="ASPH",
                codePreparation="GROOVED", codeCondSfc="GOOD", codeSts="CLSD",
            ),
        ),
        tag("Rwy", rwy_uid("XZZA", "18/36"), items(codeComposition="GRASS")),
        tag(
            "Rdn", rdn_uid("XZZA", "09/27", "09"),
            items(
                geoLat="565500.12N", geoLong="0235600.34E", valTrueBrg="090.5", valMagBrg="082",
                valElevTdz="34", uomElevTdz="FT",
            ),
        ),
        tag("Rdn", rdn_uid("XZZA", "09/27", "27")),
        tag(
            "Ahp", ahp_uid("XZZB"), org(),
            items(txtName="EXERCISE HELIPORT", codeType="HP", geoLat="5700N", geoLong="02400E"),
        ),
    )


def navaids() -> str:
    elevation = dict(valElev="120", uomDistVer="FT")
    return snapshot(
        "one navigation aid of each kind, the last in another datum",
        tag(
            "Vor", aid_uid("VorUid", "XZA", "564500N", "0210000E", mid="4500020"), org(),
            items(
                txtName="EXERCISE VOR", codeType="DVOR", valFreq="113.25", uomFreq="MHZ",
                codeTypeNorth="MAG", valDeclination="8.4", codeDatum="WGE", **elevation,
            ),
            tag("Vtt", items(codeWorkHr="TIMSH"), tag("Timsh", items(
                codeTimeRef="UTC", codeType="UNMO", dateValidWef="SDLST", dateValidTil="EDLST",
                codeDay="TUE", timeWef="22:00", timeTil="24:00",
            ))),
        ),
        tag(
            "Dme", aid_uid("DmeUid", "XZA", "564500N", "0210000E"), org(),
            aid_uid("VorUid", "XZA", "564500N", "0210000E"),
            items(
                codeType="N", codeChannel="79Y", valGhostFreq="113.25", uomGhostFreq="MHZ",
                codeDatum="WGE",
            ),
        ),
        tag(
            "Ndb", aid_uid("NdbUid", "XZB", "571500N", "0224500E"), org(),
            items(valFreq="365", uomFreq="KHZ", codeClass="L", codeDatum="WGE"),
        ),
        tag(
            "Tcn", aid_uid("TcnUid", "XZC", "574500N", "0231500E"), org(),
            items(codeChannel="57X", valMagVar="8.6", dateMagVar="2025", codeDatum="WGE", **elevation),
        ),
        tag(
            "Mkr", aid_uid("MkrUid", "-.-.", "565500N", "0235000E"), org(),
            items(codeClass="LFM", valFreq="75", uomFreq="MHZ", valAxisBrg="090", codeDatum="WGE"),
        ),
        tag(
            "Ndb", aid_uid("NdbUid", "XZD", "571500N", "0225500E"), org(),
            items(valFreq="402", uomFreq="KHZ", codeDatum="EUS"),
        ),
    )


def landing_systems() -> str:
    dme = aid_uid("DmeUid", "XZE", "565510N", "0235500E")
    return snapshot(
        "an ILS and an MLS: several sites each, and no position of their own",
        tag(
            "Ils", tag("IlsUid", rdn_uid("XZZA", "09/27", "09")), dme, items(codeCat="II"),
            tag(
                "Ilz", items(codeId="XZE", valFreq="110.3", uomFreq="MHZ", valMagBrg="082"),
                site("565500N", "0240000E", "33"), tag("Ilt", items(codeWorkHr="H24")),
            ),
            tag(
                "Igp", items(valFreq="335", uomFreq="MHZ", valSlope="3", valRdh="50", uomRdh="FT"),
                site("565503N", "0235620E", "34"),
            ),
        ),
        tag(
            "Mls", tag("MlsUid", rdn_uid("XZZA", "09/27", "27")), dme,
            items(codeId="XZF", codeCat="I", codeChannel="526"),
            tag("Men", items(valAngleNml="3"), site("565457N", "0235940E", "35")),
            tag("Mah", items(codeType="F", valTrueBrg="270.5"), site("565500N", "0235540E", "33")),
            tag("Mah", items(codeType="B"), site("565500N", "0240010E", "33")),
        ),
    )


def obstacles() -> str:
    return snapshot(
        "an obstacle in WGS-84 and one in an unknown datum",
        tag(
            "Obs", tag("ObsUid", items(geoLat="565612.5N", geoLong="0235712.5E")),
            items(
                txtName="EXERCISE MAST", txtDescrType="MAST", codeGroup="N", codeLgt="Y",
                txtDescrLgt="Red, steady", codeDatum="WGE", valElev="412.5", valElevAccuracy="3",
                valHgt="376", uomDistVer="FT",
            ),
        ),
        tag(
            "Obs", tag("ObsUid", items(geoLat="5657N", geoLong="02359E")),
            items(
                txtDescrType="CHIMNEY", codeGroup="Y", codeLgt="N", codeDatum="U", valElev="80",
                uomDistVer="M",
            ),
        ),
    )


def other_features() -> str:
    return snapshot(
        "features outside the set: identity only",
        tag("Org", org(), items(codeType="S")),
        tag(
            "Dpn", aid_uid("DpnUid", "XZZAA", "573000N", "0220000E"),
            items(codeDatum="WGE", codeType="ICAO"),
        ),
        tag(
            "Gbr", tag("GbrUid", items(txtName="EXERCISE BORDER")), items(codeType="CS"),
            *(
                tag("Gbv", items(codeType="GRC", geoLat=lat, geoLong=long, codeDatum="WGE"))
                for lat, long in (("565000N", "0232000E"), ("571000N", "0233000E"))
            ),
        ),
    )


# --------------------------------------------------------------------------------- the updates


def update(what: str, *groups: str, **attributes: str) -> str:
    return document(what, "AIXM-update", *groups, **attributes)


def update_of_features() -> str:
    """New, changed with and without a changed key, and withdrawn; two groups; a stated offset."""
    old = aid_uid("VorUid", "XZA", "564500N", "0210000E", mid="4500020")
    new = tag(
        "VorUid", items(codeId="XZA"), tag("geoLat", "564512N", chg="1"), items(geoLong="0210000E"),
        mid="4500020",
    )
    return update(
        "new, changed and withdrawn features in two groups",
        tag(
            "Group",
            tag("New", tag(
                "Obs", tag("ObsUid", items(geoLat="565700N", geoLong="0235800E")),
                items(
                    txtDescrType="CRANE", codeGroup="N", codeLgt="Y", codeDatum="WGE", valElev="65",
                    uomDistVer="M",
                ),
            )),
            tag("Changed", tag(
                "Rwy", rwy_uid("XZZA", "09/27"),
                items(valLen="2550", valWid="45", uomDimRwy="M"), tag("codeSts", "WIP", chg="1"),
            )),
            Name="XZZ-2026-03", SubName="1", Reason="Runway works",
        ),
        tag(
            "Group",
            tag("Changed", old, tag(
                "Vor", new, org(),
                items(
                    codeType="DVOR", valFreq="113.25", uomFreq="MHZ", codeTypeNorth="MAG",
                    codeDatum="WGE",
                ),
            )),
            tag("Withdrawn", aid_uid("NdbUid", "XZB", "571500N", "0224500E")),
            tag("Withdrawn", tag("AbdUid", ase_uid("AseUid", "D", "XZZA3"))),
            tag("Withdrawn", tag("OrgUid", items(txtName="XZZ FORMER AUTHORITY"))),
        ),
        effective="2026-03-19T02:00:00+02:00", number="17", use_chg="1",
    )


def update_of_airspaces() -> str:
    ring = (
        vertex("GRC", "570000N", "0213000E"),
        vertex("GRC", "570000N", "0221500E"),
        vertex("GRC", "573000N", "0215000E"),
    )
    return update(
        "a changed airspace with its border, and a new border whose airspace is not stated",
        tag(
            "Group",
            tag("Changed", tag(
                "Ase", ase_uid("AseUid", "R", "XZZA1"),
                limit("Upper", "ALT", "6000", "M"), limit("Lower", "W84", "300", "M"),
            )),
            tag("Changed", border("R", "XZZA1", *ring)),
            tag("New", border("D", "XZZA4", *ring)),
        ),
        version="4.5",
    )


# ------------------------------------------------- documents another adapter or no adapter reads


def refusals() -> dict[str, str]:
    body = obstacles()
    return {
        "aixm_5_1_1_message.xml": (
            '<?xml version="1.0" encoding="UTF-8"?>\n<!-- SYNTHETIC: the root of an AIXM 5.1.1 '
            'message -->\n<message:AIXMBasicMessage '
            'xmlns:message="http://www.aixm.aero/schema/5.1.1/message"/>\n'
        ),
        "release_4_0.xml": changed(body, 'version="4.5-r2"', 'version="4.0"'),
        "root_spelled_as_in_the_primer.xml": changed(
            update_of_airspaces(), "AIXM-update", "AIXM-Update", times=2
        ),
    }


# ------------------------------------------------------------- documents no reader should accept


def changed(text: str, old: str, new: str, times: int = 1) -> str:
    if text.count(old) != times:
        raise SystemExit(f"the edit {old!r} matches {text.count(old)} times")
    return text.replace(old, new)


def malformed() -> dict[str, str]:
    drawn, mast, moved = airspace(), obstacles(), update_of_airspaces()
    parts = derived_and_corridor()
    return {
        "latitude_with_sixty_minutes.xml": changed(mast, "565612.5N", "566012.5N"),
        "latitude_past_the_pole.xml": changed(mast, "565612.5N", "900001N"),
        "latitude_with_five_decimals.xml": changed(mast, "565612.5N", "565612.12345N"),
        "latitude_with_an_easting.xml": changed(mast, "565612.5N", "565612.5E"),
        "longitude_with_two_degree_digits.xml": changed(mast, "0235712.5E", "235712.5E"),
        "longitude_with_a_sign.xml": changed(mast, "0235712.5E", "+0235712.5"),
        "datum_not_listed.xml": changed(mast, "<codeDatum>U<", "<codeDatum>WGS84<"),
        "elevation_not_a_number.xml": changed(mast, ">412.5<", ">412,5<"),
        "elevation_in_a_flight_level.xml": changed(mast, "<uomDistVer>M<", "<uomDistVer>FL<"),
        "vertical_reference_not_listed.xml": changed(drawn, ">HEI</codeDistVerLower", ">AGL</codeDistVerLower"),
        "path_not_listed.xml": changed(drawn, "<codeType>RHL<", "<codeType>GEO<"),
        "vertex_without_a_longitude.xml": changed(drawn, "\n      <geoLong>021.5E</geoLong>", ""),
        "operation_without_a_component.xml": changed(
            parts, "\n    <codeOpr>SUBTR</codeOpr>", "\n    <codeOpr>SUBTR</codeOpr>" * 2
        ),
        "circle_and_vertices.xml": changed(
            borders_not_drawn(), "</Circle>\n", "</Circle>\n" + "\n".join(
                "    " + line for line in vertex("GRC", "571000N", "0214000E").split("\n")
            ) + "\n",
        ),
        "no_natural_key.xml": changed(
            mast, "\n      <geoLat>5657N</geoLat>\n      <geoLong>02359E</geoLong>\n    ", ""
        ),
        "feature_not_in_the_schema.xml": changed(mast, "Obs>", "Obz>", times=4),
        "no_feature.xml": snapshot("a snapshot of nothing"),
        "withdrawal_of_a_whole_feature.xml": changed(moved, "New>", "Withdrawn>", times=2),
        "time_without_zone.xml": changed(mast, "2026-03-19T00:00:00Z", "2026-03-19T00:00:00"),
        "date_that_does_not_exist.xml": changed(mast, "2026-03-19T00", "2026-02-30T00"),
        "no_effective_date.xml": changed(mast, ' effective="2026-03-19T00:00:00Z"', ""),
        "text_among_elements.xml": changed(mast, "<ObsUid>\n      <geoLat>5657N", "<ObsUid>\n      x<geoLat>5657N"),
        "entity_declaration.xml": changed(
            mast, "<!-- SYNTHETIC", '<!DOCTYPE x [<!ENTITY e "x">]>\n<!-- SYNTHETIC'
        ),
        "truncated.xml": mast[: mast.index("<codeLgt>N")] + "\n",
    }


# --------------------------------------------------------------------------------------- the files


def build() -> dict[str, bytes]:
    from synapse_cdm.adapters.aixm45 import twin_of

    harness = {
        "snapshot_airspace.xml": airspace(),
        "snapshot_borders_not_drawn.xml": borders_not_drawn(),
        "snapshot_derived_and_corridor.xml": derived_and_corridor(),
        "snapshot_aerodromes.xml": aerodromes(),
        "snapshot_navaids.xml": navaids(),
        "snapshot_landing_systems.xml": landing_systems(),
        "snapshot_obstacles.xml": obstacles(),
        "snapshot_other_features.xml": other_features(),
        "update_of_features.xml": update_of_features(),
        "update_of_airspaces.xml": update_of_airspaces(),
    }
    sets = {"": harness, "malformed/": malformed(), "refusals/": refusals()}
    files = {f"{at}{name}": text for at, members in sets.items() for name, text in members.items()}
    for name, text in harness.items():
        twin = twin_of(text.encode("utf-8"))
        files[name.removesuffix(".xml") + ".parsed.json"] = (
            json.dumps(twin, indent=2, ensure_ascii=False) + "\n"
        )
    for at in sets:
        names = [rel[len(at):] for rel in files if rel.startswith(at) and "/" not in rel[len(at):]]
        files[f"{at}PROVENANCE.json"] = provenance((f"{NAME}/{at}").rstrip("/"), names)
    return {rel: text.encode("utf-8") for rel, text in files.items()}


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
    return json.dumps(record, indent=2, ensure_ascii=False) + "\n"


def write_pin() -> None:
    from synapse_cdm.evidence import digest

    pin = HERE / "aixm45_pin.json"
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
