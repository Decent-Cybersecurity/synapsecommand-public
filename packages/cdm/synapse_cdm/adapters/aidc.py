"""`aidc`, #50 in the ordinal table: AIDC messages between ATS units -> CDM, ingest only.

WHAT A PAYLOAD IS
-----------------
One message of the Pan Regional (NAT and APAC) Interface Control Document for ATS Interfacility Data
Communications, Version 1.0 of September 2014, as its octets or as the parsed twin `twin_of`
builds. A message is a header, whose numbered optional data fields carry the message number, the
reference, the time stamp and the checksum, and one text in parentheses (section 3.2 and 4.1). Both
are needed: the text alone names neither its sender nor its time, so it is refused (`no-header`).

The twin is `{"header": {...}, "text": "(...)", "fields": {...}}`: the header by name, the text as
it stands, because the checksum is over it, and the text's fields under the numbers of the document
(`7`, `13`, `14`, `16`, then `amendment` for the fields that Field 22 introduces).

WHERE THIS DOCUMENT ENDS
------------------------
The document takes the inside of Fields 8, 9, 10, 15c and 18 from ICAO Doc 4444, which is sold and
not pinned here. Those fields are carried as the text the message states, under their number, and
not decomposed. What the document defines itself is read item by item: Field 14 with its block
level, crossing condition, Mach number and deviation; the text elements of TRU, FAN and FCN; and the
error report of LRM.

WHAT ONE MESSAGE BECOMES
------------------------
One `Event`: `PLAN_INJECT` for CPL, the current flight plan, `STATUS_CHANGE` for the other twenty.
EMG is a WARNING and every other message INFO. `payload["aidc"]` is `aidc-message/1`
(`MessageBlock`), whose `role` says whether the message notifies, co-ordinates, proposes or answers,
and the residual is the whole twin. No `Entity` is made, not even for the position in a FAN message,
and no `PlanObject`: no message identifies the flight, so a later one could not replace a route
(decision D101 of `docs/adapter-expansion-implementation.md`).

IDENTITY AND TIME
-----------------
A message is its originator, its message identification number and its time stamp, which is also
`observed_at`. The call sign is data and never a key.

REFUSALS
--------
`AidcRefused(code, text)`, a `ValueError`. A checksum that does not match is refused
(`crc-mismatch`), because the text is then not the one that was sent.
"""

from __future__ import annotations

import datetime as _dt
import re
from typing import Any, Literal, NamedTuple

from synapse_cdm import ids, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters.aixm_codec import Contract
from synapse_cdm.enums import EventType, Severity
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
from synapse_cdm.models import CDMBase, Event, Residual, SourceId, Timestamp

SYSTEM = "AIDC"
FORMAT_NAME = "AIDC (ATS Interfacility Data Communications)"
FORMAT_VERSION = "Pan Regional (NAT and APAC) ICD for AIDC, Version 1.0, September 2014"
CONTRACT = "aidc-message/1"

MAX_INPUT_BYTES = 64 * 1024
MAX_DEPTH = 8
MAX_OBJECTS = 1

#: The time stamp has a two-digit year and the document names no century.
CENTURY = 2000


