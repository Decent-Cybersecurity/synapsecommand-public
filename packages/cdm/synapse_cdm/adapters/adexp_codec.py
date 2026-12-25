"""ADEXP text (EUROCONTROL-SPEC-107, Edition 4.0): the message, its parsed twin and its items.

`adexp` and `oldi` read one text format and differ in what a message is about, so the format lives
here once. `fixtures/adexp/spec/adexp_pin.json` pins the document and holds its ambiguity register.

THE GRAMMAR
-----------
A field starts with a hyphen, any number of separators (space, CR, LF), a keyword and at least one
separator. Which keyword holds text, which holds subfields and which names a list is not in the
text: it is the tables of Annex A, transcribed below as `BASIC`, `STRUCTURED` and `LISTS`. Lines
have no meaning. The first field is TITLE.

THE TWIN
--------
`twin_of` gives `{"message": {keyword: value}}`: text as stated between its first and last
character, a dict for subfields, a list of one-key dicts for a list field (whose order counts,
section 5.2.4.3), and a plain list for a field stated more than once. The order of the other fields
carries nothing (section 4.2.4) and is not kept. Two keys in lower case hold what is not read:

- `unrecognised`: the text the standard tells a receiver to ignore (section 4.3), verbatim. A field
  or list with a keyword in it that the tables do not admit there is put here whole.
- `embedded`: a field that holds another message (`EMBEDDED`) and everything after it, verbatim. No
  rule says where such a field ends, so the reading stops there.

REFUSALS
--------
`AdexpRefused(code, text)`, a `ValueError`. The text names the keyword and never a value.
"""

from __future__ import annotations

import datetime as _dt
import re
from typing import Any, Literal

from synapse_cdm.adapters.aixm_codec import Contract
from synapse_cdm.enums import PositionSource, VerticalReference, VerticalUnit
from synapse_cdm.geo import VerticalPosition
from synapse_cdm.models import Position, Route, Timestamp, Waypoint

MAX_INPUT_BYTES = 1024 * 1024
MAX_FIELDS = 50_000
MAX_DEPTH = 16

#: A two-digit year is read as 20YY. The edition gives no century rule; it was released in 2026, so
#: no message written to it is older than this century.
CENTURY = 2000


