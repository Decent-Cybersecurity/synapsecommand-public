"""`iwxxm`, #41 in the ordinal table: IWXXM 2025-2 METAR, SPECI and TAF -> CDM, ingest only.

WHAT A PAYLOAD IS
-----------------
One XML document of the ICAO Meteorological Information Exchange Model, release 2025-2, as WMO
publishes it (http://schemas.wmo.int/iwxxm/2025-2/): an `iwxxm:METAR`, `iwxxm:SPECI` or
`iwxxm:TAF`, or a WMO Collect 1.2 `collect:MeteorologicalBulletin` holding those. It is handed over
as its octets or as the parsed twin `twin_of` builds. Every other report of IWXXM is refused by
name (`out-of-scope-report`), and so is every other release (`unsupported-version`).

WHAT ONE REPORT BECOMES
-----------------------
One `Entity` (FACILITY, the type `aixm511` gives an `aixm:AirportHeliport`) per aerodrome, and
`ENVIRONMENTAL_OBSERVATION` Events in document order, each naming that Entity:

- METAR and SPECI: one Event for the observation (`product_class` = `observation`, `observed_at` =
  the stated `observationTime`), then one per trend forecast group (`forecast`).
- TAF: one Event for the base forecast and one per change group, each `forecast`: `observed_at` and
  `time.reference_time` are the `issueTime`, and `validity.effective` is the group's own stated
  period. This is `point-observation/1`'s own rule for a model product, so a forecast is never
  read as something measured and its validity period is a typed field.

Two payload blocks are carried (decision D32 of `docs/adapter-expansion-implementation.md`: a
named, versioned payload contract, no schema change):

- `payload.observation` is `point-observation/1`: every stated number, with its unit verbatim, and
  every nilled one as an `Absence`. A group that states no number and nils none (a change group of
  weather codes only) has no such block, because the contract requires a reading and a code is not
  one.
- `payload.iwxxm` is `iwxxm-report/1` (`ReportBlock`), always present: the report's status and
  permissible usage, its times, the change indicator, the coded weather, cloud and sea state, the
  runways, the translation block and the list of nilled properties.

A REPORT THAT IS NOT OPERATIONAL NEVER READS AS ONE
---------------------------------------------------
`permissibleUsage`, its reason (TEST, EXERCISE) and its supplementary text are carried four times:
in `payload.iwxxm`, as `quality_flags` of `payload.observation`, on the aerodrome's Entity under
`attributes.reports`, and verbatim in the residual. A report that does not state `permissibleUsage`
is refused, and no default is ever supplied. `SourceRef.synthetic` stays the caller's statement: a
test report from a live feed is a real message about a test.

A report whose translation from the text form failed (`translationFailedTAC`) states no content.
Its Event has one reading, an `Absence` whose marker is the untranslated text, and the flag. A
report that carries BOTH that marker and content is refused (`partial-translation`): the schema
says "under no circumstances should partially translated content be distributed".

NIL, ABSENT AND ZERO
--------------------
- An element with a value is a `Measurement`, zero included.
- An element that is present and nilled (`xsi:nil`, a `nilReason`, or an empty property) is an
  `Absence` with the `nilReason` verbatim as its marker, and is listed in
  `payload.iwxxm.nil_properties`.
- An element that is not in the document has no reading and no entry anywhere.
- `cloudAndVisibilityOK="true"` (CAVOK) is the marker for the visibility and cloud it replaces, so
  both are Absences naming it, never a number nobody wrote.
- A nilled trend forecast (NOSIG is `noSignificantChange`) makes no Event; it is listed in
  `nil_properties` of the observation's Event.

UNITS
-----
Nothing in a reading is converted: `uom` is carried verbatim ("Cel", "[kn_i]", "[ft_i]"). A number
with no usable `uom` is an `Absence` of cause `unit_unknown`, the number staying in the residual.
The aerodrome's elevation goes to `Position.vertical` in the unit stated, reference MSL by AIXM's
own definition of `elevation`; `alt_m` stays null, because MSL is not height above the ellipsoid.

POSITION
--------
Only the `aixm:ARP` the document states, read by `aixm_codec.read_point` under decision D4's
axis-order rule. IWXXM spells the coordinate reference systems as `http://www.opengis.net/def/crs/`
URLs; the two that name D4's two systems are read as them, and any other leaves the position null
with the reason in `attributes.position_basis`. An aerodrome is never looked up.

REFUSALS
--------
`IwxxmRefused(code, text)`, a `ValueError`, or `secure_xml.XmlRefused` for the document as XML. The
text names the element and never a value of the payload.
"""

from __future__ import annotations

import dataclasses
import datetime as _dt
import math
import re
from typing import Any, Literal

from synapse_cdm import ids, secure_xml, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import aixm_codec as codec
from synapse_cdm.enums import (
    Affiliation,
    EntityType,
    EventType,
    PositionSource,
    Severity,
    VerticalReference,
    VerticalUnit,
)
from synapse_cdm.geo import Point, VerticalPosition
from synapse_cdm.lossless import Mapping
from synapse_cdm.manifest import (
    AdapterMetadata,
    Capabilities,
    ClaimStatus,
    Direction,
    Evidence,
    FormatRef,
    LicenseClass,
    LimitBasis,
    Limitation,
    LimitKind,
    Limits,
    Maturity,
    MaturityLevel,
    Residual as ResidualStance,
    UnknownFields,
    WireBinding,
)
from synapse_cdm.models import (
    CDMBase,
    Entity,
    Event,
    Period,
    Position,
    Residual,
    SourceId,
    TemporalValidity,
)
from synapse_cdm.observation_contracts import (
    Absence,
    Measurement,
    PointObservation,
    QualityFlag,
    Reading,
    TableLocator,
    TimeInputs,
    TimeSystem,
    decimal_float,
    observation_event,
    utf8_text,
)

SYSTEM = "IWXXM"
RELEASE = "2025-2"
FORMAT_NAME = "IWXXM (ICAO Meteorological Information Exchange Model)"
FORMAT_VERSION = "2025-2 (packages METAR/SPECI 3.2.0 and TAF 3.0.2; ICAO Annex 3 Amendment 82)"
CONTRACT = "iwxxm-report/1"

IWXXM_NAMESPACE = "http://icao.int/iwxxm/2025-2"
COLLECT_NAMESPACE = "http://def.wmo.int/collect/2014"
_IWXXM_FAMILY = re.compile(r"\{http://icao\.int/(?:iwxxm|saf)/[^}]*\}")

REPORTS = ("iwxxm:METAR", "iwxxm:SPECI", "iwxxm:TAF")
BULLETIN = "collect:MeteorologicalBulletin"
MEMBER = "collect:meteorologicalInformation"
OUT_OF_SCOPE = (
    "SIGMET",
    "VolcanicAshSIGMET",
    "TropicalCycloneSIGMET",
    "AIRMET",
    "VolcanicAshAdvisory",
    "TropicalCycloneAdvisory",
    "SpaceWeatherAdvisory",
    "WAFSSignificantWeatherForecast",
    "QuantitativeVolcanicAshConcentrationInformation",
    "VolcanoObservatoryNoticeForAviation",
)

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_DEPTH = 128
MAX_ELEMENTS = 500_000
MAX_OBJECTS = 20_000
XML_LIMITS = secure_xml.XmlLimits(
    max_bytes=MAX_INPUT_BYTES, max_depth=MAX_DEPTH, max_elements=MAX_ELEMENTS
)

READING_NAMESPACE = f"IWXXM 2025-2 element path below the forecast or observation ({IWXXM_NAMESPACE})"
UNIT_NAMESPACE = "the element's uom attribute, verbatim (IWXXM 2025-2)"
FLAG_NAMESPACE = f"IWXXM 2025-2 attribute or element, verbatim ({IWXXM_NAMESPACE})"
STATION_NAMESPACES = {
    "aixm:locationIndicatorICAO": "aixm:locationIndicatorICAO of iwxxm:aerodrome (the ICAO location "
    "indicator)",
    "aixm:designator": "aixm:designator of iwxxm:aerodrome (no locationIndicatorICAO is stated)",
}
CODES_REGISTER = "http://codes.wmo.int/"

