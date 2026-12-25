"""`aixm45`, #47 in the ordinal table: AIXM 4.5 snapshot and update documents -> CDM, ingest only.

WHAT A PAYLOAD IS
-----------------
One XML document of the Aeronautical Information Exchange Model 4.5 (schema release 4.5-r2), as
EUROCONTROL publishes it (https://aixm.aero): an `AIXM-Snapshot`, the versions of features that are
valid at one instant, or an `AIXM-update`, the features that are new, changed or withdrawn from one
instant on. It is handed over as its octets or as the parsed twin `twin_of` builds. AIXM 4.5 is not
GML and has no namespace; AIXM 5 is another format (`aixm511`, `aixm52`) and is refused by name.

WHAT ONE DOCUMENT BECOMES
-------------------------
- One `Entity` per feature element, in document order, with `aixm45-feature/1` (`FeatureBlock`) in
  `attributes["aixm45"]` and the element verbatim in its residual. The first one's residual holds
  the document's own attributes and groups too.
- After them, one CONTROL_MEASURE `PlanObject` per airspace border that is drawn.

The features read are the ones the family's 5.1.1 adapter reads: the airspace with its border,
derived geometry and corridor, the aerodrome or heliport, the runway and its directions, the
navigation aids and the obstacle (`READ`). Every other feature of the schema (`ELEMENTS`) is an
`UNKNOWN` Entity with its identity, its times and its verbatim element, and nothing typed.

IDENTITY
--------
A feature's natural key, its `XxxUid` element, exactly as written. `mid` is an artificial identifier
that may differ between two documents: it is carried and never a key. A changed key is stated by the
old `XxxUid` beside the feature; `previous_entity_id` is the id that key makes.

TIMES
-----
AIXM 4.5 has no time slices and none is made here. A snapshot states the instant at which its
versions are valid and not when they began, so `valid_from` is that instant and an area holds it as
`validity.observed_at`. An update's `effective` is where a new or changed version begins and where a
withdrawn feature ends. The schema does not require a time zone: a document without one is refused
(`no-zone`) unless the caller states it, `Aixm45Adapter(zone=ZoneBasis(offset, basis))`.

COORDINATES AND DATUM
---------------------
A coordinate is text, degrees, minutes and seconds with a hemisphere letter, and its datum is a
separate code. What the schema's pattern does not admit is refused. `latitude` and `longitude` in
the block are decimal degrees IN THE STATED DATUM; a CDM position or geometry, which is WGS-84, is
made only when the datum is stated as WGS-84 (`WGE`). `no_position` says why there is none:

- `other-datum`: the stated datum is another one, or the code for an unknown one;
- `no-datum`: none is stated, or the feature (a runway direction) has no element for it;
- `no-coordinates`: the feature states none;
- `components`: an ILS or an MLS is several sites, and each has its own point in the block.

BORDERS
-------
A border is drawn from its stated vertices alone, when every path between them is a great circle or
a rhumb line. Nothing is approximated; `not_drawn` names the reason:

- `withdrawn`: the border no longer exists;
- `circle`, `arc`: the CDM has no such geometry;
- `geographical-border`: the path follows a border that is another feature;
- `other-path`: the path code is OTHER, or an arc centre stands on a straight path;
- `other-datum`: a vertex is not stated in WGS-84;
- `too-few-vertices`: an area needs three different points;
- `antimeridian`: an edge crosses the 180 degree meridian;
- `stated-twice`: the document states this airspace's border more than once.

The area's vertical limits are the ones of the airspace feature with the same key in the same
document; `limits_from` says whether there was one.

REFUSALS
--------
`Aixm45Refused(code, text)`, a `ValueError`, or `secure_xml.XmlRefused` for the document as XML. The
text names the element and never a value of the payload.
"""
from __future__ import annotations

import dataclasses
import datetime as _dt
import json
import re
import uuid
from fractions import Fraction
from typing import Any, Literal

from synapse_cdm import ids, secure_xml
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import aixm_codec as codec
from synapse_cdm.enums import (
    Affiliation,
    EntityType,
    ObjectType,
    PositionSource,
    VerticalReference,
    VerticalUnit,
)
from synapse_cdm.geo import VerticalExtent, VerticalPosition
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
    Area,
    CDMBase,
    Entity,
    OperationalStatus,
    PlanObject,
    Position,
    Residual,
    SourceId,
    TemporalValidity,
    Timestamp,
)
from synapse_cdm.observation_contracts import decimal_float, utf8_text

SYSTEM = "AIXM-4.5"
FORMAT_NAME = "AIXM"
FORMAT_VERSION = "4.5-r2"

SNAPSHOT = "AIXM-Snapshot"
UPDATE = "AIXM-update"
#: What the `version` attribute may say: the release this module reads, with or without its revision.
VERSIONS = ("4.5", "4.5-r1", "4.5-r2")
CHANGES = ("New", "Changed", "Withdrawn")
WGS84 = "WGE"

#: Every feature element either entry schema admits.
ELEMENTS = frozenset(
    "Aas Abd Acr Adg Aga Agl Aha Ahc Aho Ahp Ahs Ahu Ain Als Ana Apg Apn Ase Din Dli Dme Dpn Fao Fto "
    "Fcp Fda Fdd Fdn Fdo Fds Fls Fpa Fpg Fqy Ful Gbr Gsd Hpe Iap Ils Iue Mgp Mkr Mls Ndb Nli Nsc Ntg "
    "Oaa Oae Oas Obs Ofa Oil Org Oxg Pfy Plb Plc Rcp Rda Rdd Rdn Rdo Rds Rls Rpa Rpg Rsg Rsu Rte Rwy "
    "Sae Sah Ser Shp Sia Sid Sip Sns Sny Spa Spd Srs Ssd Sse Ssr Sue Swy Tcn Tcp Tfr Thp Tla Tlg Tli "
    "Tls Tly Tsa Tsg Twy Uac Uas Uni Vli Vor Aac Dln Nln Tln Vln".split()
)

#: The elements the schema lets repeat, always a list in the twin. `codeOpr` and `Fcc` repeat in one
#: type and are single in another; they are a list in both.
REPEATED = frozenset(
    "Apg AseUidComponent Asp Avx Cdl Fcc Fce Fcl Flg Fpp Gbv Mah Msa Ooh Plg Pll Rlg Rpp Rul Tap Tfe "
    "Tfl Timsh Tlg Tre Tsp Tyg UsageCondition UsageLimit UsageLimitation codeOpr".split()
)

DATUMS = (
    "WGE WGC EUS EUT ANS BEL BRN CHI DGI IGF POT GRK HJO IRL ROM IGL NTH OGB DLX PRD RNB STO NAS NAW U"
).split()
BORDER_PATHS = ("ABE", "CIR", "GRC", "RHL", "CCA", "CWA", "FNT", "OTHER")
CENTRELINE_PATHS = ("GRC", "RHL", "CWA", "CCA", "ABE", "END", "OTHER")
STRAIGHT_PATHS = ("GRC", "RHL")
ARC_PATHS = ("ABE", "CIR", "CCA", "CWA")
OPERATIONS = ("UNION", "INTERS", "SUBTR")
VERTICAL_CODES = ("HEI", "ALT", "W84", "QFE", "QNH", "STD", "OTHER")
VERTICAL_UOMS = ("FT", "M", "FL", "SM")
ELEVATION_UOMS = ("FT", "M")
HORIZONTAL_UOMS = ("NM", "KM", "M", "FT")
RUNWAY_STATES = ("WIP", "PARKED", "CLSD", "FAILAID", "SPOWER", "OTHER")

