"""`fixm`, #46 in the ordinal table: FIXM FF-ICE messages about a flight -> CDM, ingest only.

WHAT A PAYLOAD IS
-----------------
One XML document of the Flight Information Exchange Model: an `ffice:FficeMessage` of the FF-ICE
Message application 1.1.0 (with its bug-fix extension of 30 April 2024) over FIXM Core 4.3.0, as
the FIXM Change Control Board publishes it (https://www.fixm.aero). It is handed over as its octets
or as the parsed twin `twin_of` builds. The Basic Message application, a bare `fx:Flight` and every
other release are refused by name (`unsupported-application`, `unsupported-version`).

WHAT ONE MESSAGE BECOMES
------------------------
- One `Event`. The plan messages (`PLAN_MESSAGES`) are `PLAN_INJECT`; the statuses, a cancellation,
  a departure, an arrival and a data response (`STATUS_MESSAGES`) are `STATUS_CHANGE`. Its
  `payload["fixm"]` is `fixm-flight/1` (`FlightBlock`), and its residual is the whole message.
- One `PlanObject` of type ROUTE per `desired`, `agreed` or `current` route group whose every
  element states coordinates (decision D91 of `docs/adapter-expansion-implementation.md`), with its
  waypoints in `route` and `fixm-route/1` (`PlanBlock`) in `route.metadata["fixm"]`.

A trial request, a trial response and a flight data request are refused by name: a trial changes no
flight plan data, so its route must never read as a plan.

A FILED PLAN IS NOT AN OBSERVED AIRCRAFT
----------------------------------------
No `Entity` is made and the Event has no geometry. An actual departure or arrival is a typed time in
the block, apart from the estimated one, and the position stated with it stays beside it.

THE ROUTE AS FILED
------------------
Every element of a route group is a `RoutePoint` in document order: what it names, the coordinates
its own start point states, the coordinates its `point4D` states, the level, the time and the airway
or procedure to the next one. A route text (only a data response may state one) is carried
verbatim. No named point, airway, SID or
STAR is looked up, no route text is expanded, and no bearing and distance is computed. When a group
makes no `PlanObject`, `no_plan_object` names the reason and `no_plan_object_at` the element:

- `negotiating`: the group is the one the schema calls transitory;
- `too-few-elements`: a line needs two;
- `no-coordinates`: an element states none;
- `two-positions`: an element's start point and its `point4D` state different coordinates;
- `sequence`: `seqNum` is on some elements only, or does not increase in document order.

IDENTITY
--------
The flight's GUFI, a version 4 UUID, lower-cased (decision D92). The call sign
(`aircraft_identification`) is data and never a key. `flight_key` names what the ids rest on; a
submission response that names no flight rests on its own message identifier, so two messages about
one such flight do not correlate.

TIMES
-----
`observed_at` is the message's `timestamp`. The schema lets a message omit it, and then the caller
states the instant, `FixmAdapter(as_of=AsOf(instant, basis))`, or the message is refused
(`no-message-time`): no other time of the document and no clock stands in. Estimated and actual
times are separate fields. A relative time (`relativeTimeFromInitialPredictionPoint`) is carried as
the duration it is.

NIL
---
FIXM has no nil reason; what `xsi:nil` means depends on the message. `nil_items` lists every nilled
element with that meaning: `delete` in a flight plan update, `not-available` in a flight data
response, `not-defined` elsewhere. Nothing is deleted here: an update is one message and is never
merged into an earlier plan.

SEVERITY
--------
INFO, except where the message states an emergency (`EMERGENCY_SEVERITY`) or a radio communication
failure (ADVISORY), so that neither is only in the payload.

REFUSALS
--------
`FixmRefused(code, text)`, a `ValueError`, or `secure_xml.XmlRefused` for the document as XML. The
text names the element and never a value of the payload.
"""

from __future__ import annotations

import datetime as _dt
import re
import uuid
from typing import Any, Literal

from synapse_cdm import ids, secure_xml, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import aixm_codec as codec
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.enums import (
    EventType,
    ObjectType,
    PositionSource,
    Severity,
    VerticalReference,
    VerticalUnit,
)
from synapse_cdm.geo import VerticalPosition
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
    Event,
    PlanObject,
    Position,
    Residual,
    Route,
    RouteLeg,
    SourceId,
    TemporalValidity,
    Timestamp,
    Waypoint,
)
from synapse_cdm.observation_contracts import decimal_float, utf8_text

SYSTEM = "FIXM"
GUFI_SYSTEM = "FIXM GUFI"
FORMAT_NAME = "FIXM (Flight Information Exchange Model), FF-ICE Message"
FORMAT_VERSION = "FF-ICE Message 1.1.0 with Bug Fix 2024.04.30, over FIXM Core 4.3.0"
CONTRACT = "fixm-flight/1"
ROUTE_CONTRACT = "fixm-route/1"

FFICE_NAMESPACE = "http://www.fixm.aero/app/ffice/1.1"
BUGFIX_NAMESPACE = "http://www.fixm.aero/ffice/1.1/bugfix/2024.04.30"
FLIGHT_NAMESPACE = "http://www.fixm.aero/flight/4.3"
BASE_NAMESPACE = "http://www.fixm.aero/base/4.3"
BASIC_MESSAGE_NAMESPACE = "http://www.fixm.aero/app/msg/1.1"
CRS = "urn:ogc:def:crs:EPSG::4326"

ROOT = "ffice:FficeMessage"
PREFIXES = {
    FFICE_NAMESPACE: "ffice",
    BUGFIX_NAMESPACE: "fficebugfix",
    FLIGHT_NAMESPACE: "fx",
    BASE_NAMESPACE: "fb",
    BASIC_MESSAGE_NAMESPACE: "msg",
    codec.XSI_NAMESPACE: "xsi",
}
_FIXM_FAMILY = re.compile(r"\{http://www\.fixm\.aero/[^}]*\}")

#: The published template of each message type (`xsi:type` on the root), by its local name.
TEMPLATES = {
    "FficeFFP_FficeMessageType": "FILED_FLIGHT_PLAN",
    "FficeFS_FficeMessageType": "FILING_STATUS",
    "FficeFA_FficeMessageType": "FLIGHT_ARRIVAL",
    "FficeFC_FficeMessageType": "FLIGHT_CANCELLATION",
    "FficeFDRQ_FficeMessageType": "FLIGHT_DATA_REQUEST",
    "FficeFDRP_FficeMessageType": "FLIGHT_DATA_RESPONSE",
    "FficeFD_FficeMessageType": "FLIGHT_DEPARTURE",
    "FficeFPU_FficeMessageType": "FLIGHT_PLAN_UPDATE",
    "FficePS_FficeMessageType": "PLANNING_STATUS",
    "FficePFP_FficeMessageType": "PRELIMINARY_FLIGHT_PLAN",
    "FficeSR_FficeMessageType": "SUBMISSION_RESPONSE",
    "FficeTRQ_FficeMessageType": "TRIAL_REQUEST",
    "FficeTRP_FficeMessageType": "TRIAL_RESPONSE",
}
PLAN_MESSAGES = ("FILED_FLIGHT_PLAN", "PRELIMINARY_FLIGHT_PLAN", "FLIGHT_PLAN_UPDATE")
STATUS_MESSAGES = (
    "FILING_STATUS",
    "PLANNING_STATUS",
    "SUBMISSION_RESPONSE",
    "FLIGHT_CANCELLATION",
    "FLIGHT_DEPARTURE",
    "FLIGHT_ARRIVAL",
    "FLIGHT_DATA_RESPONSE",
)
OUT_OF_SCOPE = ("TRIAL_REQUEST", "TRIAL_RESPONSE", "FLIGHT_DATA_REQUEST")

