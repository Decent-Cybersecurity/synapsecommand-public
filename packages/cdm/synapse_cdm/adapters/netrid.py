"""`netrid`, #51 in the ordinal table: InterUSS remote ID display data -> CDM, ingest only.

WHAT IS READ, AND WHAT IS NOT CLAIMED
-------------------------------------
One response payload of the "Remote ID Display Data Observation" interface, version 0.3.0, as
InterUSS publishes it under the Apache License 2.0 in `interuss/automated_testing_interfaces` at
commit 1d90915b74e6259299465aba6266db1d84133020 (`rid/v1/observation.yaml` and the
`rid/v1/commons.yaml` it refers to). A remote ID display provider answers it with what a user of
that provider sees. The interface was written for automated tests of display providers.

NOTHING HERE IS A CLAIM ABOUT ASTM F3411. That standard is sold, is not held, and was not read, and
the unofficial API definition that follows it states no licence, so neither is a source of this
module. What service providers and display providers send each other is another interface and is not
read. A flight whose `current_state` holds a position is refused for that reason: version 0.3.0
states the position beside `current_state`, and its own text plans to move it in a later version. The
licence reading is `fixtures/netrid/spec/netrid_terms.json`.

`to_cdm` takes the response body's octets (UTF-8 JSON) or the parsed object as a `dict`. There is no
network call, no polling, no token and no base URL: fetching is the caller's.

THE TWO RESPONSES
-----------------
- `GetDisplayDataResponse` (`flights`, `clusters`): one `Entity` for each flight, in list order,
  then one ANNOTATION `PlanObject` for each cluster, in list order. A cluster is an area holding a
  stated number of flights whose positions the provider withholds; it names no aircraft, so it is
  never an Entity.
- `GetDetailsResponse` (`operator`, `uas`): one `Entity`. The response names neither its flight nor
  an instant, so both are the caller's to give, `NetridAdapter(flight_id=..., as_of=AsOf(...))`:
  the id is the one that was put in the request path. Without them it is refused. Nothing is joined:
  the Entity shares its `entity_id` with the flight's own because both derive from one identifier.

The two are told apart by their members. A document with members of both, or of neither (an empty
object is a valid instance of either), is refused.

PERSONAL DATA
-------------
The operator's identifier, location and altitude and the aircraft's identifier are personal data or
lead to a person. They are kept verbatim in the residual of the details Entity and nowhere else: in
no typed field, no attribute, no source id and no refusal message.

TIME
----
`current_state.timestamp` is when the display provider generated the message, not when the position
was measured; the interface bounds the difference by `timestamp_accuracy`. It is `valid_from`. It is
optional, and its grammar is not stated, so what is read is an RFC 3339 date-time with an explicit
offset. A flight without one needs the caller's `AsOf` or the response is refused; the injected
clock never stands in.

HEIGHT
------
A position may state three heights. `alt` is metres above the WGS 84 ellipsoid, which is what
`Position.alt_m` means. Without it, `msl_alt` against EGM96 or EGM2008 is a height above mean sea
level, and without that a `height` above ground level is a height above ground; either lands in
`Position.vertical`, as stated and with no `alt_m`. A height above the takeoff location, and a mean
sea level height against `W84`, `Other` or no datum, has no CDM reference and stays in the residual
and in `attributes.reported`. Nothing is converted.

NO VALUE
--------
Absent and null are two facts and both are kept: a null optional member reads as unknown and is
named in `attributes.null_fields`, an absent one is not named, and the residual holds the flight as
it was stated. A default the interface declares (0 metres, `HAUnknown`) is never filled in.
Four numbers are read as no value, because the publisher's own evaluator of this interface's
responses reads them so: speed 255, vertical speed 63, track 361 and height -1000. The interface
definition itself names no such number, `alt` has none, and an `alt` is always carried as stated.

RECENT PATHS ARE NOT A TRACK
----------------------------
`recent_paths` holds positions with no instants. A CDM `Track` sample needs one, and the `legion`
rule that makes a list a Track rests on each result stating its own, so the paths stay in the
residual, counted in `attributes.reported`.
"""

from __future__ import annotations

import copy
import datetime as _dt
import json
import math
import re
from typing import Any

from synapse_cdm import ids
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.enums import (
    Affiliation,
    EntityType,
    ObjectType,
    PositionSource,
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
    Entity,
    Kinematics,
    OperationalStatus,
    PlanObject,
    Position,
    Residual,
    TemporalValidity,
)
from synapse_cdm.symbology import sidc_from_affiliation

#: `source.system` and the source-id system of a flight id. One token.
SYSTEM = "NETRID"

FORMAT_NAME = "InterUSS Remote ID Display Data Observation"
FORMAT_VERSION = "0.3.0 (interuss/automated_testing_interfaces commit 1d90915b74e6)"

#: Bounds. Implementation caps, each with its basis in the declaration below.
MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_DEPTH = 96
MAX_OBJECTS = 10_000
#: The members of a response that are neither list are carried on every object of it, so their size
#: times the object count is bounded too, in characters of compact JSON.
MAX_CARRIED_COPY_CHARS = 16 * 1024 * 1024

