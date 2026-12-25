"""`gmdss_dsc`, #52 in the ordinal table: maritime digital selective calls -> CDM, ingest only.

WHAT A PAYLOAD IS
-----------------
One call of Recommendation ITU-R M.493-16 (12/2023), as the characters its Tables A1-4.1 to A1-4.11 lay
out: the format specifier twice, the call, the end of sequence, the error-check character and the end
of sequence twice more. Each character is its symbol number as Table A1-1 prints it, `00` to `127`,
and a space or a line break stands between two of them, which is how section 8.3.3 writes its own
example:

    112 112 29 90 00 10 10 105 05 71 20 22 45 08 15 100 127 47 127 127

An expansion sequence of Recommendation ITU-R M.821-1 may follow. The parsed twin (`twin_of`) holds the
same symbols under the names of the document.

The document defines no other written form of a call. The sentence that carries one between devices is
defined in a standard that is sold and is not held here, so a sentence is refused (`sentence-form`).
The dot pattern, the phasing, the ten-element characters with their three check elements and the
second transmission of every character are the receiver's: they are settled before a symbol number
exists.

WHAT ONE CALL BECOMES
---------------------
One `Event`, whose `payload["gmdss_dsc"]` is `gmdss-dsc-call/1` (`CallBlock`) and whose residual is the
whole twin. `kind` says which call it is, and no kind is read as another:

- a distress alert and a distress alert relay are an `ALERT`; every other call, a distress
  acknowledgement and a distress self-cancel (section 8.6) included, is a `STATUS_CHANGE`;
- the severity is the priority the call states (section 6): distress is CRITICAL, urgency WARNING,
  safety ADVISORY, routine and the automatic connection system INFO. A test, a position and a
  polling call and a self-cancel are INFO whatever their category, because none announces anything.

No `Entity` is made, and an acknowledgement is not paired with the call it answers.

POSITION AND TIME
-----------------
Both are what the caller stated. A position is whole minutes, or ten thousandths of one where the
expansion sequence adds them, and `status` keeps five answers apart: `stated`, `not-included` (ten
nines), `no-information` (symbol 126), `not-agreed` and `undefined`, digits that name no place. Only a
stated position is a geometry; `0 00 00 000 00` is one. M.493 names no datum: the coordinates are
written as WGS 84 with that said in `source.transformations`, and a call whose expansion states another
datum has no geometry.

A DAMAGED EXPANSION SEQUENCE NEVER COSTS THE CALL
-------------------------------------------------
The expansion sequence is optional, has a check of its own and follows a distress alert as the normal
case (M.493 section 11.4). `expansion.status` keeps three answers apart: `none`, `read` and `damaged`,
and `expansion.damage` gives the reason. Behind a damaged one the call is read as if it stood alone,
with its position in whole minutes. Nothing of the damaged sequence is read, not even a field that
stands before the damage: its symbols are in the residual as received (`damaged_expansion`), and
`source.transformations` says so. A second call is no expansion sequence and is refused
(`more-than-one-call`).

The time in a call is hours and minutes of UTC, and it is the time of the position. It is given no
date. The call states no time of its own, so whoever hands it over supplies the instant it was on the
air, as the receiving station logged it, `GmdssDscAdapter(as_of=AsOf(instant, basis))`, or it is
refused (`no-call-time`, decision D93).

UNASSIGNED SYMBOLS AND REFUSALS
-------------------------------
A symbol to which Table A1-3 gives no meaning is carried with its number and `status` `unassigned` or
`reserved`. Where the layout of the call would depend on it, the call is refused.

`GmdssDscRefused(code, text)`, a `ValueError`. A call whose error-check character does not match is
refused (`ecc-mismatch`): no symbol is corrected.
"""

from __future__ import annotations

import re
from functools import reduce
from operator import xor
from typing import Any, Literal

from synapse_cdm import ids, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters.aixm_codec import Contract
from synapse_cdm.adapters.geojson import AsOf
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
from synapse_cdm.models import CDMBase, Event, Residual, SourceId

SYSTEM = "GMDSS_DSC"
FORMAT_NAME = "Maritime digital selective calling (Recommendation ITU-R M.493)"
FORMAT_VERSION = "Recommendation ITU-R M.493-16 (12/2023)"
CONTRACT = "gmdss-dsc-call/1"

MAX_INPUT_BYTES = 4 * 1024
MAX_DEPTH = 8
MAX_OBJECTS = 1