GROUPS = ("desired", "agreed", "current", "negotiating")
NIL_MEANING = {"FLIGHT_PLAN_UPDATE": "delete", "FLIGHT_DATA_RESPONSE": "not-available"}

STATUS_VALUES = {
    "submission": ("ACK", "MAN", "REJ"),
    "filing": ("ACCEPTABLE", "NOT_ACCEPTABLE", "PENDING"),
    "planning": ("CONCUR", "NEGOTIATE", "NON_CONCUR"),
}
TRAJECTORY_PURPOSES = ("ATC_CHANGE", "SYNCH")
FLIGHT_RULES = ("I", "V", "Y", "Z")
FLIGHT_TYPES = ("G", "M", "N", "S", "X")
WAKE_CATEGORIES = ("H", "J", "L", "M")
RULES_CHANGES = ("IFR", "VFR")
DEPARTURE_TIMES = ("OFF_BLOCKS", "START_TAKEOFF_ROLL", "WHEELS_OFF")
ARRIVAL_TIMES = ("END_LANDING_ROLL", "IN_BLOCKS", "WHEELS_ON")
OTHER_SEGMENTS = ("DIRECT", "UNSPECIFIED")
ZERO_BEARINGS = ("MAGNETIC_NORTH", "TRUE_NORTH")

#: `fx:emergency/fx:phase` -> the Event's severity; an emergency that states no phase is a WARNING.
EMERGENCY_SEVERITY = {
    "INCERFA": Severity.ADVISORY,
    "ALERFA": Severity.WARNING,
    "DETRESFA": Severity.CRITICAL,
}

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_DEPTH = 64
MAX_ELEMENTS = 500_000
MAX_OBJECTS = 4
XML_LIMITS = secure_xml.XmlLimits(
    max_bytes=MAX_INPUT_BYTES, max_depth=MAX_DEPTH, max_elements=MAX_ELEMENTS
)

#: The elements the schemas let repeat, so they are always a list in the twin. No name repeats in
#: one type and not in another (`tests/test_cdm_fixm_adapter.py` re-derives the set from the
#: schemas); `extension` repeats wherever it occurs.
REPEATED = frozenset(
    {
        "ffice:explanation",
        "ffice:extension",
        "ffice:recipient",
        "ffice:relevantAtmServiceProvider",
        "ffice:translationRecipient",
        "fb:extension",
        "fb:onlineContact",
        "fx:aircraftType",
        "fx:alternateAerodrome",
        "fx:constraint",
        "fx:dangerousGoods",
        "fx:dangerousGoodsPackage",
        "fx:destinationAerodromeAlternate",
        "fx:element",
        "fx:estimatedElapsedTime",
        "fx:extension",
        "fx:flightConstraint",
        "fx:packageGroup",
        "fx:pointProperty",
        "fx:profilePoint",
        "fx:subsidiaryHazardClass",
        "fx:takeoffAlternateAerodrome",
    }
)

T_IDENTITY = {
    "gufi": "ids are derived from the flight's GUFI, never from the call sign",
    "gufiLegacy": "ids are derived from the flight's legacy GUFI, never from the call sign",
    "uniqueMessageIdentifier": "the message states no GUFI: ids are derived from its own message "
    "identifier, so another message about the same flight does not correlate",
}
T_OBSERVED = "observed_at is the message's own timestamp"
T_ROUTE = (
    "geometry is the line through the coordinates the elements state, in document order; no point, "
    "airway or procedure was looked up and no route text expanded"
)
T_LEVEL = "a waypoint's vertical is the level stated at it: a flight level as FL, an altitude as MSL"

_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_DOUBLE = re.compile(_DECIMAL.pattern + r"(?:[eE][+-]?[0-9]+)?")
_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")
_DURATION = re.compile(
    r"-?P(?=[0-9T])(?:[0-9]+Y)?(?:[0-9]+M)?(?:[0-9]+D)?(?:T(?=[0-9])(?:[0-9]+H)?(?:[0-9]+M)?(?:[0-9]+S)?)?"
)
_UUID4 = re.compile(r"[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}")
_COUNT = re.compile(r"\+?[0-9]{1,10}")

_CAP = (
    "This is an IMPLEMENTATION CAP chosen on 2026-12-25 and is NOT the format's normative maximum."
)
_TESTS = "tests/test_cdm_fixm_adapter.py::"