#: The numbers read as "no value", by member name. See NO VALUE in the module docstring.
SPECIAL_SPEED = 255
SPECIAL_VERTICAL_SPEED = 63
SPECIAL_TRACK = 361
SPECIAL_HEIGHT = -1000

# ------------------------------------------------------------------ the interface's members
#
# Member names, types, bounds and enumeration values of the two pinned files, and nothing else of
# them. `fixtures/netrid/spec/netrid_pin.json` cites the line of each schema; the tests hold the
# two tables to each other.

ENUMERATIONS: dict[str, tuple[str, ...]] = {
    "AltitudeReference": ("W84", "EGM96", "EGM2008", "Other"),
    "RIDHeight.reference": ("TakeoffLocation", "GroundLevel"),
    "RIDOperationalStatus": (
        "Undeclared", "Ground", "Airborne", "Emergency", "RemoteIDSystemFailure",
    ),
    "HorizontalAccuracy": (
        "HAUnknown", "HA10NMPlus", "HA10NM", "HA4NM", "HA2NM", "HA1NM", "HA05NM", "HA03NM",
        "HA01NM", "HA005NM", "HA30m", "HA10m", "HA3m", "HA1m",
    ),
    "VerticalAccuracy": (
        "VAUnknown", "VA150mPlus", "VA150m", "VA45m", "VA25m", "VA10m", "VA3m", "VA1m",
    ),
    "SpeedAccuracy": ("SAUnknown", "SA10mpsPlus", "SA10mps", "SA3mps", "SA1mps", "SA03mps"),
    "UAType": (
        "NotDeclared", "Aeroplane", "Helicopter", "Gyroplane", "VTOL", "HybridLift", "Ornithopter",
        "Glider", "Kite", "FreeBalloon", "CaptiveBalloon", "Airship", "FreeFallOrParachute",
        "Rocket", "TetheredPoweredAircraft", "GroundObstacle", "Other",
    ),
    "OperatorAltitude.altitude_type": ("Takeoff", "Dynamic", "Fixed"),
    "UAClassificationEU.category": ("EUCategoryUndefined", "Open", "Specific", "Certified"),
    "UAClassificationEU.class": (
        "EUClassUndefined", "Class0", "Class1", "Class2", "Class3", "Class4", "Class5", "Class6",
    ),
}

_LATITUDE = ("number", -90, 90, None)
_LONGITUDE = ("number", -180, 180, None)
_ANY_NUMBER = ("number", None, None, None)

#: schema -> member -> what the member holds: `("text",)`, `("enum", <enumeration>)`,
#: `("number", low, high, special)`, `("count",)`, `("object", <schema>)`, `("list", <schema>)`.
MEMBERS: dict[str, dict[str, tuple]] = {
    "Flight": {
        "id": ("text",),
        "aircraft_type": ("enum", "UAType"),
        "current_state": ("object", "CurrentState"),
        "most_recent_position": ("object", "Position"),
        "recent_paths": ("list", "Path"),
    },
    "CurrentState": {
        "timestamp": ("text",),
        "timestamp_accuracy": ("number", 0, None, None),
        "operational_status": ("enum", "RIDOperationalStatus"),
        "track": ("number", 0, 360, SPECIAL_TRACK),
        "speed": ("number", 0, None, SPECIAL_SPEED),
        "speed_accuracy": ("enum", "SpeedAccuracy"),
        "vertical_speed": ("number", None, None, SPECIAL_VERTICAL_SPEED),
    },
    "Position": {
        "lat": _LATITUDE,
        "lng": _LONGITUDE,
        "alt": _ANY_NUMBER,
        "accuracy_h": ("enum", "HorizontalAccuracy"),
        "accuracy_v": ("enum", "VerticalAccuracy"),
        "msl_alt": ("object", "MSLAltitude"),
        "height": ("object", "RIDHeight"),
    },
    "MSLAltitude": {"meters": _ANY_NUMBER, "reference_datum": ("enum", "AltitudeReference")},
    "RIDHeight": {
        "distance": ("number", None, None, SPECIAL_HEIGHT),
        "reference": ("enum", "RIDHeight.reference"),
    },
    "Path": {"positions": ("list", "Position")},
    "Cluster": {
        "corners": ("list", "Position"),
        "area_sqm": _ANY_NUMBER,
        "number_of_flights": ("count",),
    },
    "GetDetailsResponse": {"operator": ("object", "Operator"), "uas": ("object", "UAS")},
    "Operator": {
        "id": ("text",),
        "location": ("object", "LatLngPoint"),
        "altitude": ("object", "OperatorAltitude"),
    },
    "LatLngPoint": {"lat": _LATITUDE, "lng": _LONGITUDE},
    "OperatorAltitude": {
        "altitude": _ANY_NUMBER,
        "altitude_type": ("enum", "OperatorAltitude.altitude_type"),
    },
    "UAS": {"id": ("text",), "eu_classification": ("object", "UAClassificationEU")},
    "UAClassificationEU": {
        "category": ("enum", "UAClassificationEU.category"),
        "class": ("enum", "UAClassificationEU.class"),
    },
}