class AdexpRefused(ValueError):
    """A message this package will not translate. `code` names the rule."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"{code}: {text}")
        self.code = code

    def __reduce__(self):
        # Picklable with its code: the conformance suite refuses payloads in a worker process.
        return (_rebuild_refusal, (self.code, str(self)))


def _rebuild_refusal(code: str, message: str) -> AdexpRefused:
    refusal = AdexpRefused(code, "")
    refusal.args = (message,)
    return refusal


# -- Annex A: which keyword holds what -----------------------------------------------------------

#: The basic primary fields, Annex A.3.
PRIMARY_BASIC = frozenset(
    """
    AATOT ADA ADARR ADARRZ ADD ADEP ADEPK ADEPOLD ADES ADESK ADESOLD AF AHEAD AIRTEMP ALTRNT1
    ALTRNT2 AMANTIME AOARCID AOBD AOBT AOOPR APPLIPT APPTOT APPTYP ARCADDR ARCID ARCIDK ARCIDOLD
    ARCTYP AREASTS ARRPROC ARRSEQNUMBER ASPEED ATA ATD ATFMDELAY ATOT ATTOT ATSRT AWR CDA CDMSTATUS
    CTA CEQPT CHGRUL COBD COBT COM COMMENT CONDID COP CTOD CTOT DAT DAYS DAYSK DAYSOLD DCT DELAY
    DEPAPTYPE DEPARCTYP DEPPROC DEPREG DEPSTATUS DESC DLE DPISTATUS EDA EETFIR EETPT ELDT ENDTIME
    EOBD EOBDK EOBDOLD EOBT EOBTK EOBTOLD ERRFIELD ERROR ETA ETOD ETOT EUR EVENT EVENTCLASS FILRTE
    FILTIM FLTRUL FLTSTATE FLTTYP FMP FREQ FSTDAY FURTHRTE GROUNDSPEED IFP IFPLID IFPSDISCREPANCY
    IFPSMOD IFPURESP IOBD IOBT IRULES LSTDAY MACH MESVALPERIOD MFX MINLINEUP MODELTYP MODIFNB
    MSGTXT MSGTYP NAV NBARC NBRFPD NBT NLT NEWCTOT NEWENDTIME NEWEOBD NEWEOBT NEWPTOT NEWRTE
    NEWSTARTTIME NEXTSSRCODE OLDMSG OPR ORGMSG ORGN ORGNID ORGRTE ORIGINDT PBN PER PNTSECTOR
    PREVARCID PREVSSRCODE PRF1 PRF2 PRF3 PRF4 PTOT QRORGN RALT RATE RATELIMIT RDYSTATE REASON REG
    REGCAUSE REGLOC REGUL REJCTOT RELEASE RESPBY RFL RFP RIF RMK ROUTE RRTEREF RVR RWYARR RWYDEP
    SECTOR SEL SEQPT SEVERITY SKFREQ SKSEC SID SOBD SOBT SPEED SPEEDLIMIT SPLA SPLC SPLDCAP SPLDCOL
    SPLDCOV SPLDNB SPLE SPLJ SPLN SPLP SPLR SPLS SRC SSRCODE STAR STARTTIME STS SUR TALT TAXITIME
    TFCVOL TIMESTAMP TITLE TOM TTG TTL TTLEET TTOT TWYARR TWYDEP TYPZ VALFROM VALFROMK VALFROMOLD
    VALIDITYDATE VALUNTIL VALUNTILK VALUNTILOLD WINDDIR WINDSPEED WKTRC
    """.split()
)

#: The basic subfields, Annex A.4, and the two auxiliary terms A.2 gives a keyword or an example
#: gives one (SECID, TIMEINT).
SUB_BASIC = frozenset(
    """
    ADID ADNAME ADSADDRESS AGAPPQUALIFIER AGAPPVERSION AIRSPDES APPNAME APPVERSION BRNG CMLTSP
    CONDITION CPDLCADDRESS CRFL1 CRFL2 CRMACH CRSPEED CTO DISTNC ENDREG EQPT ETI ETO FAC FIR FL
    FLOWRATE FLOWROLE FROM FROMPOS GID GEOID ILSCAT LASTNUM LATTD LONGTD NETWORKTYPE NUM PENRATE
    PTDLE PTFLTRUL PTID PTMACH PTMILRUL PTRFL PTRTE PTRULCHG PTSPEED PTSTAY RELDIST REFATSRTE REFID
    REFLOC REGDESC REGID REGNUM REGREASON REMARK RENID RESPUNIT RVRLIMIT RWYAVAIL RWYID SECID
    SEQNUM SFL STARTREG STATID STATREASON STAYIDENT STO SUREQPT TFL TFVID TIME TIMEINT TO TOPOS
    TXTIME UNITID UNTIL VALPERIOD VIA1 VIA2 VIA3 VIA4 XTI
    """.split()
)

#: Structured fields and the subfields each admits. `*` marks one that may repeat.
STRUCTURED = {
    name: subfields.split()
    for name, subfields in {
        "AD": "ADID FL FLBLOCK ETO TO CTO STO PTSTAY PTRFL PTRULCHG PTSPEED PTMACH",
        "ADDRINFO": "NETWORKTYPE FAC",
        "ADSQVLTSP": "AGAPPQUALIFIER AGAPPVERSION ADSADDRESS",
        "AFILDATA": "PTID FL ETO",
        "AIRROUTE": "NUM REFATSRTE FLBLOCK VALPERIOD REMARK",
        "AIRSPACE": "NUM AIRSPDES FLBLOCK VALPERIOD RESPUNIT REMARK",
        "ALTNZ": "ADNAME GEOID REFID PTID",
        "ASEC": "SECTOR ESLIST",
        "ASP": "AIRSPDES ETI XTI",
        "ATIQV": "AGAPPQUALIFIER AGAPPVERSION",
        "ATNLOGON": "CMLTSP ADSQVLTSP CPCQVLTSP ATIQV",
        "ATNLOGONB2": "ADSQVLTSP CPCQVLTSP",
        "CFL": "FL PTID SFL",
        "COORDATA": "PTID GID TO TFL SFL",
        "CPCQVLTSP": "AGAPPQUALIFIER AGAPPVERSION CPDLCADDRESS",
        "CRSCLIMB": "PTID CRSPEED CRMACH CRFL1 CRFL2",
        "CSTAT": "STATID STATREASON",
        "DEPZ": "ADNAME GEOID REFID PTID",
        "DESTZ": "ADNAME GEOID REFID PTID",
        "EETLAT": "LATTD TIME",
        "EETLONG": "LONGTD TIME",
        "EFL": "FL PTID",
        "ENTRYDATA": "PTID AIRSPDES FL PTRFL PTSPEED PTMACH PTFLTRUL PTMILRUL",
        "ESEC": "SECID FLBLOCK FREQ",
        "ESTDATA": "PTID ETO FL SFL",
        "EXCCOND": "REGNUM REFLOC REGREASON STARTREG ENDREG FLBLOCK RVRLIMIT REMARK",
        "EXTADDR": "NUM FAC*",
        "FANSLOGON": "APPNAME* APPVERSION*",
        "FLBAND": "FL*",
        "FLBLOCK": "FL*",
        "FLOW": "FROMPOS VIA1 VIA2 TOPOS VIA3 VIA4 FLOWROLE",
        "FRMFLI": "ARCID ARCTYP SSRCODE",
        "GEO": "GEOID LATTD LONGTD",
        "IFPDSUM": "ARCID ADEP ADES EOBT ORGN",
        "MSGREF": "SENDER RECVR SEQNUM",
        "OBTLIMIT": "VALPERIOD",
        "ORIGIN": "NETWORKTYPE FAC",
        "PART": "NUM LASTNUM",
        "POSITION": "ADID PTID TO STO FL CTO",
        "PROPFL": "TFL SFL",
        "PT": "PTID FL FLBLOCK SFL ETO TO CTO PTRTE PTSTAY PTRFL PTRULCHG PTSPEED PTMACH "
        "PTCRSCLIMB PTDLE",
        "PTCRSCLIMB": "CRSPEED CRMACH CRFL1 CRFL2",
        "RATEPERIOD": "FROM UNTIL FLOWRATE PENRATE",
        "RECVR": "FAC",
        "REF": "REFID PTID BRNG DISTNC",
        "REFDATA": "SENDER RECVR SEQNUM",
        "REGULATION": "REGNUM REGID REGDESC REFLOC STARTREG ENDREG FLBLOCK REMARK TFVID REGREASON "
        "REGCOND",
        "RENAME": "RENID PTID",
        "RFPDSUM": "ARCID ADEP ADES EOBT ORGN DAYS VALFROM VALUNTIL",
        "RRTEFROM": "TFVID REFLOC FLOWLST FLBLOCK",
        "RRTETO": "TFVID REFLOC FLOWLST FLBLOCK",
        "RVRPERIOD": "FROM UNTIL RVRLIMIT",
        "RWYINFO": "RWYID RWYAVAIL ILSCAT",
        "SENDER": "FAC",
        "SEQUENCEDATA": "TXTIME NUM",
        "STAY": "STAYIDENT TIME ADID* PTID* PTSPEED PTRFL",
        "STAYINFO": "STAYIDENT REMARK",
        "TFV": "TFVID REFLOC FLOWLST FLBLOCK",
        "TIMESEP": "ARCID TIMEINT",
        "TTO": "ADID PTID TO FL",
        "UNIT": "UNITID ADDRINFO",
        "VEC": "FL ETO RELDIST",
    }.items()
}

#: List fields and the subfields each admits.
LISTS = {
    name: subfields.split()
    for name, subfields in {
        "ADDR": "FAC",
        "AFREGULLIST": "REGUL",
        "ASPLIST": "ASP",
        "CASSADDR": "FAC",
        "EQCST": "EQPT SUREQPT",
        "ESLIST": "ESEC",
        "FLOWLST": "FLOW",
        "FMPLIST": "FMP REGLIST",
        "FRMGROUP": "FRMFLI",
        "IFPDSLIST": "IFPDSUM",
        "IGNORE": "CONDITION PTID",
        "LACDR": "AIRROUTE",
        "LATSA": "AIRSPACE",
        "LCATSRTE": "AIRROUTE",
        "LFIR": "FIR LACDR LCATSRTE LATSA LRAR LRCA",
        "LRAR": "AIRSPACE",
        "LRCA": "AIRSPACE",
        "MSGSUM": "ARCID ADEP ADES EOBT EOBD ORGN DAYS VALFROM VALUNTIL",
        "RATEPDLST": "RATEPERIOD",
        "REGCOND": "RATEPERIOD",
        "REGLIST": "REGULATION EXCCOND",
        "RFPDSLIST": "RFPDSUM",
        "RTEPTS": "PT AD VEC",
        "RVRCOND": "RVRPERIOD",
        "RWYLIST": "RWYINFO",
        "SECLIST": "ASEC",
        "SENDTO": "UNIT",
        "SPLADDR": "FAC",
    }.items()
}

#: Fields that hold a complete other message, whose text may hold hyphens.
EMBEDDED = frozenset(("ADEXPTXT", "IFPDLIST", "MSGTXT", "OLDMSG", "RFPDLIST"))

_SUB_STRUCTURED = frozenset(
    """
    ADDRINFO ADSQVLTSP AIRROUTE AIRSPACE ASEC ASP ATIQV CPCQVLTSP ESEC EXCCOND FLBLOCK FLOW FRMFLI
    IFPDSUM PT PTCRSCLIMB RATEPERIOD RECVR REGULATION RFPDSUM RWYINFO SENDER
    """.split()
)
_SUB_LISTS = frozenset(("ESLIST", "FLOWLST", "REGCOND", "REGLIST"))
PRIMARY = (
    PRIMARY_BASIC
    | (frozenset(STRUCTURED) - _SUB_STRUCTURED)
    | (frozenset(LISTS) - _SUB_LISTS)
    | EMBEDDED
)

UNRECOGNISED = "unrecognised"
EMBEDDED_KEY = "embedded"
MESSAGE = "message"

_SEPARATORS = " \r\n"
_KEYWORD = re.compile(r"[A-Z0-9]+")
_FIELD = re.compile(r"-[ \r\n]*([A-Z0-9]+)(?=[ \r\n-]|\Z)([^-]*)")


# -- text to twin --------------------------------------------------------------------------------


class _Unrecognised(Exception):
    """A keyword the tables do not admit where it stands; `at` is its place in the field list."""

    def __init__(self, at: int) -> None:
        super().__init__(at)
        self.at = at


def decoded(octets: bytes | str) -> str:
    """The characters of a message: IA-5 graphics, space, CR and LF (section 5.1.1)."""
    if isinstance(octets, str):
        text = octets
    else:
        try:
            text = bytes(octets).decode("ascii")
        except UnicodeDecodeError:
            raise AdexpRefused("bad-character", "the text holds an octet outside IA-5") from None
    if len(text) > MAX_INPUT_BYTES:
        raise AdexpRefused("too-large", f"the text is longer than {MAX_INPUT_BYTES} characters")
    if re.search(r"[^\x20-\x7e\r\n]", text):
        raise AdexpRefused("bad-character", "the text holds a character that is no IA-5 graphic, "
                                            "space, carriage return or line feed")
    return text


class _Parser:
    def __init__(self, text: str, extra: frozenset[str]) -> None:
        self.text = text
        self.primary = PRIMARY | extra
        #: (start, end, keyword, value) of every field, in order.
        self.fields: list[tuple[int, int, str, str]] = []
        at = len(text) - len(text.lstrip(_SEPARATORS))
        if text[at : at + 1] != "-":
            raise AdexpRefused("not-a-message", "the text does not open with a field")
        while at < len(text):
            match = _FIELD.match(text, at)
            if match is None:
                raise AdexpRefused(
                    "bad-field",
                    f"field {len(self.fields) + 1}: a hyphen is not followed by a keyword in "
                    "capitals and digits and a separator",
                )
            keyword, value = match[1], match[2].strip(_SEPARATORS)
            end = match.end()
            if keyword in EMBEDDED or (keyword == "BEGIN" and value in EMBEDDED):
                end = len(text)
            self.fields.append((at, end, keyword, value))
            if len(self.fields) > MAX_FIELDS:
                raise AdexpRefused("too-many-fields", f"the message has over {MAX_FIELDS} fields")
            at = end

    def keyword(self, i: int) -> str | None:
        return self.fields[i][2] if i < len(self.fields) else None

    def list_name(self, i: int) -> str:
        """The name after BEGIN or END, which is that field's whole value."""
        name = self.fields[i][3]
        if not _KEYWORD.fullmatch(name):
            raise AdexpRefused("bad-list", f"a {self.keyword(i)} does not name one list")
        return name

    def raw(self, start: int, stop: int) -> str:
        return self.text[self.fields[start][0] : self.fields[stop - 1][1]].strip(_SEPARATORS)

    def value(self, i: int, name: str, nested: bool) -> tuple[Any, int]:
        """The field `name` at `i`, and the place after it. The tables admit no field inside
        itself, so the recursion is as deep as they are."""
        if name in LISTS:
            return self.listed(i, name)
        if name in STRUCTURED:
            if self.fields[i][3]:
                raise AdexpRefused("bad-structure", f"{name} holds text where it holds subfields")
            return self.structured(i + 1, name, nested)
        return self.fields[i][3], i + 1

    def admitted(self, i: int, names: list[str]) -> str | None:
        """The name in `names` of the field at `i`, or None."""
        name = self.keyword(i)
        if name == "BEGIN":
            name = self.list_name(i)
            return name if name in LISTS and (name in names or f"{name}*" in names) else None
        if name in LISTS or name is None:
            return None
        return name if name in names or f"{name}*" in names else None

    def structured(self, i: int, name: str, nested: bool) -> tuple[dict, int]:
        """The subfields of `name` from `i` on. What it does not admit ends it: a primary field is
        the next one, and inside another field the outer one decides."""
        node: dict[str, Any] = {}
        while i < len(self.fields):
            sub = self.admitted(i, STRUCTURED[name])
            if sub is None:
                break
            if sub in node and f"{sub}*" not in STRUCTURED[name]:
                if sub in self.primary:
                    break
                raise AdexpRefused("repeated-field", f"{name} states {sub} twice")
            value, i = self.value(i, sub, True)
            _add(node, sub, value)
        stopped = self.keyword(i)
        if not nested and stopped not in self.primary and stopped not in ("BEGIN", "END", None):
            raise _Unrecognised(i)
        return node, i

    def listed(self, i: int, name: str) -> tuple[list, int]:
        items: list[dict] = []
        i += 1
        while i < len(self.fields):
            if self.keyword(i) == "END":
                if self.list_name(i) != name:
                    raise AdexpRefused("bad-list", f"the list {name} is ended by another name")
                return items, i + 1
            sub = self.admitted(i, LISTS[name])
            if sub is None:
                raise _Unrecognised(i)
            value, i = self.value(i, sub, True)
            items.append({sub: value})
        raise AdexpRefused("bad-list", f"the list {name} has no END")

    def after_list(self, i: int) -> int:
        """The place after the END of the list that opens at `i`."""
        names = [self.list_name(i)]
        while names:
            i += 1
            keyword = self.keyword(i)
            if keyword is None:
                raise AdexpRefused("bad-list", f"the list {names[-1]} has no END")
            if keyword == "BEGIN":
                names.append(self.list_name(i))
            elif keyword == "END" and self.list_name(i) != names.pop():
                raise AdexpRefused("bad-list", "a list is ended by another name")
        return i + 1

    def after_unrecognised(self, i: int) -> int:
        """Section 4.3.2: up to the next known primary field that is not within a list."""
        i += 1
        while i < len(self.fields) and self.keyword(i) not in self.primary:
            if self.keyword(i) in ("BEGIN", "END"):
                break
            i += 1
        return i

    def message(self) -> dict:
        if self.keyword(0) != "TITLE":
            raise AdexpRefused("no-title", "the first field is not TITLE")
        node: dict[str, Any] = {}
        i = 0
        while i < len(self.fields):
            start, keyword = i, self.keyword(i)
            if keyword == "END":
                raise AdexpRefused("bad-list", "an END has no BEGIN")
            name = self.list_name(i) if keyword == "BEGIN" else keyword
            assert name is not None
            if name in EMBEDDED:
                node[EMBEDDED_KEY] = self.raw(i, len(self.fields))
                break
            known = name in self.primary and (name in LISTS) == (keyword == "BEGIN")
            try:
                if not known:
                    raise _Unrecognised(i)
                value, i = self.value(i, name, False)
            except _Unrecognised as stop:
                i = self.after_list(start) if keyword == "BEGIN" else self.after_unrecognised(stop.at)
                node.setdefault(UNRECOGNISED, []).append(self.raw(start, i))
                continue
            if name in LISTS and name in node:
                raise AdexpRefused("repeated-field", f"the list {name} is stated twice")
            _add(node, name, value)
        return node


