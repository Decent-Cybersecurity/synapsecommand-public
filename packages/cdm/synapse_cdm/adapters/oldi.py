"""`oldi`, #49 in the ordinal table: OLDI co-ordination messages -> CDM, ingest only.

WHAT A PAYLOAD IS
-----------------
One message of EUROCONTROL-SPEC-106, Edition 6.0 (On-Line Data Interchange), as its octets or as
its parsed twin. The edition writes every message in ADEXP (OLDI-V6-RUL-10-M), so the grammar, the
twin and the typed items are `adexp_codec`'s. `EXTRA_PRIMARY` holds the four fields that OLDI uses
as primary fields and ADEXP defines as subfields only.

WHAT ONE MESSAGE BECOMES
------------------------
One `Event` of type `STATUS_CHANGE`. Its `payload["oldi"]` is `oldi-message/1` (`MessageBlock`) and
its residual is the whole message. A message states a transfer between two units at a point and a
time, and `role` says what the message does with it: a `proposal` or a `request` is not agreed, and
an `answer` names the message it answers in `referenced_messages`. No state is held between
messages, so nothing here says what the two units ended up agreeing.

No `Entity` is made: an estimate is not an observation. No `PlanObject` is made: a message has no
identifier for the flight, so a later message could not replace the route of an earlier one
(decision D100 of `docs/adapter-expansion-implementation.md`).

COMPOSITION
-----------
`MESSAGES` holds the contents that section 6 to 14 of the edition make mandatory for each title. A
message without its number, its aircraft identification or the reference it answers cannot be
placed and is refused (`missing-item`). Any other mandatory item that is absent is named in
`missing_items` and the message is read, because the edition's own examples omit some.

IDENTITY AND TIME
-----------------
A message is its sender, its receiver and its number (REFDATA). The number repeats after a thousand,
so the time is part of the key. ARCID is data and never a key. Every time in a message is hours and
minutes without a day, so the caller states when the message was received or sent,
`OldiAdapter(as_of=AsOf(instant, basis))`, or it is refused (`no-message-time`, decision D93). A
TIMESTAMP, which OLDI does not list and ADEXP defines, is used when a message states one.

REFUSALS
--------
`adexp_codec.AdexpRefused(code, text)`, a `ValueError`.
"""

from __future__ import annotations

import datetime as _dt
from typing import Any, Literal, NamedTuple

from synapse_cdm import ids, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import adexp_codec as codec
from synapse_cdm.adapters.adexp_codec import AdexpRefused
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
from synapse_cdm.models import CDMBase, Event, Residual, SourceId, Timestamp

SYSTEM = "OLDI"
FORMAT_NAME = "OLDI (On-Line Data Interchange)"
FORMAT_VERSION = "EUROCONTROL-SPEC-106 Edition 6.0"
CONTRACT = "oldi-message/1"

#: Rules OLDI-V6-RUL-590-M, 1210-M and 1220-M call these primary fields; ADEXP has them as subfields.
EXTRA_PRIMARY = frozenset(("CRFL1", "CRFL2", "GID", "UNITID"))

Role = Literal[
    "notification", "co-ordination", "transfer", "cancellation", "request", "proposal", "answer"
]


class Composition(NamedTuple):
    """One message type: its name, the section that states its contents, what it does, whether it
    must name the flight and the message it is about, and its other mandatory items. `A|B` is one
    item that either field states."""

    name: str
    section: str
    role: Role
    names_flight: bool
    refers: bool
    items: tuple[str, ...] = ()


_ENDS = ("ADEP", "ADES")
#: Section 16.1.1: the route is mandatory except when trajectory points are used.
_ROUTE = "ROUTE|RTEPTS"
_ACTIVATION = (*_ENDS, "COORDATA", "ARCTYP", "FLTTYP", "EQCST", _ROUTE)
_TACTICAL = (*_ENDS, "AHEAD|ASPEED|RATE")

