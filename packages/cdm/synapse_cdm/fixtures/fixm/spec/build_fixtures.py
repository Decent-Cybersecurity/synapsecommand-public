#!/usr/bin/env python3
"""Writes the synthetic FIXM fixtures of `fixtures/fixm/` from the literals below: the harness
messages with their parsed twins, `malformed/`, `refusals/` and the three PROVENANCE.json records.
Every file is reproducible byte for byte and its provenance is this script.

    python build_fixtures.py            # write
    python build_fixtures.py --check    # compare with the committed files, write nothing
    python build_fixtures.py --pin      # rewrite the file table of spec/fixm_pin.json

`--check` ends with CURRENT (exit 0) or STALE and the names (exit 1). The goldens are not written
here: `python -m synapse_cdm.harness --adapter fixm --update-golden` writes them.

EVERYTHING IS SYNTHETIC and follows CONTRIBUTING.md, "Identifiers and places in observation
fixtures": aerodromes `XZZA` to `XZZD`, named points `XZZAA` to `XZZAF`, the navaid `XZN`, the
airway `X901`, call signs `EXRCS01` to `EXRCS06`, registrations `0000001` and `0000002`, the operator
`XZZ`, version 4 UUIDs that are zeros but for their last digits, and every position inside the
Baltic rectangle. No file is a copy of a published example. Every harness message and the three
trial and request messages of `refusals/` validate against the pinned schema closure
(`tests/test_cdm_fixm_adapter.py`, where the environment holds it).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "fixm"
PIN = "fixm/spec/fixm_pin.json"

FFICE = "http://www.fixm.aero/app/ffice/1.1"
FLIGHT = "http://www.fixm.aero/flight/4.3"
BASE = "http://www.fixm.aero/base/4.3"
BUGFIX = "http://www.fixm.aero/ffice/1.1/bugfix/2024.04.30"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
CRS = "urn:ogc:def:crs:EPSG::4326"
NAMESPACES = {
    "xmlns:ffice": FFICE, "xmlns:fx": FLIGHT, "xmlns:fb": BASE, "xmlns:fficebugfix": BUGFIX,
    "xmlns:xsi": XSI,
}

ORIGIN = (
    "Written by spec/build_fixtures.py from the literals in that script, to the pinned FF-ICE "
    "Message 1.1.0 schema. No published example, no real flight, aircraft, operator, aerodrome or "
    "route is copied."
)

A, B, C, D = (57.1, 21.4), (57.7, 23.4), (58.2, 22.35), (56.6, 22.9)


# ------------------------------------------------------------------------------------ the pieces


def tag(name: str, *content: str, **attributes: str) -> str:
    """One element. Its content is text or elements; `nil=True` states `xsi:nil`."""
    if attributes.pop("nil", None):
        attributes["xsi:nil"] = "true"
    stated = "".join(f' {key}="{value}"' for key, value in attributes.items())
    parts = [part for part in content if part]
    if not parts:
        return f"<{name}{stated}/>"
    if parts[0].startswith("<"):
        inner = "\n".join(f"  {line}" for part in parts for line in part.split("\n"))
        return f"<{name}{stated}>\n{inner}\n</{name}>"
    return f"<{name}{stated}>{parts[0]}</{name}>"


def identifier(number: int) -> str:
    """A version 4 UUID that is visibly synthetic."""
    return f"00000000-0000-4000-8000-{number:012d}"


def uuid(name: str, number: int, **attributes: str) -> str:
    return tag(name, identifier(number), **attributes, codeSpace="urn:uuid")


def gufi(number: int) -> str:
    return uuid(
        "fx:gufi", number, creationTime="2026-03-09T18:00:00Z",
        namespaceDomain="FULLY_QUALIFIED_DOMAIN_NAME", namespaceIdentifier="flights.example",
    )


def identification(call_sign: str, *unique: str) -> str:
    return tag("fx:flightIdentification", tag("fx:aircraftIdentification", call_sign), *unique)


def position(name: str, at: tuple[float, float]) -> str:
    return tag(name, tag("fb:pos", f"{at[0]} {at[1]}"), srsName=CRS)


def aerodrome(name: str, indicator: str, *extra: str) -> str:
    return tag(name, tag("fb:locationIndicator", indicator), *extra)


def flight_level(name: str, value: str, uom: str = "FL") -> str:
    return tag(name, tag("fb:flightLevel", value, uom=uom))


def altitude(name: str, value: str, uom: str = "FT") -> str:
    return tag(name, tag("fb:altitude", value, uom=uom))


def at_aerodrome(indicator: str) -> str:
    return tag("fx:elementStartPoint", aerodrome("fb:aerodromeReferencePoint", indicator))


def at_point(designator: str, *extra: str) -> str:
    named = tag("fb:designatedPoint", tag("fb:designator", designator), *extra)
    return tag("fx:elementStartPoint", named)


def at_navaid(designator: str, *extra: str) -> str:
    named = tag(
        "fb:navaid", tag("fb:designator", designator), tag("fb:navaidServiceType", "VOR_DME"), *extra
    )
    return tag("fx:elementStartPoint", named)


def point4d(at: tuple[float, float], level: str, when: str, *extra: str) -> str:
    """`when` is an instant, or a duration from the initial prediction point."""
    name = "fx:relativeTimeFromInitialPredictionPoint" if when.startswith("P") else "fx:absoluteTime"
    return tag("fx:point4D", level, *extra, position("fx:position", at), tag("fx:time", tag(name, when)))


def by(kind: str, designator: str) -> str:
    if kind in ("Arrival", "Departure"):
        stated = tag(f"fx:standardInstrument{kind}", tag("fb:designator", designator))
    else:
        stated = tag(f"fx:{kind}", designator)
    return tag("fx:routeDesignatorToNextElement", stated)


def element(*content: str, **attributes: str) -> str:
    return tag("fx:element", *content, **attributes)


def information(level: str, speed: str, *, airac: str = "", text: str = "", total: str = "") -> str:
    """A route's own facts. Only a flight data response may state a route text: every other
    template leaves `routeText` out, and the route is its elements."""
    return tag(
        "fx:routeInformation",
        tag("fx:airacReference", airac) if airac else "",
        level,
        speed,
        tag("fx:routeText", text) if text else "",
        tag("fx:totalEstimatedElapsedTime", total) if total else "",
    )


def speed(value: str, uom: str = "KT") -> str:
    return tag("fx:cruisingSpeed", value, uom=uom)


def aircraft(registration: str) -> str:
    return tag(
        "fx:aircraft",
        tag("fx:aircraftAddress", "002901"),
        tag("fx:aircraftApproachCategory", "B"),
        tag(
            "fx:aircraftType",
            tag("fx:aircraftCount", "1"),
            tag("fx:otherAircraftType", "SYNTHETIC EXERCISE TYPE"),
        ),
        tag(
            "fx:capabilities",
            tag("fx:standardCapabilities", "STANDARD"),
            tag("fx:surveillance", tag("fx:surveillanceCapabilityCode", "S")),
        ),
        tag("fx:registration", registration),
        tag("fx:wakeTurbulence", "M"),
    )


def provider(name: str, identifier_: str) -> str:
    return tag(
        name, tag("fb:identifier", identifier_), tag("fb:identifierDomain", "FF-ICE")
    )


RELEVANT = tag(
    "ffice:relevantAtmServiceProvider",
    provider("ffice:provider", "XZZA"),
    tag("ffice:providerType", "FFICE_PARTICIPANT"),
)


def message(what: str, template: str, kind: str, number: int, *content: str, sent: str) -> str:
    """`content` is everything before `timestamp`, in the schema's order."""
    root = tag(
        "ffice:FficeMessage",
        *content,
        tag("ffice:timestamp", sent) if sent else "",
        tag("ffice:type", kind),
        uuid("ffice:uniqueMessageIdentifier", number),
        **NAMESPACES,
        **{"xsi:type": f"ffice:{template}_FficeMessageType"},
    )
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<!-- SYNTHETIC: {what} -->\n{root}\n'


