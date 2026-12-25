"""`adexp`, #48 in the ordinal table: ADEXP messages about one flight's plan -> CDM, ingest only.

WHAT A PAYLOAD IS
-----------------
One message in the text format of EUROCONTROL-SPEC-107, Edition 4.0 (ATS Data Exchange
Presentation), as its octets or as the parsed twin `adexp_codec.twin_of` builds. The grammar, the
twin and the typed items are that module's; this one says which messages are read and what they
become.

WHICH MESSAGES
--------------
A message states what it is in TITLE. `PLAN_TITLES` and `STATUS_TITLES` are read: a flight plan and
its changes, the state of a flight or of its slot, and its progress. Every other title of the
standard is refused by name (`out-of-scope`): a proposal, a request and their answers change no
flight plan, so none of them may read as one; a repetitive plan is a schedule and no flight; and
airspace, code-assignment and error messages state no flight. The coordination titles are the
`oldi` adapter's. The standard says what each field holds and leaves the composition of a message
to other documents (section 6.1.3), so no composition is checked.

WHAT ONE MESSAGE BECOMES
------------------------
- One `Event`: `PLAN_INJECT` for `PLAN_TITLES`, `STATUS_CHANGE` for `STATUS_TITLES`. Its
  `payload["adexp"]` is `adexp-message/1` (`MessageBlock`) and its residual is the whole message.
- One `PlanObject` of type ROUTE when the message states IFPLID and every element of its RTEPTS list
  is a point the message itself gives coordinates (decision D91 of
  `docs/adapter-expansion-implementation.md`), with `adexp-route/1` in `route.metadata["adexp"]`.
  Otherwise `no_plan_object` says why. No name is looked up, no route text is expanded and no
  bearing and distance is computed.

No `Entity` is made and the Event has no geometry: a plan is not an observed aircraft.

IDENTITY AND TIME
-----------------
The flight is its IFPLID (decision D92), and a message without one is keyed on its own REFDATA.
ARCID is data and never a key. `observed_at` is TIMESTAMP, or the transmission time of
SEQUENCEDATA; most flight plan messages state neither, and then the caller states the instant,
`AdexpAdapter(as_of=AsOf(instant, basis))`, or the message is refused (`no-message-time`,
decision D93).

REFUSALS
--------
`adexp_codec.AdexpRefused(code, text)`, a `ValueError`.
"""

from __future__ import annotations

import datetime as _dt
from typing import Any, Literal

from synapse_cdm import ids, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import adexp_codec as codec
from synapse_cdm.adapters.adexp_codec import AdexpRefused
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.enums import EventType, ObjectType, Severity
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
    Residual,
    SourceId,
    TemporalValidity,
    Timestamp,
)

SYSTEM = "ADEXP"
IFPLID_SYSTEM = "IFPS IFPLID"
FORMAT_NAME = "ADEXP (ATS Data Exchange Presentation)"
FORMAT_VERSION = "EUROCONTROL-SPEC-107 Edition 4.0"
CONTRACT = "adexp-message/1"
ROUTE_CONTRACT = "adexp-route/1"

#: The individual flight plan, its modification, and the two an ATC unit sends.
PLAN_TITLES = ("IFPL", "ICHG", "IAPL", "IACH")
STATUS_TITLES = (
    # delay, cancellation, departure, arrival, and the three answers to a flight plan message
    "IDLA", "ICNL", "IDEP", "IARR", "ACK", "MAN", "REJ",
    # the slot: allocated, revised, cancelled, missed; the flight: suspended, de-suspended,
    # confirmed, ready
    "SAM", "SRM", "SLC", "SMM", "FLS", "DES", "FCM", "REA",
    # progress: activation, update, flight data, position report, departure planning
    "FSA", "FUM", "EFD", "APR", "DPI",
)  # fmt: skip