class AidcRefused(ValueError):
    """A refusal by name: `code` is what a caller switches on, and the text quotes no value."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"aidc refuses this message ({code}): {text}")
        self.code, self.text = code, text

    def __reduce__(self):
        return (type(self), (self.code, self.text))


Role = Literal[
    "notification", "co-ordination", "transfer", "cancellation", "proposal", "answer",
    "confirmation", "information",
]


class Composition(NamedTuple):
    """One message type: its name, the section with its format, what it does, the numbered fields it
    states in order, those that Field 22 may and must add, and the name of its text part."""

    name: str
    section: str
    role: Role
    fields: tuple[str, ...]
    optional: tuple[str, ...] = ()
    mandatory: tuple[str, ...] = ()
    text: str | None = None


_WHO = ("7", "13", "16")
_ESTIMATE = ("7", "13", "14", "16")
_PLAN = ("8", "9", "10", "15", "18")

#: The 21 messages of Table 4-3, with the fields of Table 4-6 and of sections 4.4 to 4.9.
MESSAGES = {
    "ABI": Composition("Advance Boundary Information", "4.4.1", "notification", _ESTIMATE,
                       _PLAN, ("9", "15")),
    "CPL": Composition("Current Flight Plan", "4.5.1", "co-ordination",
                       ("7", "8", "9", "10", "13", "14", "15", "16", "18")),
    "EST": Composition("Coordination Estimate", "4.5.2", "co-ordination", _ESTIMATE),
    "PAC": Composition("Preliminary Activate", "4.5.3", "co-ordination", _ESTIMATE, _PLAN),
    "MAC": Composition("Cancellation of Notification and/or Coordination", "4.5.4",
                       "cancellation", _WHO, ("14", "18")),
    "CDN": Composition("Coordination Negotiation", "4.5.5", "proposal", _WHO,
                       ("10", "14", "15", "18", "DEST")),
    "ACP": Composition("Acceptance", "4.5.6", "answer", _WHO),
    "REJ": Composition("Rejection", "4.5.7", "answer", _WHO),
    "PCM": Composition("Profile Confirmation Message", "4.5.8", "confirmation", _ESTIMATE, _PLAN),
    "PCA": Composition("Profile Confirmation Acceptance", "4.5.9", "answer", _WHO),
    "TRU": Composition("Track Update", "4.5.10", "co-ordination", _WHO, text="track"),
    "TOC": Composition("Transfer of Control", "4.6.1", "transfer", _WHO),
    "AOC": Composition("Acceptance of Control", "4.6.2", "transfer", _WHO),
    "EMG": Composition("Emergency", "4.7.1", "information", ("7", "18")),
    "MIS": Composition("Miscellaneous", "4.7.2", "information", ("7", "18")),
    "LAM": Composition("Logical Acknowledgement Message", "4.8.1", "answer", ()),
    "LRM": Composition("Logical Rejection Message", "4.8.2", "answer", ("18",)),
    "ASM": Composition("Application Status Monitor", "4.8.3", "information", ()),
    "FAN": Composition("FANS Application Message", "4.8.4", "information", _WHO, text="application"),
    "FCN": Composition("FANS Completion Notification", "4.8.5", "information", _WHO,
                       text="notification"),
    "ADS": Composition("Surveillance ADS-C", "4.9.1", "information", _WHO, text="report"),
}  # fmt: skip

#: Field 18 of these holds the RMK/ indicator only (section 4.2.7.4).
_REMARK_ONLY = ("MAC", "EMG", "MIS", "LRM")

T_IDENTITY = "identity: the originator, the message identification number and the time stamp; the call sign is data"
T_OBSERVED = "observed_at is the time stamp of the header, the time the sending system released the message"
T_CENTURY = "a two-digit year is read as 20YY: the document states no century and dates from 2014"

_CAP = (
    "This is an IMPLEMENTATION CAP chosen on 2026-12-25 and is NOT the format's normative maximum."
)
_TESTS = "tests/test_cdm_aidc_adapter.py::"


# -- text to twin --------------------------------------------------------------------------------

HHMM = r"(?:[01][0-9]|2[0-3])[0-5][0-9]"
UNIT = r"[A-Z]{8}"
#: Header item: its syntax. The names are this package's; the comment gives the document's.
HEADER = {
    "priority": "FF|SS",  # section 3.2.2
    "filing_time": rf"(?:0[1-9]|[12][0-9]|3[01]){HHMM}",
    "originator": UNIT,
    "message_id": r"[0-9]{6}",  # ODF 2
    "reference": r"[A-Z]{4}[0-9]{6}",  # ODF 3
    "time_stamp": r"[0-9]{12}",  # ODF 4
    "crc": r"[0-9A-F]{4}",  # ODF 5
}
_HEADER = re.compile(
    rf"[ \r\n]*(?:(?P<priority>FF|SS) (?P<addressees>{UNIT}(?:[ \r\n]+{UNIT})*)[ \r\n]+)?"
    rf"(?P<filing_time>[0-9]{{6}}) (?P<originator>{UNIT}) "
    r"2\.(?P<message_id>[0-9]{6})-(?:3\.(?P<reference>[A-Z]{4}[0-9]{6})-)?"
    r"4\.(?P<time_stamp>[0-9]{12})-5\.(?P<crc>[0-9A-F]{4})-[ \r\n]*"
)


def crc_of(text: str) -> str:
    """CRC-CCITT (XModem) over the printable characters of the text, parentheses included (section
    3.2.8): polynomial 1021, initial value 0."""
    value = 0
    for octet in text.encode("ascii"):
        if octet < 0x20:
            continue
        value ^= octet << 8
        for _ in range(8):
            value = (value << 1) ^ 0x1021 if value & 0x8000 else value << 1
        value &= 0xFFFF
    return f"{value:04X}"


def _decoded(octets: bytes | str) -> str:
    if len(octets) > MAX_INPUT_BYTES:
        raise AidcRefused("too-large", "the message is over the input bound")
    try:
        text = octets if isinstance(octets, str) else bytes(octets).decode("ascii")
        text.encode("ascii")
    except UnicodeError:
        raise AidcRefused("bad-character", "the message holds a character outside IA-5") from None
    if any(c not in "\r\n" and not " " <= c <= "~" for c in text):
        raise AidcRefused(
            "bad-character", "the message holds a control character; the envelope is not read"
        )
    return text


def twin_of(octets: bytes | str) -> dict:
    """The parsed twin of one message."""
    text = _decoded(octets)
    match = _HEADER.match(text)
    if match is None:
        if text.lstrip(" \r\n").startswith("("):
            raise AidcRefused(
                "no-header", "the text states neither its sender nor its time; the header does"
            )
        raise AidcRefused("bad-header", "no header of section 3.2 with data fields 2, 4 and 5")
    header = {name: value for name, value in match.groupdict().items() if value is not None}
    if "addressees" in header:
        header["addressees"] = header["addressees"].split()
    body = text[match.end() :].rstrip(" \r\n")
    return {"header": header, "text": body, "fields": _fields(body)}


def _fields(text: str) -> dict[str, Any]:
    """The fields of one text by number. A line break is a space, and none after a hyphen."""
    if not (text.startswith("(") and text.endswith(")") and len(text) > 2):
        raise AidcRefused("not-a-message", "the text is not one message in parentheses")
    if re.search(r"\)[ \r\n]*\([A-Z]{3}[-)]", text):
        raise AidcRefused("not-a-message", "one transmission holds one message (section 4.1.2)")
    title, hyphen, rest = " ".join(text[1:-1].split()).partition("-")
    composition = MESSAGES.get(title)
    if composition is None:
        if title[:3] in MESSAGES and re.fullmatch(r"[A-Z]+/[A-Z]+[0-9]+.*", title[3:]):
            raise AidcRefused(
                "bad-message-type",
                f"{title[:3]} carries a number in its text, which section 4.2.1 leaves to the header",
            )
        raise AidcRefused("unknown-message-type", "the text opens with no message of Table 4-3")
    names = list(composition.fields)
    further = bool(composition.optional or composition.text)
    parts = rest.split("-", len(names) if further else len(names) - 1) if hyphen else []
    parts = [part.strip() for part in parts]
    if len(parts) < len(names) or (not names and parts):
        raise AidcRefused("bad-composition", f"{title} does not state the fields of its format")
    fields: dict[str, Any] = {"3": title, **dict(zip(names, parts))}
    tail = parts[len(names) :]
    if composition.text:
        if not tail:
            raise AidcRefused("bad-composition", f"{title} states no {composition.text} text")
        fields["text"] = tail[0]
    elif tail:
        fields["amendment"] = _amendment(title, composition, tail[0])
    for name in composition.mandatory:
        if name not in fields.get("amendment", {}):
            raise AidcRefused("bad-composition", f"{title} states no Field {name}")
    return fields


def _amendment(title: str, composition: Composition, text: str) -> dict[str, str]:
    """Field 22: a field number and an oblique stroke before the field, and `DEST/` in a CDN."""
    amended: dict[str, str] = {}
    for part in text.split("-"):
        name, stroke, value = part.strip().partition("/")
        if not stroke or name not in composition.optional:
            raise AidcRefused(
                "bad-amendment", f"{title} is followed by a part that is no field it may state"
            )
        if name in amended:
            raise AidcRefused("repeated-field", f"{title} states Field {name} twice")
        if "DEST" in amended:
            raise AidcRefused("bad-amendment", "DEST/ is the last part of a CDN (section 4.5.5.2)")
        amended[name] = value.strip()
    return amended


def checked_twin(document: dict) -> tuple[dict, dict]:
    """A twin handed over as a dict: its known keys, held to what its own text gives. Any other key
    is left where it stands and never read."""
    header, text, fields = (document.get(name) for name in ("header", "text", "fields"))
    if not (isinstance(header, dict) and isinstance(text, str) and isinstance(fields, dict)):
        raise AidcRefused("bad-twin", "a parsed twin is an object of `header`, `text` and `fields`")
    known = {}
    for name, syntax in HEADER.items():
        value = header.get(name)
        if value is None and name in ("priority", "reference"):
            continue
        if not isinstance(value, str) or not re.fullmatch(syntax, value):
            raise AidcRefused("bad-twin", f"header.{name} is not what the document writes there")
        known[name] = value
    addressees = header.get("addressees")
    if (addressees is None) != ("priority" not in known):
        raise AidcRefused("bad-twin", "a priority and its addressees are stated together")
    if addressees is not None:
        if not isinstance(addressees, list) or not addressees or not all(
            isinstance(a, str) and re.fullmatch(UNIT, a) for a in addressees
        ):
            raise AidcRefused("bad-twin", "header.addressees is not a list of addresses")
        known["addressees"] = addressees
    if _decoded(text) != text.strip(" \r\n"):
        raise AidcRefused("bad-twin", "the text of a parsed twin has nothing around it")
    again = _fields(text)
    if any(fields.get(name) != value for name, value in again.items()):
        raise AidcRefused("bad-twin", "the parsed twin is not one its own text gives")
    if set(fields) & {*_PLAN, *_ESTIMATE, "text", "amendment"} - set(again):
        raise AidcRefused("bad-twin", "the parsed twin states a field that its text does not")
    return known, again


# -- the payload contract ------------------------------------------------------------------------


class Place(Contract):
    """A position as the message writes it: a name, or degrees and minutes with the decimal degrees
    they state, or a place with a bearing and a distance, from which nothing is computed."""

    text: str
    lat: float | None = None
    lon: float | None = None
    reference_point: str | None = None
    bearing: str | None = None
    distance_nm: str | None = None


class Level(Contract):
    """`F330`, a flight level, or `A090`, an altitude in hundreds of feet. `block_upper` closes a
    block. `crossing_level` with its condition says that the flight may be climbing from it
    (`A`), descending from it (`B`) or cruise climbing from it (`C`)."""

    level: str
    block_upper: str | None = None
    crossing_level: str | None = None
    crossing_condition: Literal["A", "B", "C"] | None = None


class MachRestriction(Contract):
    mach: str
    limit: Literal["exactly", "or greater", "or less"]


class Deviation(Contract):
    """A clearance off the route: a parallel offset, or room to deviate for weather."""

    kind: Literal["offset", "weather"]
    distance_nm: int
    side: Literal["left", "right", "either"]


class Estimate(Contract):
    """Field 14."""

    position: Place
    time: str
    level: Level
    mach_restriction: MachRestriction | None = None
    deviation: Deviation | None = None


class RouteText(Contract):
    """Field 15: the speed, the level and the route as text. `truncated` is the document's `T`."""

    speed: str
    level: str
    route: str
    truncated: bool