class GmdssDscRefused(ValueError):
    """A refusal by name: `code` is what a caller switches on, and the text quotes no value."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"gmdss_dsc refuses this call ({code}): {text}")
        self.code, self.text = code, text

    def __reduce__(self):
        return (type(self), (self.code, self.text))


# -- Table A1-3: the symbols from 100 to 127 -----------------------------------------------------

AREA, DISTRESS, GROUP, ALL_SHIPS, INDIVIDUAL, AUTOMATIC = 102, 112, 114, 116, 120, 123
ROUTINE, CONNECTION, SAFETY, URGENCY = 100, 106, 108, 110
POLLING, UNABLE, DISTRESS_ACK, RELAY, TEST, SHIP_POSITION = 103, 104, 110, 112, 118, 121
ACK_RQ, ACK_BQ, END = 117, 122, 127
#: "Symbol transmitted in place of unused message information", the note `*` of the table.
NO_INFORMATION = 126

FORMATS = {
    AREA: "geographical area",
    DISTRESS: "distress",
    GROUP: "ships having common interest",
    ALL_SHIPS: "all ships",
    INDIVIDUAL: "individual stations",
}
#: 106 is the automatic connection system in section 6.3 and Table A1-4.9.2; its cell has a note only.
CATEGORIES = {
    ROUTINE: "routine",
    CONNECTION: "automatic connection system",
    SAFETY: "safety",
    URGENCY: "urgency",
    DISTRESS: "distress",
}
NATURES = {
    100: "fire, explosion",
    101: "flooding",
    102: "collision",
    103: "grounding",
    104: "listing, in danger of capsizing",
    105: "sinking",
    106: "disabled and adrift",
    107: "undesignated distress",
    108: "abandoning ship",
    109: "piracy/armed robbery attack",
    110: "man overboard",
    NO_INFORMATION: "no information",
}
#: Table A1-4.2 gives the acknowledgement of a radio beacon's alert the nature 112, and no other table.
NATURE_EPIRB = {112: "EPIRB"}
FIRST_TELECOMMANDS = {
    100: "F3E/G3E all modes telephony",
    101: "F3E/G3E duplex telephony",
    POLLING: "polling",
    UNABLE: "unable to comply",
    105: "end of call",
    106: "data",
    109: "J3E telephony",
    DISTRESS_ACK: "distress acknowledgement",
    RELAY: "distress alert relay",
    113: "F1B/J2B direct printing, FEC",
    115: "F1B/J2B direct printing, ARQ",
    TEST: "test",
    SHIP_POSITION: "ship position or location registration updating",
    NO_INFORMATION: "no information",
}
#: Assigned only after the first telecommand 104 (note 2 of the table).
REASONS = {
    100: "no reason given",
    102: "busy",
    103: "queue indication",
    104: "station barred",
    105: "no operator available",
    106: "operator temporarily unavailable",
    107: "equipment disabled",
    108: "unable to use proposed channel",
    109: "unable to use proposed mode",
}
SECOND_TELECOMMANDS = {
    101: "congestion at maritime switching centre",
    110: "ships and aircraft of States not parties to an armed conflict",
    111: "medical transports",
    112: "pay-phone/public call office",
    113: "facsimile/data according to Rec. ITU-R M.1081",
    120: "no remaining ACS sequential transmission",
    121: "1 time remaining ACS sequential transmission",
    **{120 + n: f"{n} times remaining ACS sequential transmission" for n in range(2, 6)},
    NO_INFORMATION: "no information",
}
ENDS = {
    ACK_RQ: "the call requires acknowledgement",
    ACK_BQ: "the sequence answers a call that requires acknowledgement",
    END: "end of sequence",
}
#: Cells of the table that hold a note and no meaning: 3 and 5 name another Recommendation, 6 says
#: "Should not be used in any future expansion".
RESERVED = {
    "category": {103},
    "first": {111, 116, 117, 119, 120, 122, 123, 124, 125, 127},
    "second": {115, 116, 117, 118, 119, 127},
}

#: Table 1 of M.821-1, and its Tables 3, 4 and 5.
SPECIFIERS = {
    100: "enhanced position resolution",
    101: "source and datum of position",
    102: "current speed of the vessel",
    103: "current course of the vessel",
    104: "additional station identification",
    105: "enhanced geographic area",
    106: "number of persons on board",
}
COMMANDS = {110: "data request", NO_INFORMATION: "no data available"}
#: The two fields that are read, and the number of their characters.
FINER_POSITION, SOURCE_AND_DATUM = 100, 101
POSITION_DATA = {FINER_POSITION: 4, SOURCE_AND_DATUM: 3}
INVALID_SOURCE = 0
POSITION_SOURCES = {
    INVALID_SOURCE: "current position data invalid",
    1: "differential GPS",
    2: "uncorrected GPS",
    3: "differential LORAN-C",
    4: "uncorrected LORAN-C",
    5: "GLONASS",
    6: "radar fix",
    7: "Decca",
    8: "other source",
}
DATUMS = {0: "WGS-84", 1: "WGS-72", 2: "other"}

Kind = Literal[
    "distress-alert",
    "distress-acknowledgement",
    "distress-self-cancel",
    "distress-alert-relay",
    "distress-alert-relay-acknowledgement",
    "urgency-call",
    "urgency-acknowledgement",
    "safety-call",
    "safety-acknowledgement",
    "routine-call",
    "routine-acknowledgement",
    "automatic-connection-call",
    "automatic-connection-acknowledgement",
    "unassigned-category-call",
    "unassigned-category-acknowledgement",
    "test-call",
    "test-acknowledgement",
    "position-request",
    "position-acknowledgement",
    "polling-call",
    "polling-acknowledgement",
]
_CATEGORY_KIND = {
    URGENCY: "urgency",
    SAFETY: "safety",
    ROUTINE: "routine",
    CONNECTION: "automatic-connection",
}
_SEVERITY = {DISTRESS: Severity.CRITICAL, URGENCY: Severity.WARNING, SAFETY: Severity.ADVISORY}
ALERTS = ("distress-alert", "distress-alert-relay")
ANNOUNCES_NOTHING = (
    "distress-self-cancel",
    "test-call",
    "test-acknowledgement",
    "position-request",
    "position-acknowledgement",
    "polling-call",
    "polling-acknowledgement",
)

_CAP = (
    "This is an IMPLEMENTATION CAP chosen on 2026-12-25 and is NOT the format's normative maximum."
)
_TESTS = "tests/test_cdm_gmdss_dsc_adapter.py::"

#: The as-of context of the packaged fixtures (`Adapter.fixture_instance`).
FIXTURE_AS_OF = AsOf("2026-12-28T08:20:00.000Z", "the hour the synthetic fixtures are set at")

T_IDENTITY = (
    "event_id: the self-identification, the as-of instant and the whole symbol sequence; M.493 gives a "
    "call no identifier"
)
T_POSITION = "geometry: a quadrant digit, degrees and minutes to signed decimal degrees"
T_DATUM = "geometry: the call states no datum, and its coordinates are written as WGS 84"
T_DAMAGED = (
    "payload: the expansion sequence behind the call is damaged ({damage}), so the call is read as if it "
    "stood alone; nothing of the sequence is read, and its symbols are in the residual as received"
)


# -- text to twin --------------------------------------------------------------------------------

#: The parts of a call in the order they are sent, which is one order for every table.
PARTS = (
    "format_specifier",
    "address",
    "category",
    "self_identification",
    "telecommands",
    "distress_identification",
    "nature_of_distress",
    "distress_coordinates",
    "message_2",
    "time",
    "subsequent_communications",
    "end_of_sequence",
    "error_check_character",
    "closing_end_of_sequence",
)
_TAIL = ("end_of_sequence", "error_check_character", "closing_end_of_sequence")
_INFORMATION = (
    ("distress_identification", 5),
    ("nature_of_distress", 1),
    ("distress_coordinates", 5),
    ("time", 2),
    ("subsequent_communications", 1),
)
_SYMBOL = re.compile(r"[0-9]{2}|1[01][0-9]|12[0-7]")


def ecc_of(characters: list[int]) -> int:
    """Even vertical parity over the information characters (section 10.2): one format specifier, the
    call and one end of sequence. Bit by bit that is the exclusive or of the symbol numbers."""
    return reduce(xor, characters, 0)


def _symbols(octets: bytes | str) -> list[int]:
    if len(octets) > MAX_INPUT_BYTES:
        raise GmdssDscRefused("too-large", "the call is over the input bound")
    try:
        text = octets if isinstance(octets, str) else bytes(octets).decode("ascii")
    except UnicodeError:
        raise GmdssDscRefused("bad-symbol", "the call holds an octet outside ASCII") from None
    if text.lstrip(" \r\n")[:1] in ("$", "!"):
        raise GmdssDscRefused(
            "sentence-form", "a sentence of an interface standard is not read, only the call itself"
        )
    tokens = re.split(r"[ \r\n]+", text.strip(" \r\n"))
    if any(_SYMBOL.fullmatch(token) is None for token in tokens):
        raise GmdssDscRefused(
            "bad-symbol", "a part of the call is no symbol number of Table A1-1, 00 to 127"
        )
    return [int(token) for token in tokens]


def twin_of(octets: bytes | str) -> dict:
    """The parsed twin of one call: its symbols under the names of the document."""
    return _twin(_symbols(octets))


def _twin(symbols: list[int]) -> dict:
    if len(symbols) < 2 or symbols[0] != symbols[1]:
        raise GmdssDscRefused(
            "format-specifier-not-twice", "a call opens with its format specifier, twice (section 4.1)"
        )
    specifier = symbols[0]
    if specifier == AUTOMATIC:
        raise GmdssDscRefused(
            "automatic-service", "calls of the automatic telephone service are not read"
        )
    if specifier not in FORMATS:
        raise GmdssDscRefused(
            "undefined-format-specifier", "no table of the edition lays out a call that opens like this"
        )
    # Three equal end symbols around one character close a call. No call holds that before its end: the
    # end symbols can stand before it only as telecommands, and there are two of those.
    end = next(
        (
            i
            for i in range(2, len(symbols) - 3)
            if symbols[i] in ENDS and symbols[i] == symbols[i + 2] == symbols[i + 3]
        ),
        None,
    )
    if end is None:
        raise GmdssDscRefused(
            "no-end-of-sequence", "the end of sequence does not stand before and twice after the check"
        )
    if ecc_of(symbols[1 : end + 1]) != symbols[end + 1]:
        raise GmdssDscRefused(
            "ecc-mismatch", "the error-check character is not the parity of the call (section 10.2)"
        )
    twin = {
        "call": {
            "format_specifier": symbols[:2],
            **_parts(specifier, symbols[2:end], symbols[end]),
            "end_of_sequence": symbols[end],
            "error_check_character": symbols[end + 1],
            "closing_end_of_sequence": symbols[end + 2 : end + 4],
        }
    }
    rest = symbols[end + 4 :]
    if _second_call(rest):
        raise GmdssDscRefused(
            "more-than-one-call", "one payload is one call, and a second one follows; hand over each"
        )
    if rest:
        expansion, damage = _read_expansion(rest, symbols[end])
        twin |= {"damaged_expansion": rest} if damage else {"expansion": expansion}
    return twin


def _parts(specifier: int, body: list[int], eos: int) -> dict[str, Any]:
    """What stands between the format specifier and the end of sequence, by Tables A1-4.1 to A1-4.9.2."""
    layout: tuple[tuple[str, int], ...]
    if specifier == DISTRESS:
        layout = (("self_identification", 5), *_INFORMATION[1:])
    else:
        address = () if specifier == ALL_SHIPS else (("address", 5),)
        head = (*address, ("category", 1), ("self_identification", 5))
        at = sum(length for _, length in head)
        if len(body) <= at:
            raise GmdssDscRefused("bad-length", "the call ends before its first telecommand")
        category, first = body[at - 6], body[at]
        if category == DISTRESS:
            if first not in (DISTRESS_ACK, RELAY):
                raise GmdssDscRefused(
                    "undefined-distress-call",
                    "a call of the category distress is an acknowledgement or a relay (Tables A1-4.2 "
                    "to A1-4.4), and its telecommand is neither",
                )
            layout = (*head, ("telecommands", 1), *_INFORMATION)
        elif (category, first, eos) == (SAFETY, SHIP_POSITION, ACK_BQ):
            layout = (*head, ("telecommands", 2), ("message_2", 6), ("time", 2))
        else:
            # Two frequencies in multiples of 10 Hz are eight characters (section 8.3.2, Note 2).
            eight = len(body) - at - 2 == 8 and (category, first) != (SAFETY, SHIP_POSITION)
            layout = (*head, ("telecommands", 2), ("message_2", 8 if eight else 6))
    if sum(length for _, length in layout) != len(body):
        raise GmdssDscRefused(
            "bad-length", "the call does not have the number of characters its table lays out"
        )
    parts: dict[str, Any] = {}
    at = 0
    for name, length in layout:
        listed = length > 1 or name == "telecommands"
        parts[name] = body[at : at + length] if listed else body[at]
        at += length
    return parts


#: The distress alert is the shortest call (Table A1-4.1). An expansion sequence has at most 19
#: characters: section 3.7 of M.821-1 counts 38 with the second transmission of each.
SHORTEST_CALL = 20


def _second_call(symbols: list[int]) -> bool:
    """A format specifier of the edition, twice, behind the call. The number 102 is also the specifier of
    the speed, so where it opens what follows, only the length tells a call from a damaged sequence."""
    return any(
        symbols[at] == symbols[at + 1]
        and symbols[at] in (*FORMATS, AUTOMATIC)
        and (len(symbols) - at >= SHORTEST_CALL or (at == 0 and symbols[at] not in SPECIFIERS))
        for at in range(len(symbols) - 1)
    )


Damage = Literal["no-proper-end", "failed-check", "opens-with-no-specifier", "bad-position-data"]


def _read_expansion(symbols: list[int], eos: int) -> tuple[dict[str, Any] | None, Damage | None]:
    """The expansion sequence of M.821-1, or why it is damaged: its fields, then a second end, check and
    end (section 2.2). It is read whole or not at all."""
    if len(symbols) < 4 or [symbols[-4], *symbols[-2:]] != [eos] * 3:
        return None, "no-proper-end"
    if ecc_of(symbols[:-3]) != symbols[-3]:
        return None, "failed-check"
    fields: list[dict[str, Any]] = []
    for symbol in symbols[:-4]:
        # A specifier is 100 or more, and only a command character among the data is too (Table 3).
        if symbol >= 100 and symbol not in COMMANDS:
            fields.append({"specifier": symbol, "data": []})
        elif fields:
            fields[-1]["data"].append(symbol)
        else:
            return None, "opens-with-no-specifier"
    if not fields:
        return None, "opens-with-no-specifier"
    for specifier, length in POSITION_DATA.items():
        stated = [field["data"] for field in fields if field["specifier"] == specifier]
        if len(stated) > 1 or any(not _position_data(data, length) for data in stated):
            return None, "bad-position-data"
    return {
        "fields": fields,
        "end_of_sequence": symbols[-4],
        "error_check_character": symbols[-3],
        "closing_end_of_sequence": symbols[-2:],
    }, None


def _position_data(data: list[int], length: int) -> bool:
    """One command character, or decimal characters of the field's own number (section 2.1.2)."""
    if len(data) == 1 and data[0] in COMMANDS:
        return True
    return len(data) == length and all(symbol <= 99 for symbol in data)