class FixmRefused(ValueError):
    """A document this module will not translate. `code` names the rule; the text names the element
    and never quotes a value of the payload."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"{code}: {text}")
        self.code = code

    def __reduce__(self):
        # Picklable with its code: the conformance suite refuses payloads in a worker process.
        return (_rebuild_refusal, (self.code, str(self)))


def _rebuild_refusal(code: str, message: str) -> FixmRefused:
    refusal = FixmRefused(code, "")
    refusal.args = (message,)
    return refusal


# -- the parsed twin -----------------------------------------------------------------------------


def _key(tag: str) -> str:
    """ElementTree's `{uri}local` as the twin's key: a prefix of `PREFIXES`, or the tag itself."""
    if not tag.startswith("{"):
        return tag
    uri, local = tag[1:].split("}", 1)
    prefix = PREFIXES.get(uri)
    return f"{prefix}:{local}" if prefix else tag


def _node(element: Any) -> Any:
    """One element: its text when it is only text, else its attributes (`@`), its text (`#text`) and
    its children. A child the schemas let repeat is always a list."""
    node: dict[str, Any] = {"@" + _key(name): value for name, value in element.attrib.items()}
    for child in element:
        if child.tail and child.tail.strip():
            raise FixmRefused("mixed-content", f"text stands beside the children of {_key(element.tag)}")
        name, value = _key(child.tag), _node(child)
        if name in REPEATED:
            node.setdefault(name, []).append(value)
        elif name in node:
            # Not schema-valid. Both are kept, and the reading refuses the one that it needs.
            kept = node[name]
            node[name] = [*kept, value] if isinstance(kept, list) else [kept, value]
        else:
            node[name] = value
    text = element.text if element.text and element.text.strip() else ""
    if not node:
        return text
    if text:
        node["#text"] = text
    return node


def twin_of(octets: bytes | str) -> dict:
    """The document as `{root element name: content}`."""
    root = secure_xml.parse(octets, XML_LIMITS).root
    name = _key(root.tag)
    _known_root(name)
    return {name: _node(root)}


def _known_root(name: str) -> None:
    if name == ROOT:
        return
    if name.split(":", 1)[0] in ("msg", "fx", "fb"):
        raise FixmRefused(
            "unsupported-application",
            "the root element is of the Basic Message application or of FIXM Core alone; this "
            f"adapter reads {ROOT} ({FFICE_NAMESPACE})",
        )
    if _FIXM_FAMILY.match(name):
        raise FixmRefused(
            "unsupported-version",
            "the root element is in the namespace of another FIXM release or application; this "
            f"adapter reads {FORMAT_VERSION}",
        )
    raise FixmRefused("not-a-message", f"the root element is not {ROOT}")


def _check_twin(document: dict) -> None:
    """A twin handed over as a dict holds what `twin_of` could have built: string keys and text,
    dicts and lists, and Unicode that UTF-8 carries."""
    pending: list[Any] = [document]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                if type(key) is not str or not utf8_text(key):
                    raise FixmRefused("bad-twin", "a key of the parsed twin is not text")
                if key[:1] in ("@", "#") and type(value) is not str:
                    raise FixmRefused("bad-twin", "an attribute or a text of the twin is not text")
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
        elif type(node) is not str or not utf8_text(node):
            raise FixmRefused("bad-twin", "a leaf of the parsed twin is not text")


def _root_of(twin: dict) -> tuple[str, dict]:
    """The twin's one element, and whatever a caller put beside it. A key with a colon is an element
    and a document has one; a key without one is not XML, is kept in the residual and never read."""
    elements = [key for key in twin if ":" in key] if len(twin) > 1 else list(twin)
    if len(elements) != 1:
        raise FixmRefused("bad-twin", "a parsed twin holds one root element")
    return elements[0], {key: value for key, value in twin.items() if key != elements[0]}


# -- the typed blocks ----------------------------------------------------------------------------


class Quantity(codec.Contract):
    """A number and the unit the document states with it, verbatim."""

    value: float
    uom: str


class Level(codec.Contract):
    """A flight level (`FL` hundreds of feet, `SM` tens of metres), an altitude (`FT` or `M`, above
    mean sea level) or `VFR`, which states no number."""

    kind: Literal["flight_level", "altitude", "vfr"]
    value: float | None = None
    uom: str | None = None


class Coordinates(codec.Contract):
    """EPSG 4326, as the document states it: latitude, then longitude."""

    lat: float
    lon: float


class Aerodrome(codec.Contract):
    location_indicator: str | None = None
    iata_designator: str | None = None
    name: str | None = None
    position: Coordinates | None = None


class Relative(codec.Contract):
    """A bearing and distance from a navaid, with the north the bearing is measured from. Nothing is
    computed from it."""

    reference: str
    bearing: Quantity
    zero_bearing: Literal["MAGNETIC_NORTH", "TRUE_NORTH"]
    distance: Quantity


class PointReference(codec.Contract):
    """What a significant point is and names; `position` only when the document states one."""

    kind: Literal["aerodrome", "designated_point", "navaid", "position", "relative_point"]
    designator: str | None = None
    relative: Relative | None = None
    position: Coordinates | None = None


class Segment(codec.Contract):
    """What leads to the next element: an ATS route, a procedure, or DIRECT or UNSPECIFIED."""

    kind: Literal["route", "sid", "star", "other"]
    designator: str | None = None


class RoutePoint(codec.Contract):
    """One `fx:element`, in document order. `start` is the point it begins at and `position` the
    coordinates its `point4D` states; the two are kept apart. `time` is an absolute instant and
    `relative_time` a duration from the initial prediction point; the document states one of them.
    `route_truncated` and `modified` are true where the element states the indicator, and
    `constraints` counts its constraints, which are in the residual; all three are absent otherwise."""

    index: int
    seq_num: int | None = None
    start: PointReference | None = None
    position: Coordinates | None = None
    level: Level | None = None
    time: Timestamp | None = None
    relative_time: str | None = None
    to_next: Segment | None = None
    flight_rules_change: str | None = None
    route_truncated: Literal[True] | None = None
    modified: Literal[True] | None = None
    modified_reference: str | None = None
    constraints: int | None = None


NoPlanObject = Literal[
    "negotiating", "too-few-elements", "no-coordinates", "two-positions", "sequence"
]


class RouteGroup(codec.Contract):
    """One route/trajectory group as filed. Exactly one of `plan_object_id` and `no_plan_object`."""

    group: Literal["desired", "agreed", "current", "negotiating"]
    route_text: str | None = None
    airac_reference: str | None = None
    cruising_speed: Quantity | None = None
    cruising_level: Level | None = None
    total_estimated_elapsed_time: str | None = None
    points: list[RoutePoint] = []
    plan_object_id: uuid.UUID | None = None
    no_plan_object: NoPlanObject | None = None
    no_plan_object_at: int | None = None


class Gufi(codec.Contract):
    """The globally unique flight identifier verbatim; `legacy` for `gufiLegacy`, which states none
    of the three attributes."""

    value: str
    legacy: bool = False
    creation_time: Timestamp | None = None
    namespace_domain: str | None = None
    namespace_identifier: str | None = None


class IataDesignator(codec.Contract):
    operator: str | None = None
    flight_number: str | None = None
    suffix: str | None = None


class AircraftGroup(codec.Contract):
    designator: str | None = None
    other: str | None = None
    count: int | None = None


class Aircraft(codec.Contract):
    """The aircraft as the plan describes it. A description, not a contact."""

    types: list[AircraftGroup] = []
    registrations: list[str] = []
    address: str | None = None
    wake_turbulence: str | None = None


class ActualTime(codec.Contract):
    """An actual time of departure or arrival, what it is the time of, and where."""

    time: Timestamp | None = None
    type: str | None = None
    position: Coordinates | None = None


class Departure(codec.Contract):
    aerodrome: Aerodrome | None = None
    point: PointReference | None = None
    estimated_off_block_time: Timestamp | None = None
    estimated_route_start_time: Timestamp | None = None
    actual: ActualTime | None = None
    runway: str | None = None
    airfile: Literal[True] | None = None
    takeoff_alternates: list[Aerodrome] = []
    aerodrome_previous: Aerodrome | None = None
    point_previous: PointReference | None = None
    estimated_off_block_time_previous: Timestamp | None = None
    estimated_route_start_time_previous: Timestamp | None = None


class Arrival(codec.Contract):
    destination: Aerodrome | None = None
    destination_previous: Aerodrome | None = None
    alternates: list[Aerodrome] = []
    aerodrome: Aerodrome | None = None
    actual: ActualTime | None = None
    runway: str | None = None


class Emergency(codec.Contract):
    phase: str | None = None
    description: str | None = None


class Party(codec.Contract):
    identifier: str | None = None
    identifier_domain: str | None = None
    name: str | None = None


class Status(codec.Contract):
    """A provider's answer: to the submission, about the filed plan, or about the preliminary one."""

    kind: Literal["submission", "filing", "planning"]
    value: str | None = None
    explanations: list[str] = []
    trajectory_purpose: str | None = None
    expected_evaluation_time: Timestamp | None = None


class NilItem(codec.Contract):
    """One nilled element by its path in the message, and what a nil means in this message type."""

    path: str
    meaning: Literal["delete", "not-available", "not-defined"]


class FlightBlock(codec.Contract):
    """`fixm-flight/1`, at `payload["fixm"]` of every Event of this adapter."""

    contract: Literal["fixm-flight/1"]
    message_type: str
    message_type_basis: Literal["ffice:type", "xsi:type"]
    unique_message_identifier: str | None = None
    referenced_message_identifier: str | None = None
    message_time: Timestamp | None = None
    originator: Party | None = None
    operator_flight_plan_version: int | None = None
    respond_by: Timestamp | None = None
    statuses: list[Status] = []
    flight_key: Literal["gufi", "gufiLegacy", "uniqueMessageIdentifier"]
    gufi: Gufi | None = None
    aircraft_identification: str | None = None
    aircraft_identification_previous: str | None = None
    iata_flight_designator: IataDesignator | None = None
    flight_rules: str | None = None
    flight_rules_basis: Literal["fx:flightRulesCategory", "bug-fix extension"] | None = None
    flight_type: str | None = None
    special_handling: list[str] = []
    operator: str | None = None
    remarks: str | None = None
    aircraft: Aircraft | None = None
    departure: Departure | None = None
    arrival: Arrival | None = None
    en_route_alternates: list[Aerodrome] = []
    routes: list[RouteGroup] = []
    emergency: Emergency | None = None
    radio_communication_failure: Literal[True] | None = None
    nil_items: list[NilItem] = []