#: `codeDistVer` -> the CDM reference, where one means the same. QFE, QNH and OTHER have none.
REFERENCE_TO_DATUM = {"HEI": "AGL", "ALT": "MSL", "W84": "HAE", "STD": "BARO"}
UOM_TO_UNIT = {"FT": "ft", "M": "m"}
#: The manual's convention for an unlimited upper limit (AICM Manual 4.5, chapter 5, question 8).
UNLIMITED = ("STD", 999.0, "FL")

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_DEPTH = 32
MAX_ELEMENTS = 500_000
MAX_FEATURES = 20_000
XML_LIMITS = secure_xml.XmlLimits(
    max_bytes=MAX_INPUT_BYTES, max_depth=MAX_DEPTH, max_elements=MAX_ELEMENTS
)

T_KEY = "ids are derived from the feature's natural key as written, never from `mid`"
T_SNAPSHOT = (
    "valid_from is the snapshot's `effective`, the instant at which this version is valid; the "
    "document does not state when the version began or ends"
)
T_UPDATE = "valid_from is the update's `effective`, from which this version applies"
T_WITHDRAWN = (
    "valid_to is the update's `effective`, from which the feature no longer exists; valid_from "
    "repeats it, because the document does not state when the feature began"
)
T_POSITION = "position is the stated coordinate pair, stated in WGS-84, as decimal degrees"
T_ELEVATION = "position.vertical is the stated elevation above mean sea level"
T_RING = (
    "geometry is the stated vertices in the stated order, closed on the first; an edge is a straight "
    "segment in longitude and latitude where the source states a great circle or a rhumb line"
)
T_LIMITS = "area.vertical is the lower and upper limit the airspace feature of this document states"
T_UNSTATED_LIMITS = "area.vertical is absent: the airspace feature of this document states no limit"
T_NO_LIMITS = (
    "area.vertical is absent because this document does not state the airspace feature exactly once, "
    "not because the airspace has no limits"
)

XSI = "{http://www.w3.org/2001/XMLSchema-instance}"
_AIXM5 = re.compile(r"\{http://www\.aixm\.aero/")
_UID = re.compile(r"([A-Z][a-z]{2})Uid(?:[A-Z][A-Za-z]*)?")
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_GEO = re.compile(r"([0-9]{2,7})(?:\.([0-9]{1,8}))?([NSEW])")
_DATE_TIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?"
    r"(?P<zone>Z|[+-][0-9]{2}:[0-9]{2})?"
)
_OFFSET = re.compile(r"Z|[+-](?:0[0-9]|1[0-3]):[0-5][0-9]|[+-]14:00")
_COUNT = re.compile(r"[0-9]{1,20}")

_CAP = (
    "This is an IMPLEMENTATION CAP chosen on 2026-12-25 and is NOT the format's normative maximum."
)
_TESTS = "tests/test_cdm_aixm45_adapter.py::"


class Aixm45Refused(ValueError):
    """A document this module will not translate. `code` names the rule; the text names the element
    and never quotes a value of the payload."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"{code}: {text}")
        self.code = code

    def __reduce__(self):
        # Picklable with its code: the conformance suite refuses payloads in a worker process.
        return (_rebuild_refusal, (self.code, str(self)))


def _rebuild_refusal(code: str, message: str) -> Aixm45Refused:
    refusal = Aixm45Refused(code, "")
    refusal.args = (message,)
    return refusal


@dataclasses.dataclass(frozen=True)
class ZoneBasis:
    """The offset the caller states for a document whose times have none, and where it has it from.
    A time that states its own offset keeps it. The basis is recorded on every object."""

    offset: str
    basis: str

    def __post_init__(self) -> None:
        if not isinstance(self.offset, str) or _OFFSET.fullmatch(self.offset) is None:
            raise ValueError("ZoneBasis.offset is `Z` or an offset such as `+01:00`")
        if not isinstance(self.basis, str) or len(self.basis.strip()) < 8:
            raise ValueError("ZoneBasis.basis must say, in words, where the offset came from")


# -- the parsed twin -----------------------------------------------------------------------------

def _name(tag: str) -> str:
    return "xsi:" + tag[len(XSI):] if tag.startswith(XSI) else tag


def _attributes(element: Any) -> dict[str, Any]:
    """An element's attributes as `@` keys. AIXM 4.5 has no mixed content: text beside children is
    refused, because the twin has no place for it."""
    texts = [element.text, *(child.tail for child in element)] if len(element) else []
    if any(text and text.strip() for text in texts):
        raise Aixm45Refused("mixed-content", f"text stands beside the children of {element.tag}")
    return {"@" + _name(name): value for name, value in element.attrib.items()}


def _node(element: Any) -> Any:
    """One element: its text when it is only text, else its attributes (`@`), its text (`#text`) and
    its children. An element of `REPEATED` is always a list."""
    node = _attributes(element)
    for child in element:
        name, value = _name(child.tag), _node(child)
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
    """The document as `{root element name: content}`. The feature elements are one list, `members`,
    in document order: `{"Ase": {...}}` in a snapshot; in an update also `change` (the element that
    held it) and `group` (the position of its `Group` in `groups`), and the old key beside it."""
    root = secure_xml.parse(octets, XML_LIMITS).root
    name = _name(root.tag)
    _known_root(name)
    content = _attributes(root)
    members: list[dict] = []
    if name == SNAPSHOT:
        for feature in root:
            members.append({_name(feature.tag): _node(feature)})
    else:
        groups = []
        for group in root:
            if group.tag != "Group":
                raise Aixm45Refused("bad-structure", f"a child of {UPDATE} is not a Group")
            index = str(len(groups))
            groups.append(_attributes(group))
            for change in group:
                held = _node(change)
                if not isinstance(held, dict):
                    raise Aixm45Refused("bad-structure", f"a {change.tag} states no feature")
                members.append({"change": _name(change.tag), "group": index, **held})
        content["groups"] = groups
    content["members"] = members
    return {name: content}


def _known_root(name: str) -> None:
    if name in (SNAPSHOT, UPDATE):
        return
    if _AIXM5.match(name):
        raise Aixm45Refused(
            "unsupported-version",
            "the root element is in an AIXM 5 namespace; this adapter reads AIXM 4.5, which has none",
        )
    if name.lower() == UPDATE.lower():
        raise Aixm45Refused(
            "not-a-document", f"the root element is not spelled {UPDATE}, as the schema spells it"
        )
    raise Aixm45Refused("not-a-document", f"the root element is neither {SNAPSHOT} nor {UPDATE}")


def _check_twin(document: dict) -> None:
    """A twin handed over as a dict holds what `twin_of` could have built: string keys and text,
    dicts and lists, and Unicode that UTF-8 carries."""
    pending: list[Any] = [document]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            for key in node:
                if type(key) is not str or not utf8_text(key):
                    raise Aixm45Refused("bad-twin", "a key of the parsed twin is not text")
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
        elif type(node) is not str or not utf8_text(node):
            raise Aixm45Refused("bad-twin", "a leaf of the parsed twin is not text")


def _root_of(twin: dict) -> tuple[str, dict]:
    """The twin's document, and whatever a caller put beside it, which is kept and never read."""
    roots = [key for key in twin if key in (SNAPSHOT, UPDATE)] or list(twin)
    if len(roots) != 1:
        raise Aixm45Refused("bad-twin", "a parsed twin holds one root element")
    return roots[0], {key: value for key, value in twin.items() if key != roots[0]}


# -- the typed block -----------------------------------------------------------------------------

Contract = codec.Contract


class DocumentBlock(Contract):
    kind: Literal["snapshot", "update"]
    version: str
    origin: str
    created: Timestamp
    effective: Timestamp
    number: int | None = None


class GroupBlock(Contract):
    """The `Group` of an update that holds the feature: its position, and what it states."""

    index: int
    name: str | None = None
    sub_name: str | None = None
    reason: str | None = None


class Reference(Contract):
    """Another feature this one names by its natural key. `role` is the element that names it."""

    role: str
    element: str
    key: dict[str, Any]
    entity_id: uuid.UUID


class Quantity(Contract):
    value: float
    uom: str | None = None