# -------------------------------------------------------------------------- the harness messages


def drawn_elements() -> list[str]:
    """Five elements that each state coordinates: two in their own start point, all but one in
    `point4D`, one of them with no start point at all."""
    return [
        element(
            tag("fx:alongRouteDistance", "0", uom="NM"),
            at_aerodrome("XZZA"),
            point4d(
                A, altitude("fx:level", "40"), "2026-03-10T09:10:00Z",
                tag("fx:pointProperty", tag("fx:propertyType", "WHEELS_OFF")),
            ),
            by("Departure", "XZA1A"),
        ),
        element(
            at_point("XZZAA", position("fb:position", (57.25, 21.9))),
            point4d((57.25, 21.9), flight_level("fx:level", "180"), "2026-03-10T09:19:00Z"),
            by("routeDesignator", "X901"),
        ),
        element(
            point4d(
                (57.32, 22.15), flight_level("fx:level", "240"), "2026-03-10T09:23:30Z",
                tag("fx:pointProperty", tag("fx:propertyType", "TOP_OF_CLIMB")),
            ),
            by("routeDesignator", "X901"),
        ),
        element(
            tag(
                "fx:constraint",
                tag(
                    "fx:level",
                    tag("fx:activation", "PLAN_TO_ATTAIN"),
                    flight_level("fx:level", "200"),
                ),
            ),
            at_navaid("XZN", position("fb:position", (57.55, 22.9))),
            by("Arrival", "XZB1B"),
        ),
        element(
            at_aerodrome("XZZB"),
            point4d(B, altitude("fx:level", "35"), "2026-03-10T09:52:00Z"),
        ),
    ]