def _add(node: dict, name: str, value: Any) -> None:
    if name not in node:
        node[name] = value
    elif isinstance(node[name], list):
        node[name].append(value)
    else:
        node[name] = [node[name], value]


def twin_of(octets: bytes | str, extra: frozenset[str] = frozenset()) -> dict:
    """The parsed twin. `extra` names subfields the caller's document uses as primary fields."""
    return {MESSAGE: _Parser(decoded(octets), extra).message()}


# -- twin to text, and the check of a twin a caller hands over -----------------------------------


def _rendered(name: str, value: Any) -> str:
    if name in LISTS:
        inner = " ".join(_rendered(k, v) for item in value for k, v in item.items())
        return " ".join(part for part in (f"-BEGIN {name}", inner, f"-END {name}") if part)
    if isinstance(value, list):
        return " ".join(_rendered(name, one) for one in value)
    if isinstance(value, dict):
        return " ".join((f"-{name}", *(_rendered(k, v) for k, v in value.items())))
    return f"-{name} {value}" if value else f"-{name}"


def _known_part(value: Any) -> Any:
    """A twin without the keys that are no keyword, which are kept in the residual and never read."""
    if isinstance(value, dict):
        return {
            key: _known_part(item)
            for key, item in value.items()
            if isinstance(key, str) and _KEYWORD.fullmatch(key)
        }
    if isinstance(value, list):
        return [_known_part(item) for item in value]
    if type(value) is not str:
        raise AdexpRefused("bad-twin", "a leaf of the parsed twin is not text")
    return value


