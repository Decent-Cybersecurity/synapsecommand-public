#!/usr/bin/env python3
"""Writes the synthetic IWXXM 2025-2 fixtures of `fixtures/iwxxm/` from the templates below: the
harness documents with their parsed twins, `malformed/`, `refusals/` and the three PROVENANCE.json
records. Every file is reproducible byte for byte and its provenance is this script.

    python build_fixtures.py            # write
    python build_fixtures.py --check    # compare with the committed files, write nothing
    python build_fixtures.py --pin      # rewrite the file table of spec/iwxxm_pin.json

`--check` ends with CURRENT (exit 0) or STALE and the names (exit 1). The goldens are not written
here: `python -m synapse_cdm.harness --adapter iwxxm --update-golden` writes them.

EVERYTHING IS SYNTHETIC. The aerodromes are `XZZA`, `XZZB` and `XZZC` (CONTRIBUTING.md, "Identifiers
and places in observation fixtures") and `EX001`, one that has no location indicator; every
position is inside that section's Baltic rectangle; every value, time and text was made up. No file
is a copy of a published example. Every harness document and the two 2025-2 documents of
`refusals/` validate against the pinned schema closure (`tests/test_cdm_iwxxm_adapter.py`, where the
environment holds it).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "iwxxm"
PIN = "iwxxm/spec/iwxxm_pin.json"

IWXXM = "http://icao.int/iwxxm/2025-2"
IWXXM_XSD = f"{IWXXM} http://schemas.wmo.int/iwxxm/2025-2/iwxxm.xsd"
COLLECT = "http://def.wmo.int/collect/2014"
COLLECT_XSD = f"{COLLECT} http://schemas.wmo.int/collect/1.2/collect.xsd"
XSI = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
GML = 'xmlns:gml="http://www.opengis.net/gml/3.2"'
NAMESPACES = (
    f'xmlns:iwxxm="{IWXXM}"',
    'xmlns:aixm="http://www.aixm.aero/schema/5.1.1"',
    GML,
    'xmlns:xlink="http://www.w3.org/1999/xlink"',
    XSI,
    f'xsi:schemaLocation="{IWXXM_XSD}"',
)

EPSG = 'srsName="http://www.opengis.net/def/crs/EPSG/0/4326"'
WEATHER = "http://codes.wmo.int/306/4678/"
AMOUNT = "http://codes.wmo.int/49-2/CloudAmountReportedAtAerodrome/"
CLOUD_TYPE = "http://codes.wmo.int/49-2/SigConvectiveCloudType/"
RECENT = "http://codes.wmo.int/49-2/AerodromeRecentWeather/"
SEA_STATE = "http://codes.wmo.int/bufr4/codeflag/0-22-061/"
NIL = "http://codes.wmo.int/common/nil/"

ORIGIN = (
    "Written by spec/build_fixtures.py from the templates in that script, to the pinned IWXXM "
    "2025-2 schema. No published example, no real aerodrome and no real report is copied."
)


# ------------------------------------------------------------------------------------ the pieces


def tag(name: str, content: str = "", **attributes: str) -> str:
    """One element. `gml_id` is `gml:id`, `href` is `xlink:href`, `nil` is `xsi:nil`."""
    spelled = {"gml_id": "gml:id", "href": "xlink:href", "nil": "xsi:nil"}
    stated = "".join(f' {spelled.get(key, key)}="{value}"' for key, value in attributes.items())
    if not content:
        return f"<{name}{stated}/>"
    if content.startswith("<"):
        return f"<{name}{stated}>\n{indent(content)}\n</{name}>"
    return f"<{name}{stated}>{content}</{name}>"


def indent(text: str) -> str:
    return "\n".join(f"  {line}" for line in text.split("\n"))


def join(*parts: str) -> str:
    return "\n".join(part for part in parts if part)


def instant(name: str, gml_id: str, at: str) -> str:
    position = tag("gml:timePosition", at)
    return tag(name, tag("gml:TimeInstant", position, gml_id=gml_id))


def period(name: str, gml_id: str, begin: str, end: str) -> str:
    edges = join(tag("gml:beginPosition", begin), tag("gml:endPosition", end))
    return tag(name, tag("gml:TimePeriod", edges, gml_id=gml_id))


def nil(name: str, reason: str, uom: str = "") -> str:
    """A nilled element: `xsi:nil` with its reason. A nilled measure still states a `uom`, because
    the schema requires the attribute; the published reports write `N/A`."""
    return tag(name, **({"uom": uom} if uom else {}), nilReason=NIL + reason, nil="true")


def coded(name: str, href: str) -> str:
    return tag(name, href=href)


def snapshot(feature: str, gml_id: str, facts: str) -> str:
    """An AIXM feature as IWXXM embeds one: a SNAPSHOT time slice with an empty valid time."""
    head = join(tag("gml:validTime"), tag("aixm:interpretation", "SNAPSHOT"))
    inner = tag(f"aixm:{feature}TimeSlice", join(head, facts), gml_id=f"{gml_id}.slice")
    return tag(f"aixm:{feature}", tag("aixm:timeSlice", inner), gml_id=gml_id)


def point(gml_id: str, position: str, elevation: str = "", crs: str = EPSG, axes: str = "Lat Long") -> str:
    head = f'<aixm:ElevatedPoint gml:id="{gml_id}" srsDimension="2" axisLabels="{axes}" {crs}>'
    body = join(tag("gml:pos", position), elevation)
    return tag("aixm:ARP", f"{head}\n{indent(body)}\n</aixm:ElevatedPoint>")


def aerodrome(gml_id: str, indicator: str, name: str, arp: str = "", designator: str = "") -> str:
    facts = join(
        tag("aixm:designator", designator or indicator),
        tag("aixm:name", name),
        tag("aixm:locationIndicatorICAO", indicator) if indicator else "",
        arp,
    )
    return tag("iwxxm:aerodrome", snapshot("AirportHeliport", gml_id, facts))


def runway(gml_id: str, designator: str) -> str:
    facts = tag("aixm:designator", designator)
    return tag("iwxxm:runway", snapshot("RunwayDirection", gml_id, facts))


def layer(amount: str, base: str, kind: str = "") -> str:
    facts = join(
        coded("iwxxm:amount", AMOUNT + amount),
        tag("iwxxm:base", base, uom="[ft_i]"),
        coded("iwxxm:cloudType", CLOUD_TYPE + kind) if kind else "",
    )
    return tag("iwxxm:layer", tag("iwxxm:CloudLayer", facts))


def report(kind: str, gml_id: str, content: str, *, nested: bool = False, **attributes: str) -> str:
    stated = [f'gml:id="{gml_id}"', *(f'{key}="{value}"' for key, value in attributes.items())]
    head = "\n    ".join([*([] if nested else NAMESPACES), *stated])
    return f"<iwxxm:{kind}\n    {head}>\n{indent(content)}\n</iwxxm:{kind}>"


def bulletin(gml_id: str, identifier: str, *reports: str) -> str:
    head = "\n    ".join(
        [
            f'xmlns:collect="{COLLECT}"',
            *NAMESPACES[:-1],
            f'xsi:schemaLocation="{COLLECT_XSD} {IWXXM_XSD}"',
            f'gml:id="{gml_id}"',
        ]
    )
    content = join(
        *(tag("collect:meteorologicalInformation", item) for item in reports),
        tag("collect:bulletinIdentifier", identifier),
    )
    return f"<collect:MeteorologicalBulletin\n    {head}>\n{indent(content)}\n</collect:MeteorologicalBulletin>"


def document(comment: str, root: str) -> str:
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<!-- SYNTHETIC: {comment} -->\n{root}\n'


def times(gml_id: str, issued: str, observed: str = "") -> tuple[str, str]:
    return (
        instant("iwxxm:issueTime", f"{gml_id}.issue", issued),
        instant("iwxxm:observationTime", f"{gml_id}.obs-time", observed or issued),
    )


def arp_a(gml_id: str) -> str:
    return point(gml_id, "57.10 21.40", join(tag("aixm:elevation", "12", uom="M"),
                                             tag("aixm:verticalDatum", "EGM_96")))


def aerodrome_a(gml_id: str) -> str:
    return aerodrome(gml_id, "XZZA", "SYNTHETIC ALPHA", arp_a(f"{gml_id}.arp"))


def observed(gml_id: str, content: str, **attributes: str) -> str:
    inner = tag("iwxxm:MeteorologicalAerodromeObservation", content, gml_id=gml_id, **attributes)
    return tag("iwxxm:observation", inner)


def forecast(name: str, gml_id: str, content: str, **attributes: str) -> str:
    kind = "Trend" if name == "trendForecast" else ""
    inner = tag(f"iwxxm:MeteorologicalAerodrome{kind}Forecast", content, gml_id=gml_id, **attributes)
    return tag(f"iwxxm:{name}", inner)


# --------------------------------------------------------------------------- the harness documents

MARCH = "2026-03-10T"


def metar_with_trends() -> str:
    """Every property of the observation, a freezing 0 degrees, two trend groups."""
    wind = join(
        tag("iwxxm:meanWindDirection", "240", uom="deg"),
        tag("iwxxm:meanWindSpeed", "18", uom="[kn_i]"),
        tag("iwxxm:windGustSpeed", "31", uom="[kn_i]"),
        tag("iwxxm:extremeClockwiseWindDirection", "290", uom="deg"),
        tag("iwxxm:extremeCounterClockwiseWindDirection", "200", uom="deg"),
    )
    visibility = join(
        tag("iwxxm:prevailingVisibility", "1200", uom="m"),
        tag("iwxxm:minimumVisibility", "600", uom="m"),
        tag("iwxxm:minimumVisibilityDirection", "180", uom="deg"),
    )
    range_08 = join(runway("m1.rvr0.rwy", "08"), tag("iwxxm:meanRVR", "550", uom="m"))
    range_26 = join(
        runway("m1.rvr1.rwy", "26"),
        tag("iwxxm:meanRVR", "2000", uom="m"),
        tag("iwxxm:meanRVROperator", "ABOVE"),
    )
    sea = join(
        tag("iwxxm:seaSurfaceTemperature", "4", uom="Cel"),
        coded("iwxxm:seaState", SEA_STATE + "4"),
    )
    content = join(
        tag("iwxxm:airTemperature", "0", uom="Cel"),
        tag("iwxxm:dewpointTemperature", "-1.0", uom="Cel"),
        tag("iwxxm:qnh", "1009", uom="hPa"),
        tag("iwxxm:surfaceWind", tag("iwxxm:AerodromeSurfaceWind", wind, variableWindDirection="false")),
        tag("iwxxm:visibility", tag("iwxxm:AerodromeHorizontalVisibility", visibility)),
        tag("iwxxm:rvr", tag("iwxxm:AerodromeRunwayVisualRange", range_08, pastTendency="UPWARD")),
        tag("iwxxm:rvr", tag("iwxxm:AerodromeRunwayVisualRange", range_26, pastTendency="NO_CHANGE")),
        coded("iwxxm:presentWeather", WEATHER + "-SN"),
        coded("iwxxm:presentWeather", WEATHER + "BR"),
        tag("iwxxm:cloud", tag("iwxxm:AerodromeCloud", join(layer("SCT", "400"), layer("BKN", "1000", "CB")))),
        coded("iwxxm:recentWeather", RECENT + "SN"),
        tag("iwxxm:windShear", tag("iwxxm:AerodromeWindShear", runway("m1.shear.rwy", "08"))),
        tag("iwxxm:seaCondition", tag("iwxxm:AerodromeSeaCondition", sea)),
    )
    becoming = join(
        period("iwxxm:phenomenonTime", "m1.t0.time", f"{MARCH}10:30:00Z", f"{MARCH}11:30:00Z"),
        tag("iwxxm:timeIndicator", "FROM_UNTIL"),
        tag("iwxxm:prevailingVisibility", "3000", uom="m"),
        tag("iwxxm:weather", nilReason=NIL + "nothingOfOperationalSignificance"),
    )
    coded_only = join(
        period("iwxxm:phenomenonTime", "m1.t1.time", f"{MARCH}09:50:00Z", f"{MARCH}11:50:00Z"),
        coded("iwxxm:weather", WEATHER + "SHSN"),
    )
    issue, at = times("m1", f"{MARCH}09:52:00Z", f"{MARCH}09:50:00Z")
    return document(
        "a METAR with every observed property, a temperature of zero and two trend groups.",
        report(
            "METAR",
            "m1",
            join(
                issue,
                aerodrome_a("m1.ad"),
                at,
                observed("m1.obs", content, cloudAndVisibilityOK="false"),
                forecast("trendForecast", "m1.t0", becoming, changeIndicator="BECOMING"),
                forecast("trendForecast", "m1.t1", coded_only, changeIndicator="TEMPORARY_FLUCTUATIONS"),
            ),
            reportStatus="NORMAL",
            permissibleUsage="OPERATIONAL",
            automatedStation="false",
        ),
    )


def metar_test_message() -> str:
    """A test message: NON-OPERATIONAL, TEST; calm, CAVOK, NOSIG; a position with no elevation."""
    wind = join(
        tag("iwxxm:meanWindDirection", "0", uom="deg"),
        tag("iwxxm:meanWindSpeed", "0", uom="[kn_i]"),
    )
    content = join(
        tag("iwxxm:airTemperature", "14", uom="Cel"),
        tag("iwxxm:dewpointTemperature", "6", uom="Cel"),
        tag("iwxxm:qnh", "1021", uom="hPa"),
        tag("iwxxm:surfaceWind", tag("iwxxm:AerodromeSurfaceWind", wind, variableWindDirection="false")),
    )
    issue, at = times("m2", "2026-06-02T12:20:00Z")
    return document(
        "a TEST message. Calm wind, CAVOK, no significant change.",
        report(
            "METAR",
            "m2",
            join(
                issue,
                aerodrome("m2.ad", "XZZB", "SYNTHETIC BRAVO", point("m2.ad.arp", "58.20 22.35")),
                at,
                observed("m2.obs", content, cloudAndVisibilityOK="true"),
                tag("iwxxm:trendForecast", nilReason=NIL + "noSignificantChange"),
            ),
            reportStatus="NORMAL",
            permissibleUsage="NON-OPERATIONAL",
            permissibleUsageReason="TEST",
            permissibleUsageSupplementary="Synthetic test message, not a weather report",
            automatedStation="false",
        ),
    )


def speci_exercise_nils() -> str:
    """An exercise report of an automated station: nil sensors, variable wind, no indicator."""
    wind = join(
        tag("iwxxm:meanWindSpeed", "1.5", uom="m/s"),
        nil("iwxxm:windGustSpeed", "notObservable", "N/A"),
    )
    content = join(
        nil("iwxxm:airTemperature", "notObservable", "N/A"),
        tag("iwxxm:dewpointTemperature", uom="N/A", nil="true"),
        tag("iwxxm:qnh", "998", uom="hPa"),
        tag("iwxxm:surfaceWind", tag("iwxxm:AerodromeSurfaceWind", wind, variableWindDirection="true")),
        nil("iwxxm:visibility", "notObservable"),
        nil("iwxxm:presentWeather", "notObservable"),
        nil("iwxxm:cloud", "notDetectedByAutoSystem"),
    )
    issue, at = times("s1", "2026-09-15T03:07:00Z", "2026-09-15T03:05:30Z")
    return document(
        "an EXERCISE SPECI of an automated station whose sensors are nil, at an aerodrome that has "
        "a designator and no location indicator.",
        report(
            "SPECI",
            "s1",
            join(
                issue,
                aerodrome("s1.ad", "", "SYNTHETIC STRIP", designator="EX001"),
                at,
                observed("s1.obs", content, cloudAndVisibilityOK="false"),
            ),
            reportStatus="NORMAL",
            permissibleUsage="NON-OPERATIONAL",
            permissibleUsageReason="EXERCISE",
            automatedStation="true",
        ),
    )


TRANSLATION = {
    "translatedBulletinID": "SAXX31XZZA100950",
    "translatedBulletinReceptionTime": f"{MARCH}09:53:00Z",
    "translationCentreDesignator": "XZZZ",
    "translationCentreName": "Synthetic translation centre",
    "translationTime": f"{MARCH}09:54:00Z",
}


def metar_translation_failed(content: str = "") -> str:
    issue, at = times("m3", f"{MARCH}09:52:00Z", f"{MARCH}09:50:00Z")
    return document(
        "a METAR whose translation from the text form failed.",
        report(
            "METAR",
            "m3",
            join(issue, aerodrome_a("m3.ad"), at, content),
            reportStatus="NORMAL",
            permissibleUsage="OPERATIONAL",
            translationFailedTAC="METAR XZZA 100950Z 24018G31KT SYNTHETIC UNREADABLE GROUP",
            **TRANSLATION,
        ),
    )


def taf_with_changes() -> str:
    """A base forecast and four change groups, one of them stating only a weather code."""
    wind = join(
        tag("iwxxm:meanWindDirection", "230", uom="deg"),
        tag("iwxxm:meanWindSpeed", "12", uom="[kn_i]"),
    )
    temperature = join(
        tag("iwxxm:maximumAirTemperature", "3", uom="Cel"),
        instant("iwxxm:maximumAirTemperatureTime", "t1.max", f"{MARCH}13:00:00Z"),
        tag("iwxxm:minimumAirTemperature", "0", uom="Cel"),
        instant("iwxxm:minimumAirTemperatureTime", "t1.min", "2026-03-11T04:00:00Z"),
    )
    base = join(
        period("iwxxm:phenomenonTime", "t1.base.time", f"{MARCH}12:00:00Z", "2026-03-11T12:00:00Z"),
        tag("iwxxm:prevailingVisibility", "10000", uom="m"),
        tag("iwxxm:prevailingVisibilityOperator", "ABOVE"),
        tag("iwxxm:surfaceWind", tag("iwxxm:AerodromeSurfaceWindForecast", wind, variableWindDirection="false")),
        tag("iwxxm:cloud", tag("iwxxm:AerodromeCloudForecast", layer("SCT", "2500"))),
        tag("iwxxm:temperature", tag("iwxxm:AerodromeAirTemperatureForecast", temperature)),
    )
    gusts = join(
        tag("iwxxm:meanWindDirection", "270", uom="deg"),
        tag("iwxxm:meanWindSpeed", "20", uom="[kn_i]"),
        tag("iwxxm:windGustSpeed", "35", uom="[kn_i]"),
    )
    becoming = join(
        period("iwxxm:phenomenonTime", "t1.c0.time", f"{MARCH}15:00:00Z", f"{MARCH}17:00:00Z"),
        tag("iwxxm:surfaceWind", tag("iwxxm:AerodromeSurfaceWindForecast", gusts, variableWindDirection="false")),
    )
    temporary = join(
        period("iwxxm:phenomenonTime", "t1.c1.time", f"{MARCH}18:00:00Z", f"{MARCH}22:00:00Z"),
        tag("iwxxm:prevailingVisibility", "1500", uom="m"),
        coded("iwxxm:weather", WEATHER + "-SN"),
        tag("iwxxm:cloud", tag("iwxxm:AerodromeCloudForecast", tag("iwxxm:verticalVisibility", "300", uom="[ft_i]"))),
    )
    probable = join(
        period("iwxxm:phenomenonTime", "t1.c2.time", "2026-03-11T00:00:00Z", "2026-03-11T04:00:00Z"),
        coded("iwxxm:weather", WEATHER + "FG"),
    )
    since = join(
        period("iwxxm:phenomenonTime", "t1.c3.time", "2026-03-11T06:00:00Z", "2026-03-11T12:00:00Z"),
        tag("iwxxm:surfaceWind", tag("iwxxm:AerodromeSurfaceWindForecast", wind, variableWindDirection="false")),
    )
    return document(
        "a TAF with a base forecast and four change groups.",
        report(
            "TAF",
            "t1",
            join(
                instant("iwxxm:issueTime", "t1.issue", f"{MARCH}11:00:00Z"),
                aerodrome_a("t1.ad"),
                period("iwxxm:validPeriod", "t1.valid", f"{MARCH}12:00:00Z", "2026-03-11T12:00:00Z"),
                forecast("baseForecast", "t1.base", base, cloudAndVisibilityOK="false"),
                forecast("changeForecast", "t1.c0", becoming, changeIndicator="BECOMING"),
                forecast("changeForecast", "t1.c1", temporary, changeIndicator="TEMPORARY_FLUCTUATIONS"),
                forecast("changeForecast", "t1.c2", probable, changeIndicator="PROBABILITY_30"),
                forecast(
                    "changeForecast", "t1.c3", since, changeIndicator="FROM", cloudAndVisibilityOK="true"
                ),
            ),
            reportStatus="NORMAL",
            permissibleUsage="OPERATIONAL",
        ),
    )


def taf_cancelled(content: str = "") -> str:
    return document(
        "an amendment that cancels the TAF of XZZA.",
        report(
            "TAF",
            "t2",
            join(
                instant("iwxxm:issueTime", "t2.issue", f"{MARCH}16:00:00Z"),
                aerodrome("t2.ad", "XZZA", "SYNTHETIC ALPHA"),
                period(
                    "iwxxm:cancelledReportValidPeriod", "t2.cancelled", f"{MARCH}12:00:00Z",
                    "2026-03-11T12:00:00Z",
                ),
                content,
            ),
            reportStatus="AMENDMENT",
            permissibleUsage="OPERATIONAL",
            isCancelReport="true",
        ),
    )


def taf_test_without_forecast() -> str:
    """The schema lets a non-operational TAF state its frame and no forecast at all."""
    return document(
        "a TEST TAF that states its times and aerodrome and no forecast.",
        report(
            "TAF",
            "t3",
            join(
                instant("iwxxm:issueTime", "t3.issue", "2026-06-02T11:00:00Z"),
                aerodrome("t3.ad", "XZZB", "SYNTHETIC BRAVO"),
                period("iwxxm:validPeriod", "t3.valid", "2026-06-02T12:00:00Z", "2026-06-03T12:00:00Z"),
            ),
            reportStatus="NORMAL",
            permissibleUsage="NON-OPERATIONAL",
            permissibleUsageReason="TEST",
        ),
    )


def bulletin_member(gml_id: str, place: str, content: str, *, status: str = "NORMAL", at: str) -> str:
    issue, observation = times(gml_id, at)
    return report(
        "METAR",
        gml_id,
        join(issue, place, observation, content),
        nested=True,
        reportStatus=status,
        permissibleUsage="OPERATIONAL",
        automatedStation="false",
    )


def short_observation(gml_id: str, temperature: str) -> str:
    wind = join(
        tag("iwxxm:meanWindDirection", "90", uom="deg"), tag("iwxxm:meanWindSpeed", "6", uom="[kn_i]")
    )
    return observed(
        gml_id,
        join(
            tag("iwxxm:airTemperature", temperature, uom="Cel"),
            tag("iwxxm:dewpointTemperature", "9", uom="Cel"),
            tag("iwxxm:qnh", "1015", uom="hPa"),
            tag("iwxxm:surfaceWind", tag("iwxxm:AerodromeSurfaceWind", wind, variableWindDirection="false")),
        ),
        cloudAndVisibilityOK="true",
    )


def metar_bulletin() -> str:
    """Three reports: one with content, a NIL one, and a correction that points at the aerodrome
    the first report states."""
    at = "2026-06-02T13:20:00Z"
    return document(
        "a bulletin of three METARs: a report, a NIL report, and a correction of the first.",
        bulletin(
            "b1",
            "A_LAXX31XZZA021320_C_XZZA_20260602132000.xml",
            bulletin_member("b1.r0", aerodrome_a("b1.r0.ad"), short_observation("b1.r0.obs", "17"), at=at),
            bulletin_member(
                "b1.r1",
                aerodrome("b1.r1.ad", "XZZC", "SYNTHETIC CHARLIE"),
                tag("iwxxm:observation", nilReason=NIL + "missing"),
                at=at,
            ),
            bulletin_member(
                "b1.r2",
                tag("iwxxm:aerodrome", href="#b1.r0.ad"),
                short_observation("b1.r2.obs", "16"),
                status="CORRECTION",
                at=at,
            ),
        ),
    )


# ---------------------------------------------------------------- valid documents that are not read


def sigmet(*, nested: bool = False) -> str:
    unit = snapshot("Unit", "g1.unit", tag("aixm:name", "SYNTHETIC FIR"))
    return report(
        "SIGMET",
        "g1",
        join(
            instant("iwxxm:issueTime", "g1.issue", f"{MARCH}10:00:00Z"),
            tag("iwxxm:issuingAirTrafficServicesUnit", unit),
            period("iwxxm:validPeriod", "g1.valid", f"{MARCH}10:00:00Z", f"{MARCH}14:00:00Z"),
        ),
        nested=nested,
        reportStatus="NORMAL",
        permissibleUsage="NON-OPERATIONAL",
        permissibleUsageReason="TEST",
    )


def refusals(harness: dict[str, str]) -> dict[str, str]:
    metar = bulletin_member(
        "b2.r0", aerodrome_a("b2.r0.ad"), short_observation("b2.r0.obs", "17"),
        at="2026-06-02T13:20:00Z",
    )
    return {
        "sigmet_report.xml": document("a SIGMET: a report outside this adapter's scope.", sigmet()),
        "bulletin_with_sigmet.xml": document(
            "a bulletin holding a METAR and a SIGMET: refused whole.",
            bulletin("b2", "A_LAXX32XZZA021320_C_XZZA_20260602132000.xml", metar, sigmet(nested=True)),
        ),
        "metar_release_3_0.xml": document(
            "a METAR in the namespace of release 3.0, which is not the release read. It was not "
            "checked against that release's schema, which is not pinned.",
            harness["metar_test_message.xml"].split("-->\n", 1)[1].rstrip("\n").replace(
                IWXXM_XSD, "http://icao.int/iwxxm/3.0 http://schemas.wmo.int/iwxxm/3.0/iwxxm.xsd"
            ).replace(IWXXM, "http://icao.int/iwxxm/3.0"),
        ),
        "metar_text_form.tac": "METAR XZZA 100950Z 24018G31KT 1200 -SN BR SCT004 BKN010CB 00/M01 Q1009=\n",
    }


# ------------------------------------------------------------- documents no reader should accept


def changed(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise SystemExit(f"the edit {old!r} matches {text.count(old)} times")
    return text.replace(old, new)


def malformed(harness: dict[str, str]) -> dict[str, str]:
    full, test = harness["metar_with_trends.xml"], harness["metar_test_message.xml"]
    taf = harness["taf_with_changes.xml"]
    base = forecast(
        "baseForecast",
        "t2.base",
        join(
            period("iwxxm:phenomenonTime", "t2.base.time", f"{MARCH}12:00:00Z", "2026-03-11T12:00:00Z"),
            tag("iwxxm:prevailingVisibility", "8000", uom="m"),
        ),
    )
    return {
        "no_permissible_usage.xml": changed(full, '\n    permissibleUsage="OPERATIONAL"', ""),
        "operational_with_test_reason.xml": changed(test, '"NON-OPERATIONAL"', '"OPERATIONAL"'),
        "content_beside_failed_translation.xml": metar_translation_failed(
            short_observation("m3.obs", "17")
        ),
        "forecast_beside_cancellation.xml": taf_cancelled(base),
        "cavok_beside_visibility.xml": changed(
            test,
            "    </iwxxm:MeteorologicalAerodromeObservation>",
            f"      {nil('iwxxm:visibility', 'notObservable')}\n"
            "    </iwxxm:MeteorologicalAerodromeObservation>",
        ),
        "value_and_nil.xml": changed(
            full, '<iwxxm:qnh uom="hPa">', f'<iwxxm:qnh uom="hPa" nilReason="{NIL}missing">'
        ),
        "operator_without_value.xml": changed(
            full, '<iwxxm:meanRVR uom="m">2000</iwxxm:meanRVR>', "<!-- no meanRVR -->"
        ),
        "time_without_zone.xml": changed(
            full, f"<gml:timePosition>{MARCH}09:50:00Z<", f"<gml:timePosition>{MARCH}09:50:00<"
        ),
        "latitude_out_of_range.xml": changed(full, "57.10 21.40", "97.10 21.40"),
        "trend_without_indicator.xml": changed(full, ' changeIndicator="BECOMING"', ""),
        "period_reversed.xml": changed(
            taf, f"<gml:endPosition>{MARCH}17:00:00Z<", f"<gml:endPosition>{MARCH}14:00:00Z<"
        ),
        "repeated_gml_id.xml": changed(taf, 'gml:id="t1.max"', 'gml:id="t1.min"'),
        "entity_declaration.xml": changed(
            test,
            "<!-- SYNTHETIC",
            '<!DOCTYPE iwxxm:METAR [<!ENTITY e "x">]>\n<!-- SYNTHETIC',
        ),
        "truncated.xml": full[: full.index("<iwxxm:cloud>")] + "\n",
    }


# --------------------------------------------------------------------------------------- the files


def build() -> dict[str, bytes]:
    from synapse_cdm.adapters.iwxxm import twin_of

    harness = {
        "metar_with_trends.xml": metar_with_trends(),
        "metar_test_message.xml": metar_test_message(),
        "speci_exercise_nils.xml": speci_exercise_nils(),
        "metar_translation_failed.xml": metar_translation_failed(),
        "metar_bulletin.xml": metar_bulletin(),
        "taf_with_changes.xml": taf_with_changes(),
        "taf_cancelled.xml": taf_cancelled(),
        "taf_test_without_forecast.xml": taf_test_without_forecast(),
    }
    sets = {
        "": harness,
        "malformed/": malformed(harness),
        "refusals/": refusals(harness),
    }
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

    pin = HERE / "iwxxm_pin.json"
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