def named_elements(*, truncated: bool = False) -> list[str]:
    """A route by names: no element states coordinates."""
    relative = tag(
        "fb:relativePoint",
        tag("fb:bearing", "45", uom="DEG", zeroBearingType="MAGNETIC_NORTH"),
        tag("fb:distance", "12", uom="NM"),
        tag("fb:referencePoint", tag("fb:designator", "XZN")),
    )
    return [
        element(at_aerodrome("XZZA"), by("otherRouteDesignator", "DIRECT")),
        element(at_point("XZZAC"), tag("fx:flightRulesChange", "VFR"), by("routeDesignator", "X901")),
        element(tag("fx:elementStartPoint", relative), by("otherRouteDesignator", "UNSPECIFIED")),
        element(
            at_aerodrome("XZZC"),
            tag("fx:routeTruncationIndicator", "ROUTE_TRUNCATION") if truncated else "",
        ),
    ]


def filed_flight_plan(*unique: str, sent: str = "2026-03-10T07:00:00.250Z") -> str:
    return message(
        "a filed flight plan whose every route element states coordinates.",
        "FficeFFP",
        "FILED_FLIGHT_PLAN",
        101,
        tag(
            "ffice:flight",
            aircraft("0000001"),
            tag(
                "fx:arrival",
                aerodrome("fx:destinationAerodrome", "XZZB"),
                aerodrome("fx:destinationAerodromeAlternate", "XZZC"),
                aerodrome("fx:destinationAerodromeAlternate", "XZZD"),
            ),
            tag(
                "fx:departure",
                aerodrome("fx:departureAerodrome", "XZZA"),
                tag("fx:estimatedOffBlockTime", "2026-03-10T09:00:00Z"),
            ),
            tag("fx:enRoute", aerodrome("fx:alternateAerodrome", "XZZD")),
            identification(
                "EXRCS01",
                *(unique or (gufi(1),)),
                tag(
                    "fx:iataFlightDesignator",
                    tag("fx:flightNumber", "1"),
                    tag("fx:iataOperatorCode", "XZZ"),
                ),
            ),
            tag("fx:flightRulesCategory", "I"),
            tag("fx:flightType", "G"),
            tag("fx:operator", tag("fb:designatorIcao", "XZZ")),
            tag("fx:remarks", "EXERCISE FLIGHT, NOT A REAL PLAN"),
            tag(
                "fx:routeTrajectoryGroup",
                tag(
                    "fx:desired",
                    *drawn_elements(),
                    information(
                        flight_level("fx:cruisingLevel", "240"),
                        speed("310"),
                        airac="2026-02-19Z",
                        total="PT0H42M",
                    ),
                ),
            ),
            tag("fx:specialHandling", "HUM STATE"),
            tag(
                "fx:supplementaryInformation",
                tag("fx:fuelEndurance", "PT4H0M"),
                tag("fx:personsOnBoard", "2"),
                tag("fx:pilotInCommand", tag("fb:name", "SYNTHETIC PILOT")),
            ),
        ),
        tag("ffice:operatorFlightPlanVersion", "1"),
        provider("ffice:originator", "XZZ"),
        provider("ffice:recipient", "XZZA"),
        RELEVANT,
        sent=sent,
    )