def _listed(where: str, value: Any) -> list[int]:
    values = value if isinstance(value, list) else [value]
    if any(type(v) is not int or not 0 <= v <= 127 for v in values):
        raise GmdssDscRefused("bad-twin", f"{where} is not made of symbol numbers")
    return values


def checked_twin(document: dict) -> dict:
    """The twin that the symbols of a dict give, where the dict holds a twin. Any key that is not one of
    the document's names is left where it stands and never read. An `expansion` that its own symbols do
    not give is damaged here too, and never costs the call."""
    call, expansion = document.get("call"), document.get("expansion")
    if not isinstance(call, dict) or not isinstance(expansion, (dict, type(None))):
        raise GmdssDscRefused("bad-twin", "a parsed twin is an object with a `call`")
    known: dict[str, Any] = {"call": {name: call[name] for name in PARTS if name in call}}
    symbols = [s for name, value in known["call"].items() for s in _listed(f"call.{name}", value)]
    if expansion is not None:
        fields = expansion.get("fields", [])
        if not isinstance(fields, list) or not all(isinstance(field, dict) for field in fields):
            raise GmdssDscRefused("bad-twin", "expansion.fields is not a list of fields")
        known["expansion"] = {
            "fields": [
                {name: field[name] for name in ("specifier", "data") if name in field}
                for field in fields
            ],
            **{name: expansion[name] for name in _TAIL if name in expansion},
        }
        for part in (*known["expansion"]["fields"], known["expansion"]):
            for name, value in part.items():
                symbols += _listed(f"expansion.{name}", value) if name != "fields" else []
    if document.get("damaged_expansion") is not None:
        known["damaged_expansion"] = document["damaged_expansion"]
        symbols += _listed("damaged_expansion", known["damaged_expansion"])
    read = _twin(symbols)
    damaged = {"call", "expansion"} == set(known) and {"call", "damaged_expansion"} == set(read)
    if read != known and not (damaged and read["call"] == known["call"]):
        raise GmdssDscRefused("bad-twin", "the parsed twin is not one its own symbols give")
    return read