class PlanBlock(codec.Contract):
    """`fixm-route/1`, at `route.metadata["fixm"]` of every PlanObject of this adapter."""

    contract: Literal["fixm-route/1"]
    group: Literal["desired", "agreed", "current"]
    message_type: str
    unique_message_identifier: str | None = None
    operator_flight_plan_version: int | None = None
    gufi: str | None = None
    aircraft_identification: str | None = None
    flight_rules: str | None = None
    route_text: str | None = None
    airac_reference: str | None = None
    cruising_speed: Quantity | None = None
    cruising_level: Level | None = None
    total_estimated_elapsed_time: str | None = None


# -- reading one property ------------------------------------------------------------------------


def _is_nil(node: Any) -> bool:
    return isinstance(node, dict) and node.get("@xsi:nil", "").strip() in ("true", "1")


def _value(parent: dict, name: str) -> Any:
    """The one property, or `None` when it is absent or nil."""
    value = parent.get(name)
    if isinstance(value, list):
        raise FixmRefused("bad-structure", f"{name} occurs more than once")
    return None if value is None or _is_nil(value) else value


def _object(parent: dict, name: str) -> dict | None:
    value = _value(parent, name)
    if isinstance(value, str):
        if value:
            raise FixmRefused("bad-structure", f"{name} states text where the schema has elements")
        return {}
    return value


def _objects(parent: dict, name: str) -> list[dict]:
    """The occurrences that state something, in document order."""
    values = parent.get(name, [])
    found = []
    for value in values if isinstance(values, list) else [values]:
        if _is_nil(value):
            continue
        if isinstance(value, str):
            if value:
                raise FixmRefused("bad-structure", f"{name} states text where the schema has elements")
            value = {}
        found.append(value)
    return found


def _content(value: Any, name: str) -> str | None:
    if isinstance(value, dict):
        if any(key[:1] not in ("@", "#") and ":" in key for key in value):
            raise FixmRefused("bad-structure", f"{name} states elements where the schema has text")
        value = value.get("#text", "")
    return value or None


def _text(parent: dict, name: str) -> str | None:
    """A property's text exactly as the document writes it."""
    return _content(_value(parent, name), name)


def _token(parent: dict, name: str, allowed: tuple[str, ...] | None = None) -> str | None:
    text = _text(parent, name)
    if text is None:
        return None
    text = text.strip()
    if allowed is not None and text not in allowed:
        raise FixmRefused("bad-enumeration", f"{name} is not a value the schema lists")
    return text


def _stated(parent: dict, name: str, value: str) -> Literal[True] | None:
    """An indicator: an element whose schema admits one value."""
    return None if _token(parent, name, (value,)) is None else True


def _count(parent: dict, name: str) -> int | None:
    text = _token(parent, name)
    if text is None:
        return None
    if _COUNT.fullmatch(text) is None:
        raise FixmRefused("bad-number", f"{name} is not a count")
    return int(text)


def _quantity(parent: dict, name: str) -> Quantity | None:
    text = _token(parent, name)
    if text is None:
        return None
    node = parent[name]
    uom = node.get("@uom", "").strip() if isinstance(node, dict) else ""
    if not uom:
        raise FixmRefused("no-unit", f"{name} states a number and no unit of measurement")
    value = decimal_float(text) if _DECIMAL.fullmatch(text) else None
    if value is None:
        raise FixmRefused("bad-number", f"{name} is not a decimal number")
    return Quantity(value=value, uom=uom)


def _instant(text: str, where: str) -> _dt.datetime:
    text = text.strip()
    instant = None
    if _UTC.fullmatch(text):
        try:
            instant = codec.instant_of(codec.read_time_position(text))
        except OverflowError:  # 24:00:00 on the last day a datetime holds
            instant = None
    if instant is None:
        raise FixmRefused("bad-time", f"{where} is not a date-time in UTC (Z); no zone is assumed")
    return instant


def _time(parent: dict, name: str) -> _dt.datetime | None:
    text = _text(parent, name)
    return None if text is None else _instant(text, name)


def _duration(parent: dict, name: str) -> str | None:
    text = _token(parent, name)
    if text is not None and _DURATION.fullmatch(text) is None:
        raise FixmRefused("bad-duration", f"{name} is not a duration")
    return text


def _coordinates(parent: dict, name: str) -> Coordinates | None:
    node = _object(parent, name)
    if node is None:
        return None
    if node.get("@srsName", "").strip() != CRS:
        raise FixmRefused(
            "unsupported-crs", f"{name} does not state {CRS}, the one system FIXM Core 4.3.0 uses"
        )
    numbers = (_text(node, "fb:pos") or "").split()
    values = [decimal_float(n) if _DOUBLE.fullmatch(n) else None for n in numbers]
    if len(values) != 2 or values[0] is None or values[1] is None:
        raise FixmRefused("bad-position", f"{name} is not a latitude and a longitude")
    if abs(values[0]) > 90 or abs(values[1]) > 180:
        raise FixmRefused("bad-position", f"{name} is out of range")
    return Coordinates(lat=values[0], lon=values[1])


def _choice(node: dict, where: str, names: tuple[str, ...]) -> str | None:
    """The one alternative a choice states, or `None` when the document states none of them."""
    found = [name for name in names if name in node]
    if len(found) > 1:
        raise FixmRefused("bad-structure", f"{where} states more than one alternative of a choice")
    return found[0] if found else None


def _level(parent: dict, name: str) -> Level | None:
    node = _object(parent, name)
    if node is None:
        return None
    stated = _choice(node, name, ("fb:flightLevel", "fb:altitude", "fb:visualFlightRules"))
    if stated is None:
        return None
    if stated == "fb:visualFlightRules":
        return None if _token(node, stated, ("VFR",)) is None else Level(kind="vfr")
    quantity = _quantity(node, stated)
    if quantity is None:
        return None
    flight_level = stated == "fb:flightLevel"
    if quantity.uom not in (("FL", "SM") if flight_level else ("FT", "M")):
        raise FixmRefused("bad-enumeration", f"{stated}/@uom is not a value the schema lists")
    return Level(
        kind="flight_level" if flight_level else "altitude", value=quantity.value, uom=quantity.uom
    )


def _aerodrome(node: dict | None) -> Aerodrome | None:
    if node is None:
        return None
    return Aerodrome(
        location_indicator=_token(node, "fb:locationIndicator"),
        iata_designator=_token(node, "fb:iataDesignator"),
        name=_text(node, "fb:name"),
        position=_coordinates(node, "fb:referencePoint"),
    )


def _designator(node: dict, name: str) -> str:
    designator = _token(node, "fb:designator")
    if designator is None:
        raise FixmRefused("bad-structure", f"{name} names nothing: it has no fb:designator")
    return designator


_POINTS = ("aerodromeReferencePoint", "designatedPoint", "navaid", "position", "relativePoint")


def _point(parent: dict, name: str) -> PointReference | None:
    """A significant point. Its alternatives are `fb:` elements in a route and `fx:` ones in a
    departure."""
    node = _object(parent, name)
    if node is None:
        return None
    stated = _choice(node, name, tuple(f"{p}:{local}" for p in ("fb", "fx") for local in _POINTS))
    if stated is None:
        return None
    local = stated.split(":", 1)[1]
    if local == "position":
        position = _coordinates(node, stated)
        return None if position is None else PointReference(kind="position", position=position)
    inner = _object(node, stated)
    if inner is None:
        return None
    if local == "aerodromeReferencePoint":
        site = _aerodrome(inner)
        assert site is not None
        return PointReference(
            kind="aerodrome",
            designator=site.location_indicator or site.iata_designator or site.name,
            position=site.position,
        )
    if local == "relativePoint":
        reference = _object(inner, "fb:referencePoint")
        bearing, distance = _quantity(inner, "fb:bearing"), _quantity(inner, "fb:distance")
        if reference is None or bearing is None or distance is None:
            raise FixmRefused(
                "bad-structure", f"{stated} needs a reference point, a bearing and a distance"
            )
        north = inner["fb:bearing"].get("@zeroBearingType")
        if north not in ZERO_BEARINGS:
            raise FixmRefused(
                "bad-enumeration", "fb:bearing states no north that the schema lists to measure from"
            )
        return PointReference(
            kind="relative_point",
            relative=Relative(
                reference=_designator(reference, "fb:referencePoint"),
                bearing=bearing,
                zero_bearing=north,
                distance=distance,
            ),
            position=_coordinates(inner, "fb:position"),
        )
    return PointReference(
        kind="navaid" if local == "navaid" else "designated_point",
        designator=_designator(inner, stated),
        position=_coordinates(inner, "fb:position"),
    )