class ErrorReport(Contract):
    """What an LRM says of the message it rejects: the code of Table 5-1, the field, the text."""

    error_code: str
    field_number: str | None = None
    error_text: str | None = None


class TrackUpdate(Contract):
    """The elements of a TRU. `speed_cancelled` and `deviation_cancelled` are its zeros."""

    requested_level: Level | None = None
    present_level: str | None = None
    heading_magnetic: str | None = None
    cleared_level: Level | None = None
    speed: str | None = None
    speed_cancelled: bool | None = None
    direct_to: Place | None = None
    deviation: Deviation | None = None
    deviation_cancelled: bool | None = None


class DataLinkLogon(Contract):
    """The elements of a FAN."""

    message_identifier: str
    logon_aircraft_identification: str
    registration: str
    aircraft_address: str | None = None
    position: Place | None = None
    applications: list[str]


class ConnectionStatus(Contract):
    """The elements of an FCN. `status` is the code of Table 4-4; what 0 means depends on which of
    the two units sent the message, which the message does not say."""

    status: Literal["0", "1", "2"]
    frequency: str | None = None


class MessageReference(Contract):
    """The first message of the dialogue by its number, and the location the last one came from."""

    location: str
    message_id: str


class MessageBlock(Contract):
    """`aidc-message/1`, at `payload["aidc"]` of every Event of this adapter."""

    contract: Literal["aidc-message/1"]
    message_type: str
    message_name: str
    role: Role
    originator: str
    addressees: list[str] | None = None
    priority: Literal["FF", "SS"] | None = None
    filing_time: str
    message_id: str
    referenced_message: MessageReference | None = None
    time_stamp: Timestamp
    crc: str
    aircraft_identification: str | None = None
    functional_address: str | None = None
    ssr_code: str | None = None
    departure: str | None = None
    destination: str | None = None
    estimate: Estimate | None = None
    #: Fields 8, 9, 10 and 18 as text, under their numbers.
    field_8: str | None = None
    field_9: str | None = None
    field_10: str | None = None
    field_18: str | None = None
    route: RouteText | None = None
    amended_destination: Place | None = None
    remark: str | None = None
    error: ErrorReport | None = None
    track_update: TrackUpdate | None = None
    data_link_logon: DataLinkLogon | None = None
    connection: ConnectionStatus | None = None
    #: An ADS-C report is in the residual, encoded as the aircraft sent it; `none` is its zero, which
    #: says that no further report will come.
    surveillance_report: Literal["in the residual", "none"] | None = None