def filed_flight_plan_by_names() -> str:
    """No element states coordinates, so there is nothing to draw."""
    return message(
        "a filed flight plan by names alone: a point, an airway and a bearing and distance.",
        "FficeFFP",
        "FILED_FLIGHT_PLAN",
        102,
        tag(
            "ffice:flight",
            aircraft("0000002"),
            tag("fx:arrival", aerodrome("fx:destinationAerodrome", "XZZC")),
            tag(
                "fx:departure",
                aerodrome("fx:departureAerodrome", "XZZA"),
                tag("fx:estimatedOffBlockTime", "2026-03-10T23:30:00Z"),
            ),
            identification("EXRCS02", gufi(2)),
            tag("fx:flightRulesCategory", "Y"),
            tag(
                "fx:routeTrajectoryGroup",
                tag(
                    "fx:desired",
                    *named_elements(truncated=True),
                    information(
                        tag("fx:cruisingLevel", tag("fb:visualFlightRules", "VFR")),
                        speed("120"),
                    ),
                ),
            ),
        ),
        tag("ffice:operatorFlightPlanVersion", "1"),
        RELEVANT,
        sent="2026-03-10T07:05:00Z",
    )


def preliminary_flight_plan(*numbers: str) -> str:
    """`seqNum` on every element, relative times, a metric flight level, a legacy GUFI and a flight
    that joins its route at a point in the air."""
    numbers = numbers or ("0", "10", "20")
    places = ((56.6, 21.1), (56.9, 21.6), D)
    names = ("XZZAD", "XZZAE", "XZZAF")
    times = ("PT0S", "PT8M", "PT21M30S")
    elements = [
        element(
            at_point(name),
            point4d(at, flight_level("fx:level", "1130", "SM"), when),
            by("otherRouteDesignator", "DIRECT") if name != "XZZAF" else "",
            **({"seqNum": number} if number else {}),
        )
        for name, at, when, number in zip(names, places, times, numbers)
    ]
    return message(
        "a preliminary flight plan, filed from the air, whose elements state seqNum.",
        "FficePFP",
        "PRELIMINARY_FLIGHT_PLAN",
        103,
        tag(
            "ffice:flight",
            tag("fx:arrival", aerodrome("fx:destinationAerodrome", "XZZD")),
            tag(
                "fx:departure",
                tag("fx:airfileIndicator", "AIRFILE"),
                tag("fx:departurePoint", tag("fx:designatedPoint", tag("fb:designator", "XZZAD"))),
                tag("fx:estimatedRouteStartTime", "2026-03-11T12:00:00Z"),
            ),
            identification("EXRCS03", uuid("fx:gufiLegacy", 3)),
            tag("fx:flightRulesCategory", "I"),
            tag(
                "fx:routeTrajectoryGroup",
                tag(
                    "fx:desired",
                    *elements,
                    information(
                        flight_level("fx:cruisingLevel", "1130", "SM"), speed("740", "KM_H")
                    ),
                ),
            ),
        ),
        tag("ffice:operatorFlightPlanVersion", "1"),
        RELEVANT,
        sent="2026-03-10T16:00:00Z",
    )