def checked_twin(document: dict, extra: frozenset[str] = frozenset()) -> tuple[dict, dict]:
    """A twin handed over as a dict: what is read of its message, and what stands beside it. It is
    accepted only when its text parses back to it."""
    message = document.get(MESSAGE)
    if not isinstance(message, dict):
        raise AdexpRefused("bad-twin", f"a parsed twin holds its fields under `{MESSAGE}`")
    known = _known_part(message)
    parked, embedded = message.get(UNRECOGNISED, []), message.get(EMBEDDED_KEY)
    if not isinstance(parked, list) or not all(isinstance(text, str) for text in parked):
        raise AdexpRefused("bad-twin", f"`{UNRECOGNISED}` is not a list of texts")
    if embedded is not None and not isinstance(embedded, str):
        raise AdexpRefused("bad-twin", f"`{EMBEDDED_KEY}` is not a text")
    try:
        parts = [_rendered(name, value) for name, value in known.items()]
    except (AttributeError, TypeError):
        raise AdexpRefused("bad-twin", "a field of the parsed twin has the wrong shape") from None
    text = " ".join([*parts, *parked, *([embedded] if embedded else [])])
    again = twin_of(text, extra)[MESSAGE]
    if (
        _known_part(again) != known
        or " ".join(again.get(UNRECOGNISED, [])) != " ".join(parked)
        or again.get(EMBEDDED_KEY) != (embedded or None)
    ):
        raise AdexpRefused("bad-twin", "the parsed twin is not one its own text gives")
    beside = {key: value for key, value in document.items() if key != MESSAGE}
    return again, beside


# -- the typed items -----------------------------------------------------------------------------


class Coordinates(Contract):
    """Decimal degrees, from the degrees, minutes and seconds the message states."""

    lat: float
    lon: float


class Reference(Contract):
    """A message by its sender, its receiver and its number, which repeats after a thousand."""

    sender: str
    receiver: str
    sequence_number: str


class StatedTime(Contract):
    """One time of the flight as the message states it. `at` is there only when it states the date
    too: a date is never supplied."""

    kind: str
    date: str | None = None
    time: str | None = None
    at: Timestamp | None = None


class NamedPoint(Contract):
    """A name the message gives a point: by coordinates (GEO), by a magnetic bearing and a distance
    in nautical miles from another point (REF), or for a point that occurs twice (REN)."""

    name: str
    position: Coordinates | None = None
    reference_point: str | None = None
    bearing_magnetic: str | None = None
    distance_nm: str | None = None


class RoutePoint(Contract):
    index: int
    kind: Literal["point", "aerodrome", "vector"]
    name: str | None = None
    position: Coordinates | None = None
    level: str | None = None
    level_block: list[str] | None = None
    supplementary_level: str | None = None
    estimated_time: Timestamp | None = None
    time_over: str | None = None
    calculated_time: str | None = None
    requested_level: str | None = None
    speed: str | None = None
    mach: str | None = None
    rule_change: str | None = None
    route_after: str | None = None
    distance_percent: str | None = None


class AirwaySegment(Contract):
    route: str
    start: str
    end: str


class Direct(Contract):
    start: str
    end: str


class Place(Contract):
    """An aerodrome: its location indicator, `ZZZZ` or `AFIL`, or the name or point stated for it."""

    indicator: str | None = None
    name: str | None = None
    point: str | None = None


class Crossing(Contract):
    """A flight at a point or gate: the time (HHMM, or an instant where the date is stated), the
    level, and the supplementary level with `A` (at or above) or `B` (at or below)."""

    point: str | None = None
    gate: str | None = None
    aerodrome: str | None = None
    time: str | None = None
    at: Timestamp | None = None
    level: str | None = None
    supplementary_level: str | None = None


class LevelAt(Contract):
    level: str
    point: str | None = None
    supplementary_level: str | None = None


class CoordinationStatus(Contract):
    status: str
    reason: str


class RuleChange(Contract):
    flight_rules: str | None = None
    flight_type: str | None = None
    point: str


class Capability(Contract):
    """One equipment capability and its state: EQ, UN or NO."""

    code: str
    state: str


class Member(Contract):
    aircraft_identification: str
    aircraft_type: str
    ssr_code: str | None = None


class Holding(Contract):
    """A delay or holding en route, as hours and minutes."""

    point: str
    duration: str


class Separation(Contract):
    aircraft_identification: str
    minutes: str


NoPlanObject = Literal[
    "no-flight-identifier", "too-few-points", "no-coordinates", "aerodrome-in-route",
    "vector-in-route",
]