#: The CRS URLs IWXXM writes -> the URNs `aixm_codec` reads (decision D4). The same two systems
#: under OGC's two spellings, so the axis order is the URN's.
CRS_URLS = {
    "http://www.opengis.net/def/crs/EPSG/0/4326": "urn:ogc:def:crs:EPSG::4326",
    "http://www.opengis.net/def/crs/OGC/1.3/CRS84": "urn:ogc:def:crs:OGC:1.3:CRS84",
}

USAGES = ("OPERATIONAL", "NON-OPERATIONAL")
USAGE_REASONS = ("TEST", "EXERCISE")
STATUSES = ("NORMAL", "AMENDMENT", "CORRECTION")
OPERATORS = ("ABOVE", "BELOW")
TREND_INDICATORS = ("BECOMING", "TEMPORARY_FLUCTUATIONS")
TIME_INDICATORS = ("AT", "UNTIL", "FROM", "FROM_UNTIL")
TAF_INDICATORS = (
    "BECOMING",
    "TEMPORARY_FLUCTUATIONS",
    "FROM",
    "PROBABILITY_30",
    "PROBABILITY_30_TEMPORARY_FLUCTUATIONS",
    "PROBABILITY_40",
    "PROBABILITY_40_TEMPORARY_FLUCTUATIONS",
)
TENDENCIES = ("UPWARD", "NO_CHANGE", "DOWNWARD", "MISSING_VALUE")

TIME_SYSTEM = TimeSystem(
    name="UTC",
    stated_by="source",
    basis="every gml:timePosition, beginPosition and endPosition states its own zone designator; "
    "one without a zone is refused",
)

T_AERODROME = (
    "the aerodrome is one Entity keyed on aixm:locationIndicatorICAO (aixm:designator where the "
    "indicator is not stated); its position is the document's own aixm:ARP or null, never looked up"
)
T_OBSERVATION = (
    "observed_at and validity.effective are the stated observationTime as an instant: the averaging "
    "periods of wind and visibility are not in the document and no interval is made from them"
)
T_FORECAST = (
    "a forecast: observed_at and time.reference_time are the report's issueTime, and "
    "validity.effective is the group's own phenomenonTime (null where the source states none)"
)
T_CAVOK = (
    'cloudAndVisibilityOK="true" replaces the visibility and cloud elements; both are carried as '
    "absences naming that marker, and no number is made from it"
)
M_NIL = "nilReason (or xsi:nil, or an empty property) on the element: the source nils it"
M_CAVOK = (
    "cloudAndVisibilityOK (CAVOK) is stated in place of visibility and cloud: visibility 10 km or "
    "more, no cloud of operational significance and no significant weather"
)
M_FAILED = (
    "translationFailedTAC: the text report could not be translated, so no content is stated; the "
    "marker is the untranslated text"
)
M_CANCEL = "isCancelReport: this TAF cancels an earlier one and states no forecast"
M_NO_UNIT = "the element states a number and no usable uom; the number stays in the residual"

_XS_DOUBLE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_ZONED = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}.*(?:Z|[+-]\d{2}:\d{2})")
_NO_UNIT = ("", "N/A")

_CAP = (
    "This is an IMPLEMENTATION CAP chosen on 2026-12-24 and is NOT the format's normative maximum."
)
_TESTS = "tests/test_cdm_iwxxm_adapter.py::"


class IwxxmRefused(ValueError):
    """A document this module will not translate. `code` names the rule; the text names the element
    and never quotes a value of the payload."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"{code}: {text}")
        self.code = code

    def __reduce__(self):
        # Picklable with its code: the conformance suite refuses payloads in a worker process.
        return (_rebuild_refusal, (self.code, str(self)))


def _rebuild_refusal(code: str, message: str) -> IwxxmRefused:
    refusal = IwxxmRefused(code, "")
    refusal.args = (message,)
    return refusal


# -- the parsed twin -----------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class _IwxxmVersion(codec.Version):
    """AIXM 5.1.1's prefixes, which IWXXM embeds, plus IWXXM's own and WMO Collect's."""

    @property
    def prefixes(self) -> dict[str, str]:
        return {**super().prefixes, IWXXM_NAMESPACE: "iwxxm", COLLECT_NAMESPACE: "collect"}


VERSION = _IwxxmVersion(
    codec.VERSION_511.name, codec.VERSION_511.aixm, codec.VERSION_511.message
)

#: Properties the 2025-2 schema lets repeat, so they are always a list in the twin (`runway` repeats
#: under a wind shear only).
REPEATED = frozenset(
    {
        "iwxxm:trendForecast",
        "iwxxm:changeForecast",
        "iwxxm:rvr",
        "iwxxm:presentWeather",
        "iwxxm:recentWeather",
        "iwxxm:weather",
        "iwxxm:layer",
        "iwxxm:temperature",
        "iwxxm:extension",
        MEMBER,
    }
)
REPEATED_UNDER = {"iwxxm:AerodromeWindShear": frozenset({"iwxxm:runway"})}


def _listed(node: Any, name: str | None) -> Any:
    """The twin with every repeatable property a list, however many times it occurs."""
    if isinstance(node, list):
        return [_listed(item, None) for item in node]
    if not isinstance(node, dict):
        return node
    own = REPEATED_UNDER.get(node.get("$", name) or "", frozenset())
    out = {}
    for key, value in node.items():
        value = _listed(value, None)
        if (key in REPEATED or key in own) and not isinstance(value, list):
            value = [value]
        out[key] = value
    return out


def twin_of(octets: bytes | str) -> dict:
    """The document as `{root element name: content}`, in `aixm_codec`'s twin form: attributes under
    `@`, an object's element name under `$`, everything else a property in document order."""
    root = secure_xml.parse(octets, XML_LIMITS).root
    name = codec.key_of(root.tag, VERSION)
    _known_root(name)
    return {name: _listed(codec.object_node(root, name, VERSION), name)}


def _known_root(name: str) -> None:
    if name in REPORTS or name == BULLETIN:
        return
    _refuse_report(name, "the root element")


def _refuse_report(name: str, where: str) -> None:
    local = name.split(":", 1)[1] if name.startswith("iwxxm:") else None
    if local in OUT_OF_SCOPE:
        raise IwxxmRefused(
            "out-of-scope-report",
            f"{where} is iwxxm:{local}; this adapter reads METAR, SPECI and TAF",
        )
    if _IWXXM_FAMILY.match(name):
        raise IwxxmRefused(
            "unsupported-version",
            f"{where} is in the namespace of another IWXXM release; this adapter reads {RELEASE} "
            f"({IWXXM_NAMESPACE})",
        )
    raise IwxxmRefused(
        "not-a-report",
        f"{where} is not iwxxm:METAR, iwxxm:SPECI, iwxxm:TAF or {BULLETIN}",
    )


def _check_twin(document: dict) -> None:
    """A twin handed over as a dict holds what `twin_of` could have built: string keys and text,
    dicts and lists, and Unicode that UTF-8 carries."""
    pending: list[Any] = [document]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                if type(key) is not str or not utf8_text(key):
                    raise IwxxmRefused("bad-twin", "a key of the parsed twin is not text")
                if key[:1] in ("@", "#", "$") and type(value) is not str:
                    raise IwxxmRefused("bad-twin", "an attribute or a text of the twin is not text")
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
        elif type(node) is not str or not utf8_text(node):
            raise IwxxmRefused("bad-twin", "a leaf of the parsed twin is not text")


def _root_of(twin: dict) -> tuple[str, dict]:
    """The twin's one element, and whatever a caller put beside it.

    Every element `twin_of` names carries its namespace, so a key with a colon is an element: a
    document has one, and a second would be a report nobody read. A key without a colon is not XML
    and no document gives it; it is kept in the residual and never read."""
    elements = [key for key in twin if ":" in key] if len(twin) > 1 else list(twin)
    if len(elements) != 1:
        raise IwxxmRefused("bad-twin", "a parsed twin holds one root element")
    return elements[0], {key: value for key, value in twin.items() if key != elements[0]}


# -- the typed report block ----------------------------------------------------------------------


class Code(codec.Contract):
    """One coded property: the register URL verbatim, or the reason there is none. `code` is the last
    path segment of a codes.wmo.int URL (`TSRA`), a spelling of the same reference."""

    href: str | None = None
    code: str | None = None
    title: str | None = None
    nil_reason: str | None = None