class Point(Contract):
    """A coordinate pair as written, and in decimal degrees in the datum it is stated in."""

    geo_lat: str
    geo_long: str
    latitude: float
    longitude: float
    datum: str | None = None
    accuracy: Quantity | None = None


class Elevation(Contract):
    """`value` is above mean sea level; `height` is above the ground."""

    value: float | None = None
    height: float | None = None
    accuracy: float | None = None
    geoid_undulation: float | None = None
    uom: str | None = None
    vertical_datum: str | None = None


class VerticalLimit(Contract):
    """One limit as stated, and its CDM reading or the reason there is none."""

    code: str | None = None
    value: float | None = None
    uom: str | None = None
    kind: Literal["numeric", "unlimited", "no-value"]
    cdm: codec.CdmVertical | None = None
    not_projected: str | None = None


class Timesheet(Contract):
    """One `Timsh`, every item as written."""

    time_reference: str | None = None
    hours_type: str | None = None
    valid_from: str | None = None
    valid_until: str | None = None
    day: str | None = None
    day_until: str | None = None
    start_time: str | None = None
    start_event: str | None = None
    start_event_offset: str | None = None
    start_combination: str | None = None
    end_time: str | None = None
    end_event: str | None = None
    end_event_offset: str | None = None
    end_combination: str | None = None


class Timetable(Contract):
    """`code` is the kind of timetable (`H24`, `HO`, `NOTAM`, ...); `TIMSH` means the timesheets."""

    code: str
    timesheets: list[Timesheet] = []
    remark: str | None = None


class Airspace(Contract):
    code_type: str
    code_id: str
    name: str | None = None
    local_type: str | None = None
    airspace_class: str | None = None
    location_indicator: str | None = None
    activity: str | None = None
    military: str | None = None
    upper: VerticalLimit | None = None
    lower: VerticalLimit | None = None
    maximum: VerticalLimit | None = None
    minimum: VerticalLimit | None = None
    activation: Timetable | None = None


class Arc(Contract):
    """What a vertex states about the arc to the next one: its centre, its radius, or both."""

    centre: Point | None = None
    radius: Quantity | None = None


class Vertex(Contract):
    """`path` is the code of the path from this vertex to the next one; the last leads to the first."""

    path: str
    point: Point
    arc: Arc | None = None
    references: list[Reference] = []


class Circle(Contract):
    centre: Point
    radius: Quantity
    references: list[Reference] = []


class Border(Contract):
    vertices: list[Vertex] = []
    circle: Circle | None = None
    plan_object_id: uuid.UUID
    not_drawn: (
        Literal[
            "withdrawn",
            "circle",
            "arc",
            "geographical-border",
            "other-path",
            "other-datum",
            "too-few-vertices",
            "antimeridian",
            "stated-twice",
        ]
        | None
    ) = None
    limits_from: Literal["this-document", "not-in-this-document", "stated-twice"] | None = None


class Operation(Contract):
    operation: str
    component: Reference


class DerivedGeometry(Contract):
    """The airspace has the extent of another one, or a base and the operations on it in order."""

    same_extent_as: Reference | None = None
    base: Reference | None = None
    operations: list[Operation] = []


class Corridor(Contract):
    width: Quantity
    centreline: list[Vertex]


class MagneticVariation(Contract):
    value: float
    year: str | None = None
    annual_change: float | None = None


class Aerodrome(Contract):
    code_id: str
    name: str | None = None
    code_type: str | None = None
    icao: str | None = None
    iata: str | None = None
    city_served: str | None = None
    point: Point
    elevation: Elevation | None = None
    magnetic_variation: MagneticVariation | None = None
    transition_altitude: Quantity | None = None
    working_hours: Timetable | None = None


class Runway(Contract):
    designator: str
    length: Quantity | None = None
    width: Quantity | None = None
    composition: str | None = None
    preparation: str | None = None
    condition: str | None = None
    state: str | None = None


class RunwayDirection(Contract):
    designator: str
    true_bearing: float | None = None
    magnetic_bearing: float | None = None
    threshold: Point | None = None
    touchdown_zone_elevation: Quantity | None = None


class NavaidComponent(Contract):
    component: Literal["localizer", "glide-path", "elevation", "azimuth"]
    code_id: str | None = None
    code_type: str | None = None
    frequency: Quantity | None = None
    true_bearing: float | None = None
    magnetic_bearing: float | None = None
    slope: float | None = None
    point: Point
    site: Elevation | None = None
    working_hours: Timetable | None = None


class Navaid(Contract):
    kind: Literal["VOR", "DME", "NDB", "TACAN", "MKR", "ILS", "MLS"]
    code_id: str | None = None
    name: str | None = None
    code_type: str | None = None
    frequency: Quantity | None = None
    channel: str | None = None
    category: str | None = None
    north: str | None = None
    declination: float | None = None
    axis_bearing: float | None = None
    magnetic_variation: MagneticVariation | None = None
    point: Point | None = None
    elevation: Elevation | None = None
    working_hours: Timetable | None = None
    components: list[NavaidComponent] = []


class Obstacle(Contract):
    name: str | None = None
    description: str | None = None
    group: str | None = None
    lighted: str | None = None
    lighting: str | None = None
    marking: str | None = None
    point: Point
    elevation: Elevation | None = None


class FeatureBlock(Contract):
    """`attributes["aixm45"]` of every Entity. `reading` is `identity` for a feature outside the set
    and for a withdrawn one, which states its key alone."""

    contract: Literal["aixm45-feature/1"] = "aixm45-feature/1"
    element: str
    reading: Literal["typed", "identity"]
    document: DocumentBlock
    change: Literal["New", "Changed", "Withdrawn"] | None = None
    group: GroupBlock | None = None
    key: dict[str, Any]
    mid: str | None = None
    previous_key: dict[str, Any] | None = None
    previous_entity_id: uuid.UUID | None = None
    references: list[Reference] = []
    no_position: Literal["other-datum", "no-datum", "no-coordinates", "components"] | None = None
    airspace: Airspace | None = None
    border: Border | None = None
    derived_geometry: DerivedGeometry | None = None
    corridor: Corridor | None = None
    aerodrome: Aerodrome | None = None
    runway: Runway | None = None
    runway_direction: RunwayDirection | None = None
    navaid: Navaid | None = None
    obstacle: Obstacle | None = None


# -- reading -------------------------------------------------------------------------------------

class _El:
    """One element of the twin and where it stands, for the refusals."""

    __slots__ = ("node", "path")

    def __init__(self, node: Any, path: str) -> None:
        if isinstance(node, str):
            if node.strip():
                raise Aixm45Refused("bad-structure", f"{path} states text where the schema has elements")
            node = {}
        if not isinstance(node, dict):
            raise Aixm45Refused("bad-structure", f"{path} occurs more than once")
        self.node, self.path = node, path

    def _refuse(self, code: str, name: str, text: str) -> Aixm45Refused:
        return Aixm45Refused(code, f"{self.path}/{name} {text}")

    def child(self, name: str) -> _El | None:
        return _El(self.node[name], f"{self.path}/{name}") if name in self.node else None

    def children(self, name: str) -> list[_El]:
        held = self.node.get(name, [])
        items = held if isinstance(held, list) else [held]
        return [_El(item, f"{self.path}/{name}[{i}]") for i, item in enumerate(items)]

    def text(self, name: str) -> str | None:
        """The element's text exactly as written, or `None` when it is absent or empty."""
        return self._leaf(self.node.get(name), name)

    def _leaf(self, value: Any, name: str) -> str | None:
        if isinstance(value, dict):
            if any(key[:1] not in ("@", "#") for key in value):
                raise self._refuse("bad-structure", name, "states elements where the schema has text")
            value = value.get("#text")
        elif isinstance(value, list):
            raise self._refuse("bad-structure", name, "occurs more than once")
        return value or None

    def need(self, name: str) -> str:
        text = self.text(name)
        if text is None:
            raise self._refuse("missing-item", name, "is not stated and the schema requires it")
        return text

    def code(self, name: str, allowed: Any) -> str | None:
        text = self.text(name)
        if text is not None and text not in allowed:
            raise self._refuse("bad-code", name, "is not a value the schema lists")
        return text

    def codes(self, name: str, allowed: Any) -> list[str]:
        held = self.node.get(name, [])
        found = [self._leaf(item, name) for item in (held if isinstance(held, list) else [held])]
        if any(text not in allowed for text in found):
            raise self._refuse("bad-code", name, "is not a value the schema lists")
        return found  # type: ignore[return-value]

    def number(self, name: str) -> float | None:
        text = self.text(name)
        if text is None:
            return None
        text = text.strip()
        value = decimal_float(text) if _DECIMAL.fullmatch(text) else None
        if value is None:
            raise self._refuse("bad-number", name, "is not a decimal number")
        return value

    def quantity(self, name: str, uom: str, allowed: Any) -> Quantity | None:
        value, unit = self.number(name), self.code(uom, allowed)
        return None if value is None else Quantity(value=value, uom=unit)

    def degrees(self, name: str, latitude: bool) -> tuple[str, float]:
        text = self.need(name)
        value = _degrees(text, latitude)
        if value is None:
            raise self._refuse(
                "bad-coordinate", name, "is not a coordinate as the schema's pattern admits it"
            )
        return text, value