class FlightItems(Contract):
    """What one message states of a flight. A level, speed or rate is the text of the standard
    (`F330`, `N0450`, `M082`). A field this class has no place for is named in `not_typed`, one the
    standard does not define in `unrecognised`, and both are in the residual."""

    aircraft_identification: str | None = None
    previous_aircraft_identification: str | None = None
    aircraft_address: str | None = None
    ssr_code: str | None = None
    previous_ssr_code: str | None = None
    next_ssr_code: str | None = None
    flight_rules: str | None = None
    flight_type: str | None = None
    rule_changes: list[RuleChange] | None = None
    special_handling: list[str] | None = None
    operator: str | None = None
    registration: str | None = None
    remarks: list[str] | None = None
    aircraft_type: str | None = None
    aircraft_type_name: str | None = None
    aircraft_count: int | None = None
    wake_category: str | None = None
    performance_category: str | None = None
    equipment: str | None = None
    surveillance_equipment: str | None = None
    navigation_capabilities: str | None = None
    capabilities: list[Capability] | None = None
    formation: list[Member] | None = None
    departure: Place | None = None
    destination: Place | None = None
    previous_destination: str | None = None
    alternates: list[Place] | None = None
    departure_procedure: str | None = None
    departure_runway: str | None = None
    arrival_procedure: str | None = None
    arrival_runway: str | None = None
    approach_type: str | None = None
    times: list[StatedTime] | None = None
    total_estimated_elapsed_time: str | None = None
    taxi_time: str | None = None
    delay: str | None = None
    requested_levels: list[LevelAt] | None = None
    speeds: list[str] | None = None
    route_text: str | None = None
    filed_route_text: str | None = None
    new_route_text: str | None = None
    route_points: list[RoutePoint] | None = None
    airway_segments: list[AirwaySegment] | None = None
    directs: list[Direct] | None = None
    named_points: list[NamedPoint] | None = None
    no_plan_object: NoPlanObject | None = None
    no_plan_object_at: int | None = None
    plan_object_id: str | None = None
    estimate: Crossing | None = None
    air_filed_estimate: Crossing | None = None
    target_over: Crossing | None = None
    position: Crossing | None = None
    coordination: Crossing | None = None
    coordination_point: str | None = None
    coordination_status: CoordinationStatus | None = None
    release: str | None = None
    released_level_lower: str | None = None
    released_level_upper: str | None = None
    cleared_level: LevelAt | None = None
    proposed_level: LevelAt | None = None
    entry_level: LevelAt | None = None
    assigned_heading: str | None = None
    assigned_speed: str | None = None
    speed_limit: str | None = None
    assigned_rate: str | None = None
    rate_limit: str | None = None
    frequency: str | None = None
    sector: str | None = None
    point_sector: str | None = None
    skipped_sector: str | None = None
    skipped_frequency: str | None = None
    unit: str | None = None
    gate: str | None = None
    application_point: str | None = None
    metering_fix: str | None = None
    metering_fix_time: str | None = None
    arrival_manager_time: str | None = None
    #: Minutes and seconds, as `time_to_gain`.
    time_to_lose: str | None = None
    time_to_gain: str | None = None
    arrival_sequence_number: str | None = None
    not_before: str | None = None
    not_after: str | None = None
    separations: list[Separation] | None = None
    holdings: list[Holding] | None = None
    logon_type: str | None = None
    reason: str | None = None
    referenced_title: str | None = None
    regulations: list[str] | None = None
    regulation_causes: list[str] | None = None
    flight_state: str | None = None
    departure_planning_status: str | None = None
    cdm_status: str | None = None
    model_type: str | None = None
    triggering_event: str | None = None
    event_class: str | None = None
    ifps_flags: list[str] | None = None
    comments: list[str] | None = None
    errors: list[str] | None = None
    not_typed: list[str] | None = None
    unrecognised: list[str] | None = None
    embedded: str | None = None


# -- the syntax of the values that are typed, Annex A.2 to A.4 -----------------------------------

HHMM = r"(?:[01][0-9]|2[0-3])[0-5][0-9]"
HHMMSS = HHMM + r"[0-5][0-9]"
ELAPSED = r"[0-9]{2}[0-5][0-9]"
LEVEL = r"(?:[FA][0-9]{3}|[SM][0-9]{4})"
POINT = r"(?:GEO[0-9]{2,3}|[A-Z0-9]{2,5})"
AERODROME = r"[A-Z]{4}"
SPEED = r"(?:[KN][0-9]{4})"
MACH = r"(?:M[0-9]{3})"
FREE = r"(?s:.+)"
AIRCRAFT_ID = r"[A-Z0-9]{2,7}"
SSR = r"A[0-7]{4}"
RUNWAY = r"[0-9]{2}[LCR]{0,2}"
PROCEDURE = r"[A-Z0-9]{2,5}[0-9][A-Z]?"

#: attribute of `FlightItems`, keyword, syntax: the fields that hold one value.
SINGLE = (
    ("aircraft_identification", "ARCID", AIRCRAFT_ID),
    ("previous_aircraft_identification", "PREVARCID", AIRCRAFT_ID),
    ("aircraft_address", "ARCADDR", r"[0-9A-F]{6}|NIL"),
    ("ssr_code", "SSRCODE", SSR + "|REQ"),
    ("previous_ssr_code", "PREVSSRCODE", SSR),
    ("next_ssr_code", "NEXTSSRCODE", SSR),
    ("flight_rules", "FLTRUL", r"[IVYZ]"),
    ("flight_type", "FLTTYP", r"[SNGMX]"),
    ("operator", "OPR", FREE),
    ("registration", "REG", r"(?s:.{1,50})"),
    ("aircraft_type", "ARCTYP", r"[A-Z][A-Z0-9]{1,3}"),
    ("aircraft_type_name", "TYPZ", r"(?s:.{1,60})"),
    ("aircraft_count", "NBARC", r"[0-9]{1,2}"),
    ("wake_category", "WKTRC", r"[HMLJ]"),
    ("performance_category", "PER", r"[ABCDEH]"),
    ("equipment", "CEQPT", r"(?=.)[NS]?(?:E[1-3]|J[1-7]|M[1-3]|P[1-9]|[A-DF-IKLORSTUVWXYZ])*"),
    ("surveillance_equipment", "SEQPT",
     r"N|(?=.{1,20}\Z)(?:B[12]|D1|G1|U[12]|V[12]|[IPXACEHLS])+"),
    ("navigation_capabilities", "PBN",
     r"(?:A1|B[1-6]|C[1-4]|D[1-4]|L1|O[1-4]|S[12]|T[12]){1,8}"),
    ("previous_destination", "ADESOLD", AERODROME),
    ("departure_procedure", "SID", PROCEDURE),
    ("departure_runway", "RWYDEP", RUNWAY),
    ("arrival_procedure", "STAR", PROCEDURE),
    ("arrival_runway", "RWYARR", RUNWAY),
    ("approach_type", "APPTYP", r"[A-Z0-9]{2,7}"),
    ("total_estimated_elapsed_time", "TTLEET", ELAPSED),
    ("taxi_time", "TAXITIME", HHMM),
    ("delay", "DELAY", HHMM),
    ("route_text", "ROUTE", FREE),
    ("filed_route_text", "FILRTE", FREE),
    ("new_route_text", "NEWRTE", FREE),
    ("coordination_point", "COP", POINT),
    ("release", "RELEASE", r"[CDTRLF]"),
    ("released_level_lower", "CRFL1", LEVEL),
    ("released_level_upper", "CRFL2", LEVEL + "|PLUS"),
    ("assigned_heading", "AHEAD", r"00[1-9]|0[1-9][0-9]|[12][0-9]{2}|3[0-5][0-9]|360|ZZZ|PH|AW"),
    ("assigned_speed", "ASPEED", f"{SPEED}|{MACH}|ZZZ"),
    ("speed_limit", "SPEEDLIMIT", "MIN|EQL|MAX"),
    ("assigned_rate", "RATE", r"[CD](?:[0-9]{2}|ZZZ)|ZZZ"),
    ("rate_limit", "RATELIMIT", "MIN|EQL|MAX"),
    ("frequency", "FREQ", r"[0-9]{6}"),
    ("sector", "SECTOR", r"[A-Z0-9]{1,8}"),
    ("point_sector", "PNTSECTOR", r"[A-Z0-9]{1,8}"),
    ("skipped_sector", "SKSEC", r"[A-Z0-9]{1,8}"),
    ("skipped_frequency", "SKFREQ", r"[0-9]{6}"),
    ("unit", "UNITID", r"[A-Z0-9]{2,10}"),
    ("gate", "GID", r"[A-Z0-9]{2,5}"),
    ("application_point", "APPLIPT", POINT),
    ("metering_fix", "MFX", POINT),
    ("metering_fix_time", "TOM", HHMMSS),
    ("arrival_manager_time", "AMANTIME", HHMMSS),
    ("time_to_lose", "TTL", ELAPSED),
    ("time_to_gain", "TTG", ELAPSED),
    ("arrival_sequence_number", "ARRSEQNUMBER", r"[0-9]{2}"),
    ("not_before", "NBT", HHMM),
    ("not_after", "NLT", HHMM),
    ("logon_type", "AF", "ATN|FANS1A"),
    ("reason", "REASON", r"[A-Z]{4,20}"),
    ("referenced_title", "MSGTYP", r"[A-Z]{1,10}"),
    ("flight_state", "FLTSTATE", "FI|FS|SI|TA|AA|CA|TE|SU"),
    ("departure_planning_status", "DPISTATUS", "EARLY|PROV|TARGET|SEQ|ATC|CNL"),
    ("cdm_status", "CDMSTATUS",
     "DPIEXPECTED|ESTIMATED|TARGETED|PRESEQUENCED|ACTUALOFFBLOCK|PREDICTED"),
    ("model_type", "MODELTYP", "EST|CAL|ACT"),
    ("triggering_event", "EVENT", r"[A-Z0-9]{3}"),
    ("event_class", "EVENTCLASS", "MSG|SYS|REG|MAN"),
)  # fmt: skip