def _uuid4(text: str, where: str) -> str:
    """The identifier as written, once it has the schema's version 4 form."""
    text = text.strip()
    if _UUID4.fullmatch(text.lower()) is None:
        raise FixmRefused("bad-identifier", f"{where} is not a version 4 UUID")
    return text


def _nil_items(node: Any, path: str = "") -> list[str]:
    """Every nilled element of the message by its path. A nil that states content is refused: the
    document contradicts itself about whether the item exists."""
    if isinstance(node, list):
        return [found for index, item in enumerate(node) for found in _nil_items(item, f"{path}[{index}]")]
    if not isinstance(node, dict):
        return []
    if _is_nil(node):
        if "#text" in node or any(key[:1] != "@" and ":" in key for key in node):
            raise FixmRefused("nil-with-content", f"{path} is nil and states content")
        return [path]
    return [
        found
        for key, value in node.items()
        if key[:1] not in ("@", "#")
        for found in _nil_items(value, f"{path}/{key}" if path else key)
    ]


# -- reading the message -------------------------------------------------------------------------


def _message_type(message: dict) -> tuple[str, str]:
    """The message's type and which statement it rests on. `ffice:type` and the template named by
    `xsi:type` may each be absent; they may not disagree."""
    template = message.get("@xsi:type")
    by_template = None
    if template is not None:
        named = template.strip().rsplit(":", 1)[-1]
        by_template = TEMPLATES.get(named)
        if by_template is None and named != "FficeMessageType":
            raise FixmRefused("unknown-template", "xsi:type of the root names no published template")
    stated = _token(message, "ffice:type", tuple(TEMPLATES.values()))
    if stated is not None and by_template is not None and stated != by_template:
        raise FixmRefused("contradiction", "ffice:type and the template in xsi:type name two types")
    found = stated or by_template
    if found is None:
        raise FixmRefused("no-message-type", f"{ROOT} states neither ffice:type nor a template")
    if found in OUT_OF_SCOPE:
        raise FixmRefused(
            "out-of-scope-message",
            f"a {found} is not read: "
            + (
                "a request states no flight information"
                if found == "FLIGHT_DATA_REQUEST"
                else "a trial changes no flight plan data, so its route is not a plan"
            ),
        )
    return found, "ffice:type" if stated else "xsi:type"


def _party(node: dict | None) -> Party | None:
    if node is None:
        return None
    party = Party(
        identifier=_text(node, "fb:identifier"),
        identifier_domain=_text(node, "fb:identifierDomain"),
        name=_text(node, "fb:name"),
    )
    return party if party.identifier or party.name else None


def _statuses(message: dict) -> list[Status]:
    found = []
    for kind, values in STATUS_VALUES.items():
        node = _object(message, f"ffice:{kind}Status")
        if node is None:
            continue
        explanations = node.get("ffice:explanation", [])
        found.append(
            Status(
                kind=kind,
                value=_token(node, "ffice:value", values),
                explanations=[
                    text
                    for item in (explanations if isinstance(explanations, list) else [explanations])
                    if not _is_nil(item) and (text := _content(item, "ffice:explanation"))
                ],
                trajectory_purpose=_token(node, "ffice:trajectoryPurpose", TRAJECTORY_PURPOSES),
                expected_evaluation_time=_time(node, "ffice:expectedEvaluationTime"),
            )
        )
    return found


def _gufi(identification: dict) -> Gufi | None:
    stated = _choice(identification, "fx:flightIdentification", ("fx:gufi", "fx:gufiLegacy"))
    text = _text(identification, stated) if stated else None
    if text is None:
        return None
    node = identification[stated]
    attributes = node if isinstance(node, dict) else {}
    created = attributes.get("@creationTime")
    return Gufi(
        value=_uuid4(text, stated),
        legacy=stated == "fx:gufiLegacy",
        creation_time=None if created is None else _instant(created, f"{stated}/@creationTime"),
        namespace_domain=attributes.get("@namespaceDomain"),
        namespace_identifier=attributes.get("@namespaceIdentifier"),
    )


def _aircraft(node: dict | None) -> Aircraft | None:
    if node is None:
        return None
    return Aircraft(
        types=[
            AircraftGroup(
                designator=_token(item, "fx:icaoAircraftTypeDesignator"),
                other=_text(item, "fx:otherAircraftType"),
                count=_count(item, "fx:aircraftCount"),
            )
            for item in _objects(node, "fx:aircraftType")
        ],
        registrations=(_text(node, "fx:registration") or "").split(),
        address=_token(node, "fx:aircraftAddress"),
        wake_turbulence=_token(node, "fx:wakeTurbulence", WAKE_CATEGORIES),
    )


def _actual(node: dict | None, types: tuple[str, ...]) -> ActualTime | None:
    if node is None:
        return None
    return ActualTime(
        time=_time(node, "fx:time"),
        type=_token(node, "fx:type", types),
        position=_coordinates(node, "fx:position"),
    )


def _departure(node: dict | None) -> Departure | None:
    if node is None:
        return None
    return Departure(
        aerodrome=_aerodrome(_object(node, "fx:departureAerodrome")),
        point=_point(node, "fx:departurePoint"),
        estimated_off_block_time=_time(node, "fx:estimatedOffBlockTime"),
        estimated_route_start_time=_time(node, "fx:estimatedRouteStartTime"),
        actual=_actual(_object(node, "fx:actualTimeOfDeparture"), DEPARTURE_TIMES),
        runway=_token(node, "fx:runwayDirection"),
        airfile=_stated(node, "fx:airfileIndicator", "AIRFILE"),
        takeoff_alternates=_aerodromes(node, "fx:takeoffAlternateAerodrome"),
        aerodrome_previous=_aerodrome(_object(node, "fx:departureAerodromePrevious")),
        point_previous=_point(node, "fx:departurePointPrevious"),
        estimated_off_block_time_previous=_time(node, "fx:estimatedOffBlockTimePrevious"),
        estimated_route_start_time_previous=_time(node, "fx:estimatedRouteStartTimePrevious"),
    )


def _arrival(node: dict | None) -> Arrival | None:
    if node is None:
        return None
    return Arrival(
        destination=_aerodrome(_object(node, "fx:destinationAerodrome")),
        destination_previous=_aerodrome(_object(node, "fx:destinationAerodromePrevious")),
        alternates=_aerodromes(node, "fx:destinationAerodromeAlternate"),
        aerodrome=_aerodrome(_object(node, "fx:arrivalAerodrome")),
        actual=_actual(_object(node, "fx:actualTimeOfArrival"), ARRIVAL_TIMES),
        runway=_token(node, "fx:runwayDirection"),
    )


def _aerodromes(node: dict, name: str) -> list[Aerodrome]:
    return [site for item in _objects(node, name) if (site := _aerodrome(item)) is not None]