# -- the typed block -----------------------------------------------------------------------------


class Coded(Contract):
    """One symbol of Table A1-3 with the meaning of its column. `reserved` is a cell that holds a note
    and no meaning."""

    symbol: int
    status: Literal["assigned", "unassigned", "reserved"]
    meaning: str | None = None


class Identity(Contract):
    """A maritime identity: nine digits, and the tenth that section 5.2 leaves to Rec. ITU-R M.1080."""

    status: Literal["stated", "no-information"]
    mmsi: str | None = None
    tenth_digit: str | None = None


class StatedPosition(Contract):
    """What the caller stated, never an observation. `digits` is the ten digits as sent."""

    status: Literal["stated", "not-included", "no-information", "not-agreed", "undefined"]
    digits: str | None = None
    lat: float | None = None
    lon: float | None = None
    resolution_minutes: float | None = None
    datum: Literal["not-stated", "WGS-84", "WGS-72", "other", "undefined"] | None = None
    source: str | None = None


class StatedTime(Contract):
    """When the coordinates were valid (section 8.1.3): UTC hours and minutes, and no date."""

    status: Literal["stated", "not-included", "no-information", "undefined"]
    digits: str | None = None
    utc: str | None = None


class CalledArea(Contract):
    """The rectangle a call is addressed to (section 5.3): its north-west corner and its two sides."""

    status: Literal["stated", "undefined"]
    digits: str
    north_west_lat: int | None = None
    north_west_lon: int | None = None
    degrees_to_the_south: int | None = None
    degrees_to_the_east: int | None = None


class Working(Contract):
    """One channel or frequency element (Table A1-5)."""

    kind: Literal[
        "frequency", "mf-hf-channel", "vhf-channel", "automatic-service-channel", "undefined"
    ]
    digits: str
    frequency_hz: int | None = None
    channel: int | None = None
    channel_use: Literal[
        "Radio Regulations Appendix 18", "ship frequency, simplex", "coast frequency, simplex"
    ] | None = None


class DistressInformation(Contract):
    """Messages 0 to 4 of sections 8.1 and 8.2. In an alert the station in distress is the caller."""

    station: Identity
    nature: Coded
    position: StatedPosition
    position_time: StatedTime
    subsequent_communications: Coded