#: The same for the fields that may be stated more than once, each one value of the list.
REPEATED = (
    ("remarks", "RMK", FREE),
    ("special_handling", "STS",
     "ALTRV|ATFMX|FFR|FLTCK|HAZMAT|HEAD|HOSP|HUM|MARSA|MEDEVAC|NONRVSM|SAR|STATE"),
    ("regulations", "REGUL", r"[A-Z0-9]{1,20}"),
    ("regulation_causes", "REGCAUSE", r"[ACDEGIMNOPRSTVW] ?[ADE] [0-9]{2}"),
    ("ifps_flags", "IFP",
     "ERROUTRAD|ERROUTWE|ERROUTE|ERRTYPE|ERRLEVEL|ERREOBT|NON833|833UNKNOWN|MODESASP|"
     "RVSMVIOLATION|NONRVSM|RVSMUNKNOWN"),
    ("speeds", "SPEED", f"{SPEED}(?: {POINT})?"),
    ("comments", "COMMENT", FREE),
    ("errors", "ERROR", FREE),
)  # fmt: skip

#: kind, date keyword, time keyword. A pair is joined to an instant only when both are stated.
TIMES = (
    ("scheduled_off_block", "SOBD", "SOBT"),
    ("initial_off_block", "IOBD", "IOBT"),
    ("estimated_off_block", "EOBD", "EOBT"),
    ("previous_estimated_off_block", "EOBDOLD", "EOBTOLD"),
    ("new_estimated_off_block", "NEWEOBD", "NEWEOBT"),
    ("calculated_off_block", "COBD", "COBT"),
    ("actual_off_block", "AOBD", "AOBT"),
    ("estimated_take_off", "ETOD", "ETOT"),
    ("provisional_take_off", None, "PTOT"),
    ("new_provisional_take_off", None, "NEWPTOT"),
    ("target_take_off", None, "TTOT"),
    ("operator_target_take_off", None, "ATTOT"),
    ("anticipated_take_off", None, "AATOT"),
    ("approved_take_off", None, "APPTOT"),
    ("calculated_take_off", "CTOD", "CTOT"),
    ("new_calculated_take_off", None, "NEWCTOT"),
    ("rejected_calculated_take_off", None, "REJCTOT"),
    ("actual_take_off", None, "ATOT"),
    ("actual_departure", "ADD", "ATD"),
    ("estimated_arrival", "EDA", "ETA"),
    ("calculated_arrival", "CDA", "CTA"),
    ("actual_arrival", "ADA", "ATA"),
    ("respond_by", None, "RESPBY"),
)

T_CENTURY = (
    "a two-digit year is read as 20YY: the edition states no century and was released in 2026"
)


def folded(text: str) -> str:
    """A value with each run of separators as one space: lines have no meaning (section 5.1.3.1)."""
    return " ".join(text.split())


def valued(keyword: str, text: str, syntax: str) -> str:
    value = folded(text)
    if not re.fullmatch(syntax, value):
        raise AdexpRefused("bad-value", f"{keyword} is not what the standard writes there")
    return value


def date_of(keyword: str, digits: str) -> _dt.date:
    try:
        return _dt.date(CENTURY + int(digits[:2]), int(digits[2:4]), int(digits[4:6]))
    except ValueError:
        raise AdexpRefused("bad-date", f"{keyword} is not a day of the calendar") from None


def instant_of(keyword: str, text: str, seconds: bool = True) -> _dt.datetime:
    """`YYMMDDHHMMSS`, or `YYMMDDHHMM`, in UTC."""
    value = valued(keyword, text, r"[0-9]{6}" + (HHMMSS if seconds else HHMM))
    parts = [int(value[i : i + 2]) for i in range(6, len(value), 2)]
    return _dt.datetime.combine(
        date_of(keyword, value), _dt.time(*parts), tzinfo=_dt.timezone.utc
    )


class Reader:
    """The fields of one message, each read once and by name; what is never asked for is known."""

    def __init__(self, message: dict) -> None:
        self.message = message
        self.read: set[str] = set()
        #: Subfields of a typed field that have no place in it, as `RTEPTS.PTSTAY`.
        self.parts: set[str] = set()

    def many(self, keyword: str) -> list:
        self.read.add(keyword)
        value = self.message.get(keyword, [])
        return value if isinstance(value, list) else [value]

    def one(self, keyword: str) -> Any:
        values = self.many(keyword)
        if len(values) > 1:
            raise AdexpRefused("repeated-field", f"{keyword} is stated more than once")
        return values[0] if values else None

    def one_list(self, keyword: str) -> list[dict]:
        """The elements of a list field, which a message states once."""
        self.read.add(keyword)
        return self.message.get(keyword, [])

    def text(self, keyword: str, syntax: str) -> str | None:
        value = self.one(keyword)
        return None if value is None else valued(keyword, value, syntax)

    def rest(self) -> list[str]:
        """The keywords stated and never read, sorted."""
        known = {key for key in self.message if key not in (UNRECOGNISED, EMBEDDED_KEY)}
        return sorted((known - self.read) | self.parts)


def part(owner: str, node: dict, keyword: str, syntax: str, required: bool = False) -> str | None:
    """One subfield of a structured field."""
    value = node.get(keyword)
    if value is None:
        if required:
            raise AdexpRefused("missing-subfield", f"{owner} states no {keyword}")
        return None
    return valued(f"{owner}.{keyword}", value, syntax)


def reference(owner: str, node: dict) -> Reference:
    """REFDATA or MSGREF: the sender, the receiver and the number."""
    parties = []
    for name in ("SENDER", "RECVR"):
        party = node.get(name)
        if party is None:
            raise AdexpRefused("missing-subfield", f"{owner} states no {name}")
        parties.append(part(f"{owner}.{name}", party, "FAC", r"(?s:.{1,30})", required=True))
    number = part(owner, node, "SEQNUM", r"[0-9]{3}", required=True)
    return Reference(sender=parties[0], receiver=parties[1], sequence_number=number)