def _extended(node: dict, name: str) -> str | None:
    """A property of the bug-fix extension, from the `fx:extension` elements of `node`."""
    found = {
        text for item in _objects(node, "fx:extension") if (text := _token(item, name)) is not None
    }
    if len(found) > 1:
        raise FixmRefused("contradiction", f"{name} is stated twice with two values")
    return found.pop() if found else None


def _core_or_extended(node: dict, name: str, extended: str) -> tuple[str | None, bool]:
    """The core property, else the bug-fix extension's; `True` when it is the extension's."""
    core, extra = _token(node, name), _extended(node, extended)
    if core is not None and extra is not None and core != extra:
        raise FixmRefused("contradiction", f"{name} and the bug-fix extension state two values")
    return (core, False) if core is not None else (extra, extra is not None)


def _segment(parent: dict) -> Segment | None:
    name = "fx:routeDesignatorToNextElement"
    node = _object(parent, name)
    if node is None:
        return None
    procedures = {"fx:standardInstrumentDeparture": "sid", "fx:standardInstrumentArrival": "star"}
    stated = _choice(node, name, ("fx:routeDesignator", "fx:otherRouteDesignator", *procedures))
    if stated is None:
        return None
    if stated in procedures:
        procedure = _object(node, stated) or {}
        return Segment(
            kind=procedures[stated],
            designator=_token(procedure, "fb:designator")
            or _token(procedure, "fb:abbreviatedDesignator"),
        )
    if stated == "fx:routeDesignator":
        return Segment(kind="route", designator=_token(node, stated))
    return Segment(kind="other", designator=_token(node, stated, OTHER_SEGMENTS))


def _route_point(index: int, node: dict) -> RoutePoint:
    predicted = _object(node, "fx:point4D") or {}
    at = _object(predicted, "fx:time") or {}
    _choice(at, "fx:time", ("fx:absoluteTime", "fx:relativeTimeFromInitialPredictionPoint"))
    sequence = node.get("@seqNum")
    if sequence is not None and _COUNT.fullmatch(sequence.strip()) is None:
        raise FixmRefused("bad-number", "fx:element/@seqNum is not a count")
    return RoutePoint(
        index=index,
        seq_num=None if sequence is None else int(sequence),
        start=_point(node, "fx:elementStartPoint"),
        position=_coordinates(predicted, "fx:position"),
        level=_level(predicted, "fx:level"),
        time=_time(at, "fx:absoluteTime"),
        relative_time=_duration(at, "fx:relativeTimeFromInitialPredictionPoint"),
        to_next=_segment(node),
        flight_rules_change=_token(node, "fx:flightRulesChange", RULES_CHANGES),
        route_truncated=_stated(node, "fx:routeTruncationIndicator", "ROUTE_TRUNCATION"),
        modified=_stated(node, "fx:modified", "MODIFIED_ROUTE_ITEM"),
        modified_reference=_core_or_extended(
            node, "fx:modifiedRouteItemReference", "fficebugfix:modifiedRouteItemReference"
        )[0],
        constraints=len(_objects(node, "fx:constraint")) or None,
    )


def _route_group(name: str, node: dict) -> RouteGroup:
    stated = _object(node, "fx:routeInformation") or {}
    return RouteGroup(
        group=name,
        route_text=_text(stated, "fx:routeText"),
        airac_reference=_token(stated, "fx:airacReference"),
        cruising_speed=_quantity(stated, "fx:cruisingSpeed"),
        cruising_level=_level(stated, "fx:cruisingLevel"),
        total_estimated_elapsed_time=_duration(stated, "fx:totalEstimatedElapsedTime"),
        points=[_route_point(i, item) for i, item in enumerate(_objects(node, "fx:element"))],
    )


def _stated_position(point: RoutePoint) -> Coordinates | None:
    return point.position or (point.start.position if point.start else None)


def _why_no_plan_object(route: RouteGroup) -> tuple[NoPlanObject | None, int | None]:
    """Why this group is not drawn, and the element that decides it (module docstring)."""
    if route.group == "negotiating":
        return "negotiating", None
    if len(route.points) < 2:
        return "too-few-elements", None
    for point in route.points:
        if _stated_position(point) is None:
            return "no-coordinates", point.index
    for point in route.points:
        start = point.start.position if point.start else None
        if start and point.position and start != point.position:
            return "two-positions", point.index
    numbers = [point.seq_num for point in route.points]
    if any(number is not None for number in numbers):
        for index, number in enumerate(numbers):
            if number is None or (index and number <= (numbers[index - 1] or 0)):
                return "sequence", index
    return None, None


def _vertical(level: Level | None) -> VerticalPosition | None:
    """The level as the CDM states one. A metric flight level (`SM`, tens of metres on the standard
    pressure surface) has no unit there, and is not converted: it stays in the block."""
    if level is None or level.value is None:
        return None
    if level.uom == "FL":
        return VerticalPosition(
            value=level.value, unit=VerticalUnit.FLIGHT_LEVEL, reference=VerticalReference.FL
        )
    if level.kind == "altitude":
        unit = VerticalUnit.FEET if level.uom == "FT" else VerticalUnit.METRES
        return VerticalPosition(value=level.value, unit=unit, reference=VerticalReference.MSL)
    return None


def _drawn_route(route: RouteGroup, block: PlanBlock) -> Route:
    waypoints = []
    for point in route.points:
        position = _stated_position(point)
        assert position is not None
        waypoints.append(
            Waypoint(
                position=Position(
                    lat=position.lat,
                    lon=position.lon,
                    position_source=PositionSource.UNKNOWN,
                    vertical=_vertical(point.level),
                ),
                name=point.start.designator if point.start else None,
                sequence=point.index if point.seq_num is None else point.seq_num,
                eta=point.time,
            )
        )
    legs = [
        RouteLeg(
            from_seq=waypoints[point.index].sequence,
            to_seq=waypoints[point.index + 1].sequence,
            attributes=point.to_next.model_dump(mode="json", exclude_none=True),
        )
        for point in route.points[:-1]
        if point.to_next is not None
    ]
    return Route(
        waypoints=waypoints,
        legs=legs,
        metadata={"fixm": block.model_dump(mode="json", exclude_none=True)},
    )