def flight_plan_update() -> str:
    """The first flight, one version later: a new off-block time, its previous one, and three nilled
    items, which in an update mean items to delete."""
    return message(
        "a flight plan update that changes one time and deletes three items.",
        "FficeFPU",
        "FLIGHT_PLAN_UPDATE",
        104,
        tag(
            "ffice:flight",
            tag(
                "fx:arrival",
                aerodrome("fx:destinationAerodrome", "XZZB"),
                tag("fx:destinationAerodromeAlternate", nil=True),
            ),
            tag(
                "fx:departure",
                aerodrome("fx:departureAerodrome", "XZZA"),
                tag("fx:estimatedOffBlockTime", "2026-03-10T09:25:00Z"),
                tag("fx:estimatedOffBlockTimePrevious", "2026-03-10T09:00:00Z"),
            ),
            identification("EXRCS01", gufi(1)),
            tag("fx:remarks", nil=True),
            tag("fx:specialHandling", nil=True),
        ),
        tag("ffice:operatorFlightPlanVersion", "2"),
        RELEVANT,
        sent="2026-03-10T08:10:00Z",
    )


def filing_status_agreed_route() -> str:
    """A provider's answer to the update: acceptable, with the route it agrees and the one still
    being negotiated. One element refers to a filed one through the bug-fix extension."""
    reference = tag(
        "fx:extension",
        tag("fficebugfix:modifiedRouteItemReference", "4"),
        **{"xsi:type": "fficebugfix:FficeMessageBugFixRouteTrajectoryElementExtensionType"},
    )
    plain = drawn_elements()
    changed_element = element(
        at_navaid("XZN", position("fb:position", (57.55, 22.9))),
        reference,
        tag("fx:modified", "MODIFIED_ROUTE_ITEM"),
        by("Arrival", "XZB1B"),
    )
    agreed = [plain[0], plain[1], changed_element, plain[4]]
    told = information(flight_level("fx:cruisingLevel", "200"), speed("310"))
    return message(
        "a filing status that returns an agreed and a negotiating route.",
        "FficeFS",
        "FILING_STATUS",
        105,
        tag(
            "ffice:filingStatus",
            tag("ffice:explanation", "LEVEL CAPPED AT FL200"),
            tag("ffice:explanation", "EXERCISE"),
            tag("ffice:trajectoryPurpose", "ATC_CHANGE"),
            tag("ffice:value", "ACCEPTABLE"),
        ),
        tag(
            "ffice:flight",
            identification("EXRCS01", gufi(1)),
            tag(
                "fx:routeTrajectoryGroup",
                tag("fx:agreed", *agreed, told),
                tag("fx:negotiating", *drawn_elements(), told),
            ),
        ),
        tag("ffice:operatorFlightPlanVersion", "2"),
        provider("ffice:originator", "XZZA"),
        uuid("ffice:referencedMessageIdentifier", 104),
        tag("ffice:respondByLimit", "2026-03-10T08:30:00Z"),
        sent="2026-03-10T08:12:00Z",
    )


def planning_status_negotiate() -> str:
    return message(
        "a planning status that proposes a route by names.",
        "FficePS",
        "PLANNING_STATUS",
        106,
        tag(
            "ffice:flight",
            identification("EXRCS03", uuid("fx:gufiLegacy", 3)),
            tag(
                "fx:routeTrajectoryGroup",
                tag(
                    "fx:negotiating",
                    *named_elements(),
                    information(flight_level("fx:cruisingLevel", "240"), speed("0.72", "MACH")),
                ),
            ),
        ),
        tag("ffice:operatorFlightPlanVersion", "1"),
        provider("ffice:originator", "XZZC"),
        tag(
            "ffice:planningStatus",
            tag("ffice:explanation", "RUNWAY IN USE CHANGED"),
            tag("ffice:value", "NEGOTIATE"),
        ),
        uuid("ffice:referencedMessageIdentifier", 103),
        sent="2026-03-10T16:03:00Z",
    )