REQUIRED: dict[str, tuple[str, ...]] = {
    "Flight": ("id",),
    "Position": ("lat", "lng"),
    "RIDHeight": ("distance", "reference"),
    "Path": ("positions",),
    "Cluster": ("corners", "area_sqm", "number_of_flights"),
    "LatLngPoint": ("lat", "lng"),
}

DISPLAY_MEMBERS = ("flights", "clusters")
DETAILS_MEMBERS = ("operator", "uas")

#: A position under `current_state` marks a payload of another interface or a later version. Read as
#: a member nobody named, it would leave an aircraft without a position and say nothing.
MISPLACED_POSITION = ("position", "most_recent_position")

#: RFC 3339 with seconds and an explicit offset. Digits past the sixth are cut by the parse, and
#: the CDM renders three. The hour is bounded here because some Python versions read 24:00:00 as the
#: next day.
TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T([01][0-9]|2[0-3]):[0-9]{2}:[0-9]{2}(\.[0-9]{1,9})?"
    r"(Z|[+-][0-9]{2}:[0-9]{2})"
)

#: The mean sea level datums the CDM's MSL names (a geoid model). `W84` is an ellipsoid and `Other`
#: is unnamed, so neither is a mean sea level height the CDM can state.
GEOID_DATUMS = ("EGM96", "EGM2008")

T_INSTANT = (
    "flights[*].current_state.timestamp: the RFC 3339 date-time is converted to UTC and rendered "
    "with three decimals, cutting any further digits"
)
T_SPECIAL = (
    "flights[*]: a speed of 255, a vertical speed of 63, a track of 361 or a height of -1000 is "
    "read as no value, as the publisher's evaluator of this interface reads it, and becomes an "
    "absent field; the residual keeps the number"
)
T_CLUSTER = (
    "clusters[*].corners: the two opposite corners are drawn as the closed rectangle they bound; "
    "a height a corner states stays in the residual"
)


class NetridRefused(ValueError):
    """A response this module will not translate. `code` names the rule; the text names the member
    that broke it and never quotes a value, because a value may be personal data."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"{code}: {text}")
        self.code = code

    def __reduce__(self):
        # Pickling round-trips through the conformance suite's worker process.
        return (_rebuild_refusal, (self.code, str(self)))


def _rebuild_refusal(code: str, message: str) -> NetridRefused:
    refusal = NetridRefused(code, "")
    refusal.args = (message,)
    return refusal


# ------------------------------------------------------------------ octets to a document


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict:
    seen: dict[str, Any] = {}
    for key, value in pairs:
        if key in seen:
            # json.loads would silently keep the last one, which is a value lost unseen.
            raise NetridRefused("duplicate-key", "an object states one member twice")
        seen[key] = value
    return seen


def _no_constant(_token: str) -> Any:
    raise NetridRefused(
        "non-finite-number", "the text holds NaN or Infinity, which JSON does not define"
    )


def parse_document(octets: bytes) -> Any:
    """The octets as one JSON document: UTF-8, no duplicate member, no NaN or Infinity. The depth
    bound has already been enforced on the octets by the base class's wrapper."""
    try:
        text = octets.decode("utf-8")
    except UnicodeDecodeError:
        raise NetridRefused("not-utf-8", "the octets are not UTF-8") from None
    try:
        return json.loads(text, object_pairs_hook=_no_duplicate_keys, parse_constant=_no_constant)
    except NetridRefused:
        raise
    except ValueError:
        raise NetridRefused("not-json", "the octets are not one complete JSON document") from None


def _utf8(text: str) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _finite(value: Any) -> bool:
    """A JSON number a CDM field can hold: an int or a float, never a bool, and finite as a float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except OverflowError:
        return False


def _json_values_only(document: dict) -> None:
    """Refuse what a JSON document cannot state -- a key that is not text, a tuple, bytes, a
    non-finite number, a lone surrogate -- anywhere, members the interface does not name included.
    Iterative, so a deep payload cannot exhaust the stack here. No path is named: an unnamed member's
    name is the sender's text."""
    pending: list[Any] = [document]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                if not isinstance(key, str):
                    raise NetridRefused("not-json-value", "a member's name is not text")
                if not _utf8(key):
                    raise NetridRefused("not-unicode", "a member's name is not valid Unicode")
                pending.append(value)
        elif isinstance(node, list):
            pending.extend(node)
        elif isinstance(node, str):
            if not _utf8(node):
                raise NetridRefused("not-unicode", "a text value is not valid Unicode")
        elif node is not None and not isinstance(node, bool) and not _finite(node):
            raise NetridRefused("not-json-value", "a value is not a finite number or a JSON value")


# ------------------------------------------------------------------ the interface's grammar


class _Found:
    """What one element left unsaid, by member path without indices: the members it stated as null,
    the ones the interface does not name, and the ones holding a number read as no value."""

    def __init__(self) -> None:
        self.null: set[str] = set()
        self.unknown: set[str] = set()
        self.special: set[str] = set()