def _degrees(owner: str, text: str | None, keyword: str) -> float:
    if text is None:
        raise AdexpRefused("missing-subfield", f"{owner} states no {keyword}")
    latitude = keyword == "LATTD"
    value = valued(f"{owner}.{keyword}", text, r"[0-9]{6}[NS]" if latitude else r"[0-9]{7}[EW]")
    digits, side = value[:-1], value[-1]
    whole, minutes, seconds = int(digits[:-4]), int(digits[-4:-2]), int(digits[-2:])
    degrees = whole + minutes / 60 + seconds / 3600
    if minutes > 59 or seconds > 59 or degrees > (90 if latitude else 180):
        raise AdexpRefused("bad-position", f"{owner}.{keyword} is not on the earth")
    return round(-degrees if side in "SW" else degrees, 7)


def _named_points(reader: Reader) -> list[NamedPoint]:
    points = []
    for node in reader.many("GEO"):
        points.append(
            NamedPoint(
                name=part("GEO", node, "GEOID", r"GEO[0-9]{2,3}", required=True),
                position=Coordinates(
                    lat=_degrees("GEO", node.get("LATTD"), "LATTD"),
                    lon=_degrees("GEO", node.get("LONGTD"), "LONGTD"),
                ),
            )
        )
    for node in reader.many("REF"):
        points.append(
            NamedPoint(
                name=part("REF", node, "REFID", r"REF[0-9]{2}", required=True),
                reference_point=part("REF", node, "PTID", POINT, required=True),
                bearing_magnetic=part("REF", node, "BRNG", r"[0-9]{3}", required=True),
                distance_nm=part("REF", node, "DISTNC", r"[0-9]{1,3}", required=True),
            )
        )
    for node in reader.many("RENAME"):
        points.append(
            NamedPoint(
                name=part("RENAME", node, "RENID", r"REN[0-9]{2}", required=True),
                reference_point=part("RENAME", node, "PTID", POINT, required=True),
            )
        )
    if len({point.name for point in points}) != len(points):
        raise AdexpRefused("repeated-field", "two points of the message have one name")
    return points


_UNTYPED_IN_POINT = ("PTCRSCLIMB", "PTDLE", "PTSTAY")


def _route_points(reader: Reader, positions: dict[str, Coordinates]) -> list[RoutePoint]:
    points = []
    for index, item in enumerate(reader.one_list("RTEPTS")):
        (kind, node), = item.items()
        eto = node.get("ETO")
        reader.parts.update(f"RTEPTS.{key}" for key in node if key in _UNTYPED_IN_POINT)
        name = None
        if kind == "PT":
            name = part("PT", node, "PTID", POINT, required=True)
        elif kind == "AD":
            name = part("AD", node, "ADID", AERODROME, required=True)
        block = node.get("FLBLOCK")
        time_syntax = HHMM if "TO" in node else HHMMSS
        points.append(
            RoutePoint(
                index=index,
                kind={"PT": "point", "AD": "aerodrome", "VEC": "vector"}[kind],
                name=name,
                position=positions.get(name) if kind == "PT" and name else None,
                level=part(kind, node, "FL", LEVEL),
                level_block=None if block is None else level_block(kind, block),
                supplementary_level=part(kind, node, "SFL", LEVEL + "[AB]"),
                estimated_time=None if eto is None else instant_of(f"{kind}.ETO", eto),
                time_over=part(kind, node, "TO" if "TO" in node else "STO", time_syntax),
                calculated_time=part(kind, node, "CTO", HHMM),
                requested_level=part(kind, node, "PTRFL", LEVEL),
                speed=part(kind, node, "PTSPEED", SPEED),
                mach=part(kind, node, "PTMACH", MACH),
                rule_change=part(kind, node, "PTRULCHG", FREE),
                route_after=part(kind, node, "PTRTE", FREE),
                distance_percent=part(kind, node, "RELDIST", r"[0-9]{2}", required=kind == "VEC"),
            )
        )
    return points


def level_block(owner: str, node: dict) -> list[str]:
    levels = node.get("FL")
    if not isinstance(levels, list) or len(levels) != 2:
        raise AdexpRefused("bad-structure", f"{owner}.FLBLOCK does not state two levels")
    return [valued(f"{owner}.FLBLOCK.FL", level, LEVEL) for level in levels]


def _place(reader: Reader, indicator: str, other: str, admitted: str) -> Place | None:
    stated, described = reader.text(indicator, admitted), reader.one(other)
    if stated is None and described is None:
        return None
    described = described or {}
    points = [name for name in ("GEOID", "REFID", "PTID") if name in described]
    if len(points) > 1:
        raise AdexpRefused("bad-structure", f"{other} states more than one point")
    return Place(
        indicator=stated,
        name=part(other, described, "ADNAME", r"(?s:.{1,50})"),
        point=part(other, described, points[0], POINT) if points else None,
    )


def _times(reader: Reader) -> list[StatedTime]:
    stated = []
    for kind, day, clock in TIMES:
        date = reader.text(day, r"[0-9]{6}") if day else None
        time = reader.text(clock, HHMM)
        if date is None and time is None:
            continue
        read = None if date is None else date_of(day or "", date)
        stated.append(
            StatedTime(
                kind=kind,
                date=None if read is None else read.isoformat(),
                time=time,
                at=instant_of(clock, date + time, seconds=False) if date and time else None,
            )
        )
    landing = reader.one("ELDT")
    if landing is not None:
        at = instant_of("ELDT", landing)
        stated.append(
            StatedTime(
                kind="estimated_landing", date=at.date().isoformat(), time=at.strftime("%H%M%S"),
                at=at,
            )
        )  # fmt: skip
    return stated


def _level_at(reader: Reader, keyword: str, level: str) -> LevelAt | None:
    node = reader.one(keyword)
    if node is None:
        return None
    return LevelAt(
        level=part(keyword, node, level, LEVEL, required=True),
        point=part(keyword, node, "PTID", POINT),
        supplementary_level=part(keyword, node, "SFL", LEVEL + "[AB]"),
    )


def _crossing(reader: Reader, keyword: str, level: str) -> Crossing | None:
    node = reader.one(keyword)
    if node is None:
        return None
    where = [name for name in ("PTID", "GID", "ADID") if name in node]
    if len(where) != 1:
        raise AdexpRefused("bad-structure", f"{keyword} does not state one place")
    if keyword == "COORDATA":
        for name in ("TO", "TFL"):
            part(keyword, node, name, FREE, required=True)
    if keyword == "TTO":
        part(keyword, node, "TO", FREE, required=True)
    if keyword in ("ESTDATA", "AFILDATA"):
        for name in ("ETO", "FL"):
            part(keyword, node, name, FREE, required=True)
    if "CTO" in node:
        reader.parts.add(f"{keyword}.CTO")
    eto = node.get("ETO")
    return Crossing(
        point=part(keyword, node, "PTID", POINT),
        gate=part(keyword, node, "GID", r"[A-Z0-9]{2,5}"),
        aerodrome=part(keyword, node, "ADID", AERODROME),
        time=part(keyword, node, "TO", HHMM) or part(keyword, node, "STO", HHMMSS),
        at=None if eto is None else instant_of(f"{keyword}.ETO", eto),
        level=part(keyword, node, level, LEVEL),
        supplementary_level=part(keyword, node, "SFL", LEVEL + "[AB]"),
    )