#: The 41 messages of the edition. An SSR code is no mandatory item where the edition lets it be
#: omitted (ABI, ACT, PAC, RAP).
MESSAGES = {
    "ABI": Composition("Advance Boundary Information", "6.1.2", "notification", True, False, _ACTIVATION),
    "ACT": Composition("Activate", "6.2.2", "co-ordination", True, False, _ACTIVATION),
    "REV": Composition("Revision", "6.3.2", "co-ordination", True, True, _ENDS),
    "MAC": Composition("Abrogation of Co-ordination", "6.4.2", "cancellation", True, True, _ENDS),
    "PAC": Composition("Preliminary Activation", "6.5.2", "co-ordination", True, False,
                       (*_ENDS, "ETOT|COORDATA", "ARCTYP", _ROUTE)),
    "LAM": Composition("Logical Acknowledgement", "6.6.2", "answer", False, True),
    "BFD": Composition("Basic Flight Data", "7.2.2", "notification", True, False, ("SSRCODE",)),
    "CFD": Composition("Change to Flight Data", "7.3.2", "notification", True, True),
    "TFD": Composition("Terminate Flight Data", "7.4.2", "notification", True, True),
    "COF": Composition("Change of Frequency", "8.2.2", "transfer", True, False),
    "MAS": Composition("Manual Assumption of Communications", "8.3.2", "transfer", True, False),
    "TIM": Composition("Transfer Initiation", "8.4.1", "transfer", True, False),
    "ROF": Composition("Request on Frequency", "8.5.2", "request", True, False),
    "FDM": Composition("Frequency Data", "8.6.2", "transfer", True, False, ("FREQ",)),
    "LOF": Composition("Log-On Forwarding", "9.1.2", "notification", True, False,
                       ("ARCADDR", *_ENDS, "AF", "ATNLOGON|ATNLOGONB2")),
    "NAN": Composition("Next Authority Notified", "9.2.2", "notification", True, False, _ENDS),
    "COD": Composition("SSR Code Assignment", "10.1.2", "notification", True, False,
                       ("SSRCODE", *_ENDS)),
    "PNT": Composition("Point", "10.2.2", "notification", True, False, (*_ENDS, "SECTOR")),
    "SDM": Composition("Supplementary Data", "10.3.2", "notification", True, False),
    "RST": Composition("Request STAR", "10.4.2", "request", True, False, _ENDS),
    "PST": Composition("Provide STAR", "10.5.2", "notification", True, False,
                       (*_ENDS, "STAR", "RWYARR")),
    "SFP": Composition("Sectorisation and Frequency Plan", "10.6.2", "notification", False, False,
                       ("SECLIST",)),
    "AMA": Composition("Arrival Management", "10.7.2", "notification", True, False, _ENDS),
    "CRQ": Composition("Clearance Request", "11.2.2", "request", True, False,
                       (*_ENDS, "ETOT", "SSRCODE", "SID|COP", "RWYDEP", "PROPFL")),
    "CRP": Composition("Clearance Response", "11.3.2", "answer", True, True,
                       (*_ENDS, "SSRCODE", "SID|COP", "CFL")),
    "RAP": Composition("Referred Activate Proposal", "12.2.2", "proposal", True, False, _ACTIVATION),
    "RRV": Composition("Referred Revision Proposal", "12.3.2", "proposal", True, True, _ENDS),
    "CDN": Composition("Co-ordination", "12.4.2", "proposal", True, False,
                       (*_ENDS, "PROPFL|DCT|ROUTE")),
    "SBY": Composition("Stand-by", "12.5.2", "answer", False, True),
    "ACP": Composition("Acceptance", "12.6.2", "answer", False, True),
    "RJC": Composition("Reject Co-ordination", "12.7.2", "answer", False, True),
    "CCD": Composition("Cancel Co-ordination Dialogue", "12.8.2", "cancellation", False, True),
    "RRQ": Composition("Release Request", "12.9.2", "request", True, False, ("RELEASE",)),
    "RLS": Composition("Release", "12.10.2", "transfer", True, False, ("RELEASE",)),
    "RTI": Composition("Request Tactical Instructions", "12.11.2", "request", True, False, _TACTICAL),
    "TIP": Composition("Tactical Instructions Proposal", "12.12.2", "proposal", True, False, _TACTICAL),
    "OCM": Composition("Oceanic Clearance", "13.1.2", "notification", True, False,
                       (*_ENDS, "ARCTYP", "ASPEED", "COORDATA", _ROUTE)),
    "SCO": Composition("Skip Communication", "14.1.2", "transfer", True, False,
                       (*_ENDS, "FREQ", "SECTOR")),
    "SKN": Composition("Skip Notification", "14.2.2", "notification", True, False,
                       (*_ENDS, "FREQ", "SKFREQ", "SECTOR", "SKSEC", "UNITID")),
    "BYP": Composition("Bypass Proposal", "14.3.2", "proposal", True, False, _ENDS),
    "SKC": Composition("Skip Cancellation", "14.4.2", "cancellation", True, True, _ENDS),
}  # fmt: skip