#: Every other title of Annex B, by the reason it is not read.
OUT_OF_SCOPE = {
    "a request, a proposal or an answer to one, which changes no flight plan": (
        "IRQP", "IAFP", "SIP", "SPA", "SRJ", "SWM", "RFI", "RRP", "RRN", "RJT",
    ),
    "a repetitive flight plan, which is a schedule and no flight": ("IRPL", "RCHG", "RCNL"),
    "an airspace management message": ("AUP", "CRAM", "UUP"),
    "an SSR code assignment message": ("CAM", "CCM", "COR", "CRE", "WAR"),
    "an error message": ("ERR",),
    "an ATC co-ordination message, which is for the oldi adapter where OLDI defines it": (
        "ABI", "ACP", "ACT", "AMA", "BFD", "CDN", "CFD", "COD", "COF", "CRP", "CRQ", "HOP", "INF",
        "LAM", "LOF", "LRM", "MAC", "MAS", "NAN", "OCM", "PAC", "PNT", "RAP", "RCL", "REV", "RJC",
        "RLS", "ROF", "RRQ", "RRV", "RTI", "SBY", "SCO", "SDM", "SKC", "TIM", "TIP", "XAP", "XCM",
        "XIN", "XRQ",
    ),
}  # fmt: skip

MAX_OBJECTS = 2

T_IDENTITY = {
    "IFPLID": "identity: IFPLID, the unique flight plan identifier; the call sign is data",
    "REFDATA": "identity: the message states no IFPLID and is keyed on its own REFDATA",
}
T_OBSERVED = {
    "TIMESTAMP": "observed_at is TIMESTAMP, the time at which the event occurred",
    "SEQUENCEDATA": "observed_at is the transmission time of SEQUENCEDATA",
}
T_ROUTE = "route: the points of RTEPTS, each at the coordinates its GEO field states"

_CAP = (
    "This is an IMPLEMENTATION CAP chosen on 2026-12-25 and is NOT the format's normative maximum."
)
_TESTS = "tests/test_cdm_adexp_adapter.py::"

#: The as-of context of the packaged fixtures that state no time (`Adapter.fixture_instance`).
FIXTURE_AS_OF = AsOf("2026-12-28T06:00:00.000Z", "the hour the synthetic fixtures are set at")


class Originator(codec.Contract):
    network: str | None = None
    address: str | None = None


class MessageBlock(codec.FlightItems):
    """`adexp-message/1`, at `payload["adexp"]` of every Event of this adapter."""

    contract: Literal["adexp-message/1"]
    title: str
    flight_key: Literal["IFPLID", "REFDATA"]
    ifplid: str | None = None
    message_reference: codec.Reference | None = None
    referenced_messages: list[codec.Reference] | None = None
    message_time: Timestamp | None = None
    message_time_basis: Literal["TIMESTAMP", "SEQUENCEDATA", "caller"]
    #: Day of the month, hour and minute: the standard gives a filing time no month.
    filing_time: str | None = None
    received_by_ifps: Timestamp | None = None
    data_source: str | None = None
    originator: Originator | None = None


class PlanBlock(codec.Contract):
    """`adexp-route/1`, at `route.metadata["adexp"]` of every PlanObject of this adapter."""

    contract: Literal["adexp-route/1"]
    title: str
    ifplid: str
    aircraft_identification: str | None = None
    flight_rules: str | None = None
    departure: codec.Place | None = None
    destination: codec.Place | None = None
    route_text: str | None = None
    route_points: list[codec.RoutePoint]


def _titled(message: dict) -> str:
    title = codec.valued("TITLE", codec.Reader(message).one("TITLE") or "", r"[A-Z]{1,10}")
    if title in PLAN_TITLES or title in STATUS_TITLES:
        return title
    for reason, titles in OUT_OF_SCOPE.items():
        if title in titles:
            raise AdexpRefused("out-of-scope", f"{title} is {reason}")
    raise AdexpRefused("unknown-title", "TITLE is not one the edition defines")