# -- the syntax the document itself defines ------------------------------------------------------

LEVEL = r"[FA][0-9]{3}"


def _valued(name: str, text: str, syntax: str) -> re.Match:
    match = re.fullmatch(syntax, text)
    if match is None:
        raise AidcRefused("bad-value", f"{name} is not what the document writes there")
    return match


def _place(name: str, text: str) -> Place:
    grid = re.fullmatch(
        r"([0-9]{2})([0-9]{2})?([NS])([0-9]{3})([0-9]{2})?([EW])", text
    )
    if grid is not None:
        if (grid[2] is None) != (grid[5] is None):
            raise AidcRefused("bad-position", f"{name} mixes whole degrees with minutes")
        minutes = int(grid[2] or 0), int(grid[5] or 0)
        lat, lon = int(grid[1]) + minutes[0] / 60, int(grid[4]) + minutes[1] / 60
        if max(minutes) > 59 or lat > 90 or lon > 180:
            raise AidcRefused("bad-position", f"{name} is not on the earth")
        return Place(
            text=text,
            lat=round(-lat if grid[3] == "S" else lat, 7),
            lon=round(-lon if grid[6] == "W" else lon, 7),
        )
    relative = re.fullmatch(r"([A-Z]{2,5})([0-9]{3})([0-9]{3})", text)
    if relative is not None:
        return Place(
            text=text, reference_point=relative[1], bearing=relative[2], distance_nm=relative[3]
        )
    _valued(name, text, r"[A-Z0-9]{2,5}")
    return Place(text=text)