#: The co-ordination titles ADEXP lists and Edition 6.0 of OLDI does not define.
NOT_IN_THE_EDITION = ("HOP", "INF", "LRM", "RCL", "XAP", "XCM", "XIN", "XRQ")

MAX_OBJECTS = 1

T_IDENTITY = "identity: REFDATA, the sender, the receiver and the message number; the call sign is data"
T_OBSERVED = "observed_at is TIMESTAMP, the time at which the event occurred"

_CAP = (
    "This is an IMPLEMENTATION CAP chosen on 2026-12-25 and is NOT the format's normative maximum."
)
_TESTS = "tests/test_cdm_oldi_adapter.py::"

#: The as-of context of the packaged fixtures (`Adapter.fixture_instance`).
FIXTURE_AS_OF = AsOf("2026-12-28T06:00:00.000Z", "the hour the synthetic fixtures are set at")


class LogonApplication(codec.Contract):
    """One data link application: its type and version, as the codes of the standard, and its ATN
    address."""

    application: Literal["ADS", "CPDLC", "ATI"]
    qualifier: str
    version: str
    address: str | None = None


class Logon(codec.Contract):
    field: Literal["ATNLOGON", "ATNLOGONB2"]
    transport_address: str | None = None
    applications: list[LogonApplication]


class ElementarySector(codec.Contract):
    identifier: str
    level_block: list[str]
    frequency: str


class SectorDefinition(codec.Contract):
    sector: str
    elementary_sectors: list[ElementarySector]


class MessageBlock(codec.FlightItems):
    """`oldi-message/1`, at `payload["oldi"]` of every Event of this adapter."""

    contract: Literal["oldi-message/1"]
    title: str
    message_name: str
    role: Role
    message_reference: codec.Reference
    referenced_messages: list[codec.Reference] | None = None
    message_time: Timestamp | None = None
    message_time_basis: Literal["TIMESTAMP", "caller"]
    #: The items the edition makes mandatory for this message that it does not state.
    missing_items: list[str] | None = None
    logons: list[Logon] | None = None
    sectorisation: list[SectorDefinition] | None = None


def _titled(message: dict) -> str:
    title = codec.valued("TITLE", codec.Reader(message).one("TITLE") or "", r"[A-Z]{1,10}")
    if title in MESSAGES:
        return title
    if title in NOT_IN_THE_EDITION:
        raise AdexpRefused("out-of-scope", f"{title} is not defined in Edition 6.0 of OLDI")
    raise AdexpRefused("unknown-title", "TITLE is no OLDI message; the adexp adapter reads others")


_HEX = r"(?:[0-9A-F]{36}|[0-9A-F]{38})"
_APPLICATIONS = (
    ("ADS", "ADSQVLTSP", "ADSADDRESS"), ("CPDLC", "CPCQVLTSP", "CPDLCADDRESS"), ("ATI", "ATIQV", ""),
)  # fmt: skip


def _logons(reader: codec.Reader) -> list[Logon]:
    logons = []
    for field in ("ATNLOGON", "ATNLOGONB2"):
        node = reader.one(field)
        if node is None:
            continue
        applications = []
        for name, keyword, address in _APPLICATIONS:
            stated = node.get(keyword)
            if stated is None:
                continue
            owner = f"{field}.{keyword}"
            applications.append(
                LogonApplication(
                    application=name,
                    qualifier=codec.part(owner, stated, "AGAPPQUALIFIER", "0|2|3|22", required=True),
                    version=codec.part(owner, stated, "AGAPPVERSION", "00|01|02", required=True),
                    address=codec.part(owner, stated, address, _HEX) if address else None,
                )
            )
        logons.append(
            Logon(
                field=field,
                transport_address=codec.part(field, node, "CMLTSP", _HEX),
                applications=applications,
            )
        )
    return logons