def submission_response_without_flight() -> str:
    """The schema lets a rejection name no flight: only the messages have identifiers."""
    return message(
        "a submission response that rejects a message and names no flight.",
        "FficeSR",
        "SUBMISSION_RESPONSE",
        107,
        provider("ffice:originator", "XZZA"),
        uuid("ffice:referencedMessageIdentifier", 199),
        tag(
            "ffice:submissionStatus",
            tag("ffice:explanation", "SYNTAX"),
            tag("ffice:value", "REJ"),
        ),
        sent="2026-03-10T06:59:00Z",
    )


def flight_departure() -> str:
    return message(
        "a departure: the actual time beside the estimated one.",
        "FficeFD",
        "FLIGHT_DEPARTURE",
        108,
        tag(
            "ffice:flight",
            tag("fx:arrival", aerodrome("fx:destinationAerodrome", "XZZB")),
            tag(
                "fx:departure",
                tag(
                    "fx:actualTimeOfDeparture",
                    position("fx:position", A),
                    tag("fx:time", "2026-03-10T09:31:12Z"),
                    tag("fx:type", "WHEELS_OFF"),
                ),
                aerodrome("fx:departureAerodrome", "XZZA"),
                tag("fx:estimatedOffBlockTime", "2026-03-10T09:25:00Z"),
            ),
            identification("EXRCS01", gufi(1)),
        ),
        RELEVANT,
        sent="2026-03-10T09:32:00Z",
    )


def flight_arrival() -> str:
    return message(
        "an arrival at another aerodrome than the filed destination.",
        "FficeFA",
        "FLIGHT_ARRIVAL",
        109,
        tag(
            "ffice:flight",
            tag(
                "fx:arrival",
                tag(
                    "fx:actualTimeOfArrival",
                    tag("fx:time", "2026-03-10T10:21:40Z"),
                    tag("fx:type", "WHEELS_ON"),
                ),
                aerodrome("fx:arrivalAerodrome", "XZZC"),
                aerodrome("fx:destinationAerodrome", "XZZB"),
            ),
            tag(
                "fx:departure",
                aerodrome("fx:departureAerodrome", "XZZA"),
                tag("fx:estimatedOffBlockTime", "2026-03-10T09:25:00Z"),
            ),
            identification("EXRCS01", gufi(1)),
        ),
        RELEVANT,
        sent="2026-03-10T10:22:00Z",
    )


def flight_cancellation() -> str:
    return message(
        "a cancellation.",
        "FficeFC",
        "FLIGHT_CANCELLATION",
        110,
        tag(
            "ffice:flight",
            tag("fx:arrival", aerodrome("fx:destinationAerodrome", "XZZC")),
            tag(
                "fx:departure",
                aerodrome("fx:departureAerodrome", "XZZA"),
                tag("fx:estimatedOffBlockTime", "2026-03-10T23:30:00Z"),
            ),
            identification("EXRCS02", gufi(2)),
        ),
        RELEVANT,
        sent="2026-03-10T21:00:00Z",
    )