def _rule_changes(reader: Reader) -> list[RuleChange]:
    changes = []
    for text in reader.many("CHGRUL"):
        value = valued("CHGRUL", text, f"(?:(?:VFR|IFR)(?: (?:OAT|GAT))?|OAT|GAT) {POINT}").split()
        changes.append(
            RuleChange(
                flight_rules=next((word for word in value[:-1] if word in ("VFR", "IFR")), None),
                flight_type=next((word for word in value[:-1] if word in ("OAT", "GAT")), None),
                point=value[-1],
            )
        )
    return changes


def _opening(text: str) -> str:
    """The keyword a parked text opens with, or the name of the list it opens."""
    match = _FIELD.match(text)
    assert match is not None
    return match[2].split()[0] if match[1] == "BEGIN" else match[1]


def items_of(message: dict, reader: Reader) -> dict[str, Any]:
    """The arguments of `FlightItems` the message states. `reader` knows what was read before."""
    items: dict[str, Any] = {}
    for attribute, keyword, syntax in SINGLE:
        items[attribute] = reader.text(keyword, syntax)
    if items["aircraft_count"] is not None:
        items["aircraft_count"] = int(items["aircraft_count"])
    for attribute, keyword, syntax in REPEATED:
        if keyword in ("STS", "IFP"):
            words = [word for text in reader.many(keyword) for word in text.split()]
        else:
            words = reader.many(keyword)
        items[attribute] = [valued(keyword, word, syntax) for word in words]
    items["requested_levels"] = []
    for text in reader.many("RFL"):
        level, _, point = valued("RFL", text, f"{LEVEL}(?: {POINT})?|VFR").partition(" ")
        items["requested_levels"].append(LevelAt(level=level, point=point or None))
    items["speeds"] += [valued("MACH", t, f"{MACH}(?: {POINT})?") for t in reader.many("MACH")]
    items["rule_changes"] = _rule_changes(reader)
    items["capabilities"] = []
    for item in reader.one_list("EQCST"):
        (keyword, text), = item.items()
        value = valued(f"EQCST.{keyword}", text, r"[A-Z0-9]+/(?:EQ|UN|NO)(?:/[A-Z0-9]+)?")
        code, state, *detail = value.split("/")
        items["capabilities"].append(Capability(code="/".join([code, *detail]), state=state))
    items["formation"] = [
        Member(
            aircraft_identification=part("FRMFLI", node, "ARCID", AIRCRAFT_ID, required=True),
            aircraft_type=part("FRMFLI", node, "ARCTYP", r"[A-Z][A-Z0-9]{1,3}", required=True),
            ssr_code=part("FRMFLI", node, "SSRCODE", SSR),
        )
        for item in reader.one_list("FRMGROUP")
        for node in item.values()
    ]
    items["departure"] = _place(reader, "ADEP", "DEPZ", AERODROME)
    items["destination"] = _place(reader, "ADES", "DESTZ", AERODROME)
    alternates = [reader.text(name, AERODROME) for name in ("ALTRNT1", "ALTRNT2")]
    items["alternates"] = [Place(indicator=name) for name in alternates if name]
    items["times"] = _times(reader)
    points = _named_points(reader)
    items["named_points"] = points
    items["route_points"] = _route_points(
        reader, {point.name: point.position for point in points if point.position}
    )
    items["airway_segments"] = [
        AirwaySegment(route=route, start=start, end=end)
        for text in reader.many("ATSRT")
        for route, start, end in [valued("ATSRT", text, f"[A-Z0-9]{{2,7}} {POINT} {POINT}").split()]
    ]
    items["directs"] = [
        Direct(start=start, end=end)
        for text in reader.many("DCT")
        for start, end in [valued("DCT", text, f"{POINT} {POINT}").split()]
    ]
    items["estimate"] = _crossing(reader, "ESTDATA", "FL")
    items["air_filed_estimate"] = _crossing(reader, "AFILDATA", "FL")
    items["target_over"] = _crossing(reader, "TTO", "FL")
    items["position"] = _crossing(reader, "POSITION", "FL")
    items["coordination"] = _crossing(reader, "COORDATA", "TFL")
    items["cleared_level"] = _level_at(reader, "CFL", "FL")
    items["proposed_level"] = _level_at(reader, "PROPFL", "TFL")
    items["entry_level"] = _level_at(reader, "EFL", "FL")
    status = reader.one("CSTAT")
    if status is not None:
        items["coordination_status"] = CoordinationStatus(
            status=part("CSTAT", status, "STATID", r"[A-Z]{3}", required=True),
            reason=part("CSTAT", status, "STATREASON", r"[A-Z]{3,7}", required=True),
        )
    items["separations"] = [
        Separation(
            aircraft_identification=part("TIMESEP", node, "ARCID", AIRCRAFT_ID, required=True),
            minutes=part("TIMESEP", node, "TIMEINT", r"[0-5][0-9]", required=True),
        )
        for node in reader.many("TIMESEP")
    ]
    items["holdings"] = [
        Holding(point=point, duration=duration)
        for text in reader.many("DLE")
        for point, duration in [valued("DLE", text, f"{POINT} {ELAPSED}").split()]
    ]
    items["not_typed"] = reader.rest()
    items["unrecognised"] = [_opening(text) for text in message.get(UNRECOGNISED, [])]
    if message.get(EMBEDDED_KEY):
        items["embedded"] = _opening(message[EMBEDDED_KEY])
    return {key: value for key, value in items.items() if value not in (None, [])}


# -- a route that states every position ----------------------------------------------------------


def why_no_plan_object(items: FlightItems) -> tuple[NoPlanObject | None, int | None]:
    """Why the route points make no line, and the point that decides it."""
    points = items.route_points or []
    if len(points) < 2:
        return "too-few-points", None
    for point in points:
        if point.position is None:
            reason: NoPlanObject = "no-coordinates"
            if point.kind != "point":
                reason = "aerodrome-in-route" if point.kind == "aerodrome" else "vector-in-route"
            return reason, point.index
    return None, None


def drawn_route(items: FlightItems, metadata: dict) -> Route:
    """The route points as waypoints. Only `F` (a flight level) has a vertical of the CDM: the
    standard does not say from what `A`, `S` and `M` are measured."""
    waypoints = []
    for point in items.route_points or []:
        assert point.position is not None
        vertical = None
        if point.level and point.level[0] == "F":
            vertical = VerticalPosition(
                value=float(point.level[1:]),
                unit=VerticalUnit.FLIGHT_LEVEL,
                reference=VerticalReference.FL,
            )
        waypoints.append(
            Waypoint(
                position=Position(
                    lat=point.position.lat,
                    lon=point.position.lon,
                    position_source=PositionSource.UNKNOWN,
                    vertical=vertical,
                ),
                name=point.name,
                sequence=point.index,
                eta=point.estimated_time,
            )
        )
    return Route(waypoints=waypoints, legs=[], metadata=metadata)