def _degrees(text: str, latitude: bool) -> float | None:
    """`DD[MM[SS]][.f]` and N or S, `DDD[MM[SS]][.f]` and E or W; the fraction is of the last unit
    written, of at most four digits on seconds and eight on the others."""
    match = _GEO.fullmatch(text)
    if match is None:
        return None
    digits, fraction, letter = match[1], match[2] or "", match[3]
    width, limit, hemispheres = (2, 90, "NS") if latitude else (3, 180, "EW")
    units = (len(digits) - width) / 2
    if letter not in hemispheres or units not in (0, 1, 2) or (units == 2 and len(fraction) > 4):
        return None
    minutes, seconds = int(digits[width:width + 2] or 0), int(digits[width + 2:] or 0)
    if minutes > 59 or seconds > 59:
        return None
    value = int(digits[:width]) + Fraction(minutes, 60) + Fraction(seconds, 3600)
    value += Fraction(int(fraction or 0), 10 ** len(fraction) * 60 ** int(units))
    if value > limit:
        return None
    return float(-value if letter == hemispheres[1] else value)


def _point(el: _El, lat: str = "geoLat", long: str = "geoLong", key: _El | None = None) -> Point | None:
    """The pair at `el`, or at the feature's `key`, which is where a navigation aid states it."""
    at = key or el
    if at.text(lat) is None and at.text(long) is None:
        return None
    (lat_text, latitude), (long_text, longitude) = at.degrees(lat, True), at.degrees(long, False)
    return Point(
        geo_lat=lat_text,
        geo_long=long_text,
        latitude=latitude,
        longitude=longitude,
        datum=el.code("codeDatum", DATUMS),
        accuracy=el.quantity("valGeoAccuracy", "uomGeoAccuracy", HORIZONTAL_UOMS),
    )


def _need_point(el: _El, lat: str = "geoLat", long: str = "geoLong", key: _El | None = None) -> Point:
    point = _point(el, lat, long, key)
    if point is None:
        raise Aixm45Refused("missing-item", f"{(key or el).path} states no coordinates")
    return point


def _elevation(el: _El) -> Elevation | None:
    read = Elevation(
        value=el.number("valElev"),
        height=el.number("valHgt"),
        accuracy=el.number("valElevAccuracy"),
        geoid_undulation=el.number("valGeoidUndulation"),
        uom=el.code("uomDistVer", ELEVATION_UOMS),
        vertical_datum=el.text("txtVerDatum"),
    )
    return read if read.model_dump(exclude_none=True) else None


def _limit(el: _El, which: str) -> VerticalLimit | None:
    code = el.code(f"codeDistVer{which}", VERTICAL_CODES)
    value = el.number(f"valDistVer{which}")
    uom = el.code(f"uomDistVer{which}", VERTICAL_UOMS)
    if code is None and value is None and uom is None:
        return None
    kind, cdm, reason = "numeric", None, None
    if value is None:
        kind, reason = "no-value", "no value is stated"
    elif (code, value, uom) == UNLIMITED and which in ("Upper", "Max"):
        kind, reason = "unlimited", "FL 999 STD is the model's way to state no upper limit"
    elif code is None or uom is None:
        reason = "the unit or the reference is not stated"
    elif uom == "SM":
        reason = "standard metres have no unit in the CDM"
    elif uom == "FL":
        if code == "STD":
            cdm = codec.CdmVertical(value=value, unit="FL", reference="FL")
        else:
            reason = "a flight level is stated against a reference other than STD"
    elif code in REFERENCE_TO_DATUM:
        cdm = codec.CdmVertical(
            value=value, unit=UOM_TO_UNIT[uom], reference=REFERENCE_TO_DATUM[code]  # type: ignore[arg-type]
        )
    else:
        reason = f"reference {code} has no counterpart in the CDM"
    return VerticalLimit(code=code, value=value, uom=uom, kind=kind, cdm=cdm, not_projected=reason)  # type: ignore[arg-type]


_TIMESHEET = (
    ("time_reference", "codeTimeRef"),
    ("hours_type", "codeType"),
    ("valid_from", "dateValidWef"),
    ("valid_until", "dateValidTil"),
    ("day", "codeDay"),
    ("day_until", "codeDayTil"),
    ("start_time", "timeWef"),
    ("start_event", "codeEventWef"),
    ("start_event_offset", "timeRelEventWef"),
    ("start_combination", "codeCombWef"),
    ("end_time", "timeTil"),
    ("end_event", "codeEventTil"),
    ("end_event_offset", "timeRelEventTil"),
    ("end_combination", "codeCombTil"),
)


def _timetable(el: _El, name: str) -> Timetable | None:
    at = el.child(name)
    if at is None:
        return None
    return Timetable(
        code=at.need("codeWorkHr"),
        timesheets=[
            Timesheet(**{field: sheet.text(item) for field, item in _TIMESHEET})
            for sheet in at.children("Timsh")
        ],
        remark=at.text("txtRmkWorkHr"),
    )


def _variation(el: _El) -> MagneticVariation | None:
    value = el.number("valMagVar")
    if value is None:
        return None
    return MagneticVariation(
        value=value, year=el.text("dateMagVar"), annual_change=el.number("valMagVarChg")
    )


def _key_of(node: Any, path: str) -> dict[str, Any]:
    """A natural key: the elements of a `Uid` and their text, without `mid` and any other attribute."""
    if not isinstance(node, dict):
        raise Aixm45Refused("no-key", f"{path} states no natural key")
    key: dict[str, Any] = {}
    for name, value in node.items():
        if name[:1] in ("@", "#"):
            continue
        if isinstance(value, list):
            raise Aixm45Refused("bad-structure", f"{path}/{name} occurs more than once")
        if isinstance(value, dict) and any(item[:1] not in ("@", "#") for item in value):
            key[name] = _key_of(value, f"{path}/{name}")
            continue
        text = value.get("#text", "") if isinstance(value, dict) else value
        if text:
            key[name] = text
    if not key:
        raise Aixm45Refused("no-key", f"{path} states no natural key")
    return key