class ExpansionField(Contract):
    """One message field of M.821-1. `data` is its symbols; only 100 and 101 are read further."""

    specifier: int
    status: Literal["assigned", "unassigned"]
    name: str | None = None
    data: list[int]
    command: Literal["data request", "no data available"] | None = None


class Expansion(Contract):
    """The expansion sequence behind the call. Of a `damaged` one nothing is read, and `damage` says why;
    its symbols are in the residual (`damaged_expansion`)."""

    status: Literal["none", "read", "damaged"]
    damage: Damage | None = None
    fields: list[ExpansionField] | None = None


class CallBlock(Contract):
    """`gmdss-dsc-call/1`: one call. `table` is the table of M.493-16 that lays it out, and `departures`
    names what that table has otherwise.

    `called_station_receives` and `called_station_transmits` are the two elements of message 2. In an
    acknowledgement they are the acknowledging station's own (section 8.3.2)."""

    contract: Literal["gmdss-dsc-call/1"]
    kind: Kind
    table: str | None = None
    departures: list[Literal["format-and-category", "end-of-sequence"]] | None = None
    format_specifier: Coded
    addressee: Identity | None = None
    addressed_area: CalledArea | None = None
    category: Coded | None = None
    caller: Identity
    first_telecommand: Coded | None = None
    second_telecommand: Coded | None = None
    distress: DistressInformation | None = None
    called_station_receives: Working | None = None
    called_station_transmits: Working | None = None
    ship_position: StatedPosition | None = None
    ship_position_time: StatedTime | None = None
    end_of_sequence: Coded
    error_check_character: int
    expansion: Expansion
    no_geometry: Literal[
        "no-position-in-the-call", "position-not-stated", "position-stated-invalid", "other-datum"
    ] | None = None


def _coded(symbol: int, meanings: dict[int, str], column: str = "") -> Coded:
    if symbol in meanings:
        return Coded(symbol=symbol, status="assigned", meaning=meanings[symbol])
    reserved = symbol in RESERVED.get(column, ())
    return Coded(symbol=symbol, status="reserved" if reserved else "unassigned")


def _unused(symbols: list[int]) -> bool:
    return all(symbol == NO_INFORMATION for symbol in symbols)


def _digits(symbols: list[int], what: str) -> str:
    """Two decimal figures for each character (Table A1-2)."""
    if any(symbol > 99 for symbol in symbols):
        raise GmdssDscRefused("not-decimal", f"{what} holds a symbol that is not two decimal figures")
    return "".join(f"{symbol:02d}" for symbol in symbols)


def _identity(symbols: list[int], what: str) -> Identity:
    if _unused(symbols):
        return Identity(status="no-information")
    digits = _digits(symbols, what)
    return Identity(
        status="stated", mmsi=digits[:9], tenth_digit=None if digits[9] == "0" else digits[9]
    )


def _signed(quadrant: int, lat: int, lon: int, unit: int) -> tuple[Any, Any]:
    """Quadrants NE, NW, SE and SW are 0 to 3 (section 5.3). A zero has no sign."""
    south, west = quadrant in (2, 3), quadrant in (1, 3)
    lat, lon = -lat if south else lat, -lon if west else lon
    return (lat, lon) if unit == 1 else (lat / unit, lon / unit)


def _area(symbols: list[int]) -> CalledArea:
    digits = _digits(symbols, "the area address")
    quadrant, lat, lon = int(digits[0]), int(digits[1:3]), int(digits[3:6])
    if quadrant > 3 or lat > 90 or lon > 180:
        return CalledArea(status="undefined", digits=digits)
    lat, lon = _signed(quadrant, lat, lon, 1)
    return CalledArea(
        status="stated",
        digits=digits,
        north_west_lat=lat,
        north_west_lon=lon,
        degrees_to_the_south=int(digits[6:8]),
        degrees_to_the_east=int(digits[8:]),
    )


class _Added:
    """What the expansion sequence adds to the call: finer coordinates, their source and their datum."""

    def __init__(self, twin: dict) -> None:
        self.finer: tuple[int, int] | None = None
        self.datum: str = "not-stated"
        self.source: str | None = None
        self.invalid = False
        self.block = Expansion(status="none")
        if "damaged_expansion" in twin:
            damage = _read_expansion(twin["damaged_expansion"], twin["call"]["end_of_sequence"])[1]
            self.block = Expansion(status="damaged", damage=damage)
        elif "expansion" in twin:
            fields = [self._field(**field) for field in twin["expansion"]["fields"]]
            self.block = Expansion(status="read", fields=fields)

    def _field(self, specifier: int, data: list[int]) -> ExpansionField:
        command = COMMANDS.get(data[0]) if len(data) == 1 else None
        if specifier == FINER_POSITION and not command:
            self.finer = (data[0] * 100 + data[1], data[2] * 100 + data[3])
        if specifier == SOURCE_AND_DATUM and not command:
            self.source = POSITION_SOURCES.get(data[0], "undefined")
            self.invalid = data[0] == INVALID_SOURCE
            self.datum = DATUMS.get(data[2], "undefined")
        return ExpansionField(
            specifier=specifier,
            status="assigned" if specifier in SPECIFIERS else "unassigned",
            name=SPECIFIERS.get(specifier),
            data=data,
            command=command,  # type: ignore[arg-type]
        )

    def position(self, symbols: list[int]) -> StatedPosition:
        """Ten digits (section 8.1.2): quadrant, latitude DDMM, longitude DDDMM, and the ten
        thousandths of a minute where the expansion states them."""
        if _unused(symbols):
            return StatedPosition(status="no-information")
        digits = _digits(symbols, "the position")
        if digits == "9" * 10:
            return StatedPosition(status="not-included", digits=digits)
        quadrant, minutes = int(digits[0]), (int(digits[3:5]), int(digits[8:]))
        finer = self.finer or (0, 0)
        lat = (int(digits[1:3]) * 60 + minutes[0]) * 10_000 + finer[0]
        lon = (int(digits[5:8]) * 60 + minutes[1]) * 10_000 + finer[1]
        if quadrant > 3 or max(minutes) > 59 or lat > 90 * 600_000 or lon > 180 * 600_000:
            return StatedPosition(status="undefined", digits=digits)
        lat_deg, lon_deg = _signed(quadrant, lat, lon, 600_000)
        return StatedPosition(
            status="stated",
            digits=digits,
            lat=lat_deg,
            lon=lon_deg,
            resolution_minutes=0.0001 if self.finer else 1.0,
            datum=self.datum,  # type: ignore[arg-type]
            source=self.source,
        )

    def no_geometry(self, position: StatedPosition | None) -> str | None:
        if position is None:
            return "no-position-in-the-call"
        if position.status != "stated":
            return "position-not-stated"
        if self.invalid:
            return "position-stated-invalid"
        return None if self.datum in ("not-stated", "WGS-84") else "other-datum"