def flight_data_response_emergency() -> str:
    """The rules category comes through the bug-fix extension, one item is nilled (in a data
    response: not available to the requestor), and an alert phase is stated."""
    rules = tag(
        "fx:extension",
        tag("fficebugfix:flightRulesCategory", "Z"),
        **{"xsi:type": "fficebugfix:FficeMessageBugFixFlightExtensionType"},
    )
    current = [
        element(at_point("XZZAA", position("fb:position", (57.25, 21.9))), by("routeDesignator", "X901")),
        element(at_navaid("XZN", position("fb:position", (57.55, 22.9)))),
    ]
    return message(
        "a flight data response with an emergency phase and a current route.",
        "FficeFDRP",
        "FLIGHT_DATA_RESPONSE",
        111,
        tag(
            "ffice:flight",
            tag("fx:aircraft", nil=True),
            tag(
                "fx:emergency",
                tag("fx:emergencyDescription", "EXERCISE: NO CONTACT SINCE 0940"),
                tag("fx:phase", "ALERFA"),
            ),
            rules,
            identification("EXRCS04", gufi(4)),
            tag(
                "fx:radioCommunicationFailure",
                tag("fx:radioFailureRemarks", "EXERCISE"),
            ),
            tag(
                "fx:routeTrajectoryGroup",
                tag(
                    "fx:current",
                    *current,
                    information(
                        flight_level("fx:cruisingLevel", "120"),
                        speed("180"),
                        text="DCT XZZAA/N0180F120 IFR X901 XZN DCT XZZAF",
                    ),
                ),
            ),
        ),
        uuid("ffice:referencedMessageIdentifier", 198),
        sent="2026-03-10T10:05:00Z",
    )


# ---------------------------------------------------------------- valid documents that are not read


def refusals() -> dict[str, str]:
    head = tag(
        "fx:arrival", aerodrome("fx:destinationAerodrome", "XZZB")
    ), tag(
        "fx:departure",
        aerodrome("fx:departureAerodrome", "XZZA"),
        tag("fx:estimatedOffBlockTime", "2026-03-10T09:00:00Z"),
    )
    told = information(flight_level("fx:cruisingLevel", "240"), speed("310"))
    trial = tag(
        "fx:routeTrajectoryGroup", tag("fx:negotiating", *drawn_elements(), told)
    )
    basic = tag(
        "msg:BasicMessage",
        tag("msg:flight", identification("EXRCS05", gufi(5))),
        **{"xmlns:msg": "http://www.fixm.aero/app/msg/1.1", "xmlns:fx": FLIGHT, "xmlns:fb": BASE},
    )
    bare = tag(
        "fx:Flight", identification("EXRCS05", gufi(5)), **{"xmlns:fx": FLIGHT, "xmlns:fb": BASE}
    )
    prolog = '<?xml version="1.0" encoding="UTF-8"?>\n<!-- SYNTHETIC: '
    return {
        "trial_request.xml": message(
            "a trial request: a route that changes no flight plan data.",
            "FficeTRQ", "TRIAL_REQUEST", 120,
            tag("ffice:flight", *head, identification("EXRCS01", gufi(1)),
                tag("fx:flightRulesCategory", "I"), trial),
            RELEVANT,
            sent="2026-03-10T08:20:00Z",
        ),
        "trial_response.xml": message(
            "a trial response.",
            "FficeTRP", "TRIAL_RESPONSE", 121,
            tag("ffice:flight", identification("EXRCS01", gufi(1)), trial),
            tag("ffice:planningStatus", tag("ffice:value", "CONCUR")),
            uuid("ffice:referencedMessageIdentifier", 120),
            sent="2026-03-10T08:21:00Z",
        ),
        "flight_data_request.xml": message(
            "a flight data request, which states no flight information.",
            "FficeFDRQ", "FLIGHT_DATA_REQUEST", 122,
            tag("ffice:flight", *head, identification("EXRCS01", gufi(1))),
            tag("ffice:informationRequest", tag("ffice:type", "FLIGHT_PLAN")),
            sent="2026-03-10T08:22:00Z",
        ),
        "basic_message.xml": f"{prolog}the Basic Message application, which is not read. -->\n{basic}\n",
        "core_flight.xml": f"{prolog}a flight of FIXM Core in no message. -->\n{bare}\n",
        "ffice_message_1_0.xml": changed(
            flight_cancellation(), "app/ffice/1.1", "app/ffice/1.0"
        ),
    }


# ------------------------------------------------------------- documents no reader should accept