def _external(element: str, key: dict[str, Any]) -> str:
    """The feature's identifier in this module's space: its element and its key, in one spelling."""
    return element + ":" + json.dumps(key, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _reference(role: str, node: Any, path: str) -> Reference:
    match = _UID.fullmatch(role)
    assert match is not None  # the callers select by the same pattern
    key = _key_of(node, f"{path}/{role}")
    return Reference(
        role=role, element=match[1], key=key, entity_id=ids.derive(SYSTEM, _external(match[1], key))
    )


def _references(el: _El, own: str | None = None) -> list[Reference]:
    """The features named inside the feature's own key, then the ones named beside it."""
    found = []
    held = el.node.get(own) if own else None
    for path, node in ((f"{el.path}/{own}", held), (el.path, el.node)):
        for name, value in node.items() if isinstance(node, dict) else ():
            if name == own or _UID.fullmatch(name) is None:
                continue
            for item in value if isinstance(value, list) else [value]:
                found.append(_reference(name, item, path))
    return found


# -- the features read ---------------------------------------------------------------------------

def _airspace(el: _El, key: _El, block: FeatureBlock) -> None:
    block.airspace = Airspace(
        code_type=key.need("codeType"),
        code_id=key.need("codeId"),
        name=el.text("txtName"),
        local_type=el.text("txtLocalType"),
        airspace_class=el.text("codeClass"),
        location_indicator=el.text("codeLocInd"),
        activity=el.text("codeActivity"),
        military=el.text("codeMil"),
        upper=_limit(el, "Upper"),
        lower=_limit(el, "Lower"),
        maximum=_limit(el, "Max"),
        minimum=_limit(el, "Mnm"),
        activation=_timetable(el, "Att"),
    )


def _vertex(el: _El, paths: tuple[str, ...]) -> Vertex:
    path = el.code("codeType", paths)
    if path is None:
        raise Aixm45Refused("missing-item", f"{el.path}/codeType is not stated")
    point = _need_point(el)
    centre = _point(el, "geoLatArc", "geoLongArc")
    if centre is not None:
        centre.accuracy = None
    radius = el.quantity("valRadiusArc", "uomRadiusArc", HORIZONTAL_UOMS)
    return Vertex(
        path=path,
        point=point,
        arc=Arc(centre=centre, radius=radius) if centre or radius else None,
        references=_references(el),
    )


def _border(el: _El, key: _El, block: FeatureBlock) -> None:
    vertices = [_vertex(vertex, BORDER_PATHS) for vertex in el.children("Avx")]
    circle = None
    at = el.child("Circle")
    if at is not None:
        radius = at.quantity("valRadius", "uomRadius", HORIZONTAL_UOMS)
        if radius is None:
            raise Aixm45Refused("missing-item", f"{at.path}/valRadius is not stated")
        circle = Circle(
            centre=_need_point(at, "geoLatCen", "geoLongCen"),
            radius=radius,
            references=_references(at),
        )
    if bool(vertices) == bool(circle):
        raise Aixm45Refused("bad-structure", f"{el.path} states neither or both of Avx and Circle")
    block.border = Border(vertices=vertices, circle=circle, plan_object_id=_plan_id(key))
    block.border.not_drawn = _why_not_drawn(block.border)


def _plan_id(border_key: _El) -> uuid.UUID:
    """The area of an airspace: one id per airspace, whichever document states its border."""
    airspace = _key_of(border_key.node.get("AseUid"), f"{border_key.path}/AseUid")
    return ids.derive(SYSTEM, _external("Ase", airspace), kind="plan_object")


def _why_not_drawn(border: Border) -> Any:
    if border.circle is not None:
        return "circle"
    for reason, applies in (
        ("arc", lambda v: v.path in ARC_PATHS),
        ("geographical-border", lambda v: v.path == "FNT"),
        ("other-path", lambda v: v.path not in STRAIGHT_PATHS or v.arc is not None),
        ("other-datum", lambda v: v.point.datum != WGS84),
    ):
        if any(applies(vertex) for vertex in border.vertices):
            return reason
    ring = _ring(border)
    if len({tuple(position) for position in ring}) < 3:
        return "too-few-vertices"
    if any(abs(a[0] - b[0]) > 180 for a, b in zip(ring, ring[1:])):
        return "antimeridian"
    return None


def _ring(border: Border) -> list[list[float]]:
    ring = [[vertex.point.longitude, vertex.point.latitude] for vertex in border.vertices]
    return ring if len(ring) > 1 and ring[0] == ring[-1] else [*ring, ring[0]]


def _derived(el: _El, key: _El, block: FeatureBlock) -> None:
    same, base = (
        _reference(name, el.node[name], el.path) if name in el.node else None
        for name in ("AseUidSameExtent", "AseUidBase")
    )
    codes = el.codes("codeOpr", OPERATIONS)
    components = el.children("AseUidComponent")
    if len(codes) != len(components) or (same is None) == (base is None) or (base and not codes):
        raise Aixm45Refused(
            "bad-structure",
            f"{el.path} states neither one extent nor a base with an operation per component",
        )
    block.derived_geometry = DerivedGeometry(
        same_extent_as=same,
        base=base,
        operations=[
            Operation(operation=code, component=_reference("AseUidComponent", component.node, el.path))
            for code, component in zip(codes, components)
        ],
    )


def _corridor(el: _El, key: _El, block: FeatureBlock) -> None:
    width = el.quantity("valWidth", "uomWidth", HORIZONTAL_UOMS)
    if width is None:
        raise Aixm45Refused("missing-item", f"{el.path}/valWidth is not stated")
    centreline = [_vertex(vertex, CENTRELINE_PATHS) for vertex in el.children("Avx")]
    if len(centreline) < 2:
        raise Aixm45Refused("missing-item", f"{el.path} states fewer than two centreline vertices")
    block.corridor = Corridor(width=width, centreline=centreline)


def _aerodrome(el: _El, key: _El, block: FeatureBlock) -> None:
    block.aerodrome = Aerodrome(
        code_id=key.need("codeId"),
        name=el.text("txtName"),
        code_type=el.text("codeType"),
        icao=el.text("codeIcao"),
        iata=el.text("codeIata"),
        city_served=el.text("txtNameCitySer"),
        point=_need_point(el),
        elevation=_elevation(el),
        magnetic_variation=_variation(el),
        transition_altitude=el.quantity("valTransitionAlt", "uomTransitionAlt", ELEVATION_UOMS),
        working_hours=_timetable(el, "Aht"),
    )


def _runway(el: _El, key: _El, block: FeatureBlock) -> None:
    block.runway = Runway(
        designator=key.need("txtDesig"),
        length=el.quantity("valLen", "uomDimRwy", HORIZONTAL_UOMS),
        width=el.quantity("valWid", "uomDimRwy", HORIZONTAL_UOMS),
        composition=el.text("codeComposition"),
        preparation=el.text("codePreparation"),
        condition=el.text("codeCondSfc"),
        state=el.code("codeSts", RUNWAY_STATES),
    )


def _runway_direction(el: _El, key: _El, block: FeatureBlock) -> None:
    block.runway_direction = RunwayDirection(
        designator=key.need("txtDesig"),
        true_bearing=el.number("valTrueBrg"),
        magnetic_bearing=el.number("valMagBrg"),
        threshold=_point(el),
        touchdown_zone_elevation=el.quantity("valElevTdz", "uomElevTdz", ELEVATION_UOMS),
    )


NAVAIDS = {
    # element: kind, its `codeType`, its channel, its category or class, its working hours
    "Vor": ("VOR", "codeType", None, None, "Vtt"),
    "Dme": ("DME", "codeType", "codeChannel", None, "Dtt"),
    "Ndb": ("NDB", None, None, "codeClass", "Ntt"),
    "Tcn": ("TACAN", None, "codeChannel", None, "Ttt"),
    "Mkr": ("MKR", None, None, "codeClass", "Mtt"),
}


def _navaid(el: _El, key: _El, block: FeatureBlock) -> None:
    kind, code_type, channel, category, hours = NAVAIDS[block.element]
    block.navaid = Navaid(
        kind=kind,  # type: ignore[arg-type]
        code_id=key.need("codeId"),
        name=el.text("txtName"),
        code_type=el.text(code_type) if code_type else None,
        frequency=el.quantity("valFreq", "uomFreq", ("HZ", "KHZ", "MHZ", "GHZ")),
        channel=el.text(channel) if channel else None,
        category=el.text(category) if category else None,
        north=el.text("codeTypeNorth"),
        declination=el.number("valDeclination"),
        axis_bearing=el.number("valAxisBrg"),
        magnetic_variation=_variation(el),
        point=_need_point(el, key=key),
        elevation=_elevation(el),
        working_hours=_timetable(el, hours),
    )


def _component(el: _El, component: str, hours: str) -> NavaidComponent:
    return NavaidComponent(
        component=component,  # type: ignore[arg-type]
        code_id=el.text("codeId"),
        code_type=el.text("codeType"),
        frequency=el.quantity("valFreq", "uomFreq", ("HZ", "KHZ", "MHZ", "GHZ")),
        true_bearing=el.number("valTrueBrg"),
        magnetic_bearing=el.number("valMagBrg"),
        slope=el.number("valSlope"),
        point=_need_point(el),
        site=_elevation(el),
        working_hours=_timetable(el, hours),
    )


def _landing_system(el: _El, key: _El, block: FeatureBlock) -> None:
    components = [
        _component(at, component, hours)
        for name, component, hours in (
            ("Ilz", "localizer", "Ilt"),
            ("Igp", "glide-path", "Igt"),
            ("Men", "elevation", "Met"),
            ("Mah", "azimuth", "Mat"),
        )
        for at in el.children(name)
    ]
    if not components:
        raise Aixm45Refused("missing-item", f"{el.path} states no component")
    block.navaid = Navaid(
        kind="ILS" if block.element == "Ils" else "MLS",
        code_id=el.text("codeId"),
        channel=el.text("codeChannel"),
        category=el.text("codeCat"),
        components=components,
    )


def _obstacle(el: _El, key: _El, block: FeatureBlock) -> None:
    block.obstacle = Obstacle(
        name=el.text("txtName"),
        description=el.text("txtDescrType"),
        group=el.text("codeGroup"),
        lighted=el.text("codeLgt"),
        lighting=el.text("txtDescrLgt"),
        marking=el.text("txtDescrMarking"),
        point=_need_point(el, key=key),
        elevation=_elevation(el),
    )


#: The features read, each with its CDM type. Every other element of `ELEMENTS` is identity only.
READ = {
    "Ase": (_airspace, EntityType.OVERLAY_OBJECT),
    "Abd": (_border, EntityType.OVERLAY_OBJECT),
    "Adg": (_derived, EntityType.OVERLAY_OBJECT),
    "Acr": (_corridor, EntityType.OVERLAY_OBJECT),
    "Ahp": (_aerodrome, EntityType.FACILITY),
    "Rwy": (_runway, EntityType.FACILITY),
    "Rdn": (_runway_direction, EntityType.FACILITY),
    "Vor": (_navaid, EntityType.FACILITY),
    "Dme": (_navaid, EntityType.FACILITY),
    "Ndb": (_navaid, EntityType.FACILITY),
    "Tcn": (_navaid, EntityType.FACILITY),
    "Mkr": (_navaid, EntityType.FACILITY),
    "Ils": (_landing_system, EntityType.FACILITY),
    "Mls": (_landing_system, EntityType.FACILITY),
    "Obs": (_obstacle, EntityType.FACILITY),
}


@dataclasses.dataclass
class _Member:
    """One feature of the document while it is read."""

    index: int
    raw: dict
    element: str
    change: str | None
    external: str
    block: FeatureBlock
    notes: list[str]
    position: Position | None = None


def _where(point: Point | None) -> str | None:
    if point is None:
        return "no-coordinates"
    if point.datum is None:
        return "no-datum"
    return None if point.datum == WGS84 else "other-datum"


def _position(member: _Member) -> None:
    """The feature's position, or the reason in `no_position`. The airspace features have none: their
    geometry is the border's."""
    block = member.block
    elevation = None
    if block.aerodrome is not None:
        point, elevation = block.aerodrome.point, block.aerodrome.elevation
    elif block.obstacle is not None:
        point, elevation = block.obstacle.point, block.obstacle.elevation
    elif block.runway_direction is not None:
        point = block.runway_direction.threshold
    elif block.navaid is not None:
        if block.navaid.components:
            block.no_position = "components"
            return
        point, elevation = block.navaid.point, block.navaid.elevation
    else:
        return
    block.no_position = _where(point)  # type: ignore[assignment]
    if point is None or block.no_position is not None:
        return
    vertical = None
    if elevation is not None and elevation.value is not None and elevation.uom is not None:
        vertical = VerticalPosition(
            value=elevation.value,
            unit=VerticalUnit(UOM_TO_UNIT[elevation.uom]),
            reference=VerticalReference.MSL,
        )
    member.position = Position(
        lat=point.latitude,
        lon=point.longitude,
        alt_m=None,
        position_source=PositionSource.MANUAL,
        vertical=vertical,
    )
    member.notes += [T_POSITION, *([T_ELEVATION] if vertical else [])]


def _bound(limit: VerticalLimit | None) -> VerticalPosition | None:
    if limit is None or limit.cdm is None:
        return None
    return VerticalPosition(
        value=limit.cdm.value,
        unit=VerticalUnit(limit.cdm.unit),
        reference=VerticalReference(limit.cdm.reference),
    )


class Aixm45Adapter(Adapter):
    """One AIXM 4.5 document in; one Entity per feature, then one PlanObject per drawn border, out."""

    name = "aixm45"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `OPEN`: the publisher puts an instance of the BSD licence template in every schema file
    #: (`fixtures/aixm45/spec/aixm45_terms.json`). No schema file is redistributed all the same.
    metadata = AdapterMetadata(
        id="aixm45",
        name="AIXM 4.5 snapshot and update translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.OPEN,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter aixm45` reports translate, schema, provenance, lossless "
            "(basis: ledger, MAPPINGS declared, no LOST leaf) and golden PASS on every fixture, and "
            "every fixture validates against the pinned AIXM 4.5 schema closure where the "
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
                "AIXM-Snapshot: one Entity per feature element, and one CONTROL_MEASURE PlanObject "
                "per airspace border whose every vertex is stated in WGS-84 on a straight path",
                "AIXM-update: the same for each New and Changed feature, and one Entity that ends "
                "for each Withdrawn one",
            ],
            limits=Limits(
                max_input_bytes=MAX_INPUT_BYTES,
                max_depth=MAX_DEPTH,
                max_objects=2 * MAX_FEATURES,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_decompressed_bytes": "this adapter inflates nothing: a compressed document "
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
                            "AIXM 4.5 states no maximum document size. 16 MiB (`MAX_INPUT_BYTES`, "
                            "`adapters/aixm45.py`) is the bound of the family's 5.1.1 adapter. "
                            + _CAP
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
                            "AIXM 4.5 states no maximum nesting. The key of an ILS inside an update "
                            "sits 9 elements deep; 32 (`MAX_DEPTH`) is more than three times that. "
                            + _CAP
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
                            "One Entity for each of at most 20 000 features (`MAX_FEATURES`, the "
                            "family's bound on time slices), and at most one PlanObject for each of "
                            "them. A second cap the manifest has no field for stands beside it: "
                            "`MAX_ELEMENTS` (500 000), refused by `secure_xml.parse`. " + _CAP
                        ),
                        enforced_at=(
                            "`Aixm45Adapter.to_cdm` counts the features of the document and refuses "
                            "(`too-many-features`) before any object is built"
                        ),
                        test=_TESTS + "test_the_feature_bound",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "each Entity holds its feature element verbatim in its structured residual "
                "(`residual.data.member`), and the first one holds the document's own attributes, "
                "its groups and any key a parsed twin holds beside its root element, so an attribute "
                "or an element this module does not type is carried"
            ),
        ),
        limitations=[
            Limitation(
                id="features-in-scope",
                summary="typed reading covers the airspace, its border, derived geometry and corridor, "
                "the aerodrome, the runway and its directions, the navigation aids and the obstacle; "
                "every other feature is an UNKNOWN Entity with its identity and its element in the "
                "residual",
            ),
            Limitation(
                id="release-4-5-only",
                summary="a document whose `version` is not 4.5, 4.5-r1 or 4.5-r2 is refused, and so is "
                "a root element spelled AIXM-Update, which the schema does not define",
            ),
            Limitation(
                id="wgs-84-only",
                summary="no datum is converted: a feature stated in another datum, or without one, has "
                "typed coordinates and no CDM position",
            ),
            Limitation(
                id="runway-direction-has-no-position",
                summary="AIXM 4.5 has no datum element for a runway direction, so its threshold is "
                "typed and never a CDM position",
            ),
            Limitation(
                id="border-drawn-only-from-straight-paths",
                summary="a border with a circle, an arc, a stretch of a geographical border or a vertex "
                "in another datum is typed and not drawn; `not_drawn` states the reason and nothing is "
                "approximated",
            ),
            Limitation(
                id="antimeridian-not-split",
                summary="a border across the 180 degree meridian is typed and not drawn",
            ),
            Limitation(
                id="derived-geometry-not-computed",
                summary="an airspace defined by operations on others, by another one's extent or by a "
                "corridor is typed and not drawn",
            ),
            Limitation(
                id="limits-from-the-same-document",
                summary="an area has vertical limits only when the document also states its airspace "
                "feature; an update that states the border alone makes an area without them",
            ),
            Limitation(
                id="vertical-references",
                summary="a limit in standard metres, or against QFE, QNH or OTHER, has no counterpart "
                "in the CDM and is typed, not projected",
            ),
            Limitation(
                id="no-start-of-validity-in-a-snapshot",
                summary="a snapshot does not state when a version began: `valid_from` is the instant "
                "the snapshot was selected for",
            ),
            Limitation(
                id="zone-stated-by-the-caller",
                summary="the schema does not require a time zone: a document without one is refused "
                "unless the caller states it with `Aixm45Adapter(zone=ZoneBasis(offset, basis))`",
            ),
            Limitation(
                id="identity-is-the-natural-key",
                summary="a feature is keyed on its natural key as written, so a coordinate in a key "
                "written with another precision makes another id; a changed key is linked by "
                "`previous_entity_id`",
            ),
            Limitation(
                id="updates-not-merged",
                summary="each document is translated alone: a withdrawal ends its own feature and "
                "removes no earlier object, and a correction to pending data is not recognised as one",
            ),
            Limitation(
                id="schema-not-run",
                summary="the XML Schema is not run at translation time: only the items this adapter "
                "reads are checked",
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

    #: The ledger. Each feature is its Entity's residual, so every leaf binds there; the items whose
    #: loss would change what the feature is bind to the typed block too.
    MAPPINGS = {
        **{
            f'"{root}".members[*].{element}.{element}Uid.{item}': (
                Mapping(to=f"#[*]:residual.data.member.{element}.{element}Uid.{item}", kind="residual"),
                Mapping(to=f"#[*]:attributes.aixm45.key.{item}"),
            )
            for root in (SNAPSHOT, UPDATE)
            for element, items in (
                ("Ase", ("codeType", "codeId")),
                ("Ahp", ("codeId",)),
                ("Rwy", ("txtDesig",)),
                ("Rdn", ("txtDesig",)),
                ("Obs", ("geoLat", "geoLong")),
                *((element, ("codeId", "geoLat", "geoLong")) for element in NAVAIDS),
            )
            for item in items
        },
        **{
            f'"{root}"."@origin"': (
                Mapping(to='#0:residual.data.document."@origin"', kind="residual"),
                Mapping(to="#0:attributes.aixm45.document.origin"),
            )
            for root in (SNAPSHOT, UPDATE)
        },
        **{
            f'"{root}".members[*]': Mapping(to="#[*]:residual.data.member", kind="residual")
            for root in (SNAPSHOT, UPDATE)
        },
        **{
            f'"{root}"': Mapping(to="#0:residual.data.document", kind="residual")
            for root in (SNAPSHOT, UPDATE)
        },
    }

    def __init__(self, clock=None, *, synthetic: bool = True, zone: ZoneBasis | None = None) -> None:
        """`zone` is the offset of a document whose times state none, and where the caller has it
        from."""
        super().__init__(clock, synthetic=synthetic)
        if zone is not None and not isinstance(zone, ZoneBasis):
            raise TypeError("zone must be a ZoneBasis(offset, basis)")
        self._zone = zone

    def detect(self, raw: bytes | dict) -> bool | None:
        """The root element only."""
        try:
            twin = raw if isinstance(raw, dict) else twin_of(self._octets(raw))
        except (ValueError, TypeError):
            return False
        return [key for key in twin if key in (SNAPSHOT, UPDATE)] == list(twin) != []

    @staticmethod
    def _octets(raw: Any) -> bytes | str:
        if isinstance(raw, (bytes, bytearray, memoryview)):
            return bytes(raw)
        if isinstance(raw, str):
            return raw
        raise Aixm45Refused(
            "unsupported-input", "a document is handed over as its XML or as its parsed twin"
        )

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One document -> an Entity per feature in document order, then the drawn areas."""
        if isinstance(raw, dict):
            _check_twin(raw)
            twin = raw
        else:
            twin = twin_of(self._octets(raw))
        root, beside = _root_of(twin)
        _known_root(root)
        content = twin[root]
        if not isinstance(content, dict) or not isinstance(content.get("members"), list):
            raise Aixm45Refused("bad-twin", f"{root} holds no list of features")
        features = content["members"]
        if not features:
            raise Aixm45Refused("no-feature", f"{root} states no feature")
        if len(features) > MAX_FEATURES:
            raise Aixm45Refused("too-many-features", f"{root} states more than {MAX_FEATURES}")
        document, notes = self._document(root, content)
        groups = content.get("groups", [])
        members = [
            self._member(index, member, root, document, groups, notes)
            for index, member in enumerate(features)
        ]
        plans = self._plans(members, document)
        head = {key: value for key, value in content.items() if key != "members"}
        stamp = self.source_ref().model_copy(update={"observed_at": document.created})
        return [
            *(
                self._entity(
                    member,
                    document,
                    stamp,
                    {"document": head, **({"beside_root": beside} if beside else {})}
                    if member.index == 0
                    else {},
                )
                for member in members
            ),
            *(self._plan(member, airspace, document, stamp) for member, airspace in plans),
        ]

    def _document(self, root: str, content: dict) -> tuple[DocumentBlock, list[str]]:
        def stated(name: str) -> str:
            value = content.get("@" + name)
            if not isinstance(value, str) or not value.strip():
                raise Aixm45Refused("missing-item", f"{root}/@{name} is not stated")
            return value.strip()

        version = stated("version")
        if version not in VERSIONS:
            raise Aixm45Refused(
                "unsupported-version", f"{root}/@version is not one of {', '.join(VERSIONS)}"
            )
        number = content.get("@number")
        if number is not None and (type(number) is not str or not _COUNT.fullmatch(number.strip())):
            raise Aixm45Refused("bad-number", f"{root}/@number is not a count")
        zoned = []
        block = DocumentBlock(
            kind="snapshot" if root == SNAPSHOT else "update",
            version=version,
            origin=stated("origin"),
            created=self._instant(stated("created"), f"{root}/@created", zoned),
            effective=self._instant(stated("effective"), f"{root}/@effective", zoned),
            number=None if number is None else int(number),
        )
        if zoned and self._zone is not None:
            return block, [
                f"no zone is stated in {' or '.join(zoned)}: the caller stated {self._zone.offset} "
                f"({self._zone.basis.strip()})"
            ]
        return block, []

    def _instant(self, text: str, where: str, zoned: list[str]) -> _dt.datetime:
        match = _DATE_TIME.fullmatch(text)
        instant = None
        if match is not None:
            if match["zone"] is None:
                if self._zone is None:
                    raise Aixm45Refused(
                        "no-zone",
                        f"{where} states no time zone and none is assumed; the caller states it with "
                        "Aixm45Adapter(zone=ZoneBasis(offset, basis))",
                    )
                zoned.append(where.rsplit("/", 1)[1])
                text += self._zone.offset
            try:
                instant = codec.instant_of(codec.read_time_position(text))
            except OverflowError:
                instant = None
        if instant is None:
            raise Aixm45Refused("bad-time", f"{where} is not a date-time as XML Schema writes one")
        return instant

    def _member(
        self, index: int, raw: Any, root: str, document: DocumentBlock, groups: Any, notes: list[str]
    ) -> _Member:
        where = f"{root}/members[{index}]"
        if not isinstance(raw, dict):
            raise Aixm45Refused("bad-twin", f"{where} is not a feature")
        change = group = None
        if root == UPDATE:
            change = raw.get("change")
            if change not in CHANGES:
                raise Aixm45Refused("bad-structure", f"{where} is not a New, Changed or Withdrawn")
            group = _group(raw.get("group"), groups, where)
        named = [name for name in raw if name in ELEMENTS]
        keys = [name for name in raw if _UID.fullmatch(name)]
        if change == "Withdrawn":
            if named or len(keys) != 1 or keys[0][:3] not in ELEMENTS or len(keys[0]) != 6:
                raise Aixm45Refused("bad-structure", f"{where} withdraws no one feature by its key")
            element, node, held = keys[0][:3], None, raw[keys[0]]
        else:
            if len(named) != 1:
                unknown = [name for name in raw if name[:1] not in ("@", "#", "_") and name.istitle()]
                raise Aixm45Refused(
                    "unknown-feature" if unknown and not named else "bad-structure",
                    f"{where} states no one feature of the schema",
                )
            element = named[0]
            node = _El(raw[element], f"{where}/{element}")
            held = node.node.get(f"{element}Uid")
        key = _key_of(held, f"{where}/{element}Uid")
        block = FeatureBlock(
            element=element,
            reading="typed" if node is not None and element in READ else "identity",
            document=document,
            change=change,
            group=group,
            key=key,
            mid=held.get("@mid"),
        )
        if change == "Changed" and f"{element}Uid" in raw:
            block.previous_key = _key_of(raw[f"{element}Uid"], f"{where}/{element}Uid")
            block.previous_entity_id = ids.derive(SYSTEM, _external(element, block.previous_key))
        timing = {None: T_SNAPSHOT, "Withdrawn": T_WITHDRAWN}.get(change, T_UPDATE)
        member = _Member(
            index=index,
            raw=raw,
            element=element,
            change=change,
            external=_external(element, key),
            block=block,
            notes=[T_KEY, timing, *notes],
        )
        own = _El(held, f"{where}/{element}Uid")
        if block.reading == "typed":
            assert node is not None
            block.references = _references(node, f"{element}Uid")
            READ[element][0](node, own, block)
            _position(member)
        elif element == "Abd":
            block.border = Border(plan_object_id=_plan_id(own), not_drawn="withdrawn")
        return member

    @staticmethod
    def _plans(members: list[_Member], document: DocumentBlock) -> list[tuple[_Member, Airspace | None]]:
        """The borders that are drawn, each with the airspace feature that states its limits."""
        airspaces: dict[str, list[Airspace]] = {}
        borders: dict[uuid.UUID, int] = {}
        for member in members:
            if member.block.airspace is not None:
                airspaces.setdefault(member.external, []).append(member.block.airspace)
            if member.block.border is not None:
                area = member.block.border.plan_object_id
                borders[area] = borders.get(area, 0) + 1
        drawn = []
        for member in members:
            border = member.block.border
            if border is None:
                continue
            if border.not_drawn is None and borders[border.plan_object_id] > 1:
                border.not_drawn = "stated-twice"
            if border.not_drawn is not None:
                continue
            stated = airspaces.get(_external("Ase", member.block.key["AseUid"]), [])
            border.limits_from = (
                "this-document"
                if len(stated) == 1
                else "stated-twice" if stated else "not-in-this-document"
            )
            drawn.append((member, stated[0] if len(stated) == 1 else None))
        return drawn

    def _entity(
        self, member: _Member, document: DocumentBlock, stamp: Any, extra: dict[str, Any]
    ) -> Entity:
        block = member.block
        state = block.runway.state if block.runway else None
        previous = (
            [SourceId(system=SYSTEM, external_id=_external(member.element, block.previous_key))]
            if block.previous_key
            else []
        )
        return Entity(
            source=stamp.model_copy(
                update={
                    "original_id": block.mid,
                    "record_index": member.index,
                    "transformations": member.notes,
                }
            ),
            source_ids=[SourceId(system=SYSTEM, external_id=member.external), *previous],
            entity_id=ids.derive(SYSTEM, member.external),
            entity_type=READ[member.element][1] if member.element in READ else EntityType.UNKNOWN,
            affiliation=Affiliation.UNKNOWN,
            position=member.position,
            status=OperationalStatus(state=state, namespace=f"{FORMAT_NAME} 4.5 codeStsSfc")
            if state
            else None,
            attributes={"aixm45": block.model_dump(mode="json", exclude_none=True)},
            valid_from=document.effective,
            valid_to=document.effective if member.change == "Withdrawn" else None,
            residual=Residual(namespace=FORMAT_NAME, data={"member": member.raw, **extra}),
        )

    @staticmethod
    def _plan(
        member: _Member, airspace: Airspace | None, document: DocumentBlock, stamp: Any
    ) -> PlanObject:
        border = member.block.border
        assert border is not None
        key = member.block.key["AseUid"]
        geometry = {"type": "Polygon", "coordinates": [_ring(border)]}
        validity = (
            TemporalValidity(observed_at=document.effective)
            if document.kind == "snapshot"
            else TemporalValidity(valid_from=document.effective)
        )
        notes, vertical = [*member.notes, T_RING], None
        if airspace is None:
            notes.append(T_NO_LIMITS)
        elif airspace.lower is None and airspace.upper is None:
            notes.append(T_UNSTATED_LIMITS)
        else:
            notes.append(T_LIMITS)
            vertical = VerticalExtent(lower=_bound(airspace.lower), upper=_bound(airspace.upper))
            for which, limit in (("lower", airspace.lower), ("upper", airspace.upper)):
                if limit is not None and limit.cdm is None:
                    notes.append(f"the {which} limit is not in area.vertical: {limit.not_projected}")
        return PlanObject(
            source=stamp.model_copy(
                update={
                    "original_id": member.block.mid,
                    "record_index": member.index,
                    "transformations": notes,
                }
            ),
            source_ids=[
                SourceId(system=SYSTEM, external_id=member.external),
                SourceId(system=SYSTEM, external_id=_external("Ase", key)),
            ],
            object_id=border.plan_object_id,
            object_type=ObjectType.CONTROL_MEASURE,
            label=key.get("codeId"),
            geometry=geometry,
            validity=validity,
            area=Area(geometry=geometry, vertical=vertical, validity=validity),
            residual=Residual(
                namespace=FORMAT_NAME, data={"AbdUid": member.raw["Abd"]["AbdUid"]}
            ),
        )


def _group(index: Any, groups: Any, where: str) -> GroupBlock:
    held = None
    if type(index) is str and _COUNT.fullmatch(index) and isinstance(groups, list):
        held = groups[int(index)] if int(index) < len(groups) else None
    if not isinstance(held, dict):
        raise Aixm45Refused("bad-twin", f"{where} names no group of the document")
    return GroupBlock(
        index=int(index),
        name=held.get("@Name"),
        sub_name=held.get("@SubName"),
        reason=held.get("@Reason"),
    )