def _time(symbols: list[int]) -> StatedTime:
    if _unused(symbols):
        return StatedTime(status="no-information")
    digits = _digits(symbols, "the time")
    if digits == "8888":
        return StatedTime(status="not-included", digits=digits)
    if symbols[0] > 23 or symbols[1] > 59:
        return StatedTime(status="undefined", digits=digits)
    return StatedTime(status="stated", digits=digits, utc=f"{digits[:2]}:{digits[2:]}")


def _working(symbols: list[int]) -> Working | None:
    """Table A1-5. The first digit, HM, says what the others are."""
    if _unused(symbols):
        return None
    digits = _digits(symbols, "a channel or frequency")
    kind, rest = digits[0], digits[1:]
    if len(symbols) == 4:
        if kind == "4" and rest[0] in "012":
            return Working(kind="frequency", digits=digits, frequency_hz=int(rest) * 10)
        return Working(kind="undefined", digits=digits)
    if kind in "012":
        return Working(kind="frequency", digits=digits, frequency_hz=int(digits) * 100)
    if kind == "3":
        return Working(kind="mf-hf-channel", digits=digits, channel=int(rest))
    if kind == "8":
        return Working(kind="automatic-service-channel", digits=digits)
    if kind == "9" and rest[0] == "0" and rest[1] in "012":
        uses = ("Radio Regulations Appendix 18", "ship frequency, simplex", "coast frequency, simplex")
        return Working(
            kind="vhf-channel", digits=digits, channel=int(rest), channel_use=uses[int(rest[1])]
        )
    return Working(kind="undefined", digits=digits)


def _kind(call: dict) -> str:
    specifier, eos = call["format_specifier"][0], call["end_of_sequence"]
    if specifier == DISTRESS:
        return "distress-alert"
    first, answers = call["telecommands"][0], eos == ACK_BQ
    if call["category"] == DISTRESS:
        if first == RELAY:
            return "distress-alert-relay" + ("-acknowledgement" if answers else "")
        own = call["self_identification"]
        cancels = own == call["distress_identification"] and not _unused(own)
        return "distress-self-cancel" if cancels else "distress-acknowledgement"
    if (call["category"], first) == (SAFETY, SHIP_POSITION):  # Table A1-4.7, and no other table
        return "position-acknowledgement" if answers else "position-request"
    named = {TEST: "test", POLLING: "polling"}.get(first)
    named = named or _CATEGORY_KIND.get(call["category"], "unassigned-category")
    return named + ("-acknowledgement" if answers else "-call")


#: The tables for calls that are not of the category distress: format specifier, category, and the ends
#: of sequence they have.
_ONE, _TWO = (END,), (ACK_RQ, ACK_BQ)
TABLES = {
    (ALL_SHIPS, URGENCY): ("A1-4.5", _ONE),
    (ALL_SHIPS, SAFETY): ("A1-4.5", _ONE),
    (AREA, URGENCY): ("A1-4.6", _ONE),
    (AREA, SAFETY): ("A1-4.6", _ONE),
    (INDIVIDUAL, URGENCY): ("A1-4.7", _TWO),
    (INDIVIDUAL, SAFETY): ("A1-4.7", _TWO),
    (GROUP, ROUTINE): ("A1-4.8", _ONE),
    (INDIVIDUAL, ROUTINE): ("A1-4.9.1", _TWO),
    (INDIVIDUAL, CONNECTION): ("A1-4.9.2", _TWO),
}


def _table(call: dict, kind: str) -> tuple[str | None, tuple[int, ...]]:
    """The table that lays the call out, and the ends of sequence it has there."""
    specifier, category = call["format_specifier"][0], call.get("category")
    if kind == "distress-alert":
        return "A1-4.1", _ONE
    if kind in ("distress-acknowledgement", "distress-self-cancel"):
        return ("A1-4.2" if specifier == ALL_SHIPS else None), _ONE
    if kind == "distress-alert-relay":
        return "A1-4.3", ((ACK_RQ,) if specifier == INDIVIDUAL else _ONE)
    if kind == "distress-alert-relay-acknowledgement":
        return ("A1-4.4" if specifier != AREA else None), (ACK_BQ,)
    none = None, (_TWO if specifier == INDIVIDUAL else _ONE)  # section 9
    only = {"test": SAFETY, "position": SAFETY, "polling": ROUTINE}.get(kind.split("-")[0])
    if only is not None and (specifier, category) != (INDIVIDUAL, only):
        return none
    return TABLES.get((specifier, category), none)