class Interval(codec.Contract):
    """A stated time: an instant (`begin` == `end`) or a period."""

    form: Literal["instant", "period"]
    begin: str
    end: str


class CloudLayer(codec.Contract):
    amount: Code | None = None
    cloud_type: Code | None = None
    base_reading: str | None = None


class RunwayRange(codec.Contract):
    runway: str | None = None
    past_tendency: str | None = None
    mean_reading: str | None = None


class WindShear(codec.Contract):
    all_runways: bool | None = None
    runways: list[str | None] = []


class TemperatureTimes(codec.Contract):
    maximum_reading: str
    maximum_time: str
    minimum_reading: str
    minimum_time: str


class Translation(codec.Contract):
    """The text-to-XML translation the report states about itself, verbatim."""

    failed_tac: str | None = None
    bulletin_id: str | None = None
    bulletin_reception_time: str | None = None
    centre_designator: str | None = None
    centre_name: str | None = None
    time: str | None = None


class NilProperty(codec.Contract):
    path: str
    nil_reason: str | None = None


class ReportBlock(codec.Contract):
    """`iwxxm-report/1`: what one group of one report states beside its numbers."""

    contract: Literal["iwxxm-report/1"] = CONTRACT
    release: Literal["2025-2"] = RELEASE
    report: Literal["METAR", "SPECI", "TAF"]
    group: Literal["observation", "trendForecast", "baseForecast", "changeForecast"]
    group_index: int | None = None
    report_gml_id: str
    bulletin_identifier: str | None = None
    report_status: Literal["NORMAL", "AMENDMENT", "CORRECTION"]
    permissible_usage: Literal["OPERATIONAL", "NON-OPERATIONAL"]
    permissible_usage_reason: Literal["TEST", "EXERCISE"] | None = None
    permissible_usage_supplementary: str | None = None
    automated_station: bool | None = None
    is_cancel_report: bool | None = None
    translation: Translation | None = None
    issue_time: str
    observation_time: str | None = None
    valid_period: Interval | None = None
    cancelled_report_valid_period: Interval | None = None
    phenomenon_time: Interval | None = None
    change_indicator: str | None = None
    time_indicator: str | None = None
    cloud_and_visibility_ok: bool | None = None
    variable_wind_direction: bool | None = None
    weather: list[Code] = []
    recent_weather: list[Code] = []
    cloud_layers: list[CloudLayer] = []
    runway_visual_ranges: list[RunwayRange] = []
    wind_shear: WindShear | None = None
    sea_state: Code | None = None
    temperatures: list[TemperatureTimes] = []
    nil_properties: list[NilProperty] = []
    has_extension: bool = False


# -- reading properties --------------------------------------------------------------------------


def _is_nil(node: Any) -> bool:
    """A property that is present and states nothing: `xsi:nil`, a `nilReason` with no text, or an
    empty property. A property that only points somewhere (`xlink:href`) is not nil."""
    if node == "":
        return True
    if not isinstance(node, dict) or "$" in node:
        return False
    if node.get("@xsi:nil") in ("true", "1"):
        return True
    return "#text" not in node and "@xlink:href" not in node


def _nil_reason(node: Any) -> str | None:
    reason = node.get("@nilReason") if isinstance(node, dict) else None
    return reason if reason and reason.strip() else None


def _one_of(value: str | None, allowed: tuple[str, ...], where: str) -> str | None:
    if value is not None and value not in allowed:
        raise IwxxmRefused("bad-enumeration", f"{where} is not a value the 2025-2 schema lists")
    return value


def _boolean(value: str | None, where: str) -> bool | None:
    if value is None:
        return None
    if value in ("true", "1"):
        return True
    if value in ("false", "0"):
        return False
    raise IwxxmRefused("bad-boolean", f"{where} is not an xs:boolean")


def _text(node: Any, where: str) -> str | None:
    """The text of a simple property; `None` when it is absent or nil."""
    if node is None or _is_nil(node):
        return None
    try:
        value = codec.scalar(node)
    except ValueError:
        raise IwxxmRefused("bad-structure", f"{where} is not one simple property") from None
    return value.text if value.present else None


class _Document:
    """The `gml:id` index of one document, so `xlink:href="#..."` resolves inside it and nowhere
    else."""

    def __init__(self, twin: dict) -> None:
        self.by_id: dict[str, dict] = {}
        pending: list[Any] = list(twin.values())
        while pending:
            node = pending.pop()
            if isinstance(node, dict):
                identifier = node.get("@gml:id")
                if isinstance(identifier, str) and "$" in node:
                    if identifier in self.by_id:
                        raise IwxxmRefused("repeated-id", "a gml:id occurs twice in the document")
                    self.by_id[identifier] = node
                pending.extend(node.values())
            elif isinstance(node, list):
                pending.extend(node)

    def object(self, node: Any, where: str, *names: str) -> dict | None:
        """The object a property holds, by value or by a local reference. `None` = absent or nil."""
        if node is None or _is_nil(node):
            return None
        if isinstance(node, list):
            raise IwxxmRefused("bad-structure", f"{where} occurs more than once")
        if isinstance(node, dict) and "$" not in node and "@xlink:href" in node:
            href = node["@xlink:href"]
            target = self.by_id.get(href[1:]) if href.startswith("#") else None
            if target is None:
                raise IwxxmRefused(
                    "unresolved-reference",
                    f"{where} is an xlink:href that names nothing in this document, and no "
                    "reference is ever fetched",
                )
            node = target
        if not isinstance(node, dict) or node.get("$") not in names:
            raise IwxxmRefused("bad-structure", f"{where} holds none of {', '.join(names)}")
        return node

    def instant(self, node: Any, where: str) -> _dt.datetime | None:
        found = self.object(node, where, "gml:TimeInstant")
        return None if found is None else self._position(found.get("gml:timePosition"), where)

    @staticmethod
    def _position(node: Any, where: str) -> _dt.datetime:
        text = _text(node, where)
        if text is None or _ZONED.fullmatch(text) is None:
            raise IwxxmRefused(
                "bad-time", f"{where} is not a date-time that states its zone; none is assumed"
            )
        frame = node.get("@frame") if isinstance(node, dict) else None
        if frame is not None and frame != "#ISO-8601":
            raise IwxxmRefused("bad-time", f"{where} is stated in another temporal frame")
        if isinstance(node, dict) and "@indeterminatePosition" in node:
            raise IwxxmRefused("bad-time", f"{where} is an indeterminate position")
        try:
            instant = codec.instant_of(codec.read_time_position(text))
        except OverflowError:  # a zone that carries the instant past the years a datetime holds
            instant = None
        if instant is None:
            raise IwxxmRefused("bad-time", f"{where} names a date or time that does not exist")
        return instant

    def interval(
        self, node: Any, where: str, *names: str
    ) -> tuple[Literal["instant", "period"], _dt.datetime, _dt.datetime] | None:
        found = self.object(node, where, *names)
        if found is None:
            return None
        if found["$"] == "gml:TimeInstant":
            at = self._position(found.get("gml:timePosition"), where)
            return "instant", at, at
        bounds = []
        for edge in ("begin", "end"):
            if f"gml:{edge}" in found:
                at = self.instant(found[f"gml:{edge}"], f"{where}/gml:{edge}")
                if at is None:
                    raise IwxxmRefused("bad-time", f"{where}/gml:{edge} states no instant")
                bounds.append(at)
            else:
                bounds.append(self._position(found.get(f"gml:{edge}Position"), where))
        if bounds[1] < bounds[0]:
            raise IwxxmRefused("bad-time", f"{where} ends before it begins")
        return "period", bounds[0], bounds[1]


def _interval_block(interval: tuple | None) -> Interval | None:
    if interval is None:
        return None
    return Interval(form=interval[0], begin=times.render(interval[1]), end=times.render(interval[2]))


def _code(node: Any, where: str) -> Code:
    if isinstance(node, dict) and "$" not in node and node.get("@xlink:href"):
        href = node["@xlink:href"]
        code = href.rstrip("/").rsplit("/", 1)[1] if href.startswith(CODES_REGISTER) else None
        return Code(
            href=href, code=code or None, title=node.get("@xlink:title") or None,
            nil_reason=_nil_reason(node),
        )
    if _is_nil(node):
        return Code(nil_reason=_nil_reason(node))
    raise IwxxmRefused("bad-structure", f"{where} is neither a code reference nor nil")