def _check(node: Any, schema: str, where: str, shape: str, found: _Found) -> None:
    """Hold one object to its schema. `where` is the path with indices, for a refusal; `shape` the
    same path without them, for the three lists."""
    if not isinstance(node, dict):
        raise NetridRefused("wrong-type", f"{where} is not an object")
    for key in REQUIRED.get(schema, ()):
        if node.get(key) is None:
            raise NetridRefused(
                "missing-member", f"{where}.{key} is required and is absent or null"
            )
    for key, value in node.items():
        at = f"{shape}.{key}" if shape else key
        holds = MEMBERS[schema].get(key)
        if holds is None:
            found.unknown.add(at)
        elif value is None:
            found.null.add(at)
        else:
            _check_value(value, holds, f"{where}.{key}", at, found)


def _check_value(value: Any, holds: tuple, where: str, shape: str, found: _Found) -> None:
    kind = holds[0]
    if kind == "object":
        _check(value, holds[1], where, shape, found)
    elif kind == "list":
        if not isinstance(value, list):
            raise NetridRefused("wrong-type", f"{where} is not an array")
        for index, item in enumerate(value):
            _check(item, holds[1], f"{where}[{index}]", f"{shape}[*]", found)
    elif kind == "text":
        if not isinstance(value, str):
            raise NetridRefused("wrong-type", f"{where} is not text")
    elif kind == "enum":
        if not isinstance(value, str) or value not in ENUMERATIONS[holds[1]]:
            raise NetridRefused(
                "unknown-enumeration-value",
                f"{where} is not one of the {len(ENUMERATIONS[holds[1]])} values the interface "
                "lists",
            )
    elif not _finite(value):
        raise NetridRefused("wrong-type", f"{where} is not a number")
    elif kind == "count":
        if value < 1 or value != int(value):
            raise NetridRefused("out-of-range", f"{where} is not a whole number of at least 1")
    else:
        _, low, high, special = holds
        if special is not None and value == special:
            found.special.add(shape)
        elif (low is not None and value < low) or (high is not None and value > high):
            raise NetridRefused("out-of-range", f"{where} is outside the interface's bounds")
        elif high == 360 and value == 360:
            raise NetridRefused(
                "out-of-range", f"{where} is 360; the interface's track is below 360"
            )


def _instant(text: str, where: str) -> _dt.datetime:
    if TIMESTAMP.fullmatch(text) is None:
        raise NetridRefused(
            "bad-timestamp",
            f"{where} is not an RFC 3339 date-time with seconds and an explicit offset; an instant "
            "without an offset is refused, never assumed UTC",
        )
    try:
        return _dt.datetime.fromisoformat(text).astimezone(_dt.timezone.utc)
    except (ValueError, OverflowError):
        raise NetridRefused("bad-timestamp", f"{where} is not a calendar instant") from None


# ------------------------------------------------------------------ one flight's readings


def _stated(node: dict, key: str, special: float | None = None) -> Any:
    """The member's value, or None when it is absent, null or the number read as no value."""
    value = node.get(key)
    return None if special is not None and value == special else value


def _vertical(position: dict) -> tuple[VerticalPosition | None, str]:
    """The one height the CDM can state, and which of the three it is."""
    alt = position.get("alt")
    if alt is not None:
        return (
            VerticalPosition(value=alt, unit=VerticalUnit.METRES, reference=VerticalReference.HAE),
            "alt, metres above the WGS 84 ellipsoid",
        )
    msl = position.get("msl_alt") or {}
    if msl.get("meters") is not None and msl.get("reference_datum") in GEOID_DATUMS:
        return (
            VerticalPosition(
                value=msl["meters"], unit=VerticalUnit.METRES, reference=VerticalReference.MSL
            ),
            f"msl_alt, metres above mean sea level by {msl['reference_datum']}; the response "
            "states no alt, and nothing is converted to the ellipsoid",
        )
    height = position.get("height") or {}
    distance = _stated(height, "distance", SPECIAL_HEIGHT)
    if distance is not None and height["reference"] == "GroundLevel":
        return (
            VerticalPosition(
                value=distance, unit=VerticalUnit.METRES, reference=VerticalReference.AGL
            ),
            "height above ground level, metres; the response states no alt and no usable msl_alt",
        )
    return None, "none: the response states no height the CDM has a reference for"


def _position(position: dict | None) -> tuple[Position | None, str]:
    if position is None:
        return None, "none: the response states no position"
    vertical, basis = _vertical(position)
    on_ellipsoid = vertical is not None and vertical.reference is VerticalReference.HAE
    return (
        Position(
            lat=position["lat"],
            lon=position["lng"],
            alt_m=vertical.value if on_ellipsoid else None,
            position_source=PositionSource.UNKNOWN,
            accuracy_m=None,
            vertical=vertical,
        ),
        basis,
    )


def _reported(flight: dict) -> dict[str, Any]:
    """The readings with no typed CDM field, null where the response states none."""
    state = flight.get("current_state") or {}
    position = flight.get("most_recent_position") or {}
    msl = position.get("msl_alt") or {}
    height = position.get("height") or {}
    paths = flight.get("recent_paths") or []
    return {
        "aircraft_type": flight.get("aircraft_type"),
        "timestamp_accuracy_s": state.get("timestamp_accuracy"),
        "speed_accuracy": state.get("speed_accuracy"),
        "horizontal_accuracy": position.get("accuracy_h"),
        "vertical_accuracy": position.get("accuracy_v"),
        "msl_altitude_m": msl.get("meters"),
        "msl_reference_datum": msl.get("reference_datum"),
        "height_m": _stated(height, "distance", SPECIAL_HEIGHT),
        "height_reference": height.get("reference"),
        "recent_path_count": len(paths),
        "recent_position_count": sum(len(path["positions"]) for path in paths),
    }