def block_of(twin: dict) -> tuple[CallBlock, StatedPosition | None]:
    """The typed reading of one checked twin, and the one position it states."""
    call, added = twin["call"], _Added(twin)
    specifier, eos = call["format_specifier"][0], call["end_of_sequence"]
    kind = _kind(call)
    table, ends = _table(call, kind)
    departures = ["format-and-category"] if table is None else []
    departures += [] if eos in ends else ["end-of-sequence"]
    caller = _identity(call["self_identification"], "the self-identification")
    items: dict[str, Any] = {}
    if "address" in call:
        if specifier == AREA:
            items["addressed_area"] = _area(call["address"])
        else:
            items["addressee"] = _identity(call["address"], "the address")
    if "category" in call:
        items["category"] = _coded(call["category"], CATEGORIES, "category")
        first = call["telecommands"][0]
        items["first_telecommand"] = _coded(first, FIRST_TELECOMMANDS, "first")
        if len(call["telecommands"]) == 2:
            seconds = {**SECOND_TELECOMMANDS, **(REASONS if first == UNABLE else {})}
            items["second_telecommand"] = _coded(call["telecommands"][1], seconds, "second")
    position = None
    if "nature_of_distress" in call:
        natures = {**NATURES, **(NATURE_EPIRB if kind == "distress-acknowledgement" else {})}
        position = added.position(call["distress_coordinates"])
        items["distress"] = DistressInformation(
            station=_identity(call["distress_identification"], "the identity of the unit in distress")
            if "distress_identification" in call
            else caller,
            nature=_coded(call["nature_of_distress"], natures),
            position=position,
            position_time=_time(call["time"]),
            subsequent_communications=_coded(
                call["subsequent_communications"], FIRST_TELECOMMANDS, "first"
            ),
        )
    else:
        position = _message_2(kind, call["message_2"], added, items)
        if "time" in call:
            items["ship_position_time"] = _time(call["time"])
    block = CallBlock(
        contract="gmdss-dsc-call/1",
        kind=kind,  # type: ignore[arg-type]
        table=table,
        departures=departures or None,  # type: ignore[arg-type]
        format_specifier=_coded(specifier, FORMATS),
        caller=caller,
        end_of_sequence=_coded(eos, ENDS),
        error_check_character=call["error_check_character"],
        expansion=added.block,
        no_geometry=added.no_geometry(position),  # type: ignore[arg-type]
        **items,
    )
    return block, position


def _message_2(
    kind: str, message: list[int], added: _Added, items: dict[str, Any]
) -> StatedPosition | None:
    """Message 2 of a call that is not of the category distress (section 8.3.2, Tables A1-5 to A1-7)."""
    if kind == "position-acknowledgement":
        if _unused(message):
            position = StatedPosition(status="not-agreed")
        elif message[5] == NO_INFORMATION:
            position = added.position(message[:5])
        else:
            raise GmdssDscRefused(
                "undefined-message-2", "a position acknowledgement is five characters and symbol 126"
            )
    elif len(message) == 6 and message[0] == 55:
        position = added.position(message[1:])
    else:
        half = len(message) // 2
        items["called_station_receives"] = _working(message[:half])
        items["called_station_transmits"] = _working(message[half:])
        return None
    items["ship_position"] = position
    return position