def _level(name: str, text: str, conditions: str = "ABC") -> Level:
    """One level, a block of two, or either with a level and a condition behind it."""
    match = _valued(name, text, rf"({LEVEL})(?:({LEVEL}))??(?:({LEVEL})([{conditions}]))?")
    if match[2] and match[4] == "C":
        raise AidcRefused("bad-value", f"{name} cruise climbs into a block (section 4.2.4.3.2)")
    return Level(
        level=match[1], block_upper=match[2], crossing_level=match[3], crossing_condition=match[4]
    )


def _deviation(name: str, text: str) -> Deviation:
    match = _valued(name, text, r"([OW])([1-9][0-9]{0,2})([LRE])")
    if match[1] == "O" and match[3] == "E":
        raise AidcRefused("bad-value", f"{name} is an offset to both sides (section 2.3.9.3)")
    return Deviation(
        kind="offset" if match[1] == "O" else "weather",
        distance_nm=int(match[2]),
        side={"L": "left", "R": "right", "E": "either"}[match[3]],
    )


def _estimate(text: str) -> Estimate:
    position, *rest = text.split("/")
    if not 1 <= len(rest) <= 3:
        raise AidcRefused("bad-value", "Field 14 does not state a position, a time and a level")
    clock = _valued("Field 14", rest[0], rf"({HHMM}(?:[0-5][0-9])?)([FA].*)")
    mach = deviation = None
    for index, item in enumerate(rest[1:]):
        if index == 0 and "M" in item:
            stated = _valued("Field 14", item, r"([GEL])(M[0-9]{3})")
            limit = {"G": "or greater", "E": "exactly", "L": "or less"}[stated[1]]
            mach = MachRestriction(mach=stated[2], limit=limit)
        elif deviation is None:
            deviation = _deviation("Field 14", item)
        else:
            raise AidcRefused("bad-value", "Field 14 states two deviations")
    return Estimate(
        position=_place("Field 14", position),
        time=clock[1],
        level=_level("Field 14", clock[2]),
        mach_restriction=mach,
        deviation=deviation,
    )


def _route(text: str) -> RouteText:
    match = _valued("Field 15", text, r"([NM][0-9]+)([FA][0-9]{3}) (\S.*)")
    _valued("Field 15", match[1], r"N[0-9]{4}|M[0-9]{3}")
    return RouteText(
        speed=match[1], level=match[2], route=match[3], truncated=match[3].split()[-1] == "T"
    )


def _elements(title: str, text: str, order: tuple[str, ...]) -> dict[str, list[str]]:
    """The `NAME/value` elements of a text part, one space apart and in the order listed."""
    found: dict[str, list[str]] = {}
    last = 0
    for word in text.split(" "):
        name, stroke, value = word.partition("/")
        if not stroke or not value or name not in order:
            raise AidcRefused("bad-element", f"{title} states a part that is none of its elements")
        if order.index(name) < last:
            raise AidcRefused("bad-element", f"{title} does not state its elements in their order")
        last = order.index(name)
        if name in found and name != "FCO":
            raise AidcRefused("bad-element", f"{title} states {name} twice")
        found.setdefault(name, []).append(value)
    return found