def _rectangle(corners: list[dict], where: str) -> tuple[dict, str]:
    """The box two opposite corners bound, as a GeoJSON polygon, and its text key."""
    (lat1, lon1), (lat2, lon2) = ((float(c["lat"]), float(c["lng"])) for c in corners)
    south, north = sorted((lat1, lat2))
    west, east = sorted((lon1, lon2))
    if south == north or west == east:
        raise NetridRefused("cluster-without-area", f"{where}.corners bound no area")
    if east - west >= 180:
        raise NetridRefused(
            "cluster-box-ambiguous",
            f"{where}.corners are 180 degrees of longitude or more apart, and the interface does "
            "not say on which side of the earth the box lies",
        )
    ring = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    return {"type": "Polygon", "coordinates": [ring]}, f"{lat1},{lon1},{lat2},{lon2}"


_CAP = "This is an IMPLEMENTATION CAP and is NOT the format's normative maximum."


class NetridAdapter(Adapter):
    """InterUSS remote ID display data -> CDM. One response per call, as octets or a `dict`.
    `synthetic` defaults to True; a caller translating a real response passes False."""

    name = "netrid"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `OPEN`: the interface definition is under the Apache License 2.0, by its own repository's
    #: licence file and the publisher's contribution terms (`fixtures/netrid/spec/
    #: netrid_terms.json`).
    metadata = AdapterMetadata(
        id="netrid",
        name="InterUSS remote ID display data translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.OPEN,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter netrid` reports `translate`, `schema` and `provenance` "
            "PASS on every fixture, which carries L1 to L3, and its `lossless` column rests on the "
            "path-bound ledger (`MAPPINGS` declared) with no LOST leaf. L4 is NOT declared: this "
            "adapter is ingest-only, so the roundtrip check is inapplicable rather than passed. "
            "Every fixture is synthetic; no display provider's response is part of the evidence.",
            external_exercise=None,
        ),
        claim_status=ClaimStatus.VERIFIED,
        claim_external_system=None,
        profiles=[],
        capabilities=Capabilities(
            wire=True,
            directions_exercised=["ingest"],
            message_types=[
                "GetDisplayDataResponse (GET /display_data): one Entity per flight and one "
                "ANNOTATION PlanObject per cluster",
                "GetDetailsResponse (GET /display_data/{id}): one Entity, under the caller's "
                "flight id and as-of instant",
            ],
            limits=Limits(
                max_input_bytes=MAX_INPUT_BYTES,
                max_depth=MAX_DEPTH,
                max_objects=MAX_OBJECTS,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_decompressed_bytes": "this adapter accepts no compressed payload; HTTP "
                    "content encoding is the caller's to undo, so there is no expansion to bound",
                    "max_parse_seconds": "no wall-clock bound is enforced: this module reads no "
                    "clock, and the byte, depth, object and carried-copy bounds make every walk "
                    "linear in a bounded input; the conformance suite's worker kills a decode "
                    "that overruns its deadline",
                },
                declared_because={
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "The interface states no maximum response size. A flight with a "
                            "minute of recent positions is about 10 kB, so 16 MiB (16 777 216 "
                            "octets, `MAX_INPUT_BYTES`, `adapters/netrid.py`) holds more than a "
                            "thousand of them. " + _CAP
                        ),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time (`adapter.py`, "
                            "`_bind_input_bound`), so the octets are measured and refused "
                            "before this module decodes anything"
                        ),
                        test=(
                            "tests/test_cdm_input_bounds.py::"
                            "test_every_adapter_refuses_one_octet_over_its_declared_bound"
                        ),
                    ),
                    "max_depth": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "A response nests eight containers (a height in a position of a "
                            "recent path); a member the interface does not name can add more. 96 "
                            "(`MAX_DEPTH`) follows the repository's rule of at least eight times "
                            "the deepest JSON document shipped beside the fixtures, a golden that "
                            "nests ten, rounded up. " + _CAP
                        ),
                        enforced_at=(
                            "the base class: `Adapter.__init_subclass__`'s wrapper calls "
                            "`adapter.enforce_depth_bound` on the octets and on a parsed object "
                            "before this class's `to_cdm` runs"
                        ),
                        test=(
                            "tests/test_cdm_parser_safety.py::"
                            "test_the_json_adapters_declare_a_depth_bound_and_refuse_a_document_past_it"
                        ),
                    ),
                    "max_objects": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "One object per flight and one per cluster. The interface states no "
                            "maximum; 10 000 (`MAX_OBJECTS`) is far above what one view shows. "
                            + _CAP
                        ),
                        enforced_at=(
                            "`to_cdm`, before any flight or cluster is read: the lengths of the "
                            "two lists are added and compared, refused `too-many-objects`"
                        ),
                        test=(
                            "tests/test_cdm_netrid_adapter.py::"
                            "test_max_objects_admits_the_bound_and_refuses_one_past"
                        ),
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "the residual of each object holds its own flight or cluster whole, and every "
                "member of the response beside the two lists, so a member the interface does not "
                "name is kept at its own path; the names inside a flight are also listed at "
                "`attributes.unknown_keys`. A response with no flight and no cluster yields no "
                "object to keep one on"
            ),
        ),
        limitations=[
            Limitation(
                id="not-astm-f3411",
                summary="reads the InterUSS display data observation interface and claims nothing about "
                "ASTM F3411, which was not read",
            ),
            Limitation(
                id="position-beside-current-state",
                summary="a flight with a position inside `current_state` is refused, because version "
                "0.3.0 states it beside that member",
            ),
            Limitation(
                id="testing-interface",
                summary="the interface was written for automated tests of display providers, and no "
                "provider's response is part of the evidence",
            ),
            Limitation(
                id="personal-data-in-the-residual",
                summary="operator and aircraft identifiers and an operator's location and altitude "
                "stay in the residual; removing them is the caller's",
            ),
            Limitation(
                id="details-need-the-callers-context",
                summary="a details response is refused without the caller's flight id and as-of "
                "instant, because it states neither",
            ),
            Limitation(
                id="flight-without-a-timestamp",
                summary="a flight without a timestamp is refused unless the caller gives an as-of "
                "instant",
            ),
            Limitation(
                id="recent-paths-are-no-track",
                summary="no Track is made of recent paths, because their positions state no instants",
            ),
            Limitation(
                id="accuracy-categories-not-converted",
                summary="accuracy categories are carried as words, and `accuracy_m` stays null",
            ),
            Limitation(
                id="takeoff-height-has-no-reference",
                summary="a height above the takeoff location is reported and not mapped",
            ),
            Limitation(
                id="special-values-from-the-evaluator",
                summary="speed 255, vertical speed 63, track 361 and height -1000 are read as no "
                "value, as the publisher's evaluator reads them; the definition names none of them",
            ),
            Limitation(
                id="flight-id-is-the-providers",
                summary="flight ids of different display providers are neither matched nor kept apart",
            ),
            Limitation(
                id="cluster-has-no-identity",
                summary="a cluster states no identifier, so its object id does not follow it from one "
                "response to the next",
            ),
            Limitation(
                id="cluster-box",
                summary="a cluster box without area, or 180 degrees wide or more, is refused",
            ),
            Limitation(
                id="emergency-raises-no-event",
                summary="an `Emergency` status is the Entity's status and raises no Event",
            ),
            Limitation(
                id="one-response-per-call",
                summary="pagination, polling and correlation across calls are the caller's",
            ),
            Limitation(
                id="no-operational-intents",
                summary="operational intents (ASTM F3548) are another interface and are not read",
            ),
            Limitation(
                id="empty-response",
                summary="a response with no flight and no cluster yields no object, so nothing else it "
                "states is kept",
            ),
            Limitation(
                id="evidence-availability",
                summary="the evidence record for this adapter is not in the distribution, and "
                "`evidence.available` is true because every published release that carries the "
                "adapter attaches it",
            ),
        ],
        limitations_empty_reason=None,
        residual=ResidualStance.STRUCTURED,
        payload_adapter=None,
        constituents=[],
        evidence=Evidence(available=True),
    )

    TRANSFORMS: dict[str, str] = {
        "flights[*].current_state.timestamp": T_INSTANT,
        "flights[*].current_state.speed": T_SPECIAL,
        "flights[*].current_state.vertical_speed": T_SPECIAL,
        "flights[*].current_state.track": T_SPECIAL,
        "flights[*].most_recent_position.height.distance": T_SPECIAL,
        "clusters[*].corners": T_CLUSTER,
    }

    #: The ledger. Object i of the output is flight i, so a flight's leaves are held to that object
    #: and no other; the clusters follow the flights, so theirs are held by kind. Every other member
    #: is parked at its own path, which is what an undeclared leaf is held to.
    MAPPINGS = {
        "flights[*]": Mapping(to="#[*]:residual.data.flights[0]", kind="residual"),
        "clusters[_]": Mapping(to="plan_object:residual.data.clusters[0]", kind="residual"),
    }

    def __init__(
        self,
        clock=None,
        *,
        synthetic: bool = True,
        as_of: AsOf | None = None,
        flight_id: str | None = None,
    ) -> None:
        """`as_of` is the instant of a flight that states none and of a details response, with the
        reason the caller has for it; an instant the response states always wins. `flight_id` is
        the id a details response was requested with, and is read for that response only."""
        super().__init__(clock, synthetic=synthetic)
        if as_of is not None and not isinstance(as_of, AsOf):
            raise TypeError("as_of must be an AsOf(instant, basis)")
        if flight_id is not None and not (isinstance(flight_id, str) and flight_id):
            raise ValueError("flight_id must be the non-empty text the details were requested with")
        self._as_of = as_of
        self._flight_id = flight_id

    @classmethod
    def fixture_instance(cls, clock=None, *, synthetic: bool = True) -> "NetridAdapter":
        """The packaged fixtures' context: the flight the details fixture was requested with and
        the instant it was asked at. It is the context of those fixtures only."""
        return cls(
            clock,
            synthetic=synthetic,
            as_of=AsOf("2026-12-22T10:00:05Z", "the fixture set's own instant of the request"),
            flight_id="EX-RID-0001",
        )

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One response -> its objects. Refuses what it cannot read; never returns a part."""
        if isinstance(raw, (bytes, bytearray, memoryview)):
            document = parse_document(bytes(raw))
        elif isinstance(raw, dict):
            document = raw
        else:
            raise NetridRefused(
                "unsupported-input",
                "a response is handed over as its UTF-8 octets or as the parsed object; JSON text "
                "as str and other types are not read",
            )
        if not isinstance(document, dict):
            raise NetridRefused("not-an-object", "the JSON document is not an object")
        is_display = any(key in document for key in DISPLAY_MEMBERS)
        is_details = any(key in document for key in DETAILS_MEMBERS)
        if is_display and is_details:
            raise NetridRefused(
                "mixed-response", "the document has members of both responses of the interface"
            )
        if not (is_display or is_details):
            raise NetridRefused(
                "unrecognised-response",
                "the document has none of flights, clusters, operator and uas; an empty object is "
                "a valid instance of both responses and says which it is of neither",
            )
        if is_display:
            return self._display(document)
        return [self._details(document)]

    # -------------------------------------------------------------- the display data response

    def _display(self, document: dict) -> list[CDMBase]:
        for key in DISPLAY_MEMBERS:
            if document.get(key) is not None and not isinstance(document[key], list):
                raise NetridRefused("wrong-type", f"{key} is not an array")
        flights, clusters = (document.get(key) or [] for key in DISPLAY_MEMBERS)
        count = len(flights) + len(clusters)
        if count > MAX_OBJECTS:
            raise NetridRefused(
                "too-many-objects",
                f"the response holds more than max_objects = {MAX_OBJECTS} flights and clusters; "
                "refused before any is read",
            )
        _json_values_only(document)
        # Everything beside the two lists, and a list stated null or empty: kept on every object.
        rest = {k: v for k, v in document.items() if k not in DISPLAY_MEMBERS or not v}
        if len(json.dumps(rest, separators=(",", ":"))) * count > MAX_CARRIED_COPY_CHARS:
            raise NetridRefused(
                "carried-copies-too-large",
                "the members beside flights and clusters are carried on every object, and their "
                f"copies pass {MAX_CARRIED_COPY_CHARS} characters",
            )
        return [self._flight(f, i, rest) for i, f in enumerate(flights)] + [
            self._cluster(c, i, rest) for i, c in enumerate(clusters)
        ]

    def _flight(self, flight: Any, index: int, rest: dict) -> Entity:
        where = f"flights[{index}]"
        found = _Found()
        _check(flight, "Flight", where, "", found)
        flight_id = flight["id"]
        if not flight_id:
            raise NetridRefused("empty-id", f"{where}.id is empty and identifies nothing")
        state = flight.get("current_state") or {}
        if any(key in state for key in MISPLACED_POSITION):
            raise NetridRefused(
                "position-in-current-state",
                f"{where}.current_state holds a position; version 0.3.0 states it beside "
                "current_state, so this is another interface or another version",
            )
        stated_instant, chain = None, []
        if state.get("timestamp") is not None:
            instant = _instant(state["timestamp"], f"{where}.current_state.timestamp")
            stated_instant = instant
            chain.append(T_INSTANT)
            valid_from_basis = (
                "current_state.timestamp, when the display provider generated the message; the "
                "position is of that instant to within timestamp_accuracy, where one is stated"
            )
        elif self._as_of is not None:
            instant = self._as_of.instant
            chain.append(f"valid_from: the caller's as-of context: {self._as_of.basis}")
            valid_from_basis = (
                f"the flight states no timestamp; the caller's as-of context: {self._as_of.basis}"
            )
        else:
            raise NetridRefused(
                "flight-without-a-timestamp",
                f"{where} states no current_state.timestamp; the caller gives the instant, "
                "NetridAdapter(as_of=AsOf(instant, basis)), and no other time stands in",
            )
        if found.special:
            chain.append(T_SPECIAL)
        position, vertical_basis = _position(flight.get("most_recent_position"))
        speed = _stated(state, "speed", SPECIAL_SPEED)
        course = _stated(state, "track", SPECIAL_TRACK)
        climb = _stated(state, "vertical_speed", SPECIAL_VERTICAL_SPEED)
        kinematics = None
        if not (speed is None and course is None and climb is None):
            kinematics = Kinematics(speed_mps=speed, course_deg=course, climb_mps=climb)
        status = None
        if state.get("operational_status") is not None:
            status = OperationalStatus(state=state["operational_status"], namespace=FORMAT_NAME)
        obstacle = flight.get("aircraft_type") == "GroundObstacle"
        return self._entity(
            flight_id,
            instant,
            chain,
            {**rest, "flights": [flight]},
            entity_type=EntityType.FACILITY if obstacle else EntityType.PLATFORM,
            position=position,
            kinematics=kinematics,
            status=status,
            source_update={
                "original_id": flight_id,
                "record_index": index,
                "observed_at": stated_instant,
            },
            attributes={
                "entity_type_basis": (
                    "aircraft_type GroundObstacle names a fixed object"
                    if obstacle
                    else "a flight is an aircraft, whatever its aircraft_type or without one"
                ),
                "position_source_basis": (
                    "UNKNOWN: the interface does not say how a position was obtained"
                ),
                "vertical_basis": vertical_basis,
                "accuracy_basis": (
                    "accuracy_m is null: the interface states categories that bound an error and "
                    "no probability, and the CDM field is one sigma"
                ),
                "kinematics_basis": (
                    "ground speed in m/s, track in degrees east of true north, vertical speed in "
                    "m/s positive up, as stated; absent, null and a special value are unknown, "
                    "never zero"
                ),
                "valid_from_basis": valid_from_basis,
                "reported": _reported(flight),
                "recent_paths_basis": (
                    "the paths' positions state no instant, so no Track is made of them; they are "
                    "in the residual"
                ),
                "null_fields": sorted(found.null),
                "special_values": sorted(found.special),
                "unknown_keys": sorted(found.unknown),
            },
        )

    def _cluster(self, cluster: Any, index: int, rest: dict) -> PlanObject:
        where = f"clusters[{index}]"
        _check(cluster, "Cluster", where, "", _Found())
        if len(cluster["corners"]) != 2:
            raise NetridRefused("wrong-corner-count", f"{where}.corners does not hold two corners")
        geometry, corners = _rectangle(cluster["corners"], where)
        external_id = f"cluster:{index}:{corners}"
        chain, validity = [T_CLUSTER], None
        if self._as_of is not None:
            chain.append(f"validity.observed_at: the caller's as-of context: {self._as_of.basis}")
            validity = TemporalValidity(observed_at=self._as_of.instant)
        return PlanObject(
            source=self.source_ref().model_copy(
                update={"record_index": index, "transformations": chain}
            ),
            source_ids=[{"system": SYSTEM, "external_id": external_id}],
            object_id=ids.derive(SYSTEM, external_id, kind="plan_object"),
            object_type=ObjectType.ANNOTATION,
            label=None,
            geometry=geometry,
            style={},
            validity=validity,
            residual=Residual(
                namespace=FORMAT_NAME, data=copy.deepcopy({**rest, "clusters": [cluster]})
            ),
        )

    # -------------------------------------------------------------- the details response

    def _details(self, document: dict) -> Entity:
        _json_values_only(document)
        found = _Found()
        _check(document, "GetDetailsResponse", "$", "", found)
        if self._flight_id is None or self._as_of is None:
            raise NetridRefused(
                "details-without-context",
                "a details response names neither its flight nor an instant; the caller gives "
                "both, NetridAdapter(flight_id=..., as_of=AsOf(instant, basis))",
            )
        return self._entity(
            self._flight_id,
            self._as_of.instant,
            [
                "entity_id: the flight id the caller requested the details with; the response "
                "states none",
                f"valid_from: the caller's as-of context: {self._as_of.basis}",
            ],
            document,
            entity_type=EntityType.PLATFORM,
            position=None,
            kinematics=None,
            status=None,
            source_update={},
            attributes={
                "entity_type_basis": "the details of a flight; the response states no type",
                "valid_from_basis": (
                    f"the response states no instant; the caller's as-of context: "
                    f"{self._as_of.basis}"
                ),
                "personal_data_basis": (
                    "the operator and uas members are in the residual and nowhere else on this "
                    "object, because they are personal data or lead to a person"
                ),
                "null_fields": sorted(found.null),
                "unknown_keys": sorted(found.unknown),
            },
        )

    # -------------------------------------------------------------- shared

    def _entity(
        self,
        flight_id: str,
        instant: _dt.datetime,
        chain: list[str],
        residual: dict,
        *,
        entity_type: EntityType,
        position: Position | None,
        kinematics: Kinematics | None,
        status: OperationalStatus | None,
        source_update: dict,
        attributes: dict,
    ) -> Entity:
        return Entity(
            source=self.source_ref().model_copy(
                update={"transformations": chain, **source_update}
            ),
            source_ids=[{"system": SYSTEM, "external_id": flight_id}],
            entity_id=ids.derive(SYSTEM, flight_id, kind="entity"),
            entity_type=entity_type,
            affiliation=Affiliation.UNKNOWN,
            symbol=sidc_from_affiliation(Affiliation.UNKNOWN, synthetic=self._synthetic),
            position=position,
            kinematics=kinematics,
            status=status,
            valid_from=instant,
            valid_to=None,
            confidence=None,
            attributes={
                "entity_id_basis": (
                    "the flight id, which the display provider issues; it need not be the id the "
                    "remote ID system uses"
                ),
                "affiliation_basis": "UNKNOWN: the interface states no side",
                "symbol_basis": "derived from the affiliation; the interface states no symbol",
                **attributes,
            },
            residual=Residual(namespace=FORMAT_NAME, data=copy.deepcopy(residual)),
        )


__all__ = ["AsOf", "NetridAdapter", "NetridRefused", "parse_document"]