def _sectorisation(reader: codec.Reader) -> list[SectorDefinition]:
    return [
        SectorDefinition(
            sector=codec.part("ASEC", node, "SECTOR", r"[A-Z0-9]{1,8}", required=True),
            elementary_sectors=[
                ElementarySector(
                    identifier=codec.part("ESEC", inner, "SECID", r"[A-Z0-9]{1,8}", required=True),
                    level_block=codec.level_block("ESEC", inner.get("FLBLOCK") or {}),
                    frequency=codec.part("ESEC", inner, "FREQ", r"[0-9]{6}", required=True),
                )
                for element in node.get("ESLIST", [])
                for inner in element.values()
            ],
        )
        for item in reader.one_list("SECLIST")
        for node in item.values()
    ]


def _reference(owner: str, node: dict) -> codec.Reference:
    """Rule OLDI-V6-RUL-80-M: a unit's identifier has eight characters at most."""
    found = codec.reference(owner, node)
    if max(len(found.sender), len(found.receiver)) > 8:
        raise AdexpRefused("bad-value", f"{owner} names a unit in more than eight characters")
    return found


class OldiAdapter(Adapter):
    """One OLDI message in; one Event out."""

    name = "oldi"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `PUBLIC_GOVERNMENT`: a public body offers the standard free of charge
    #: (`fixtures/oldi/spec/oldi_terms.json`). It is not redistributed.
    metadata = AdapterMetadata(
        id="oldi",
        name="OLDI co-ordination message translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter oldi` reports translate, schema, provenance, lossless "
            "(basis: ledger, MAPPINGS declared, no LOST leaf) and golden PASS on every fixture. "
            "Every fixture is synthetic, and the standard has no machine-readable form to validate "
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
                "TITLE " + ", ".join(MESSAGES) + ": one STATUS_CHANGE Event, whose block says "
                "whether the message notifies, co-ordinates, transfers, cancels, requests, proposes "
                "or answers",
            ],
            limits=Limits(
                max_input_bytes=codec.MAX_INPUT_BYTES,
                max_depth=codec.MAX_DEPTH,
                max_objects=MAX_OBJECTS,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_decompressed_bytes": "this adapter inflates nothing",
                    "max_parse_seconds": "no wall-clock bound is enforced by this adapter; the "
                    "conformance suite's parser worker kills a decode that overruns its deadline, "
                    "and the byte and field bounds make every walk linear in a bounded input",
                },
                declared_because={
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "The edition states no maximum message size. Its longest example, a "
                            "sector list, is under 2 KB, so 1 MiB (`adexp_codec.MAX_INPUT_BYTES`) "
                            "is over five hundred times that. A second cap the manifest has no "
                            "field for stands beside it: 50 000 fields (`adexp_codec.MAX_FIELDS`). "
                            + _CAP
                        ),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time, and "
                            "`adexp_codec.decoded` reads the same bound off the text"
                        ),
                        test="tests/test_cdm_input_bounds.py::"
                        "test_every_adapter_refuses_one_octet_over_its_declared_bound",
                    ),
                    "max_depth": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "The field tables are the ADEXP reader's: the deepest twin they can "
                            "give nests 10 containers, and 16 (`adexp_codec.MAX_DEPTH`) leaves room "
                            "above it. " + _CAP
                        ),
                        enforced_at=(
                            "a parsed twin (a dict) is held to it by the base class's "
                            "`enforce_depth_bound` before `to_cdm` runs; the parser of the text "
                            "recurses only as deep as those tables"
                        ),
                        test=_TESTS + "test_a_twin_past_the_depth_bound_is_refused",
                    ),
                    "max_objects": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source="One message is one Event. " + _CAP,
                        enforced_at="`OldiAdapter.to_cdm` builds one Event and nothing else",
                        test=_TESTS + "test_every_message_is_one_status_event",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "a field neither standard defines is parked verbatim, as section 4.3 of ADEXP "
                "bounds it, in the Event's structured residual "
                "(`residual.data.message.unrecognised`), and the block names it; any key a parsed "
                "twin holds that is no keyword is kept there too"
            ),
        ),
        limitations=[
            Limitation(
                id="edition-6-only",
                summary="the 41 messages of Edition 6.0 are read, in ADEXP; the ICAO format of "
                "earlier editions and the messages those editions had are refused",
            ),
            Limitation(
                id="as-of-context-required",
                summary="a message states hours and minutes without a day, so it needs "
                "`OldiAdapter(as_of=AsOf(instant, basis))` unless it carries a TIMESTAMP, and no "
                "date is supplied for its times",
            ),
            Limitation(
                id="no-flight-identifier",
                summary="a message has no identifier for the flight, so the Events about one flight "
                "share only the call sign and the message numbers they state",
            ),
            Limitation(
                id="message-number-repeats",
                summary="a message number repeats after a thousand, so `referenced_messages` is "
                "carried as stated and not resolved to an Event",
            ),
            Limitation(
                id="messages-not-merged",
                summary="each message is translated alone: no co-ordination state is held, and "
                "nothing says whether a proposal was accepted but the answer itself",
            ),
            Limitation(
                id="mandatory-items-reported",
                summary="a message without its number, its aircraft identification or a mandatory "
                "reference is refused; any other absent mandatory item is named in `missing_items`",
            ),
            Limitation(
                id="bilateral-items-not-checked",
                summary="whether an item is allowed in a message is not checked, because the units "
                "may agree further items between them",
            ),
            Limitation(
                id="field-15-not-parsed",
                summary="ROUTE is carried as text: its syntax is defined in ICAO Doc 4444, which is "
                "not pinned here",
            ),
            Limitation(
                id="no-plan-object",
                summary="no PlanObject is made, not even for trajectory points with coordinates: "
                "without a flight identifier a later message could not replace the route",
            ),
            Limitation(
                id="no-aircraft-entity",
                summary="no Entity is made and no Event has a geometry: an estimate at a point is "
                "not an observation of the flight there",
            ),
            Limitation(
                id="fields-in-the-residual",
                summary="an ADEXP field the block does not type is carried in the residual only and "
                "is not checked against its syntax; `not_typed` names it",
            ),
            Limitation(
                id="published-examples-refused",
                summary="26 of the edition's 91 examples are refused, because they break the "
                "grammar the edition itself requires",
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

    #: The ledger. The whole message is the Event's residual, so every leaf binds there; the fields
    #: whose loss would change what the message says bind to the typed block too.
    MAPPINGS = {
        **{
            f"{codec.MESSAGE}.{keyword}": (
                Mapping(to=f"event:residual.data.{codec.MESSAGE}.{keyword}", kind="residual"),
                Mapping(to=f"event:payload.oldi.{field}"),
            )
            for keyword, field in (
                ("TITLE", "title"),
                ("ARCID", "aircraft_identification"),
            )
        },
        codec.MESSAGE: Mapping(to=f"event:residual.data.{codec.MESSAGE}", kind="residual"),
    }

    def __init__(
        self,
        clock: times.Clock | None = None,
        *,
        synthetic: bool = True,
        as_of: AsOf | None = None,
    ) -> None:
        """`as_of` is the instant the message was sent or received at, and where the caller has it
        from. A message that carries a TIMESTAMP keeps its own."""
        super().__init__(clock, synthetic=synthetic)
        if as_of is not None and not isinstance(as_of, AsOf):
            raise TypeError("as_of must be an AsOf(instant, basis)")
        self._as_of = as_of

    @classmethod
    def fixture_instance(cls, clock=None, *, synthetic=True):
        """The packaged fixtures' context: `FIXTURE_AS_OF`."""
        return cls(clock=clock, synthetic=synthetic, as_of=FIXTURE_AS_OF)

    def detect(self, raw: bytes | dict) -> bool | None:
        """The title only."""
        try:
            twin = raw if isinstance(raw, dict) else twin_of(self._octets(raw))
            _titled(twin[codec.MESSAGE])
        except (KeyError, TypeError, ValueError, AttributeError):
            return False
        return True

    @staticmethod
    def _octets(raw: Any) -> bytes | str:
        if isinstance(raw, (bytes, bytearray, memoryview)):
            return bytes(raw)
        if isinstance(raw, str):
            return raw
        raise AdexpRefused(
            "unsupported-input", "a message is handed over as its text or as its parsed twin"
        )

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One message -> [its Event]."""
        if isinstance(raw, dict):
            message, beside = codec.checked_twin(raw, EXTRA_PRIMARY)
            held = raw[codec.MESSAGE]
        else:
            message, beside = twin_of(self._octets(raw))[codec.MESSAGE], {}
            held = message
        title = _titled(message)
        block, observed = self._block(title, message)
        own = block.message_reference
        number = f"{own.sender}>{own.receiver}#{own.sequence_number}"
        external = f"{number}@{times.render(observed)}"
        when = T_OBSERVED
        if block.message_time_basis == "caller":
            assert self._as_of is not None
            when = (
                "observed_at: the message states no time with a day; the caller's as-of context: "
                f"{self._as_of.basis}"
            )
        event = Event(
            source=self.source_ref().model_copy(
                update={
                    "original_id": number,
                    "observed_at": observed,
                    "transformations": [T_IDENTITY, when]
                    + ([codec.T_CENTURY] if _states_a_year(block) else []),
                }
            ),
            source_ids=[SourceId(system=SYSTEM, external_id=external)],
            event_id=ids.derive(SYSTEM, external, kind="event"),
            event_type=EventType.STATUS_CHANGE,
            severity=Severity.INFO,
            payload={"oldi": block.model_dump(mode="json", exclude_none=True)},
            observed_at=observed,
            received_at=self.now(),
            residual=Residual(
                namespace=FORMAT_NAME,
                data={codec.MESSAGE: held, **({"beside_message": beside} if beside else {})},
            ),
        )
        return [event]

    def _block(self, title: str, message: dict) -> tuple[MessageBlock, _dt.datetime]:
        composition = MESSAGES[title]
        needed = ["REFDATA"]
        needed += ["ARCID"] if composition.names_flight else []
        needed += ["MSGREF"] if composition.refers else []
        for keyword in needed:
            if keyword not in message:
                raise AdexpRefused(
                    "missing-item",
                    f"{title} states no {keyword}, which section {composition.section} requires",
                )
        reader = codec.Reader(message)
        reader.one("TITLE")
        stamped = reader.one("TIMESTAMP")
        sent = None if stamped is None else codec.instant_of("TIMESTAMP", stamped)
        observed = sent or (self._as_of.instant if self._as_of else None)
        if observed is None:
            raise AdexpRefused(
                "no-message-time",
                "the times of an OLDI message have no day; the caller states the instant with "
                "OldiAdapter(as_of=AsOf(instant, basis))",
            )
        absent = [
            item
            for item in composition.items
            if not any(keyword in message for keyword in item.split("|"))
        ]
        block = MessageBlock(
            contract="oldi-message/1",
            title=title,
            message_name=composition.name,
            role=composition.role,
            message_reference=_reference("REFDATA", reader.one("REFDATA")),
            referenced_messages=[_reference("MSGREF", n) for n in reader.many("MSGREF")] or None,
            message_time=sent,
            message_time_basis="TIMESTAMP" if sent else "caller",
            missing_items=[item.replace("|", " or ") for item in absent] or None,
            logons=_logons(reader) or None,
            sectorisation=_sectorisation(reader) or None,
            **codec.items_of(message, reader),
        )
        if block.route_points:
            block.no_plan_object = "no-flight-identifier"
        return block, observed


def twin_of(octets: bytes | str) -> dict:
    """The parsed twin of one OLDI message: `adexp_codec.twin_of` with OLDI's own primary fields."""
    return codec.twin_of(octets, EXTRA_PRIMARY)


def _states_a_year(block: MessageBlock) -> bool:
    """Whether a two-digit year was read: a TIMESTAMP, a date of the flight or an estimate's day."""
    crossings = (block.estimate, block.air_filed_estimate, block.position)
    return bool(
        block.message_time
        or any(time.date for time in block.times or [])
        or any(point.estimated_time for point in block.route_points or [])
        or any(crossing and crossing.at for crossing in crossings)
    )