def _track_update(text: str) -> TrackUpdate:
    stated = {
        name: values[0]
        for name, values in _elements(
            "TRU", text, ("RFL", "PRL", "HDG", "CFL", "SPD", "DCT", "OTD")
        ).items()
    }
    items: dict[str, Any] = {}
    if "RFL" in stated:
        items["requested_level"] = _level("RFL", stated["RFL"], "C")
    if "PRL" in stated:
        items["present_level"] = _valued("PRL", stated["PRL"], LEVEL)[0]
    if "HDG" in stated:
        syntax = "00[1-9]|0[1-9][0-9]|[12][0-9]{2}|3[0-5][0-9]|360"
        items["heading_magnetic"] = _valued("HDG", stated["HDG"], syntax)[0]
    if "CFL" in stated:
        items["cleared_level"] = _level("CFL", stated["CFL"])
    if stated.get("SPD") == "0":
        items["speed_cancelled"] = True
    elif "SPD" in stated:
        items["speed"] = _valued("SPD", stated["SPD"], "M[0-9]{3}|I[0-9]{4}")[0]
    if "DCT" in stated:
        items["direct_to"] = _place("DCT", stated["DCT"])
    if stated.get("OTD") == "0":
        items["deviation_cancelled"] = True
    elif "OTD" in stated:
        items["deviation"] = _deviation("OTD", stated["OTD"])
    return TrackUpdate(**items)


def _logon(text: str) -> DataLinkLogon:
    stated = _elements("FAN", text, ("SMI", "FMH", "REG", "CODE", "FPO", "FCO"))
    for name in ("SMI", "FMH", "REG", "FCO"):
        if name not in stated:
            raise AidcRefused("bad-element", f"FAN states no {name}")
    position = _place("FPO", stated["FPO"][0]) if "FPO" in stated else None
    if position is not None and position.lat is None:
        raise AidcRefused("bad-value", "FPO is not a latitude and a longitude")
    return DataLinkLogon(
        message_identifier=_valued("SMI", stated["SMI"][0], "[A-Z0-9]{3}")[0],
        logon_aircraft_identification=_valued("FMH", stated["FMH"][0], "[A-Z0-9]{2,7}")[0],
        registration=_valued("REG", stated["REG"][0], "[A-Z0-9][A-Z0-9-]*")[0],
        aircraft_address=_valued("CODE", stated["CODE"][0], "[0-9A-F]{6}")[0]
        if "CODE" in stated
        else None,
        position=position,
        applications=[_valued("FCO", v, "(?:ATC|ADS)(?:0[1-9]|[1-9][0-9])")[0] for v in stated["FCO"]],
    )


def _connection(text: str) -> ConnectionStatus:
    stated = _elements("FCN", text, ("CPD", "FREQ"))
    if "CPD" not in stated:
        raise AidcRefused("bad-element", "FCN states no CPD")
    frequency = None
    if "FREQ" in stated:
        frequency = _valued("FREQ", stated["FREQ"][0], r"(?=.{1,7}\Z)[1-9][0-9]*(?:\.[0-9]+)?")[0]
    return ConnectionStatus(status=_valued("CPD", stated["CPD"][0], "[012]")[0], frequency=frequency)


def _error(remark: str) -> ErrorReport:
    match = _valued("RMK/ of LRM", remark, r"([1-9][0-9]{0,2})/([A-Z0-9]{0,6}| )/(.{0,256})")
    return ErrorReport(
        error_code=match[1], field_number=match[2].strip() or None, error_text=match[3].strip() or None
    )


def _instant(text: str) -> _dt.datetime:
    parts = [int(text[i : i + 2]) for i in range(0, 12, 2)]
    try:
        return _dt.datetime(CENTURY + parts[0], *parts[1:], tzinfo=_dt.timezone.utc)
    except ValueError:
        raise AidcRefused("bad-date", "the time stamp is not a day and a time") from None