class FixmAdapter(Adapter):
    """One FF-ICE message in; one Event, then one PlanObject per drawn route group, out."""

    name = "fixm"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `OPEN`: the publisher puts an instance of the BSD licence template in every schema file
    #: (`fixtures/fixm/spec/fixm_terms.json`). No schema file is redistributed all the same.
    metadata = AdapterMetadata(
        id="fixm",
        name="FIXM FF-ICE flight message translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.OPEN,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter fixm` reports translate, schema, provenance, lossless "
            "(basis: ledger, MAPPINGS declared, no LOST leaf) and golden PASS on every fixture, and "
            "every fixture validates against the pinned FF-ICE Message schema closure where the "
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
                "ffice:FficeMessage of type FILED_FLIGHT_PLAN, PRELIMINARY_FLIGHT_PLAN or "
                "FLIGHT_PLAN_UPDATE: one PLAN_INJECT Event, and one ROUTE PlanObject per route "
                "group whose every element states coordinates",
                "ffice:FficeMessage of type FILING_STATUS, PLANNING_STATUS, SUBMISSION_RESPONSE, "
                "FLIGHT_CANCELLATION, FLIGHT_DEPARTURE, FLIGHT_ARRIVAL or FLIGHT_DATA_RESPONSE: one "
                "STATUS_CHANGE Event, and the same PlanObject for a route it returns",
            ],
            limits=Limits(
                max_input_bytes=MAX_INPUT_BYTES,
                max_depth=MAX_DEPTH,
                max_objects=MAX_OBJECTS,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_decompressed_bytes": "this adapter inflates nothing: a compressed message "
                    "is unwrapped by the host under its own bounds before it is handed over",
                    "max_parse_seconds": "no wall-clock bound is enforced by this adapter; the "
                    "conformance suite's parser worker kills a decode that overruns its deadline, "
                    "and the byte, depth and element bounds make every walk in this module linear "
                    "in a bounded input",
                },
                declared_because={
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "FIXM states no maximum document size. A published filed flight plan "
                            "with 22 route elements is about 43 KB, so 16 MiB (`MAX_INPUT_BYTES`, "
                            "`adapters/fixm.py`) holds four route groups of the 2 000 elements the "
                            "schema admits in one. " + _CAP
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
                            "FIXM states no maximum nesting. A level constraint's bound inside a "
                            "route element sits 11 elements deep; 64 (`MAX_DEPTH`) is more than "
                            "five times that. " + _CAP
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
                            "One Event, and at most one PlanObject for each of the three route "
                            "groups that are drawn; the schema admits each group once. A second cap "
                            "the manifest has no field for stands beside it: `MAX_ELEMENTS` "
                            "(500 000), refused by `secure_xml.parse`. " + _CAP
                        ),
                        enforced_at=(
                            "`FixmAdapter.to_cdm` builds one Event and walks the four group names "
                            "of the schema; a group stated twice is refused (`bad-structure`)"
                        ),
                        test=_TESTS + "test_a_message_makes_at_most_four_objects",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "the Event holds the whole message verbatim in its structured residual "
                "(`residual.data.message`), and any key a parsed twin holds beside its root element "
                "with it, so an extension, an attribute or an element this module does not type is "
                "carried"
            ),
        ),
        limitations=[
            Limitation(
                id="ff-ice-message-only",
                summary="only the FF-ICE Message 1.1.0 over FIXM Core 4.3.0 is read: the Basic "
                "Message application, a bare fx:Flight and every other release are refused at the "
                "root",
            ),
            Limitation(
                id="message-types-in-scope",
                summary="TRIAL_REQUEST, TRIAL_RESPONSE and FLIGHT_DATA_REQUEST are refused by name: "
                "a trial changes no flight plan data and a request states no flight information",
            ),
            Limitation(
                id="route-drawn-only-from-stated-coordinates",
                summary="a route becomes a PlanObject only when every element states coordinates; no "
                "named point, airway, SID or STAR is resolved, no route text expanded and no bearing "
                "and distance computed, and `no_plan_object` states the reason",
            ),
            Limitation(
                id="antimeridian-not-split",
                summary="a route across the 180 degree meridian is one line through the stated "
                "coordinates and is not split there",
            ),
            Limitation(
                id="negotiating-route-not-drawn",
                summary="a negotiating route group is carried in the Event and never drawn, because "
                "the schema calls it transitory",
            ),
            Limitation(
                id="no-aircraft-entity",
                summary="no Entity is made and no Event has a geometry: a flight plan is not an "
                "observed aircraft",
            ),
            Limitation(
                id="message-time-required",
                summary="a message without `timestamp`, which the schema allows, needs "
                "`FixmAdapter(as_of=AsOf(instant, basis))` and is otherwise refused; no other time "
                "stands in",
            ),
            Limitation(
                id="identity-without-a-gufi",
                summary="a message that states no GUFI is keyed on its own message identifier, so "
                "two such messages about one flight do not correlate",
            ),
            Limitation(
                id="updates-not-merged",
                summary="each message is translated alone: an update states only what changed, a "
                "nilled item is listed and not deleted from an earlier plan, and a cancellation "
                "removes no PlanObject",
            ),
            Limitation(
                id="constraints-in-the-residual",
                summary="route constraints, planned speed and level changes, climb and descent "
                "profiles, elapsed times and weather at a point are carried only in the residual; "
                "`constraints` counts the first",
            ),
            Limitation(
                id="metric-flight-level",
                summary="a flight level in tens of metres (SM) has no unit in the CDM and is not "
                "converted: the waypoint has no vertical and the block states the level",
            ),
            Limitation(
                id="template-rules-not-run",
                summary="the message templates are not validated at run time: a message that omits an "
                "item its template requires is read when the reading does not need it",
            ),
            Limitation(
                id="synthetic-fixtures-only",
                summary="every fixture is synthetic, written from the pinned schema; the publisher's "
                "examples prove the schema closure outside the repository and are not part of it",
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

    #: The ledger. The whole message is the Event's residual, so every leaf binds there; the items
    #: whose loss would change what the message says bind to the typed block too.
    MAPPINGS = {
        **{
            f"{ROOT}.{path}": (
                Mapping(to=f"event:residual.data.message.{path}", kind="residual"),
                Mapping(to=f"event:payload.fixm.{field}"),
            )
            for path, field in (
                ("ffice:type", "message_type"),
                ("ffice:flight.fx:flightIdentification.fx:gufi.#text", "gufi.value"),
                ("ffice:flight.fx:flightIdentification.fx:gufiLegacy.#text", "gufi.value"),
                (
                    "ffice:flight.fx:flightIdentification.fx:aircraftIdentification",
                    "aircraft_identification",
                ),
            )
        },
        ROOT: Mapping(to="event:residual.data.message", kind="residual"),
    }

    def __init__(
        self,
        clock: times.Clock | None = None,
        *,
        synthetic: bool = True,
        as_of: AsOf | None = None,
    ) -> None:
        """`as_of` is the instant a message without a `timestamp` was sent at, and where the caller
        has it from. A message that states its own time keeps it."""
        super().__init__(clock, synthetic=synthetic)
        if as_of is not None and not isinstance(as_of, AsOf):
            raise TypeError("as_of must be an AsOf(instant, basis)")
        self._as_of = as_of

    def detect(self, raw: bytes | dict) -> bool | None:
        """The root element and its namespace only."""
        try:
            twin = raw if isinstance(raw, dict) else twin_of(self._octets(raw))
        except (ValueError, TypeError):
            return False
        elements = [key for key in twin if isinstance(key, str) and ":" in key]
        return elements == [ROOT]

    @staticmethod
    def _octets(raw: Any) -> bytes | str:
        if isinstance(raw, (bytes, bytearray, memoryview)):
            return bytes(raw)
        if isinstance(raw, str):
            return raw
        raise FixmRefused(
            "unsupported-input", "a document is handed over as its XML or as its parsed twin"
        )

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One message -> [its Event, then a PlanObject per drawn route group in the order
        `GROUPS`]."""
        if isinstance(raw, dict):
            _check_twin(raw)
            twin = raw
        else:
            twin = twin_of(self._octets(raw))
        root, beside = _root_of(twin)
        _known_root(root)
        message = twin[root]
        if not isinstance(message, dict):
            raise FixmRefused("bad-structure", "the root element states nothing")
        kind, basis = _message_type(message)
        nils = _nil_items(message)
        flight = _object(message, "ffice:flight")
        if flight is None and kind != "SUBMISSION_RESPONSE":
            raise FixmRefused("no-flight", f"a {kind} states no ffice:flight")
        flight = flight or {}
        sent = _time(message, "ffice:timestamp")
        observed = sent or (self._as_of.instant if self._as_of else None)
        if observed is None:
            raise FixmRefused(
                "no-message-time",
                "the message states no ffice:timestamp; the caller states the instant with "
                "FixmAdapter(as_of=AsOf(instant, basis)), and no other time stands in",
            )
        groups = _object(flight, "fx:routeTrajectoryGroup") or {}
        stated = [(name, node) for name in GROUPS if (node := _object(groups, f"fx:{name}"))]
        block = self._block(message, flight, kind, basis, sent)
        block.nil_items = [
            NilItem(path=path, meaning=NIL_MEANING.get(kind, "not-defined")) for path in nils
        ]
        key = (block.gufi.value if block.gufi else block.unique_message_identifier or "").lower()
        notes = [T_IDENTITY[block.flight_key], self._time_note(sent)]
        stamp = self.source_ref().model_copy(
            update={
                "original_id": block.unique_message_identifier,
                "observed_at": observed,
                "transformations": notes,
            }
        )
        correlated = [SourceId(system=GUFI_SYSTEM, external_id=key)] if block.gufi else []
        plans = []
        for name, node in stated:
            route = _route_group(name, node)
            route.no_plan_object, route.no_plan_object_at = _why_no_plan_object(route)
            if route.no_plan_object is None:
                plan = self._plan(block, route, node, key, stamp, observed, correlated)
                route.plan_object_id = plan.object_id
                plans.append(plan)
            block.routes.append(route)
        return [
            self._event(block, message, beside, key, stamp, observed, correlated),
            *plans,
        ]

    def _time_note(self, sent: _dt.datetime | None) -> str:
        if sent is not None:
            return T_OBSERVED
        assert self._as_of is not None
        return f"observed_at: the message states no timestamp; the caller's as-of context: {self._as_of.basis}"

    @staticmethod
    def _block(
        message: dict, flight: dict, kind: str, basis: str, sent: _dt.datetime | None
    ) -> FlightBlock:
        identification = _object(flight, "fx:flightIdentification") or {}
        gufi = _gufi(identification)
        own = _text(message, "ffice:uniqueMessageIdentifier")
        referenced = _text(message, "ffice:referencedMessageIdentifier")
        own = None if own is None else _uuid4(own, "ffice:uniqueMessageIdentifier")
        if gufi is None and own is None:
            raise FixmRefused(
                "no-identity",
                "the message states neither a GUFI nor a unique message identifier; a call sign is "
                "never used as one",
            )
        iata = _object(identification, "fx:iataFlightDesignator")
        operator = _object(flight, "fx:operator") or {}
        rules, extended = _core_or_extended(
            flight, "fx:flightRulesCategory", "fficebugfix:flightRulesCategory"
        )
        if rules is not None and rules not in FLIGHT_RULES:
            raise FixmRefused("bad-enumeration", "flightRulesCategory is not a value the schema lists")
        emergency = _object(flight, "fx:emergency")
        return FlightBlock(
            contract="fixm-flight/1",
            message_type=kind,
            message_type_basis=basis,
            unique_message_identifier=own,
            referenced_message_identifier=None
            if referenced is None
            else _uuid4(referenced, "ffice:referencedMessageIdentifier"),
            message_time=sent,
            originator=_party(_object(message, "ffice:originator")),
            operator_flight_plan_version=_count(message, "ffice:operatorFlightPlanVersion"),
            respond_by=_time(message, "ffice:respondByLimit"),
            statuses=_statuses(message),
            flight_key="uniqueMessageIdentifier"
            if gufi is None
            else ("gufiLegacy" if gufi.legacy else "gufi"),
            gufi=gufi,
            aircraft_identification=_token(identification, "fx:aircraftIdentification"),
            aircraft_identification_previous=_token(
                identification, "fx:aircraftIdentificationPrevious"
            ),
            iata_flight_designator=None
            if iata is None
            else IataDesignator(
                operator=_token(iata, "fx:iataOperatorCode"),
                flight_number=_token(iata, "fx:flightNumber"),
                suffix=_token(iata, "fx:operationalSuffix"),
            ),
            flight_rules=rules,
            flight_rules_basis=None
            if rules is None
            else ("bug-fix extension" if extended else "fx:flightRulesCategory"),
            flight_type=_token(flight, "fx:flightType", FLIGHT_TYPES),
            special_handling=(_text(flight, "fx:specialHandling") or "").split(),
            operator=_token(operator, "fb:designatorIcao"),
            remarks=_text(flight, "fx:remarks"),
            aircraft=_aircraft(_object(flight, "fx:aircraft")),
            departure=_departure(_object(flight, "fx:departure")),
            arrival=_arrival(_object(flight, "fx:arrival")),
            en_route_alternates=_aerodromes(
                _object(flight, "fx:enRoute") or {}, "fx:alternateAerodrome"
            ),
            emergency=None
            if emergency is None
            else Emergency(
                phase=_token(emergency, "fx:phase", tuple(EMERGENCY_SEVERITY)),
                description=_text(emergency, "fx:emergencyDescription"),
            ),
            radio_communication_failure=None
            if _object(flight, "fx:radioCommunicationFailure") is None
            else True,
        )

    def _event(
        self, block: FlightBlock, message: dict, beside: dict, key: str, stamp, observed, correlated
    ) -> Event:
        external = key
        if block.gufi is not None:
            own = block.unique_message_identifier
            external += "#" + (own.lower() if own else f"{block.message_type}@{times.render(observed)}")
        severity = Severity.INFO
        if block.emergency is not None:
            severity = EMERGENCY_SEVERITY.get(block.emergency.phase or "", Severity.WARNING)
        elif block.radio_communication_failure:
            severity = Severity.ADVISORY
        return Event(
            source=stamp,
            source_ids=[SourceId(system=SYSTEM, external_id=external), *correlated],
            event_id=ids.derive(SYSTEM, external, kind="event"),
            event_type=EventType.PLAN_INJECT
            if block.message_type in PLAN_MESSAGES
            else EventType.STATUS_CHANGE,
            severity=severity,
            payload={"fixm": block.model_dump(mode="json", exclude_none=True)},
            observed_at=observed,
            received_at=self.now(),
            residual=Residual(
                namespace=FORMAT_NAME,
                data={"message": message, **({"beside_root": beside} if beside else {})},
            ),
        )

    @staticmethod
    def _plan(
        block: FlightBlock, route: RouteGroup, node: dict, key: str, stamp, observed, correlated
    ) -> PlanObject:
        external = f"{key}#{route.group}"
        party = block.originator
        if route.group == "agreed" and party is not None:
            # The schema defines `agreed` as one provider's agreement, so two providers' routes for
            # one flight are two objects.
            external += f"#{party.identifier_domain or ''}:{party.identifier or party.name}"
        plan_block = PlanBlock(
            contract="fixm-route/1",
            group=route.group,
            message_type=block.message_type,
            unique_message_identifier=block.unique_message_identifier,
            operator_flight_plan_version=block.operator_flight_plan_version,
            gufi=block.gufi.value if block.gufi else None,
            aircraft_identification=block.aircraft_identification,
            flight_rules=block.flight_rules,
            route_text=route.route_text,
            airac_reference=route.airac_reference,
            cruising_speed=route.cruising_speed,
            cruising_level=route.cruising_level,
            total_estimated_elapsed_time=route.total_estimated_elapsed_time,
        )
        drawn = _drawn_route(route, plan_block)
        preliminary = " (preliminary)" if block.message_type == "PRELIMINARY_FLIGHT_PLAN" else ""
        return PlanObject(
            source=stamp.model_copy(
                update={"transformations": [*stamp.transformations, T_ROUTE, T_LEVEL]}
            ),
            source_ids=[SourceId(system=SYSTEM, external_id=external), *correlated],
            object_id=ids.derive(SYSTEM, external, kind="plan_object"),
            object_type=ObjectType.ROUTE,
            label=f"{block.aircraft_identification or 'flight'} {route.group}{preliminary}",
            geometry={
                "type": "LineString",
                "coordinates": [[w.position.lon, w.position.lat] for w in drawn.waypoints],
            },
            validity=TemporalValidity(observed_at=observed),
            route=drawn,
            residual=Residual(namespace=FORMAT_NAME, data={"group": node}),
        )