def changed(text: str, old: str, new: str, times: int = 1) -> str:
    if text.count(old) != times:
        raise SystemExit(f"the edit {old!r} matches {text.count(old)} times")
    return text.replace(old, new)


def malformed() -> dict[str, str]:
    filed, departed = filed_flight_plan(), flight_departure()
    update, response = flight_plan_update(), flight_data_response_emergency()
    status = filing_status_agreed_route()
    return {
        "type_contradicts_template.xml": changed(
            departed, "<ffice:type>FLIGHT_DEPARTURE<", "<ffice:type>FLIGHT_ARRIVAL<"
        ),
        "no_timestamp.xml": filed_flight_plan(sent=""),
        "no_flight.xml": changed(
            submission_response_without_flight().replace("FficeSR_", "FficeFC_"),
            "SUBMISSION_RESPONSE", "FLIGHT_CANCELLATION",
        ),
        "no_identity.xml": changed(
            submission_response_without_flight(),
            "\n  " + uuid("ffice:uniqueMessageIdentifier", 107), "",
        ),
        "gufi_not_a_uuid.xml": changed(filed, identifier(1), "EXRCS01"),
        "gufi_and_legacy_gufi.xml": filed_flight_plan(gufi(1), uuid("fx:gufiLegacy", 1)),
        "time_without_zone.xml": changed(filed, "2026-03-10T09:00:00Z", "2026-03-10T09:00:00"),
        "date_that_does_not_exist.xml": changed(filed, "2026-03-10T09:00:00Z", "2026-02-30T09:00:00Z"),
        "latitude_out_of_range.xml": changed(filed, "57.32 22.15", "97.32 22.15"),
        "position_with_one_number.xml": changed(filed, "57.32 22.15", "57.32"),
        "another_reference_system.xml": changed(
            departed, CRS, "urn:ogc:def:crs:OGC:1.3:CRS84"
        ),
        "level_without_unit.xml": changed(
            filed, '<fb:flightLevel uom="FL">180<', "<fb:flightLevel>180<"
        ),
        "speed_not_a_number.xml": changed(filed, ">310<", ">N0310<"),
        "nil_with_content.xml": changed(
            update, '<fx:remarks xsi:nil="true"/>', '<fx:remarks xsi:nil="true">EXERCISE</fx:remarks>'
        ),
        "unknown_filing_status.xml": changed(status, ">ACCEPTABLE<", ">ACCEPTED<"),
        "unknown_emergency_phase.xml": changed(response, ">ALERFA<", ">MAYDAY<"),
        "two_off_block_times.xml": changed(
            departed,
            tag("fx:estimatedOffBlockTime", "2026-03-10T09:25:00Z"),
            tag("fx:estimatedOffBlockTime", "2026-03-10T09:25:00Z") * 2,
        ),
        "entity_declaration.xml": changed(
            departed, "<!-- SYNTHETIC", '<!DOCTYPE x [<!ENTITY e "x">]>\n<!-- SYNTHETIC'
        ),
        "truncated.xml": filed[: filed.index("<fx:specialHandling>")] + "\n",
    }


# --------------------------------------------------------------------------------------- the files


def build() -> dict[str, bytes]:
    from synapse_cdm.adapters.fixm import twin_of

    harness = {
        "filed_flight_plan.xml": filed_flight_plan(),
        "filed_flight_plan_by_names.xml": filed_flight_plan_by_names(),
        "preliminary_flight_plan.xml": preliminary_flight_plan(),
        "flight_plan_update.xml": flight_plan_update(),
        "filing_status_agreed_route.xml": filing_status_agreed_route(),
        "planning_status_negotiate.xml": planning_status_negotiate(),
        "submission_response_without_flight.xml": submission_response_without_flight(),
        "flight_departure.xml": flight_departure(),
        "flight_arrival.xml": flight_arrival(),
        "flight_cancellation.xml": flight_cancellation(),
        "flight_data_response_emergency.xml": flight_data_response_emergency(),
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

    pin = HERE / "fixm_pin.json"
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