class AdexpAdapter(Adapter):
    """One ADEXP message in; one Event, then one PlanObject for a drawn route, out."""

    name = "adexp"
    version = "1.0.0"
    direction = "ingest"
    system = SYSTEM

    #: `PUBLIC_GOVERNMENT`: a public body offers the standard free of charge
    #: (`fixtures/adexp/spec/adexp_terms.json`). It is not redistributed.
    metadata = AdapterMetadata(
        id="adexp",
        name="ADEXP flight message translator",
        adapter_version="1.0.0",
        format=FormatRef(name=FORMAT_NAME, version=FORMAT_VERSION),
        binding=WireBinding.STANDARD,
        direction=Direction.INGEST,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L3,
            basis="L3 PROVENANCE VERIFIED, from evidence that runs today: `python -m "
            "synapse_cdm.harness --adapter adexp` reports translate, schema, provenance, lossless "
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
                "TITLE " + ", ".join(PLAN_TITLES) + ": one PLAN_INJECT Event, and one ROUTE "
                "PlanObject when the message states IFPLID and the coordinates of every route point",
                "TITLE " + ", ".join(STATUS_TITLES) + ": one STATUS_CHANGE Event, and the same "
                "PlanObject for a route it states",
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
                            "The edition states no maximum message size. Its own flight plan with "
                            "21 route points is about 2 KB, so 1 MiB "
                            "(`adexp_codec.MAX_INPUT_BYTES`) is some five hundred times that. A "
                            "second cap the manifest has no field for stands beside it: 50 000 "
                            "fields (`adexp_codec.MAX_FIELDS`). " + _CAP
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
                            "The tables of Annex A admit no field inside itself, and the deepest "
                            "twin they can give nests 10 containers; 16 (`adexp_codec.MAX_DEPTH`) "
                            "leaves room above it. " + _CAP
                        ),
                        enforced_at=(
                            "a parsed twin (a dict) is held to it by the base class's "
                            "`enforce_depth_bound` before `to_cdm` runs; the parser of the text "
                            "recurses only as deep as those tables"
                        ),
                        test=_TESTS + "test_the_tables_nest_less_deep_than_the_declared_bound",
                    ),
                    "max_objects": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source="One Event, and at most one PlanObject: a message states one route "
                        "point list. " + _CAP,
                        enforced_at="`AdexpAdapter.to_cdm` builds one of each; a second RTEPTS list "
                        "is refused (`repeated-field`)",
                        test=_TESTS + "test_a_message_makes_at_most_two_objects",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "a field the standard does not define is parked verbatim, as section 4.3 bounds it, "
                "in the Event's structured residual (`residual.data.message.unrecognised`), and the "
                "block names it; any key a parsed twin holds that is no keyword is kept there too"
            ),
        ),
        limitations=[
            Limitation(
                id="edition-4-only",
                summary="the field tables are those of Edition 4.0; a field another edition or a "
                "national use adds is parked and not read",
            ),
            Limitation(
                id="titles-in-scope",
                summary="24 of the 87 message titles are read; requests, proposals and their "
                "answers, repetitive plans, airspace, code-assignment, error and co-ordination "
                "messages are refused by name",
            ),
            Limitation(
                id="composition-not-checked",
                summary="the standard leaves the composition of each message to other documents, so "
                "a message that omits a field is not refused for it",
            ),
            Limitation(
                id="message-time-required",
                summary="a message without TIMESTAMP or SEQUENCEDATA needs "
                "`AdexpAdapter(as_of=AsOf(instant, basis))` and is otherwise refused; no off-block, "
                "filing or receipt time stands in",
            ),
            Limitation(
                id="two-digit-years",
                summary="a year is read as 20YY, because the standard states two digits and no "
                "century",
            ),
            Limitation(
                id="dates-not-supplied",
                summary="a time stated without its date stays hours and minutes: no date is "
                "supplied from another field",
            ),
            Limitation(
                id="identity-without-ifplid",
                summary="a message that states no IFPLID is keyed on its REFDATA, so it does not "
                "correlate with others about the flight and its route is not drawn; one that states "
                "neither is refused, as some of the standard's own examples would be",
            ),
            Limitation(
                id="route-drawn-only-from-stated-coordinates",
                summary="a route becomes a PlanObject only when the message gives coordinates for "
                "every point of RTEPTS; no point, airway or procedure is resolved, no route text "
                "expanded and no bearing and distance computed",
            ),
            Limitation(
                id="antimeridian-not-split",
                summary="a route across the 180 degree meridian is one line through the stated "
                "coordinates and is not split there",
            ),
            Limitation(
                id="field-15-not-parsed",
                summary="ROUTE is carried as text: its syntax is defined in ICAO Doc 4444, which is "
                "not pinned here",
            ),
            Limitation(
                id="no-aircraft-entity",
                summary="no Entity is made and no Event has a geometry, not even for a position "
                "report, which names a point and does not state who observed the flight there",
            ),
            Limitation(
                id="messages-not-merged",
                summary="each message is translated alone: a change states only what it states, and "
                "a cancellation removes no PlanObject",
            ),
            Limitation(
                id="fields-in-the-residual",
                summary="a field the block does not type is carried in the residual only and is not "
                "checked against its syntax; `not_typed` names it",
            ),
            Limitation(
                id="embedded-message-ends-the-reading",
                summary="the standard does not say where OLDMSG, MSGTXT, ADEXPTXT, IFPDLIST or "
                "RFPDLIST ends, so such a field and everything after it are parked as one text",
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
                Mapping(to=f"event:payload.adexp.{field}"),
            )
            for keyword, field in (
                ("TITLE", "title"),
                ("IFPLID", "ifplid"),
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
        """`as_of` is the instant a message that states no time of its own was sent at, and where
        the caller has it from. A message that states its time keeps it."""
        super().__init__(clock, synthetic=synthetic)
        if as_of is not None and not isinstance(as_of, AsOf):
            raise TypeError("as_of must be an AsOf(instant, basis)")
        self._as_of = as_of

    @classmethod
    def fixture_instance(cls, clock=None, *, synthetic=True):
        """The packaged fixtures' context: `FIXTURE_AS_OF`, for those that state no time."""
        return cls(clock=clock, synthetic=synthetic, as_of=FIXTURE_AS_OF)

    def detect(self, raw: bytes | dict) -> bool | None:
        """The title only."""
        try:
            twin = raw if isinstance(raw, dict) else codec.twin_of(self._octets(raw))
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
        """One message -> [its Event, then its route's PlanObject when it is drawn]."""
        if isinstance(raw, dict):
            message, beside = codec.checked_twin(raw)
            held = raw[codec.MESSAGE]
        else:
            message, beside = codec.twin_of(self._octets(raw))[codec.MESSAGE], {}
            held = message
        title = _titled(message)
        block, observed = self._block(title, message)
        key = block.ifplid or ""
        own = block.message_reference
        external = f"{key}#" + (
            f"{own.sender}>{own.receiver}#{own.sequence_number}" if own else title
        )
        external += f"@{times.render(observed)}"
        basis = block.message_time_basis
        if basis == "caller":
            assert self._as_of is not None
            when = f"observed_at: the message states no time; the caller's as-of context: {self._as_of.basis}"
        else:
            when = T_OBSERVED[basis]
        stamp = self.source_ref().model_copy(
            update={
                "original_id": block.ifplid,
                "observed_at": observed,
                "transformations": [T_IDENTITY[block.flight_key], when, codec.T_CENTURY],
            }
        )
        correlated = [SourceId(system=IFPLID_SYSTEM, external_id=key)] if key else []
        plans = []
        if block.route_points and not key:
            block.no_plan_object = "no-flight-identifier"
        elif block.route_points:
            block.no_plan_object, block.no_plan_object_at = codec.why_no_plan_object(block)
            if block.no_plan_object is None:
                plans = [self._plan(block, message["RTEPTS"], key, stamp, observed, correlated)]
                block.plan_object_id = str(plans[0].object_id)
        event = Event(
            source=stamp,
            source_ids=[SourceId(system=SYSTEM, external_id=external), *correlated],
            event_id=ids.derive(SYSTEM, external, kind="event"),
            event_type=EventType.PLAN_INJECT if title in PLAN_TITLES else EventType.STATUS_CHANGE,
            severity=Severity.INFO,
            payload={"adexp": block.model_dump(mode="json", exclude_none=True)},
            observed_at=observed,
            received_at=self.now(),
            residual=Residual(
                namespace=FORMAT_NAME,
                data={codec.MESSAGE: held, **({"beside_message": beside} if beside else {})},
            ),
        )
        return [event, *plans]

    def _block(self, title: str, message: dict) -> tuple[MessageBlock, _dt.datetime]:
        reader = codec.Reader(message)
        reader.one("TITLE")
        ifplid = reader.text("IFPLID", r"[A-Z]{2}[0-9]{8}")
        own = reader.one("REFDATA")
        if ifplid is None and own is None:
            raise AdexpRefused(
                "no-identity",
                "the message states neither IFPLID nor REFDATA; a call sign is never used as one",
            )
        stamped, sequence = reader.one("TIMESTAMP"), reader.one("SEQUENCEDATA")
        sent, basis = None, "caller"
        if stamped is not None:
            sent, basis = codec.instant_of("TIMESTAMP", stamped), "TIMESTAMP"
        elif sequence is not None:
            text = codec.part("SEQUENCEDATA", sequence, "TXTIME", codec.FREE, required=True)
            sent, basis = codec.instant_of("SEQUENCEDATA.TXTIME", text or ""), "SEQUENCEDATA"
        observed = sent or (self._as_of.instant if self._as_of else None)
        if observed is None:
            raise AdexpRefused(
                "no-message-time",
                "the message states neither TIMESTAMP nor SEQUENCEDATA; the caller states the "
                "instant with AdexpAdapter(as_of=AsOf(instant, basis)), and no other time stands in",
            )
        received, origin = reader.one("ORIGINDT"), reader.one("ORIGIN")
        block = MessageBlock(
            contract="adexp-message/1",
            title=title,
            flight_key="IFPLID" if ifplid else "REFDATA",
            ifplid=ifplid,
            message_reference=None if own is None else codec.reference("REFDATA", own),
            referenced_messages=[codec.reference("MSGREF", n) for n in reader.many("MSGREF")] or None,
            message_time=sent,
            message_time_basis=basis,
            filing_time=reader.text("FILTIM", r"[0-3][0-9]" + codec.HHMM),
            received_by_ifps=None
            if received is None
            else codec.instant_of("ORIGINDT", received, seconds=False),
            data_source=reader.text(
                "SRC", rf"(?:RPL|FPL|AFIL|MFS|FNM|RQP|AFP|DIV)(?: ?{codec.AERODROME})?"
            ),
            originator=None
            if origin is None
            else Originator(
                network=codec.part("ORIGIN", origin, "NETWORKTYPE", r"[A-Z0-9]{2,10}"),
                address=codec.part("ORIGIN", origin, "FAC", r"(?s:.{1,30})"),
            ),
            **codec.items_of(message, reader),
        )
        return block, observed

    @staticmethod
    def _plan(
        block: MessageBlock, route_points: list, key: str, stamp, observed, correlated
    ) -> PlanObject:
        external = f"{key}#route"
        plan_block = PlanBlock(
            contract="adexp-route/1",
            title=block.title,
            ifplid=key,
            aircraft_identification=block.aircraft_identification,
            flight_rules=block.flight_rules,
            departure=block.departure,
            destination=block.destination,
            route_text=block.route_text,
            route_points=block.route_points or [],
        )
        drawn = codec.drawn_route(
            block, {"adexp": plan_block.model_dump(mode="json", exclude_none=True)}
        )
        return PlanObject(
            source=stamp.model_copy(
                update={"transformations": [*stamp.transformations, T_ROUTE]}
            ),
            source_ids=[SourceId(system=SYSTEM, external_id=external), *correlated],
            object_id=ids.derive(SYSTEM, external, kind="plan_object"),
            object_type=ObjectType.ROUTE,
            label=f"{block.aircraft_identification or 'flight'} {block.title}",
            geometry={
                "type": "LineString",
                "coordinates": [[w.position.lon, w.position.lat] for w in drawn.waypoints],
            },
            validity=TemporalValidity(observed_at=observed),
            route=drawn,
            residual=Residual(namespace=FORMAT_NAME, data={"RTEPTS": route_points}),
        )