class AidcAdapter(Adapter):
    """One AIDC message in; one Event out."""

    name = "aidc"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `PUBLIC_GOVERNMENT`: a public body offers the document free of charge
    #: (`fixtures/aidc/spec/aidc_terms.json`). It is not redistributed.
    metadata = AdapterMetadata(
        id="aidc",
        name="AIDC message translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter aidc` reports translate, schema, provenance, lossless "
            "(basis: ledger, MAPPINGS declared, no LOST leaf) and golden PASS on every fixture. "
            "Every fixture is synthetic, and the document has no machine-readable form to validate "
            "one against. L4 is NOT declared: the adapter is ingest-only, so the roundtrip check "
            "is inapplicable rather than passed.",
            external_exercise=None,
        ),
        claim_status=ClaimStatus.VERIFIED,
        claim_external_system=None,
        profiles=[],
        capabilities=Capabilities(
            wire=True,
            directions_exercised=["ingest"],
            message_types=[
                "CPL: one PLAN_INJECT Event",
                ", ".join(t for t in MESSAGES if t != "CPL") + ": one STATUS_CHANGE Event, a "
                "WARNING for EMG",
            ],
            limits=Limits(
                max_input_bytes=MAX_INPUT_BYTES,
                max_depth=MAX_DEPTH,
                max_objects=MAX_OBJECTS,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_decompressed_bytes": "this adapter inflates nothing",
                    "max_parse_seconds": "no wall-clock bound is enforced by this adapter; the "
                    "conformance suite's parser worker kills a decode that overruns its deadline, "
                    "and the byte bound makes every walk linear in a bounded input",
                },
                declared_because={
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "The document states no maximum message size, and its longest example is "
                            "under 1 KB. 64 KiB (`aidc.MAX_INPUT_BYTES`) is over sixty times that. "
                            + _CAP
                        ),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time, and `aidc._decoded` "
                            "reads the same bound off the text"
                        ),
                        test="tests/test_cdm_input_bounds.py::"
                        "test_every_adapter_refuses_one_octet_over_its_declared_bound",
                    ),
                    "max_depth": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "The deepest twin nests 3 containers (`fields.amendment`), and 8 "
                            "(`aidc.MAX_DEPTH`) leaves room above it. " + _CAP
                        ),
                        enforced_at=(
                            "a parsed twin (a dict) is held to it by the base class's "
                            "`enforce_depth_bound` before `to_cdm` runs; the text has no nesting"
                        ),
                        test=_TESTS + "test_a_twin_past_the_depth_bound_is_refused",
                    ),
                    "max_objects": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source="One message is one Event. " + _CAP,
                        enforced_at="`AidcAdapter.to_cdm` builds one Event and nothing else",
                        test=_TESTS + "test_every_message_is_one_event",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "a text has no unknown field: its parts are the fields of its message type, and any "
                "other part is refused. A key a parsed twin holds that this adapter does not know is "
                "kept in the Event's structured residual and never read"
            ),
        ),
        limitations=[
            Limitation(
                id="one-document",
                summary="the PAN ICD Version 1.0 is read; the regional documents before it and what "
                "a bilateral agreement changes are not",
            ),
            Limitation(
                id="doc-4444-fields-are-text",
                summary="Fields 8, 9, 10, 15c and 18 are carried as text and not checked: their "
                "inner syntax is defined in ICAO Doc 4444, which is not pinned here",
            ),
            Limitation(
                id="header-required",
                summary="a text without its header is refused, because only the header states the "
                "sender, the number, the time and the checksum",
            ),
            Limitation(
                id="envelope-not-read",
                summary="the control characters and the transmission line that a fixed network puts "
                "around a message are refused, and so is optional data field 1",
            ),
            Limitation(
                id="two-digit-years",
                summary="the year of the time stamp is read as 20YY, and a time in a message stays "
                "hours and minutes: no date is supplied",
            ),
            Limitation(
                id="no-flight-identifier",
                summary="a message has no identifier for the flight, so the Events about one flight "
                "share only the call sign and the message references they state",
            ),
            Limitation(
                id="messages-not-merged",
                summary="each message is translated alone: no dialogue is held, and nothing says "
                "whether a proposal was accepted but the answer itself",
            ),
            Limitation(
                id="retransmissions-repeat",
                summary="a message sent again keeps its number, so it is the same Event only when it "
                "also keeps its time stamp",
            ),
            Limitation(
                id="no-plan-object",
                summary="no PlanObject is made, not even for a CPL: its route is text, and no "
                "message identifies the flight whose route it would replace",
            ),
            Limitation(
                id="no-aircraft-entity",
                summary="no Entity is made and no Event has a geometry: an estimate is no "
                "observation, and a FAN position is one the sending unit determined",
            ),
            Limitation(
                id="ads-c-report-not-decoded",
                summary="the encoded ADS-C report of an ADS message is carried in the residual only",
            ),
            Limitation(
                id="synthetic-fixtures-only",
                summary="every fixture is synthetic, written from the pinned document",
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

    #: The ledger. The whole twin is the Event's residual, so every leaf binds there; the leaves
    #: that say which message this is, whose and when bind to the typed block too.
    MAPPINGS = {
        **{
            f"header.{name}": (
                Mapping(to=f"event:residual.data.header.{name}", kind="residual"),
                Mapping(to=f"event:payload.aidc.{name}"),
            )
            for name in ("originator", "message_id", "crc", "filing_time")
        },
        "fields.3": (
            Mapping(to="event:residual.data.fields.3", kind="residual"),
            Mapping(to="event:payload.aidc.message_type"),
        ),
        "header": Mapping(to="event:residual.data.header", kind="residual"),
        "text": Mapping(to="event:residual.data.text", kind="residual"),
        "fields": Mapping(to="event:residual.data.fields", kind="residual"),
    }

    def detect(self, raw: bytes | dict) -> bool | None:
        """The header and the message type."""
        try:
            twin = raw if isinstance(raw, dict) else twin_of(self._octets(raw))
            return twin["fields"]["3"] in MESSAGES
        except (KeyError, TypeError, ValueError, AttributeError):
            return False

    @staticmethod
    def _octets(raw: Any) -> bytes | str:
        if isinstance(raw, (bytes, bytearray, memoryview)):
            return bytes(raw)
        if isinstance(raw, str):
            return raw
        raise AidcRefused(
            "unsupported-input", "a message is handed over as its text or as its parsed twin"
        )

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One message -> [its Event]."""
        if isinstance(raw, dict):
            header, fields = checked_twin(raw)
            held = raw
        else:
            held = twin_of(self._octets(raw))
            header, fields = held["header"], held["fields"]
        if crc_of(held["text"]) != header["crc"]:
            raise AidcRefused("crc-mismatch", "the checksum of the header is not that of the text")
        if not re.fullmatch(HEADER["filing_time"], header["filing_time"]):
            raise AidcRefused("bad-value", "the filing time is not a day, an hour and a minute")
        stamp = _instant(header["time_stamp"])
        block = self._block(header, fields, stamp)
        title = block.message_type
        external = f"{block.originator}#{block.message_id}@{times.render(stamp)}"
        event = Event(
            source=self.source_ref().model_copy(
                update={
                    "original_id": f"{block.originator}#{block.message_id}",
                    "observed_at": stamp,
                    "transformations": [T_IDENTITY, T_OBSERVED, T_CENTURY],
                }
            ),
            source_ids=[SourceId(system=SYSTEM, external_id=external)],
            event_id=ids.derive(SYSTEM, external, kind="event"),
            event_type=EventType.PLAN_INJECT if title == "CPL" else EventType.STATUS_CHANGE,
            severity=Severity.WARNING if title == "EMG" else Severity.INFO,
            payload={"aidc": block.model_dump(mode="json", exclude_none=True)},
            observed_at=stamp,
            received_at=self.now(),
            residual=Residual(namespace=FORMAT_NAME, data=held),
        )
        return [event]

    @staticmethod
    def _block(header: dict, fields: dict, stamp: _dt.datetime) -> MessageBlock:
        title = fields["3"]
        composition = MESSAGES[title]
        stated = {**fields, **fields.get("amendment", {})}
        items: dict[str, Any] = {}
        who = stated.get("7")
        if who is not None and who.startswith("/"):
            if title not in ("EMG", "MIS"):
                raise AidcRefused("bad-value", f"{title} names a function and no flight in Field 7")
            items["functional_address"] = _valued("Field 7", who, r"/([A-Z0-9]{1,7})")[1]
        elif who is not None:
            flight = _valued("Field 7", who, r"([A-Z0-9]{2,7})(?:/(A[0-7]{4}))?")
            items["aircraft_identification"], items["ssr_code"] = flight[1], flight[2]
        for number, name in (("13", "departure"), ("16", "destination")):
            if number in stated:
                items[name] = _valued(f"Field {number}", stated[number], "[A-Z]{4}")[0]
        for number in ("8", "9", "10", "18"):
            if number in stated and not (number == "18" and title in _REMARK_ONLY):
                items[f"field_{number}"] = _valued(f"Field {number}", stated[number], ".+")[0]
        if "18" in stated and title in _REMARK_ONLY:
            remark = _valued("Field 18", stated["18"], r"RMK/(.*)")[1].strip()
            if title == "LRM":
                items["error"] = _error(remark)
            else:
                items["remark"] = remark
        if "14" in stated:
            items["estimate"] = _estimate(stated["14"])
        if "15" in stated:
            items["route"] = _route(stated["15"])
        if "DEST" in stated:
            items["amended_destination"] = _place("DEST", stated["DEST"])
        text = stated.get("text")
        if title == "TRU":
            items["track_update"] = _track_update(text)
        elif title == "FAN":
            items["data_link_logon"] = _logon(text)
        elif title == "FCN":
            items["connection"] = _connection(text)
        elif title == "ADS":
            report = _valued("the text of ADS", text, r"ADS/(\S.*)")[1]
            items["surveillance_report"] = "none" if report == "0" else "in the residual"
        reference = header.get("reference")
        return MessageBlock(
            contract="aidc-message/1",
            message_type=title,
            message_name=composition.name,
            role=composition.role,
            originator=header["originator"],
            addressees=header.get("addressees"),
            priority=header.get("priority"),
            filing_time=header["filing_time"],
            message_id=header["message_id"],
            referenced_message=MessageReference(location=reference[:4], message_id=reference[4:])
            if reference
            else None,
            time_stamp=stamp,
            crc=header["crc"],
            **items,
        )