class GmdssDscAdapter(Adapter):
    """One digital selective call in; one Event out."""

    name = "gmdss_dsc"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `PUBLIC_GOVERNMENT`: a United Nations agency offers both documents free of charge
    #: (`fixtures/gmdss_dsc/spec/gmdss_dsc_terms.json`). They are not redistributed.
    metadata = AdapterMetadata(
        id="gmdss_dsc",
        name="Maritime digital selective calling translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter gmdss_dsc` reports translate, schema, provenance, lossless "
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
                "distress alert and distress alert relay: one ALERT Event",
                "distress acknowledgement, distress self-cancel and distress alert relay "
                "acknowledgement: one STATUS_CHANGE Event",
                "urgency, safety, routine and automatic connection calls, position requests, tests, "
                "polling and their acknowledgements: one STATUS_CHANGE Event",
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
                            "The document states no size for a written call. The longest call and "
                            "expansion sequence it lays out are 51 characters, about 200 octets, so "
                            "4 KiB (`gmdss_dsc.MAX_INPUT_BYTES`) is about twenty times that. " + _CAP
                        ),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time, and `gmdss_dsc._symbols` "
                            "reads the same bound off the text"
                        ),
                        test="tests/test_cdm_input_bounds.py::"
                        "test_every_adapter_refuses_one_octet_over_its_declared_bound",
                    ),
                    "max_depth": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "The deepest twin nests 5 containers (`expansion.fields[].data`), and 8 "
                            "(`gmdss_dsc.MAX_DEPTH`) leaves room above it. " + _CAP
                        ),
                        enforced_at=(
                            "a parsed twin (a dict) is held to it by the base class's "
                            "`enforce_depth_bound` before `to_cdm` runs; the text has no nesting"
                        ),
                        test=_TESTS + "test_a_twin_past_the_depth_bound_is_refused",
                    ),
                    "max_objects": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source="One call is one Event. " + _CAP,
                        enforced_at="`GmdssDscAdapter.to_cdm` builds one Event and nothing else",
                        test=_TESTS + "test_every_call_is_one_event_of_its_own_kind",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "a call has no unknown field: its parts are the ones its table lays out, and a symbol "
                "without a meaning is carried by its number and named unassigned or reserved. A key a "
                "parsed twin holds that this adapter does not know is kept in the Event's structured "
                "residual and never read"
            ),
        ),
        limitations=[
            Limitation(
                id="one-edition",
                summary="calls are read as M.493-16 lays them out; an earlier edition's call with "
                "another layout is refused",
            ),
            Limitation(
                id="sentence-form-not-read",
                summary="the sentence that carries a call between devices is refused, because the "
                "standard that defines it is sold and not held; the input is the call's symbol numbers",
            ),
            Limitation(
                id="characters-already-received",
                summary="the ten-element characters, their check elements and the time diversity are the "
                "receiver's; only the error-check character is verified here, and that parity does not see two "
                "characters that changed places",
            ),
            Limitation(
                id="as-of-context-required",
                summary="a call states no time of its own, so it needs "
                "`GmdssDscAdapter(as_of=AsOf(instant, basis))`, and the time of a position stays hours "
                "and minutes without a date",
            ),
            Limitation(
                id="datum-assumed",
                summary="M.493 names no datum: a position is drawn as WGS 84 unless the call states "
                "another one, and then it is not drawn",
            ),
            Limitation(
                id="position-is-the-callers",
                summary="a position is what the caller stated, in whole minutes unless an expansion "
                "sequence refines it, and it may be up to 23.5 hours old",
            ),
            Limitation(
                id="calls-not-paired",
                summary="each call is translated alone: an acknowledgement or a self-cancel changes no "
                "earlier Event, and nothing says whether a distress is over",
            ),
            Limitation(
                id="repeats-not-merged",
                summary="a call sent again, or received by two stations, is another Event unless the "
                "symbols and the supplied instant are the same",
            ),
            Limitation(
                id="caller-not-authenticated",
                summary="the format has no authentication, and an identity is carried as digits: what "
                "kind of station it is, or whether it exists, is not checked",
            ),
            Limitation(
                id="no-vessel-entity",
                summary="no Entity is made for the caller or for the vessel in distress",
            ),
            Limitation(
                id="area-not-drawn",
                summary="the area a call is addressed to is typed and never a geometry",
            ),
            Limitation(
                id="automatic-service-not-read",
                summary="calls of the automatic telephone service (format specifier 123) and calls laid "
                "out in other Recommendations are refused",
            ),
            Limitation(
                id="expansion-read-in-part",
                summary="of an expansion sequence only the finer coordinates, their source and their "
                "datum are read; its other fields are carried as symbols",
            ),
            Limitation(
                id="damaged-expansion-not-read",
                summary="behind a damaged expansion sequence the call is read as if it stood alone; the "
                "sequence is named damaged and its symbols are carried, but nothing of it is read",
            ),
            Limitation(
                id="other-gmdss-services-not-read",
                summary="NAVTEX and the satellite safety services are not read",
            ),
            Limitation(
                id="synthetic-fixtures-only",
                summary="every fixture is synthetic, written from the pinned documents",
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

    #: The ledger. The whole twin is the Event's residual, so every leaf binds there; the symbols that say
    #: who calls, how urgently and what is wrong bind to the typed block too.
    MAPPINGS = {
        **{
            f"call.{part}": (
                Mapping(to=f"event:residual.data.call.{part}", kind="residual"),
                Mapping(to=f"event:payload.gmdss_dsc.{path}"),
            )
            for part, path in (
                ("category", "category.symbol"),
                ("nature_of_distress", "distress.nature.symbol"),
                ("subsequent_communications", "distress.subsequent_communications.symbol"),
                ("end_of_sequence", "end_of_sequence.symbol"),
                ("error_check_character", "error_check_character"),
            )
        },
        "call": Mapping(to="event:residual.data.call", kind="residual"),
        "expansion": Mapping(to="event:residual.data.expansion", kind="residual"),
        "damaged_expansion": Mapping(to="event:residual.data.damaged_expansion", kind="residual"),
    }

    def __init__(
        self,
        clock: times.Clock | None = None,
        *,
        synthetic: bool = True,
        as_of: AsOf | None = None,
    ) -> None:
        """`as_of` is the instant the call was on the air, as the station that received it logged it, and
        where the caller has it from. It is not `received_at`, when this system took delivery."""
        super().__init__(clock, synthetic=synthetic)
        if as_of is not None and not isinstance(as_of, AsOf):
            raise TypeError("as_of must be an AsOf(instant, basis)")
        self._as_of = as_of

    @classmethod
    def fixture_instance(cls, clock=None, *, synthetic=True):
        """The packaged fixtures' context: `FIXTURE_AS_OF`."""
        return cls(clock=clock, synthetic=synthetic, as_of=FIXTURE_AS_OF)

    def detect(self, raw: bytes | dict) -> bool | None:
        """A call that passes its own check."""
        try:
            checked_twin(raw) if isinstance(raw, dict) else twin_of(self._octets(raw))
        except (KeyError, TypeError, ValueError, AttributeError):
            return False
        return True

    @staticmethod
    def _octets(raw: Any) -> bytes | str:
        if isinstance(raw, (bytes, bytearray, memoryview)):
            return bytes(raw)
        if isinstance(raw, str):
            return raw
        raise GmdssDscRefused(
            "unsupported-input", "a call is handed over as its symbol numbers or as its parsed twin"
        )

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One call -> [its Event]."""
        if isinstance(raw, dict):
            twin, held = checked_twin(raw), raw
        else:
            twin = held = twin_of(self._octets(raw))
        block, position = block_of(twin)
        if self._as_of is None:
            raise GmdssDscRefused(
                "no-call-time",
                "a call states no time of its own; say when it was on the air with "
                "GmdssDscAdapter(as_of=AsOf(instant, basis))",
            )
        received = self._as_of.instant
        drawn = position is not None and block.no_geometry is None
        steps = [
            T_IDENTITY,
            "observed_at: a call states no time of its own; the as-of context given to the adapter: "
            f"{self._as_of.basis}",
        ]
        steps += [T_POSITION] if drawn else []
        steps += [T_DATUM] if drawn and position.datum == "not-stated" else []
        if block.expansion.status == "damaged":
            steps.append(T_DAMAGED.format(damage=block.expansion.damage))
        who = block.caller.mmsi or "unidentified"
        external = f"{who}@{times.render(received)}#{_text(twin)}"
        quiet = block.kind in ANNOUNCES_NOTHING
        stated = DISTRESS if block.kind == "distress-alert" else twin["call"]["category"]
        event = Event(
            source=self.source_ref().model_copy(update={"transformations": steps}),
            source_ids=[SourceId(system=SYSTEM, external_id=external)],
            event_id=ids.derive(SYSTEM, external, kind="event"),
            event_type=EventType.ALERT if block.kind in ALERTS else EventType.STATUS_CHANGE,
            severity=Severity.INFO if quiet else _SEVERITY.get(stated, Severity.INFO),
            geometry={"type": "Point", "coordinates": [position.lon, position.lat]} if drawn else None,
            payload={"gmdss_dsc": block.model_dump(mode="json", exclude_none=True)},
            observed_at=received,
            received_at=self.now(),
            residual=Residual(namespace=FORMAT_NAME, data=held),
        )
        return [event]


def _text(twin: dict) -> str:
    """The symbol numbers of a checked twin, as `twin_of` reads them."""
    call, expansion = twin["call"], twin.get("expansion", {"fields": []})
    symbols = [s for name in PARTS if name in call for s in _listed(name, call[name])]
    for field in expansion["fields"]:
        symbols += [field["specifier"], *field["data"]]
    symbols += [s for name in _TAIL if name in expansion for s in _listed(name, expansion[name])]
    symbols += twin.get("damaged_expansion", [])
    return "-".join(f"{symbol:02d}" for symbol in symbols)