class _Group:
    """One observation or forecast being read: its readings, its flags and its nilled properties."""

    def __init__(self, document: _Document) -> None:
        self.document = document
        self.readings: list[Reading] = []
        self.flags: list[tuple[str, str, str]] = []
        self.nils: list[NilProperty] = []
        self.block: dict[str, Any] = {}

    # The three ways a property states no number, and the one way it does.

    def absence(self, path: str, sentinel: str, mechanism: str) -> None:
        self.readings.append(
            Reading(
                name=path,
                namespace=READING_NAMESPACE,
                absence=Absence(cause="sentinel", sentinel=sentinel, mechanism=mechanism),
            )
        )

    def nil(self, path: str, node: Any, *, reading: bool = True) -> None:
        reason = _nil_reason(node)
        self.nils.append(NilProperty(path=path, nil_reason=reason))
        if reading:
            self.absence(path, reason or "nil, with no nilReason stated", M_NIL)

    def quantity(self, path: str, node: Any) -> str | None:
        """One number with its unit -> a reading named `path`. Returns the name, or `None` when the
        element is not in the document."""
        if node is None:
            return None
        if _is_nil(node):
            if isinstance(node, dict) and "#text" in node:
                raise IwxxmRefused("value-and-nil", f"{path} is nilled and states a value")
            self.nil(path, node)
            return path
        text = _text(node, path)
        if text is None or _XS_DOUBLE.fullmatch(text) is None or decimal_float(text) is None:
            raise IwxxmRefused("bad-value", f"{path} is not a finite decimal number")
        if _nil_reason(node) is not None:
            raise IwxxmRefused("value-and-nil", f"{path} states a value and a nilReason")
        unit = (node.get("@uom") or "").strip() if isinstance(node, dict) else ""
        if unit in _NO_UNIT:
            self.readings.append(
                Reading(
                    name=path,
                    namespace=READING_NAMESPACE,
                    absence=Absence(cause="unit_unknown", mechanism=M_NO_UNIT),
                )
            )
            return path
        self.readings.append(
            Reading(
                name=path,
                namespace=READING_NAMESPACE,
                measurement=Measurement(
                    value=decimal_float(text), unit=unit, unit_namespace=UNIT_NAMESPACE
                ),
            )
        )
        return path

    def operator(self, path: str, node: Any, qualifies: str | None) -> None:
        """ABOVE or BELOW on the reading `qualifies` names: the number is a bound, not the value."""
        if node is None:
            return
        if _is_nil(node):
            self.nil(path, node, reading=False)
            return
        value = _one_of(_text(node, path), OPERATORS, path)
        if qualifies is None or value is None:
            raise IwxxmRefused("bad-structure", f"{path} qualifies no number")
        position = next(i for i, reading in enumerate(self.readings) if reading.name == qualifies)
        self.flags.append((path, value, f"readings[{position}]"))

    def flag(self, name: str, value: str) -> None:
        self.flags.append((name, value, "record"))

    # The groups the reports share.

    def wind(self, node: Any) -> None:
        if node is None:
            return
        wind = self.document.object(
            node, "surfaceWind", "iwxxm:AerodromeSurfaceWind", "iwxxm:AerodromeSurfaceWindForecast",
            "iwxxm:AerodromeSurfaceWindTrendForecast",
        )
        if wind is None:
            self.nil("surfaceWind", node)
            return
        self.extension(wind)
        variable = _boolean(wind.get("@variableWindDirection"), "variableWindDirection")
        self.block["variable_wind_direction"] = variable
        if variable is not None:
            self.flag("surfaceWind/variableWindDirection", wind["@variableWindDirection"])
        for name in (
            "meanWindDirection", "meanWindSpeed", "windGustSpeed", "extremeClockwiseWindDirection",
            "extremeCounterClockwiseWindDirection",
        ):
            speed = self.quantity(f"surfaceWind/{name}", wind.get(f"iwxxm:{name}"))
            if name in ("meanWindSpeed", "windGustSpeed"):
                self.operator(
                    f"surfaceWind/{name}Operator", wind.get(f"iwxxm:{name}Operator"), speed
                )

    def codes(self, name: str, node: dict) -> list[Code]:
        found = []
        for index, item in enumerate(codec.as_list(node, f"iwxxm:{name}")):
            path = f"{name}[{index}]"
            code = _code(item, path)
            if code.href is None:
                self.nil(path, item, reading=False)
            found.append(code)
        return found

    def cloud(self, node: Any) -> None:
        if node is None:
            return
        cloud = self.document.object(
            node, "cloud", "iwxxm:AerodromeCloud", "iwxxm:AerodromeCloudForecast"
        )
        if cloud is None:
            self.nil("cloud", node)
            return
        self.extension(cloud)
        self.quantity("cloud/verticalVisibility", cloud.get("iwxxm:verticalVisibility"))
        layers = []
        for index, item in enumerate(codec.as_list(cloud, "iwxxm:layer")):
            path = f"cloud/layer[{index}]"
            layer = self.document.object(item, path, "iwxxm:CloudLayer")
            if layer is None:
                self.nil(path, item)
                continue
            self.extension(layer)
            coded = {}
            for key, name in (("amount", "amount"), ("cloud_type", "cloudType")):
                value = layer.get(f"iwxxm:{name}")
                if value is None:
                    continue
                coded[key] = _code(value, f"{path}/{name}")
                if coded[key].href is None:
                    self.nil(f"{path}/{name}", value, reading=False)
            base = self.quantity(f"{path}/base", layer.get("iwxxm:base"))
            layers.append(CloudLayer(**coded, base_reading=base))
        self.block["cloud_layers"] = layers

    def cavok(self, node: dict, visibility: str) -> None:
        stated = node.get("@cloudAndVisibilityOK")
        value = _boolean(stated, "cloudAndVisibilityOK")
        self.block["cloud_and_visibility_ok"] = value
        if value is None:
            return
        self.flag("cloudAndVisibilityOK", stated)
        if not value:
            return
        for name in (visibility, "cloud"):
            if f"iwxxm:{name}" in node:
                raise IwxxmRefused(
                    "cavok-contradicted",
                    f"cloudAndVisibilityOK is true and {name} is stated beside it",
                )
            self.absence(name, f'cloudAndVisibilityOK="{stated}"', M_CAVOK)

    def extension(self, node: dict) -> None:
        if "iwxxm:extension" in node:
            self.block["has_extension"] = True


# -- one report ----------------------------------------------------------------------------------


@dataclasses.dataclass
class _Report:
    """What every group of one report shares."""

    index: int
    node: dict
    kind: str
    gml_id: str
    issued: _dt.datetime
    observed: _dt.datetime | None
    aerodrome: dict
    shared: dict[str, Any]
    flags: list[tuple[str, str, str]]
    usage: dict[str, Any]
    groups: list[tuple] = dataclasses.field(default_factory=list)


class IwxxmAdapter(Adapter):
    """One IWXXM document in; per report its Events, then one Entity per aerodrome out."""

    name = "iwxxm"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `PUBLIC_GOVERNMENT`: WMO, an intergovernmental body, publishes the schema at no charge from
    #: its official schema repository. The schema files state no licence and WMO's site terms reserve
    #: reproduction, so none is redistributed (`fixtures/iwxxm/spec/iwxxm_terms.json`).
    metadata = AdapterMetadata(
        id="iwxxm",
        name="IWXXM METAR, SPECI and TAF translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter iwxxm` reports translate, schema, provenance, lossless "
            "(basis: ledger, MAPPINGS declared, no LOST leaf) and golden PASS on every fixture, and "
            "every fixture validates against the pinned IWXXM 2025-2 schema closure where the "
            "environment holds it (BLOCKED, never passed, where it does not). Every fixture is "
            "synthetic. L4 is NOT declared: the adapter is ingest-only, so the roundtrip check is "
            "inapplicable rather than passed, and a rung passed vacuously is not a rung declared.",
            external_exercise=None,
        ),
        claim_status=ClaimStatus.VERIFIED,
        claim_external_system=None,
        profiles=[],
        capabilities=Capabilities(
            wire=True,
            directions_exercised=["ingest"],
            message_types=[
                "iwxxm:METAR and iwxxm:SPECI (package METAR/SPECI 3.2.0): one observation Event, one "
                "forecast Event per trend forecast group",
                "iwxxm:TAF (package TAF 3.0.2): one forecast Event for the base forecast, one per "
                "change group",
                "collect:MeteorologicalBulletin (WMO Collect 1.2) holding only the reports above",
            ],
            limits=Limits(
                max_input_bytes=MAX_INPUT_BYTES,
                max_depth=MAX_DEPTH,
                max_objects=MAX_OBJECTS,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_decompressed_bytes": "this adapter inflates nothing: a compressed bulletin "
                    "is unwrapped by the host under its own bounds before it is handed over",
                    "max_parse_seconds": "no wall-clock bound is enforced by this adapter; the "
                    "conformance suite's parser worker kills a decode that overruns its deadline, "
                    "and the byte, depth, element and object bounds make every walk in this module "
                    "linear in a bounded input",
                },
                declared_because={
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "IWXXM states no maximum document size. A published METAR example is "
                            "about 7 KB and a TAF with three change groups about 9 KB, so 16 MiB "
                            "(`MAX_INPUT_BYTES`, `adapters/iwxxm.py`) holds a bulletin of more than "
                            "a thousand reports. " + _CAP
                        ),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time, and `secure_xml.parse` "
                            "reads the same bound off the octets before it creates a parser"
                        ),
                        test="tests/test_cdm_input_bounds.py::"
                        "test_every_adapter_refuses_one_octet_over_its_declared_bound",
                    ),
                    "max_depth": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "IWXXM states no maximum nesting. A runway's designator inside a runway "
                            "visual range of a METAR in a bulletin sits 12 elements deep; 128 "
                            "(`MAX_DEPTH`) is more than ten times that. " + _CAP
                        ),
                        enforced_at=(
                            "`secure_xml.parse` counts the depth in expat's StartElementHandler and "
                            "refuses on the element that crosses the bound; a parsed twin (a dict) "
                            "is held to it by the base class's `enforce_depth_bound` before "
                            "`to_cdm` runs"
                        ),
                        test=_TESTS + "test_a_document_past_the_depth_bound_is_refused",
                    ),
                    "max_objects": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "One Event per group plus one Entity per aerodrome. A TAF should not "
                            "exceed five change groups and a METAR three trend groups, so 20 000 "
                            "(`MAX_OBJECTS`) holds a bulletin of about three thousand reports. A "
                            "second cap the manifest has no field for stands beside it: "
                            "`MAX_ELEMENTS` (500 000), refused by `secure_xml.parse`. " + _CAP
                        ),
                        enforced_at=(
                            "`IwxxmAdapter.to_cdm` counts the groups and the reports on the twin "
                            "and refuses `too-many-objects` before any object is built"
                        ),
                        test=_TESTS + "test_a_document_past_the_object_bound_is_refused",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "the first Event of every report holds the whole report verbatim in its structured "
                "residual (`residual.data.report`), and the bulletin's own properties and any key a "
                "parsed twin holds beside its root element with it, so "
                "an extension, an attribute or an element this module does not type is carried"
            ),
        ),
        limitations=[
            Limitation(
                id="reports-in-scope",
                summary="METAR, SPECI and TAF only: SIGMET (volcanic ash and tropical cyclone "
                "included), AIRMET, the volcanic ash, tropical cyclone and space weather "
                "advisories, WAFS significant weather, volcanic ash concentration and volcano "
                "observatory notices are refused by name, and a bulletin holding one is refused "
                "whole",
            ),
            Limitation(
                id="text-forms-not-read",
                summary="the alphanumeric (TAC) forms of METAR, SPECI and TAF are not read; they are "
                "a separate later adapter, and a text payload is refused as not being XML",
            ),
            Limitation(
                id="one-release",
                summary="release 2025-2 only: a document in the namespace of another IWXXM release "
                "is refused at the root. IWXXM 3.0, which some deployed systems cite, is recorded "
                "in `fixtures/iwxxm/spec/iwxxm_pin.json` as a candidate second profile and is not "
                "built",
            ),
            Limitation(
                id="coded-only-group",
                summary="a forecast group that states only codes (weather with no number and nothing "
                "nilled) has no `payload.observation`, because `point-observation/1` requires a "
                "reading and a code is not one; `payload.iwxxm` carries it whole",
            ),
            Limitation(
                id="change-group-semantics",
                summary="a change or trend group is its own Event with its own period and its "
                "indicator (BECOMING, TEMPORARY_FLUCTUATIONS, PROBABILITY_30 ...) as a typed value "
                "and a quality flag; the groups are never merged into a resolved forecast, and a "
                "probability is not turned into a confidence",
            ),
            Limitation(
                id="observation-is-an-instant",
                summary="the averaging periods of wind, visibility and runway visual range are not "
                "in the document, so an observation's validity is the stated observationTime as an "
                "instant",
            ),
            Limitation(
                id="position-as-stated",
                summary="the position is the document's own aerodrome reference point in EPSG 4326 or "
                "CRS84; an aerodrome stated without one, or in another coordinate reference system, "
                "has a null position with the reason, and no aerodrome is ever looked up",
            ),
            Limitation(
                id="codes-not-resolved",
                summary="weather, cloud, sea-state and nil-reason codes are carried as the "
                "codes.wmo.int URL the source wrote; the registers are not fetched and no code is "
                "expanded into words",
            ),
            Limitation(
                id="schematron-not-run",
                summary="the release's Schematron rules are not executed. The rules whose breach "
                "would make a report misread are refused in this module (content beside a failed "
                "translation or a cancellation, CAVOK beside visibility or cloud, a report with no "
                "content and no stated reason); the others are not checked",
            ),
            Limitation(
                id="synthetic-stays-the-callers",
                summary="`permissibleUsage` does not set `SourceRef.synthetic`: a test or exercise "
                "report from a live feed is marked by its permissible usage, in the payload, the "
                "quality flags and the Entity, and the layer it is filed in is the caller's",
            ),
            Limitation(
                id="synthetic-fixtures-only",
                summary="every fixture is synthetic, written from the pinned schema; WMO's published "
                "examples are used outside the repository to prove the schema closure and are not "
                "part of it",
            ),
            Limitation(
                id="evidence-availability",
                summary="the evidence record for this adapter is not in the distribution: the "
                "release pipeline generates it and attaches it to the GitHub Release of each "
                "version. `evidence.available` is true because every published distribution that "
                "carries this adapter has that Release, and it says nothing about what the wheel "
                "contains",
            ),
        ],
        limitations_empty_reason=None,
        residual=ResidualStance.STRUCTURED,
        payload_adapter=None,
        constituents=[],
        evidence=Evidence(available=True),
    )

    #: The ledger. The whole report is the residual of its first Event, so every leaf binds there;
    #: the attributes whose loss would change how the report may be used bind to the typed block too.
    MAPPINGS = {
        **{
            f"{prefix}.@{attribute}": (
                Mapping(to=f"event:residual.data.report.@{attribute}", kind="residual"),
                Mapping(to=f"event:payload.iwxxm.{field}"),
            )
            for prefix in (*REPORTS, f"{BULLETIN}.{MEMBER}[*]")
            for attribute, field in (
                ("permissibleUsage", "permissible_usage"),
                ("permissibleUsageReason", "permissible_usage_reason"),
                ("permissibleUsageSupplementary", "permissible_usage_supplementary"),
                ("reportStatus", "report_status"),
                ("translationFailedTAC", "translation.failed_tac"),
            )
        },
        **{name: Mapping(to="event:residual.data.report", kind="residual") for name in REPORTS},
        f"{BULLETIN}.{MEMBER}[*]": Mapping(to="event:residual.data.report", kind="residual"),
        BULLETIN: Mapping(to="event:residual.data.bulletin", kind="residual"),
    }

    def detect(self, raw: bytes | dict) -> bool | None:
        """The root element and its namespace only."""
        try:
            twin = raw if isinstance(raw, dict) else twin_of(self._octets(raw))
        except (ValueError, TypeError):
            return False
        elements = [key for key in twin if isinstance(key, str) and ":" in key]
        return len(elements) == 1 and elements[0] in (*REPORTS, BULLETIN)

    @staticmethod
    def _octets(raw: Any) -> bytes | str:
        if isinstance(raw, (bytes, bytearray, memoryview)):
            return bytes(raw)
        if isinstance(raw, str):
            return raw
        raise IwxxmRefused(
            "unsupported-input", "a document is handed over as its XML or as its parsed twin"
        )

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One document -> [the Events of each report in document order, then one Entity per
        aerodrome in the order aerodromes first appear]."""
        if isinstance(raw, dict):
            _check_twin(raw)
            twin = raw
        else:
            twin = twin_of(self._octets(raw))
        root, beside = _root_of(twin)
        _known_root(root)
        content = twin[root]
        if not isinstance(content, dict):
            raise IwxxmRefused("bad-structure", "the root element states nothing")
        members, bulletin = self._members(root, content)
        self._count(members)
        document = _Document({root: content})
        reports = [
            self._report(document, node, kind, index, bulletin)
            for index, (kind, node) in enumerate(members)
        ]
        carried = {
            **({"bulletin": bulletin} if bulletin else {}),
            **({"beside_root": beside} if beside else {}),
        }
        return self._objects(reports, carried)

    @staticmethod
    def _members(root: str, content: dict) -> tuple[list[tuple[str, dict]], dict | None]:
        if root != BULLETIN:
            return [(root, content)], None
        members = []
        for index, node in enumerate(codec.as_list(content, MEMBER)):
            name = codec.object_name(node)
            if name not in REPORTS:
                _refuse_report(name or "", f"member {index} of the bulletin")
            members.append((name, node))
        if not members:
            raise IwxxmRefused("no-report", "the bulletin holds no report")
        return members, {key: value for key, value in content.items() if key != MEMBER}

    @staticmethod
    def _count(members: list[tuple[str, dict]]) -> None:
        count = sum(
            2 + len(codec.as_list(node, "iwxxm:trendForecast"))
            + len(codec.as_list(node, "iwxxm:changeForecast"))
            for _, node in members
        )
        if count > MAX_OBJECTS:
            raise IwxxmRefused(
                "too-many-objects",
                f"the document would make up to {count} objects and the bound is {MAX_OBJECTS}",
            )

    # -- the report's own properties -------------------------------------------------------------

    def _report(
        self, document: _Document, node: dict, kind: str, index: int, bulletin: dict | None
    ) -> _Report:
        local = kind.split(":", 1)[1]
        gml_id = node.get("@gml:id")
        if not gml_id:
            raise IwxxmRefused("no-report-id", f"{local} states no gml:id")
        usage = _one_of(node.get("@permissibleUsage"), USAGES, "permissibleUsage")
        if usage is None:
            raise IwxxmRefused(
                "no-permissible-usage",
                f"{local} does not state permissibleUsage; whether it may be used operationally is "
                "never assumed",
            )
        status = _one_of(node.get("@reportStatus"), STATUSES, "reportStatus")
        if status is None:
            raise IwxxmRefused("no-report-status", f"{local} does not state reportStatus")
        reason = _one_of(node.get("@permissibleUsageReason"), USAGE_REASONS, "permissibleUsageReason")
        supplementary = node.get("@permissibleUsageSupplementary")
        if usage == "OPERATIONAL" and reason is not None:
            raise IwxxmRefused(
                "usage-contradicted",
                "permissibleUsage is OPERATIONAL and a test or exercise reason is stated beside it",
            )
        automated = _boolean(node.get("@automatedStation"), "automatedStation")
        cancel = _boolean(node.get("@isCancelReport"), "isCancelReport")
        translation = {
            field: node[f"@{attribute}"]
            for field, attribute in (
                ("failed_tac", "translationFailedTAC"),
                ("bulletin_id", "translatedBulletinID"),
                ("bulletin_reception_time", "translatedBulletinReceptionTime"),
                ("centre_designator", "translationCentreDesignator"),
                ("centre_name", "translationCentreName"),
                ("time", "translationTime"),
            )
            if f"@{attribute}" in node
        }
        issued = document.instant(node.get("iwxxm:issueTime"), "issueTime")
        if issued is None:
            raise IwxxmRefused("no-issue-time", f"{local} states no issueTime")
        observed = None
        if local != "TAF":
            observed = document.instant(node.get("iwxxm:observationTime"), "observationTime")
            if observed is None:
                raise IwxxmRefused("no-observation-time", f"{local} states no observationTime")
        valid = document.interval(node.get("iwxxm:validPeriod"), "validPeriod", "gml:TimePeriod")
        cancelled = document.interval(
            node.get("iwxxm:cancelledReportValidPeriod"), "cancelledReportValidPeriod",
            "gml:TimePeriod",
        )
        usage_block = {
            "permissible_usage": usage,
            "permissible_usage_reason": reason,
            "permissible_usage_supplementary": supplementary,
        }
        flags = [("permissibleUsage", usage, "record")]
        for name, value in (
            ("permissibleUsageReason", reason),
            ("permissibleUsageSupplementary", supplementary),
            ("reportStatus", status),
            ("automatedStation", node.get("@automatedStation")),
            ("isCancelReport", node.get("@isCancelReport")),
            ("translationFailedTAC", translation.get("failed_tac")),
        ):
            if value is not None and value.strip():
                flags.append((name, value, "record"))
        report = _Report(
            index=index,
            node=node,
            kind=local,
            gml_id=gml_id,
            issued=issued,
            observed=observed,
            aerodrome=self._aerodrome(document, node.get("iwxxm:aerodrome"), local),
            shared={
                "report": local,
                "report_gml_id": gml_id,
                "bulletin_identifier": _text(
                    (bulletin or {}).get("collect:bulletinIdentifier"), "bulletinIdentifier"
                ),
                "report_status": status,
                **usage_block,
                "automated_station": automated,
                "is_cancel_report": cancel,
                "translation": Translation(**translation) if translation else None,
                "issue_time": times.render(issued),
                "observation_time": None if observed is None else times.render(observed),
                "valid_period": _interval_block(valid),
                "cancelled_report_valid_period": _interval_block(cancelled),
            },
            flags=flags,
            usage=usage_block,
        )
        self._groups(document, report, valid)
        return report

    def _aerodrome(self, document: _Document, node: Any, local: str) -> dict:
        airport = document.object(node, "aerodrome", "aixm:AirportHeliport")
        if airport is None:
            raise IwxxmRefused("no-aerodrome", f"{local} states no aerodrome")
        facts = self._slice(airport, "aixm:AirportHeliportTimeSlice", "aerodrome")
        if facts is None:
            raise IwxxmRefused("bad-aerodrome", "the aerodrome does not hold exactly one time slice")
        texts = {
            name: _text(facts.get(f"aixm:{name}"), f"aerodrome/{name}")
            for name in ("locationIndicatorICAO", "designator", "designatorIATA", "name")
        }
        if texts["locationIndicatorICAO"] is not None:
            identity, namespace = texts["locationIndicatorICAO"], "aixm:locationIndicatorICAO"
            external = identity
        elif texts["designator"] is not None:
            identity, namespace = texts["designator"], "aixm:designator"
            external = f"designator:{identity}"
        else:
            raise IwxxmRefused(
                "no-aerodrome-identity",
                "the aerodrome states neither locationIndicatorICAO nor designator",
            )
        position, attributes = self._position(facts.get("aixm:ARP"))
        return {
            "identity": identity,
            "external": external,
            "namespace": namespace,
            "position": position,
            "attributes": {
                "site_class": "aerodrome",
                **{
                    key: texts[name]
                    for key, name in (
                        ("location_indicator_icao", "locationIndicatorICAO"),
                        ("designator", "designator"),
                        ("designator_iata", "designatorIATA"),
                        ("name", "name"),
                    )
                    if texts[name] is not None
                },
                **attributes,
            },
        }

    @staticmethod
    def _slice(feature: dict, name: str, where: str) -> dict | None:
        """The one time slice of an embedded AIXM feature, or `None`."""
        slices = [s for s in codec.as_list(feature, "aixm:timeSlice") if codec.object_name(s) == name]
        return slices[0] if len(slices) == 1 else None

    @staticmethod
    def _position(node: Any) -> tuple[Position | None, dict[str, str]]:
        if node is None:
            return None, {"position_basis": "no position: the aerodrome states no aixm:ARP"}
        if _is_nil(node):
            return None, {"position_basis": "no position: aixm:ARP is nil"}
        if not isinstance(node, dict):
            raise IwxxmRefused("bad-position", "aixm:ARP is not one point")
        stated = node.get("@srsName")
        try:
            point = codec.read_point({**node, "@srsName": CRS_URLS[stated]} if stated in CRS_URLS
                                     else node)
        except codec.GeometryUnsupported as problem:
            if problem.kind == "coordinates":
                raise IwxxmRefused(
                    "bad-position", "aixm:ARP states coordinates that are not a WGS84 position"
                ) from None
            return None, {
                "position_basis": f"no position: aixm:ARP is outside the pinned point form "
                f"({problem.kind}); it is carried verbatim in the report's residual"
            }
        except ValueError:
            raise IwxxmRefused("bad-position", "aixm:ARP is not one point") from None
        attributes = {
            "position_basis": "the aerodrome reference point (aixm:ARP) the report states, "
            f"{point.crs.axis_order[0]} first by its srsName"
        }
        try:
            elevation = codec.read_elevation(node, "SNAPSHOT")
        except ValueError:
            raise IwxxmRefused("bad-position", "aixm:elevation is not one simple property") from None
        if elevation.cdm is not None and not math.isfinite(elevation.cdm.value):
            raise IwxxmRefused("bad-position", "aixm:elevation is not a finite number")
        vertical = None
        if elevation.cdm is not None:
            vertical = VerticalPosition(
                value=elevation.cdm.value,
                unit=VerticalUnit(elevation.cdm.unit),
                reference=VerticalReference(elevation.cdm.reference),
            )
            attributes["vertical_basis"] = (
                "aixm:elevation in its stated uom; mean sea level by AIXM's definition of elevation"
            )
        elif elevation.elevation.state != "absent":
            attributes["vertical_basis"] = (
                "no height: aixm:elevation is nil, or its uom has no canonical unit; it is carried "
                "verbatim in the report's residual"
            )
        return (
            Position(
                lat=point.latitude,
                lon=point.longitude,
                position_source=PositionSource.MANUAL,
                vertical=vertical,
            ),
            attributes,
        )

    # -- the groups ------------------------------------------------------------------------------

    def _groups(self, document: _Document, report: _Report, valid: tuple | None) -> None:
        """Every group of the report, the main one first. `report.groups` gets (group name, index,
        the group read, its period or None, its node)."""
        node, taf = report.node, report.kind == "TAF"
        main = "baseForecast" if taf else "observation"
        others = "changeForecast" if taf else "trendForecast"
        content = node.get(f"iwxxm:{main}")
        members = codec.as_list(node, f"iwxxm:{others}")
        failed = report.shared["translation"] is not None and (
            report.shared["translation"].failed_tac is not None
        )
        cancels = report.shared["is_cancel_report"] is True
        if failed and (content is not None or members):
            raise IwxxmRefused(
                "partial-translation",
                "the report states translationFailedTAC and content beside it; partially translated "
                "content is not read",
            )
        if cancels and (content is not None or members):
            raise IwxxmRefused(
                "cancellation-with-forecast", "a cancelling TAF states a forecast beside it"
            )

        group = _Group(document)
        group.extension(node)
        period: tuple | None = None
        found = document.object(
            content, main,
            "iwxxm:MeteorologicalAerodromeForecast" if taf
            else "iwxxm:MeteorologicalAerodromeObservation",
        )
        if found is not None:
            period = self._forecast(group, found, TAF_INDICATORS) if taf else None
            if not taf:
                self._observation(group, found)
        elif content is not None:
            group.nil(main, content)
        elif failed:
            text = report.shared["translation"].failed_tac
            group.absence(main, text if text.strip() else "translationFailedTAC, empty", M_FAILED)
        elif cancels:
            group.absence(main, f'isCancelReport="{node["@isCancelReport"]}"', M_CANCEL)
        elif report.usage["permissible_usage"] == "OPERATIONAL" or members:
            raise IwxxmRefused(
                "no-content",
                f"{report.kind} states no {main} and no reason for it: not nil, not cancelled, no "
                "failed translation, and not a non-operational report",
            )
        elif taf:
            period = valid
        report.groups.append((main, None, group, period, content))

        for index, member in enumerate(members):
            path = f"{others}[{index}]"
            found = document.object(
                member, path,
                "iwxxm:MeteorologicalAerodromeForecast" if taf
                else "iwxxm:MeteorologicalAerodromeTrendForecast",
            )
            if found is None:
                # NOSIG, or a group the source nils: a statement about the report, not a forecast.
                group.nil(path, member, reading=False)
                continue
            other = _Group(document)
            period = self._forecast(other, found, TAF_INDICATORS if taf else TREND_INDICATORS)
            if other.block["change_indicator"] is None:
                raise IwxxmRefused(
                    "no-change-indicator",
                    f"{path} states no changeIndicator, and would read as the prevailing condition",
                )
            report.groups.append((others, index, other, period, member))

    def _observation(self, group: _Group, node: dict) -> None:
        document = group.document
        group.extension(node)
        for name in ("airTemperature", "dewpointTemperature", "qnh"):
            group.quantity(name, node.get(f"iwxxm:{name}"))
        group.wind(node.get("iwxxm:surfaceWind"))
        group.cavok(node, "visibility")
        stated = node.get("iwxxm:visibility")
        if stated is not None:
            visibility = document.object(
                stated, "visibility", "iwxxm:AerodromeHorizontalVisibility"
            )
            if visibility is None:
                group.nil("visibility", stated)
            else:
                group.extension(visibility)
                for name in ("prevailingVisibility", "minimumVisibility", "minimumVisibilityDirection"):
                    distance = group.quantity(f"visibility/{name}", visibility.get(f"iwxxm:{name}"))
                    if name == "prevailingVisibility":
                        group.operator(
                            f"visibility/{name}Operator", visibility.get(f"iwxxm:{name}Operator"),
                            distance,
                        )
        self._runway_ranges(group, node)
        group.block["weather"] = group.codes("presentWeather", node)
        group.cloud(node.get("iwxxm:cloud"))
        group.block["recent_weather"] = group.codes("recentWeather", node)
        self._wind_shear(group, node.get("iwxxm:windShear"))
        self._sea(group, node.get("iwxxm:seaCondition"))

    def _runway(self, group: _Group, node: Any, path: str) -> str | None:
        """The designator of an embedded runway direction, or `None` when it is nil."""
        runway = group.document.object(node, path, "aixm:RunwayDirection")
        if runway is None:
            if node is not None:
                group.nil(path, node, reading=False)
            return None
        facts = self._slice(runway, "aixm:RunwayDirectionTimeSlice", path)
        designator = None if facts is None else _text(facts.get("aixm:designator"), path)
        if designator is None:
            raise IwxxmRefused("bad-runway", f"{path} holds a runway that states no designator")
        return designator

    def _runway_ranges(self, group: _Group, node: dict) -> None:
        ranges = []
        for index, item in enumerate(codec.as_list(node, "iwxxm:rvr")):
            path = f"rvr[{index}]"
            rvr = group.document.object(item, path, "iwxxm:AerodromeRunwayVisualRange")
            if rvr is None:
                group.nil(path, item)
                continue
            group.extension(rvr)
            runway = self._runway(group, rvr.get("iwxxm:runway"), f"{path}/runway")
            mean = group.quantity(f"{path}/meanRVR", rvr.get("iwxxm:meanRVR"))
            group.operator(f"{path}/meanRVROperator", rvr.get("iwxxm:meanRVROperator"), mean)
            ranges.append(
                RunwayRange(
                    runway=runway,
                    past_tendency=_one_of(rvr.get("@pastTendency"), TENDENCIES, "pastTendency"),
                    mean_reading=mean,
                )
            )
        group.block["runway_visual_ranges"] = ranges

    def _wind_shear(self, group: _Group, node: Any) -> None:
        if node is None:
            return
        shear = group.document.object(node, "windShear", "iwxxm:AerodromeWindShear")
        if shear is None:
            group.nil("windShear", node, reading=False)
            return
        group.extension(shear)
        group.block["wind_shear"] = WindShear(
            all_runways=_boolean(shear.get("@allRunways"), "allRunways"),
            runways=[
                self._runway(group, item, f"windShear/runway[{index}]")
                for index, item in enumerate(codec.as_list(shear, "iwxxm:runway"))
            ],
        )

    def _sea(self, group: _Group, node: Any) -> None:
        if node is None:
            return
        sea = group.document.object(node, "seaCondition", "iwxxm:AerodromeSeaCondition")
        if sea is None:
            group.nil("seaCondition", node)
            return
        group.extension(sea)
        for name in ("seaSurfaceTemperature", "significantWaveHeight"):
            group.quantity(f"seaCondition/{name}", sea.get(f"iwxxm:{name}"))
        state = sea.get("iwxxm:seaState")
        if state is not None:
            group.block["sea_state"] = _code(state, "seaCondition/seaState")
            if group.block["sea_state"].href is None:
                group.nil("seaCondition/seaState", state, reading=False)

    def _forecast(self, group: _Group, node: dict, indicators: tuple[str, ...]) -> tuple | None:
        """One forecast group of a TAF or a trend; returns its stated period."""
        document = group.document
        group.extension(node)
        stated = node.get("iwxxm:phenomenonTime")
        if stated is None:
            raise IwxxmRefused("no-phenomenon-time", "a forecast group states no phenomenonTime")
        period = document.interval(stated, "phenomenonTime", "gml:TimePeriod", "gml:TimeInstant")
        if period is None:
            group.nil("phenomenonTime", stated, reading=False)
        group.block["phenomenon_time"] = _interval_block(period)
        indicator = _one_of(node.get("@changeIndicator"), indicators, "changeIndicator")
        group.block["change_indicator"] = indicator
        if indicator is not None:
            group.flag("changeIndicator", indicator)
        group.block["time_indicator"] = _one_of(
            _text(node.get("iwxxm:timeIndicator"), "timeIndicator"), TIME_INDICATORS, "timeIndicator"
        )
        group.cavok(node, "prevailingVisibility")
        distance = group.quantity("prevailingVisibility", node.get("iwxxm:prevailingVisibility"))
        group.operator(
            "prevailingVisibilityOperator", node.get("iwxxm:prevailingVisibilityOperator"), distance
        )
        group.wind(node.get("iwxxm:surfaceWind"))
        group.block["weather"] = group.codes("weather", node)
        group.cloud(node.get("iwxxm:cloud"))
        temperatures = []
        for index, item in enumerate(codec.as_list(node, "iwxxm:temperature")):
            path = f"temperature[{index}]"
            pair = document.object(item, path, "iwxxm:AerodromeAirTemperatureForecast")
            if pair is None:
                group.nil(path, item)
                continue
            group.extension(pair)
            values = {}
            for edge in ("maximum", "minimum"):
                name = f"{edge}AirTemperature"
                reading = group.quantity(f"{path}/{name}", pair.get(f"iwxxm:{name}"))
                at = document.instant(pair.get(f"iwxxm:{name}Time"), f"{path}/{name}Time")
                if reading is None or at is None:
                    raise IwxxmRefused("bad-structure", f"{path} does not state {name} and its time")
                values[f"{edge}_reading"], values[f"{edge}_time"] = reading, times.render(at)
            temperatures.append(TemperatureTimes(**values))
        group.block["temperatures"] = temperatures
        return period

    # -- the canonical objects -------------------------------------------------------------------

    def _objects(self, reports: list[_Report], carried: dict) -> list[CDMBase]:
        received = self.now()
        stamp = self.source_ref()
        sites: dict[str, dict] = {}
        for report in reports:
            aerodrome = report.aerodrome
            instant = report.observed or report.issued
            site = sites.setdefault(
                aerodrome["external"], {"facts": aerodrome, "from": instant, "reports": [], "stated": []}
            )
            known = site["facts"]
            if aerodrome["position"] is not None:
                if known["position"] is None:
                    site["facts"] = aerodrome
                elif known["position"] != aerodrome["position"]:
                    raise IwxxmRefused(
                        "aerodrome-contradicted",
                        "two reports of the document state two positions for one aerodrome",
                    )
            site["from"] = min(site["from"], instant)
            site["reports"].append(
                {
                    "report": report.kind,
                    "report_gml_id": report.gml_id,
                    **{key: value for key, value in report.usage.items() if value is not None},
                }
            )
            site["stated"].append(
                {"report_gml_id": report.gml_id, "aerodrome": report.node["iwxxm:aerodrome"]}
            )
        entities = {
            external: Entity(
                source=stamp.model_copy(
                    update={"observed_at": site["from"], "transformations": [T_AERODROME]}
                ),
                source_ids=[SourceId(system=SYSTEM, external_id=external)],
                entity_id=ids.derive(SYSTEM, external),
                entity_type=EntityType.FACILITY,
                affiliation=Affiliation.UNKNOWN,
                position=site["facts"]["position"],
                valid_from=site["from"],
                attributes={
                    **site["facts"]["attributes"],
                    "valid_from_basis": "the earliest observationTime (a TAF's issueTime) the "
                    "document states for the aerodrome",
                    "reports": site["reports"],
                },
                residual=Residual(namespace=FORMAT_NAME, data={"aerodromes": site["stated"]}),
            )
            for external, site in sites.items()
        }
        events = [
            self._event(report, group, entities[report.aerodrome["external"]], stamp, received,
                        carried)
            for report in reports
            for group in report.groups
        ]
        return [*events, *entities.values()]

    def _event(
        self, report: _Report, member: tuple, entity: Entity, stamp, received, carried: dict
    ) -> CDMBase:
        name, index, group, period, node = member
        observation = name == "observation"
        block = ReportBlock(
            group=name,
            group_index=index,
            nil_properties=group.nils,
            **report.shared,
            **group.block,
        )
        flags = [
            QualityFlag(name=flag, value=value, namespace=FLAG_NAMESPACE, applies_to=applies_to)
            for flag, value, applies_to in (*report.flags, *group.flags)
        ]
        at = report.observed if observation else report.issued
        assert at is not None
        if observation:
            validity = TemporalValidity(effective=Period(start=at, end=at))
        elif period is not None:
            validity = TemporalValidity(effective=Period(start=period[1], end=period[2]))
        else:
            validity = None
        notes = [T_OBSERVATION if observation else T_FORECAST, T_AERODROME]
        if group.block.get("cloud_and_visibility_ok"):
            notes.append(T_CAVOK)
        source = stamp.model_copy(
            update={
                "original_id": report.gml_id,
                "observed_at": at,
                "record_index": report.index,
                "transformations": notes,
            }
        )
        external = "/".join(
            (report.kind, report.aerodrome["external"], times.render(at), report.gml_id, name)
            + (() if index is None else (str(index),))
        )
        source_ids = [SourceId(system=SYSTEM, external_id=external)]
        position = entity.position
        geometry = None if position is None else Point(coordinates=[position.lon, position.lat])
        data: dict[str, Any] = {"group": node}
        if index is None:
            # The report's first Event holds the whole report; the others hold their own group.
            data = {"report": report.node, **carried}
        residual = Residual(namespace=FORMAT_NAME, data=data)
        typed = {"iwxxm": block.model_dump(mode="json", exclude_none=True)}
        if not group.readings:
            return Event(
                source=source,
                source_ids=source_ids,
                event_id=ids.derive(SYSTEM, external, kind="event"),
                event_type=EventType.ENVIRONMENTAL_OBSERVATION,
                severity=Severity.INFO,
                related_entities=[entity.entity_id],
                geometry=geometry,
                payload=typed,
                observed_at=at,
                received_at=received,
                validity=validity,
                residual=residual,
            )
        event = observation_event(
            source=source,
            source_ids=source_ids,
            observation=PointObservation(
                contract="point-observation/1",
                product_class="observation" if observation else "forecast",
                time=TimeInputs(
                    source_time_system=TIME_SYSTEM, reference_time=None if observation else at
                ),
                locator=TableLocator(kind="table", row=report.index, header_lines=0),
                quality_flags=flags,
                station_id=report.aerodrome["identity"],
                station_namespace=STATION_NAMESPACES[report.aerodrome["namespace"]],
                readings=group.readings,
            ),
            observed_at=at,
            received_at=received,
            validity=validity,
            related_entities=[entity.entity_id],
            geometry=geometry,
            residual=residual,
        )
        return event.model_copy(update={"payload": {**event.payload, **typed}})


__all__ = ["CONTRACT", "IwxxmAdapter", "IwxxmRefused", "ReportBlock", "twin_of"]
