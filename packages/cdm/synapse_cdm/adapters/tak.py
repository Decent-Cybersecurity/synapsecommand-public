"""Cursor-on-Target (TAK) — CoT event XML in, CDM out; CDM out to a CoT drawing.

Adapter #2, and the first bidirectional one.

Contact reports become an Entity and a TRACK_UPDATE. Drawings and native routes
become a PlanObject and a PLAN_INJECT carrying their original CoT details. The
companion event allows a forwarded plan to retain waypoint attributes and extensions.
Any other type keeps the generic path of 1.0.0: an Entity of unknown affiliation and
type and a TRACK_UPDATE, with every field parked. synapse-tak-bridge models chat,
transfers and deletion itself and does not hand them to this adapter.

from_cdm preserves incomplete offline records for archival round trips. Use
to_wire for transmission. It requires a position, an explicit expiry or a
caller-supplied lifetime, and supplies the current schema's access attribute.

THE XML, AND WHY BOTH FIXTURE FORMS EXIST
-----------------------------------------
`to_cdm()` accepts CoT XML bytes OR the dict that XML parses to. That is not two translators:
`_parse_cot()` produces the dict and everything after it is shared, so the dict form exercises
the same translation minus the parse.

Both forms ship as fixtures because of a real hole in what the harness can check. Given a
non-JSON fixture the harness has no leaf structure to harvest, so `lossless` reports SKIP —
and the never-drop rule is the most important rule in the CDM. An XML-only adapter would show
a green run with its central check never executed. So each ingest fixture ships twice, `.xml`
and `.parsed.json`, the second holding exactly what the first parses to (string-valued
attributes included, because that is what XML attributes are). The two golden files are
byte-identical, and a test asserts it — which is also how the parser and the translator are
kept from disagreeing.

CoT ATTRIBUTES ARE STRINGS, AND ONE OF THEM IS A SENTINEL
---------------------------------------------------------
CoT spells "unknown" for `hae`, `ce` and `le` as **9999999**, exactly as AIS spells unknown
speed as 102.3. Forwarding it would put a contact 9999 km up with 9999 km of error. So it is
TRANSLATED to null and the translation is declared in TRANSFORMS — which is what that
mechanism is for, and which makes the exemption a printed line in every harness report.

Note the direction that is NOT a sentinel: `lat="0" lon="0"`. Some implementations use it to
mean "no position", and this adapter does not, because 0/0 is a real point in the Gulf of
Guinea and discarding it would be the mirror-image of the null-to-zero defect. A CoT event
with no `point` element at all yields `position: None`; a CoT event at 0/0 yields a position
at 0/0.

XML PARSING IS A GUARDED PARSE
------------------------------
This is the first adapter that will be handed bytes off a network. `xml.etree.ElementTree`
does not resolve external entities, but expat does expand INTERNAL ones, which is the
"billion laughs" amplification. A CoT event has no legitimate use for a DTD, so a document
carrying one is refused before the parser sees it. Refusing is right rather than
conservative: the alternative is an adapter that can be made to consume all available memory
by a well-formed-looking message.

The parse is bounded in DEPTH as well as in size (2026-09-16). expat builds a tree of any
depth without recursing; every walk after it recurses once per level; so a document deeper
than `COT_MAX_DEPTH` is refused the moment the tree exists and before anything descends it,
and the JSON and dict forms are held to the same number by the base class before this module's
decoder runs (`adapter.enforce_depth_bound`, 2026-09-17). That constant is the declared
`max_depth` and carries the reasoning.
"""
from __future__ import annotations

import json
import math
import time
from datetime import timedelta
from decimal import Decimal
import xml.etree.ElementTree as ET
from typing import Any

from synapse_cdm import ids, lossless, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.enums import (
    Affiliation,
    EntityType,
    EventType,
    ObjectType,
    PositionSource,
    Severity,
)
from synapse_cdm.models import CDMBase, Entity, Event, Kinematics, PlanObject, Position
from synapse_cdm.symbology import affiliation_from_cot, sidc_from_affiliation
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                   FormatRef, LicenseClass, LimitBasis, LimitKind, Limits,
                                   Maturity, MaturityLevel, Residual, UnknownFields,
                                   WireBinding)

SYSTEM = "TAK"

# CoT's "value not available" sentinel for the numeric point and track attributes. Compared
# for EQUALITY, not with a threshold: a threshold would be this adapter deciding that some
# large-but-real altitude is unknown, which is a judgement, and 9999999 is the documented
# value rather than an approximate one.
COT_UNKNOWN = 9999999.0

# How deep a CoT document may nest before it is refused — §3.5's `max_depth`, declared in the
# metadata below FROM this constant so the number the manifest publishes is the number the
# parser enforces (2026-09-16).
#
# WHY A BOUND, AND WHY IT IS NOT THE PARSER'S. libexpat and `ET.fromstring` build a tree of any
# depth without recursing — a document nested fifty thousand elements deep parses — and
# everything that walks the tree afterwards recurses once per level: `_element_to_dict` here,
# `lossless.residual` over the dict it produces, and the serialisers that dump what was parked.
# So before this bound a VALID event whose `<detail>` nested a thousand empty elements — about
# 7 KB, against a `max_input_bytes` of 1 MiB — raised `RecursionError`, which is one of the four
# crash classes the conformance suite refuses to count as a refusal (`suite.CRASH_CLASSES`).
# Rewriting one walker iteratively would have left the others, and a bound the manifest
# publishes is a fact a consumer can read where an interpreter's recursion limit is not.
#
# WHY 64. Every CoT fixture in this package nests THREE elements deep (`event` › `detail` › a
# child), and the base-event schema constrains nothing below `<detail>`, so the figure is an
# IMPLEMENTATION CAP and `declared_because` says so: twenty times the deepest detail block this
# adapter has met, and shallow enough that the walkers' deepest recursion stays under two
# hundred Python frames — inside the interpreter's default limit of a thousand from any call
# depth the harness, the suite or a pytest run puts beneath it.
#
# THE SAME NUMBER BOUNDS THE PARSED FORM, AND THE BASE CLASS MEASURES IT. `to_cdm` also takes the
# dict the XML parses to, as bytes of JSON or as a dict, and the walkers after the parse recurse
# over THAT, so the dict form is measured too — one level per dict or list, which is what they
# descend — by `adapter.enforce_depth_bound`, off the octets for JSON text and off the containers
# for a dict, before `_as_parsed` runs. Off the octets and not after `json.loads`, because on
# CPython 3.11 the decoder itself recurses once per container and raises `RecursionError` a
# little under a thousand containers deep (the reading and its conditions are in
# `adapter.InputTooDeep`); the first draft measured the decoded document, which was one step too
# late on that interpreter. The dict form
# of a document runs at most two levels deeper than the document (the wrapper `_parse_cot` puts
# round the root, and a list where siblings repeat), so a twin sits that much closer to the
# bound than its XML; at sixty-four against a fixture set that nests three, that is not a
# difference this adapter will meet, and it is stated rather than papered over.
COT_MAX_DEPTH = 64
COT_MAX_SECONDS = 2.0
COT_MAX_OBJECTS = 2
COT_MAX_NODES = 32768
SPOT_MARKER = "b-m-p-s-m"
POINT_MARKERS = {SPOT_MARKER, "b-m-p-w", "b-m-p-c", "b-m-p-i"}
DRAWINGS = {"u-d-f", "u-d-r", "b-m-r"} | POINT_MARKERS

# CoT `type` field 3 — the battle dimension — to what kind of thing the CDM says it is.
# Only the dimensions the coverage table names, plus the ones whose omission would force a
# false statement. Anything else resolves to UNKNOWN, which is a member and therefore an
# honest answer; the full type string is parked either way.
BATTLE_DIMENSION: dict[str, EntityType] = {
    "G": EntityType.UNIT,        # ground
    "F": EntityType.UNIT,        # special operations forces
    "A": EntityType.PLATFORM,    # air
    "S": EntityType.PLATFORM,    # sea surface
    "U": EntityType.PLATFORM,    # subsurface
    "P": EntityType.PLATFORM,    # space
    "X": EntityType.UNKNOWN,     # other
    "Z": EntityType.UNKNOWN,     # unknown
}

# CoT `how` -> how much the position may be trusted. Keyed on the first two fields ("m-g"),
# then on the first letter alone.
#
# An unrecognised `how` resolves to ESTIMATED rather than GNSS, which UNDERSTATES the fix.
# That is the safe direction here: `position_source` is the field a commander uses to tell a
# fix from a guess in a GNSS-denied environment, and a guess promoted to a fix is the error
# that gets acted on. The source's own word is kept at `attributes.cot_how` either way.
#
# Meanings are from the public CoT type catalogue. `m-i` is mensurated, measured in imagery, and
# `m-n` is the inertial one: until 1.2.0 `m-i` was read as INERTIAL.
HOW: dict[str, PositionSource] = {
    "m-g": PositionSource.GNSS,        # machine, GPS; also m-g-d (differential), m-g-n (with INS)
    "m-n": PositionSource.INERTIAL,    # machine, INS
    "m-i": PositionSource.SENSOR,      # machine, mensurated
    "m-a": PositionSource.SENSOR,      # machine, tracker
    "m-r": PositionSource.SENSOR,      # machine, radio; also m-r-e, m-r-t-j and the others
    "m-e": PositionSource.ESTIMATED,   # machine, estimated
    "m-f": PositionSource.ESTIMATED,   # machine, fused
    "m-c": PositionSource.ESTIMATED,   # machine, configured
    "h-e": PositionSource.MANUAL,      # human, entered
    "h-t": PositionSource.MANUAL,      # human, transcribed
    "h-c": PositionSource.MANUAL,      # human, calculated
}
HOW_BY_ORIGIN: dict[str, PositionSource] = {
    "h": PositionSource.MANUAL,
    "m": PositionSource.ESTIMATED,
}

# The way out, for an Entity that holds no `how` of its own. The other members have no CoT word
# that claims neither more nor something else, so they go out as "m", machine generated.
HOW_FROM_SOURCE: dict[PositionSource, str] = {
    PositionSource.GNSS: "m-g",
    PositionSource.INERTIAL: "m-n",
    PositionSource.MANUAL: "h-e",
}

# CoT `type` from field 3 on, for an Entity that holds no type of its own. Only what the CDM
# states: a UNIT is on the ground, but a PLATFORM is an aircraft, a vessel or a satellite.
DIMENSION_FROM_ENTITY: dict[EntityType, str] = {
    EntityType.UNIT: "G",
    EntityType.FACILITY: "G-I",
}

# Style keys with a conventional CoT drawing element. Everything else in `style` is emitted
# on an extension element rather than dropped — see _style_elements().
STYLE_ELEMENTS = {
    "stroke_color": "strokeColor",
    "stroke_weight": "strokeWeight",
    "fill_color": "fillColor",
}


class TakAdapter(Adapter):
    """Map a contact, drawing or route between CDM and a single CoT event."""

    name = "tak"
    version = "1.2.0"
    direction = "bidirectional"
    system = SYSTEM

    #: Adapter API v2's declaration (ARCHITECTURE.md §3). Licence class from
    #: `fixtures/tak/spec/tak_terms.json` — `license_class_supported_by_these_readings`
    metadata = AdapterMetadata(
        id="tak",
        name="Cursor-on-Target",
        adapter_version="1.2.0",
        format=FormatRef(name="Cursor-on-Target (TAK)",
                         version="2.0"),
        binding=WireBinding.STANDARD,
        direction=Direction.BIDIRECTIONAL,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L4,
            basis="L4. synapse conformance run --adapter tak passes the "
                  "`values` tolerance (`ROUNDTRIP_TOLERANCE`) as exercised by "
                  "tests/test_cdm_tak_adapter.py::test_ingest_round_trip_loses_no_source_value. "
                  "Contact twins are checked by the preservation "
                  "ledger. Drawing tests cover geometry and source details separately. "
                  "No claim of live ATAK verification or streaming in this package.",
            external_exercise=None,
        ),
        claim_status=ClaimStatus.VERIFIED,
        claim_external_system=None,
        profiles=[],
        capabilities=Capabilities(
            wire=True,
            directions_exercised=["ingest", "egress"],
            message_types=[
                "CoT atoms (`a-.-...`) — contact reports",
                "CoT free-form drawings and rectangles (u-d-f, u-d-r)",
                "CoT routes (b-m-r)",
                "Spot Map and waypoint markers (b-m-p-s-m, b-m-p-w, b-m-p-c, b-m-p-i)",
            ],
            limits=Limits(
                max_input_bytes=1048576,
                max_depth=COT_MAX_DEPTH,
                max_objects=COT_MAX_OBJECTS,
                max_decompressed_bytes=None,
                max_parse_seconds=COT_MAX_SECONDS,
                absent_because={
                    "max_decompressed_bytes":
                        "this adapter accepts no archived or compressed payload, so there is "
                        "no expansion to bound",
                },
                declared_because={
                    "max_objects": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source="One CoT message yields one subject and one reporting event.",
                        enforced_at="TakAdapter.to_cdm checks the result before returning it.",
                        test="tests/test_cdm_tak_adapter.py::test_translation_limits"),
                    "max_parse_seconds": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source="A two-second cooperative translation budget per bounded message.",
                        enforced_at="TakAdapter.to_cdm checks elapsed monotonic time after decode "
                                    "and before return. This cannot interrupt a native call.",
                        test="tests/test_cdm_tak_adapter.py::test_translation_limits"),
                    "max_depth": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "Cursor-on-Target is XML, it nests, and the base-event schema "
                            "constrains nothing below `<detail>`, so no document states a "
                            "maximum depth. 64 is chosen from the parser audit of 2026-09-16: "
                            "`ET.fromstring` builds a tree of any depth without recursing, "
                            "every walk after it recurses once per level, and a valid event "
                            "nesting a thousand empty elements — about 7 KB — raised "
                            "`RecursionError` under a 1 MiB `max_input_bytes`. Every CoT "
                            "fixture in this package nests three deep; 64 is twenty times "
                            "that and keeps the walkers under two hundred frames. This is an "
                            "IMPLEMENTATION CAP (`COT_MAX_DEPTH`, `adapters/tak.py`) and is "
                            "NOT the format's normative maximum."),
                        enforced_at=(
                            "`_parse_cot` measures the element tree without recursing, "
                            "immediately after `ET.fromstring` and before `_element_to_dict` "
                            "walks it, and refuses with `ValueError`. A JSON or dict payload "
                            "is measured by the base class: `Adapter.__init_subclass__`'s "
                            "wrapper calls `adapter.enforce_depth_bound` before this class's "
                            "`to_cdm` runs, reading JSON text off its octets so that CPython "
                            "3.11's recursive decoder never sees a deep document (2026-09-17), "
                            "and refuses with `InputTooDeep`, a `ValueError`. Both name both "
                            "numbers"),
                        test="tests/test_cdm_tak_adapter.py::test_a_deeply_nested_document_is_refused_before_anything_recurses_into_it",
                    ),
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.IMPLEMENTATION_CAP,
                        source=(
                            "Cursor-on-Target is XML and no document in this tree states a "
                            "maximum event size. 1 MiB is chosen from the parser audit: the "
                            "document reaches `ET.fromstring` (`adapters/tak.py`'s `_parse_cot`), "
                            "the "
                            "largest TAK fixture in this package is 1003 octets, and the bound "
                            "is what makes the stdlib-XML posture defensible in Part 1 — it "
                            "bounds the document, and libexpat's own amplification limit "
                            "bounds what internal entities may expand it to. This is an "
                            "IMPLEMENTATION CAP under M's F5.4 ruling and is NOT the format's "
                            "normative maximum."),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time (`adapter.py`, "
                            "`_bind_input_bound`), so the payload is measured and refused "
                            "before any decoder in this module runs"),
                        test="tests/test_cdm_input_bounds.py::test_every_adapter_refuses_one_octet_over_its_declared_bound",
                    ),
                },
            ),
            unknown_fields=UnknownFields.PRESERVED,
            unknown_fields_basis=(
                "Cursor-on-Target's `<detail>` is an open extension point by design — the schema "
                "states that its contents are not constrained — and the parsed twin is an open "
                "document; every child this adapter does not consume is parked verbatim under "
                "`source_extras`"),
        ),
        limitations=[
            "Targets the CoT 2.0 base event schema with the May 2023 access amendment. "
            "The offline from_cdm path can reproduce partial historical records. "
            "Use to_wire to require coordinates and an expiry before transmission.",
            "Contact atom ledger coverage is limited to the parsed twins. Drawing source "
            "extensions ride in the companion PLAN_INJECT event. Only the exterior polygon "
            "ring is representable. A type outside contacts, drawings and routes translates "
            "to a generic Entity of unknown affiliation and type; the sibling bridge models "
            "chat, transfers and deletion.",
            "`evidence.available` is true because prior releases publish conformance records "
            "for the tak adapter. The records are separate from the wheel and do not attest "
            "to this checkout or to interoperability with an external TAK system.",
            "Elapsed time is checked cooperatively. The XML decoder refuses DTDs and "
            "limits nodes after the standard library xml.etree.ElementTree parse. "
            "The package does not depend on defusedxml.",
        ],
        limitations_empty_reason=None,
        residual=Residual.LEGACY,
        payload_adapter=None,
        constituents=[],
        evidence=Evidence(available=True),
    )

    #: XML: `from_cdm` emits `ET.indent`-ed bytes with an XML declaration, attribute order is
    #: the serialiser's and not the source's, and a re-rendered timestamp is a different string
    #: for the same instant — so octet equality is not a promise this format lets an emitter
    #: make. The harness therefore re-ingests what was emitted and asks the never-drop question
    #: of every parsed twin (2026-09-16), which is the comparison
    #: `tests/test_cdm_tak_adapter.py::test_ingest_round_trip_loses_no_source_value` has always
    #: made, printed as a declaration rather than assumed.
    ROUNDTRIP_TOLERANCE = "values"

    TRANSFORMS = {
        "event.@time": "re-rendered from CoT's second-precision Z form into the CDM's fixed "
                       "three-decimal form (times.render) — same instant, different string",
        "event.@start": "re-rendered into the CDM's fixed three-decimal form (times.render)",
        "event.@stale": "re-rendered into the CDM's fixed three-decimal form (times.render); "
                        "CoT staleness IS an interval end, so it maps to valid_to exactly",
        "event.@how": "mapped to the PositionSource enum; the source's own word is kept "
                      "verbatim at attributes.cot_how",
        "event.point.@hae": "CoT's 9999999 'value unknown' sentinel becomes null rather than "
                           "being forwarded as an altitude — the AIS 102.3 lesson. A REAL "
                           "altitude is carried through unchanged and needs no exemption, so "
                           "this declaration only ever covers the sentinel",
        "event.point.@ce": "CoT's 9999999 sentinel becomes null rather than being forwarded "
                           "as a 9999 km circular error; a real value is carried unchanged",
        "event.point.@le": "CoT's 9999999 sentinel becomes null; a real value is parked at "
                           "attributes.vertical_error_m (gap 6 — the CDM has no canonical "
                           "vertical-accuracy field until Position.alt_accuracy_m in 1.1.0)",
        "event.detail.track.@speed": "CoT's 9999999 sentinel becomes null; a real value is "
                                     "carried unchanged, both in metres per second",
        "event.detail.track.@course": "CoT's 9999999 sentinel becomes null; a real value is "
                                      "reduced modulo 360 so that CoT's 360.0 (due north) "
                                      "becomes the CDM's 0.0, which is the same bearing and "
                                      "the only one Kinematics.course_deg admits",
    }

    # Dotted paths in the PARSED form that this adapter maps to canonical fields. Everything
    # else is collected by lossless.residual() and parked with its structure intact, which is
    # also what lets egress graft it back — see from_cdm().
    #
    # Kept as data rather than buried in the translation below so that "what does this adapter
    # understand?" is answerable by reading one list. Note what is absent on purpose:
    # `event.@version`, `event.detail.contact.@endpoint` and `event.detail.__group.@role` are
    # NOT consumed, so they park automatically — the coverage table does not map them, and an
    # unmapped field parked is the never-drop rule working rather than a gap.
    CONSUMED = (
        "event.@uid",
        "event.@type",
        "event.@time",
        "event.@start",
        "event.@stale",
        "event.@how",
        "event.point.@lat",
        "event.point.@lon",
        "event.point.@hae",
        "event.point.@ce",
        "event.point.@le",
        "event.detail.track.@speed",
        "event.detail.track.@course",
        "event.detail.contact.@callsign",
        "event.detail.remarks",
        "event.detail.__group.@name",
    )

    # Parsed contact twins have one XML string per leaf. Unknown extensions
    # must survive at their original relative paths in source_extras.
    MAPPINGS = {
        "event.@uid": (lossless.Mapping("entity:source_ids[0].external_id"),
                       lossless.Mapping("event:source_ids[0].external_id")),
        "event.@type": lossless.Mapping("entity:attributes.cot_type"),
        "event.@time": lossless.Mapping("event:observed_at", "instant"),
        "event.@start": lossless.Mapping("entity:valid_from", "instant"),
        "event.@stale": lossless.Mapping("entity:valid_to", "instant"),
        "event.@how": lossless.Mapping("entity:attributes.cot_how"),
        "event.point.@lat": lossless.Mapping("entity:position.lat", "numeric_text"),
        "event.point.@lon": lossless.Mapping("entity:position.lon", "numeric_text"),
        "event.detail.contact.@callsign": lossless.Mapping("entity:attributes.callsign"),
        "event.detail.__group.@name": lossless.Mapping("entity:attributes.group_name"),
        "event.detail.remarks": lossless.Mapping("entity:attributes.remarks", kind="residual"),
        **{path: lossless.Mapping("entity:" + dest, "absent_if", params={
            "sentinel": COT_UNKNOWN, "numeric_sentinel": True, "else": "numeric_text",
            **({"modulus": 360.0} if path.endswith("@course") else {}),
        }) for path, dest in {
            "event.point.@hae": "position.alt_m", "event.point.@ce": "position.accuracy_m",
            "event.point.@le": "attributes.vertical_error_m",
            "event.detail.track.@speed": "kinematics.speed_mps",
            "event.detail.track.@course": "kinematics.course_deg",
        }.items()},
    }

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        deadline = time.monotonic() + COT_MAX_SECONDS
        parsed = self._as_parsed(raw)
        if time.monotonic() > deadline:
            raise ValueError("CoT parse time limit exceeded")
        result = self._translate(parsed)
        if len(result) > COT_MAX_OBJECTS:
            raise ValueError("CoT object limit exceeded")
        if time.monotonic() > deadline:
            raise ValueError("CoT translation time limit exceeded")
        return result

    def _translate(self, parsed: dict) -> list[CDMBase]:
        event_node = parsed.get("event")
        if not isinstance(event_node, dict):
            raise ValueError(
                "CoT payload has no <event> element — refusing to translate; top-level keys: "
                f"{sorted(parsed)}"
            )

        uid = event_node.get("@uid")
        cot_type = event_node.get("@type")
        observed = event_node.get("@time")
        for field, value in (("uid", uid), ("type", cot_type), ("time", observed)):
            if not value:
                raise ValueError(
                    f"CoT event is missing the required @{field} attribute — refusing to "
                    f"translate a partial event; attributes present: "
                    f"{sorted(k for k in event_node if k.startswith('@'))}"
                )

        if not isinstance(cot_type, str) or not isinstance(uid, str):
            raise ValueError("CoT type and uid must be strings")
        if cot_type in DRAWINGS:
            return self._read_plan(event_node)
        # Every other type keeps the generic path 1.0.0 gave it and is never refused: that
        # would reject input the released adapter accepts. Affiliation and battle dimension
        # are fields of an ATOM's type string only, so they are read when the first field is
        # `a` and for no other type: 1.0.0 read them by position from any string, and gave
        # `t-h-A` a hostile affiliation it never stated. The type itself is parked in full.
        atom_type = cot_type if cot_type.split("-")[0] == "a" else None

        # `@start` is required by CoT and absent in the wild. Falling back to `@time` is a
        # STATED fallback, not a silent one: the basis is recorded in attributes, the same way
        # the reference adapter records which identifier it keyed an id on. Inventing an
        # interval start and saying nothing is what this avoids.
        start = event_node.get("@start")
        valid_from_basis = "event/@start"
        if not start:
            start, valid_from_basis = observed, "event/@time (event/@start absent)"

        point = event_node.get("point") if isinstance(event_node.get("point"), dict) else {}
        detail = event_node.get("detail") if isinstance(event_node.get("detail"), dict) else {}
        contact = detail.get("contact") if isinstance(detail.get("contact"), dict) else {}
        track = detail.get("track") if isinstance(detail.get("track"), dict) else {}
        group = detail.get("__group") if isinstance(detail.get("__group"), dict) else {}

        affiliation = affiliation_from_cot(atom_type)
        source = self.source_ref()
        entity_id = ids.derive(SYSTEM, uid, kind="entity")

        # The event id is keyed on (uid, time), NOT on uid alone. A CoT uid identifies the
        # OBJECT and is repeated by every position report about it, so an event id derived
        # from uid alone would collapse a thousand reports into one event. Keying on the
        # instant as well makes a redelivery of the same report idempotent — which is what an
        # id is for — while keeping two genuine reports distinct.
        event_id = ids.derive(SYSTEM, f"{uid}@{observed}", kind="event")

        attributes: dict[str, Any] = {
            # The full type string, kept verbatim. This is what makes the 7 -> 4 affiliation
            # collapse (gap 2) RECOVERABLE: a consumer that needs to know the source said
            # "suspect" rather than "unknown" reads it here. The lossless check enforces its
            # presence rather than trusting this comment.
            "cot_type": cot_type,
            "cot_affiliation_letter": _affiliation_letter(atom_type),
            "cot_battle_dimension": _battle_dimension_letter(atom_type),
            "cot_how": event_node.get("@how"),
            "valid_from_basis": valid_from_basis,
            "entity_id_basis": "event/@uid",
            "symbol_basis": "derived from affiliation; CoT states a type, not a 2525D SIDC",
            # gap 1: no canonical name field until Entity.label in 1.1.0.
            "callsign": contact.get("@callsign"),
            "remarks": detail.get("remarks"),
            # A colour-based team, not an affiliation — which is why it lives here and not in
            # `affiliation`. A meaning encoded in a colour is a meaning that can be dropped.
            "group_name": group.get("@name"),
            # gap 6: CoT @le has no canonical home; Position.accuracy_m is horizontal only.
            "vertical_error_m": _number(point.get("@le")),
            "source_extras": lossless.residual(parsed, self.CONSUMED),
        }

        entity = Entity(
            source=source,
            entity_id=entity_id,
            source_ids=[{"system": SYSTEM, "external_id": str(uid)}],
            entity_type=_entity_type(atom_type),
            affiliation=affiliation,
            symbol=sidc_from_affiliation(affiliation, synthetic=self._synthetic),
            position=self._position(point, event_node.get("@how")),
            kinematics=_kinematics(track),
            valid_from=start,
            valid_to=event_node.get("@stale"),
            # CoT carries no confidence figure. None means unknown, which is the truth.
            confidence=None,
            attributes={k: v for k, v in attributes.items() if v is not None},
        )

        event = Event(
            source=source,
            source_ids=[{"system": SYSTEM, "external_id": str(uid)}],
            event_id=event_id,
            # TRACK_UPDATE, not DETECTION. A CoT atom reports the state of an object; it does
            # not claim a sensor found something new, and this adapter cannot know from one
            # message whether it did. DETECTION would be an inference about the feed.
            event_type=EventType.TRACK_UPDATE,
            # CoT has no urgency field at all, so INFO is not a misread severity — it is the
            # honest statement that the format carries none. That is a different case from a
            # source whose severity IS present and unreadable, which is refused.
            severity=Severity.INFO,
            related_entities=[entity_id],
            # No geometry: CoT carries ONE point and it belongs to the object. Copying it onto
            # the event as well would be the adapter inventing a second representation of one
            # measurement.
            geometry=None,
            payload={
                "cot_type": cot_type,
                "cot_how": event_node.get("@how"),
                "event_id_basis": "event/@uid + event/@time",
                "severity_basis": "CoT carries no urgency field; INFO is the format's silence",
            },
            observed_at=observed,
            received_at=self.now(),
        )
        return [entity, event]

    # ------------------------------------------------------------------- egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """One CDM object -> one CoT event document, as UTF-8 XML bytes.

        Exactly one emittable object, because a CoT event document holds exactly one event.
        Several drawings are several messages, which is how TAK actually carries them; wrapping
        them in a container element would invent a document type no client parses.

        An `Event` in the list is not emittable on its own — CoT has no separate report object,
        the atom IS the report — but it is not ignored either: its `observed_at` becomes the
        atom's `@time`, which is the row the coverage table states.
        """
        emittable = [o for o in objects if isinstance(o, (Entity, PlanObject))]
        if len(emittable) != 1:
            kinds = [getattr(o, "object_kind", type(o).__name__) for o in objects]
            raise ValueError(
                f"from_cdm() emits ONE CoT event document and was given {len(emittable)} "
                f"emittable objects (kinds: {kinds or 'none'}). A CoT event document holds one "
                "event — push several objects as several messages. An Event alone is not "
                "emittable: CoT's atom is both the object and the report about it."
            )

        subject = emittable[0]
        if isinstance(subject, PlanObject):
            root = self._drawing_element(subject)
            for obj in objects:
                if (isinstance(obj, Event) and obj.event_type == EventType.PLAN_INJECT
                        and obj.payload.get("object_id") == str(subject.object_id)):
                    extras = obj.payload.get("source_extras")
                    if isinstance(extras, dict) and isinstance(extras.get("event"), dict):
                        _restore_plan(root, extras["event"])
                        break
        else:
            root = self._atom_element(subject, objects)
        ET.indent(root, space="  ")
        return ET.tostring(root, encoding="utf-8", xml_declaration=True)

    def to_wire(self, objects: list[CDMBase], *, lifetime: int | None = None,
                native_route: bool = False) -> bytes:
        """Produce one complete live CoT message. No fabricated position or classification."""
        root = ET.fromstring(self.from_cdm(objects))
        point = root.find("point")
        if point is None or not all(point.get(k) for k in ("lat", "lon")):
            raise ValueError("a live CoT message requires a known position")
        if not root.get("stale"):
            if not isinstance(lifetime, int) or isinstance(lifetime, bool) or lifetime <= 0:
                raise ValueError("a live CoT message requires an expiry or a positive lifetime")
            root.set("stale", times.render(times.parse(root.attrib["time"]) +
                                           timedelta(seconds=lifetime)))
        if times.parse(root.attrib["stale"]) <= times.parse(root.attrib["start"]):
            raise ValueError("CoT expiry must follow start")
        if not root.get("access"):
            root.set("access", "Undefined")
        plan = next((o for o in objects if isinstance(o, PlanObject)), None)
        if plan and plan.geometry.type == "Polygon" and len(plan.geometry.coordinates) > 1:
            raise ValueError("CoT drawings cannot encode polygon holes")
        # EditablePolylineImporter requires at least two links. A single annotation
        # belongs to SpotMapImporter and carries its location on the event point.
        if plan and plan.geometry.type == "Point" and root.get("type") == "u-d-f":
            root.set("type", SPOT_MARKER)
            _remove_anchor_link(root)
        if native_route and plan and plan.object_type == ObjectType.ROUTE:
            if plan.geometry.type != "LineString":
                raise ValueError("native route requires a line")
            root.set("type", "b-m-r")
            for i, link in enumerate(root.findall("./detail/link[@point]")):
                link.attrib.setdefault("uid", str(ids.derive(SYSTEM, f"{root.get('uid')}:{i}",
                                                             kind="waypoint")))
                link.attrib.setdefault("type", "b-m-p-w")
                link.attrib.setdefault("relation", "c")
                if link.get("type") == "b-m-p-w":
                    link.attrib.setdefault("callsign", f"WP{i + 1}")
        if root.get("type") == "b-m-r":
            _route_style(root.find("detail"))
        if plan and root.get("type") not in POINT_MARKERS:
            # CotPoint.decimate emits two fields when a vertex has no altitude.
            for link in root.findall("./detail/link[@point]"):
                fields = link.get("point").split(",")
                if len(fields) == 3 and float(fields[2]) == COT_UNKNOWN:
                    link.set("point", ",".join(fields[:2]))
        result = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        if len(result) > self.metadata.capabilities.limits.max_input_bytes:
            raise ValueError("live CoT event exceeds input size limit")
        return result

    def _read_plan(self, node: dict) -> list[CDMBase]:
        uid, kind = node["@uid"], node["@type"]
        detail = node.get("detail") or {}
        if not isinstance(detail, dict):
            raise ValueError("invalid CoT drawing detail")
        meta = detail.get("synapse_plan") or {}
        contact = detail.get("contact") or {}
        if not isinstance(meta, dict) or not isinstance(contact, dict):
            raise ValueError("invalid CoT drawing metadata")
        if kind in POINT_MARKERS:
            point = node.get("point")
            if not isinstance(point, dict) or any(
                    point.get(key) in (None, "") for key in ("@lat", "@lon")):
                raise ValueError("a CoT marker requires a position")
            components = [str(point["@lat"]), str(point["@lon"])]
            if point.get("@hae") is not None:
                components.append(str(point["@hae"]))
            vertices = [_vertex(",".join(components))]
        else:
            vertices = [_vertex(link["@point"]) for link in _links(detail)
                        if _is_vertex(link, kind)]
        if kind == "u-d-r":
            if len(vertices) == 5 and vertices[-1] == vertices[0]:
                vertices.pop()
            if len(vertices) != 4 or len({tuple(v[:2]) for v in vertices}) != 4:
                raise ValueError("a CoT rectangle requires four distinct corners")
        if not vertices or (kind == "b-m-r" and len(vertices) < 2):
            raise ValueError("drawing or route lacks required link points")
        closed = (kind == "u-d-r" or meta.get("@closed") == "true"
                  or meta.get("@geometry") == "Polygon"
                  or (kind != "b-m-r" and len(vertices) >= 4 and vertices[0] == vertices[-1]))
        if kind == "b-m-r" and closed:
            raise ValueError("route cannot be a polygon")
        if closed:
            if len({tuple(vertex[:2]) for vertex in vertices}) < 3:
                raise ValueError("polygon requires three distinct positions")
            if vertices[0] != vertices[-1]:
                vertices.append(vertices[0])
            shape, coords, default = "Polygon", [vertices], ObjectType.COA_SKETCH
        elif len(vertices) == 1:
            shape, coords, default = "Point", vertices[0], ObjectType.ANNOTATION
        else:
            shape, coords, default = "LineString", vertices, ObjectType.ROUTE
        style = {name: detail[tag]["@value"] for name, tag in STYLE_ELEMENTS.items()
                 if isinstance(detail.get(tag), dict) and "@value" in detail[tag]}
        route_style = detail.get("link_attr")
        if kind == "b-m-r" and isinstance(route_style, dict):
            for key, name in (("@color", "stroke_color"), ("@stroke", "stroke_weight")):
                if key in route_style:
                    style[name] = route_style[key]
        other = detail.get("synapse_style", {})
        if isinstance(other, dict):
            style.update({k[1:]: v for k, v in other.items() if k.startswith("@")})
        source_ids = [{"system": SYSTEM, "external_id": uid}]
        plan = PlanObject(
            source=self.source_ref(), source_ids=source_ids,
            object_id=meta.get("@object_id") or ids.derive(SYSTEM, uid, kind="plan_object"),
            object_type=meta.get("@object_type", default), label=contact.get("@callsign") or None,
            geometry={"type": shape, "coordinates": coords}, style=style,
            expires_at=node.get("@stale"),
        )
        event = Event(
            source=self.source_ref(), source_ids=source_ids, event_type=EventType.PLAN_INJECT,
            event_id=ids.derive(SYSTEM, f"{uid}@{node['@time']}", kind="event"),
            severity=Severity.INFO, observed_at=node["@time"], received_at=self.now(),
            payload={"cot_type": kind, "object_id": str(plan.object_id),
                     "source_extras": {"event": node}},
        )
        return [plan, event]

    def _atom_element(self, entity: Entity, objects: list[CDMBase]) -> ET.Element:
        """An Entity back out as a CoT atom, restoring what ingest parked."""
        attributes = dict(entity.attributes)
        extras = attributes.get("source_extras") or {}

        # The HELD type wins over a derived one. Reconstructing "a-f-G-U-C" from
        # FRIENDLY + UNIT would produce "a-f-G" and silently drop the function fields the
        # source actually stated — so the parked original is preferred, and derivation is the
        # fallback for an Entity that never came from CoT.
        cot_type = attributes.get("cot_type") or _cot_type_from_cdm(entity)
        observed = _observed_at_for(entity, objects) or entity.valid_from

        root = ET.Element("event", _drop_empty({
            "version": _extras_attribute(extras, "@version", "2.0"),
            "uid": _external_id(entity, default=str(entity.entity_id)),
            "type": cot_type,
            "how": attributes.get("cot_how") or _how_from_cdm(entity.position),
            "time": times.render(observed),
            "start": times.render(entity.valid_from),
            # Omitted when the CDM holds no end. Computing one would invent an expiry the plan
            # never stated; a receiving client applies its own default, which is its decision
            # to make and not ours to fabricate.
            "stale": times.render(entity.valid_to) if entity.valid_to else None,
        }))

        position = entity.position
        # hae/ce/le go out as CoT's own 9999999 sentinel when unknown, which is the mirror of
        # the ingest translation and how CoT spells unknown for those three.
        #
        # lat/lon do NOT. They are OMITTED when there is no position, for two reasons: 9999999
        # is outside [-90, 90] so it is not a latitude a strict consumer would accept, and 0
        # would be the null-to-zero defect running outbound — painting a contact in the Gulf of
        # Guinea instead of admitting we do not know where it is. An absent coordinate is what
        # "position unknown" looks like on the wire, and it is what a degraded CoT client
        # actually sends.
        ET.SubElement(root, "point", _drop_empty({
            "lat": _render_number(position.lat) if position else None,
            "lon": _render_number(position.lon) if position else None,
            "hae": _render_number(position.alt_m if position else None),
            "ce": _render_number(position.accuracy_m if position else None),
            "le": _render_number(attributes.get("vertical_error_m")),
        }))

        detail = ET.SubElement(root, "detail")
        if attributes.get("callsign"):
            ET.SubElement(detail, "contact", {"callsign": str(attributes["callsign"])})
        kinematics = entity.kinematics
        if kinematics and (kinematics.speed_mps is not None or kinematics.course_deg is not None):
            ET.SubElement(detail, "track", {
                "speed": _render_number(kinematics.speed_mps),
                "course": _render_number(kinematics.course_deg),
            })
        if attributes.get("group_name"):
            ET.SubElement(detail, "__group", {"name": str(attributes["group_name"])})
        if "remarks" in attributes:
            _graft_extras(detail, {"remarks": attributes["remarks"]})

        # Everything ingest could not map, grafted back from the structure `residual()`
        # preserved. This is why residual() being structure-preserving matters twice: it is
        # what keeps a list a list on the way in, and it is what makes the way out lossless
        # without this adapter keeping a second inventory of fields it does not understand.
        _graft_extras(root, extras.get("event") if isinstance(extras, dict) else None)
        return root

    def _drawing_element(self, plan: PlanObject) -> ET.Element:
        """A PlanObject as a `u-d-f` free-form drawing — the COA-sketch direction."""
        vertices = _vertices(plan.geometry)
        if not vertices:
            raise ValueError(
                f"PlanObject {plan.object_id} has geometry type "
                f"{getattr(plan.geometry, 'type', '?')!r} with no positions — a drawing with "
                "no vertices cannot be rendered, and an overlay that silently fails to appear "
                "on a TAK client is worse than one that fails here"
            )

        now = times.render(self.now())
        root = ET.Element("event", _drop_empty({
            "version": "2.0",
            "uid": _external_id(plan, default=str(plan.object_id)),
            "type": "u-d-f",
            # Human-entered: a plan is authored, not sensed. Claiming a machine origin for a
            # commander's sketch would misstate its provenance on the receiving client.
            "how": "h-e",
            # A PlanObject carries no observation time — it was never observed. The emission
            # instant is the honest answer, and it comes from the injected clock so a golden
            # file is stable.
            "time": now,
            "start": now,
            "stale": times.render(plan.expires_at) if plan.expires_at else None,
        }))

        # The FIRST vertex, not a computed centroid. A centroid is a coordinate the plan never
        # stated; the first vertex is one it did. CoT wants an anchor point here and the
        # shape itself is carried by the links below, so nothing depends on which is chosen —
        # which is exactly why it should not be invented.
        lon, lat = vertices[0][0], vertices[0][1]
        ET.SubElement(root, "point", {
            "lat": _render_number(lat),
            "lon": _render_number(lon),
            "hae": _render_number(vertices[0][2] if len(vertices[0]) > 2 else None),
            "ce": _render_number(None),
            "le": _render_number(None),
        })

        detail = ET.SubElement(root, "detail")
        if plan.label:
            ET.SubElement(detail, "contact", {"callsign": plan.label})
        for vertex in vertices:
            altitude = vertex[2] if len(vertex) > 2 else None
            ET.SubElement(detail, "link", {
                "point": f"{_render_number(vertex[1])},{_render_number(vertex[0])},"
                         f"{_render_number(altitude)}",
            })
        for element in _style_elements(plan.style):
            detail.append(element)
        # The CDM facts a CoT drawing has no field for. Written on an extension element rather
        # than dropped, because egress may no more be lossy than ingest — and the round-trip
        # test found all three by measuring rather than by review:
        #
        #   object_id   the uid carries the TAK identifier when the object has one, so without
        #               this a consumer holding the drawing cannot get back to the CDM object.
        #   geometry    `u-d-f` plus links is a shape, but the CDM's own geometry KIND has no
        #               representation in it, and Point/LineString/Polygon are not recoverable
        #               from the link count alone (a two-point line and a two-point ring).
        #   closed      kept alongside `geometry` on purpose: it is the hint a TAK client
        #               reads, where `geometry` is the provenance a CDM consumer reads. Same
        #               fact, two audiences, and neither is served by the other's spelling.
        ET.SubElement(detail, "synapse_plan", {
            "object_id": str(plan.object_id),
            "object_type": str(plan.object_type),
            "geometry": str(getattr(plan.geometry, "type", "")),
            "schema_version": plan.schema_version,
            "closed": "true" if getattr(plan.geometry, "type", "") == "Polygon" else "false",
        })
        return root

    # ------------------------------------------------------------------ helpers

    def _as_parsed(self, raw: bytes | dict) -> dict:
        """XML bytes -> the parsed dict form; a dict passes straight through."""
        # Depth is not measured here: a dict or JSON payload was held to `COT_MAX_DEPTH` by
        # `adapter.enforce_depth_bound` before `to_cdm` ran (2026-09-17), off the octets, so the
        # decoder below never meets a document it could recurse into.
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, (bytes, bytearray, str)):
            text = raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else raw
            stripped = text.lstrip()
            if stripped.startswith("{"):
                # A .json fixture handed over as bytes. Accepted so the parsed form can be
                # replayed either way, and distinguished by inspection rather than by suffix,
                # because the harness does not tell an adapter what it opened.
                return json.loads(text)
            return _parse_cot(text)
        raise TypeError(
            f"TAK adapter takes CoT XML bytes, a JSON string or a parsed dict, got "
            f"{type(raw).__name__}"
        )

    @staticmethod
    def _position(point: dict, how: str | None) -> Position | None:
        """A Position only when CoT actually stated one.

        `lat is None or lon is None` -> None. The check is for ABSENCE: `if not lat` would
        discard a real position on the equator or the Greenwich meridian, and CoT feeds carry
        both. Note also what is NOT treated as absence — lat="0" lon="0" is a real coordinate
        here, not a sentinel, however some implementations abuse it.
        """
        lat, lon = _number(point.get("@lat")), _number(point.get("@lon"))
        if lat is None or lon is None:
            return None
        return Position(
            lat=lat,
            lon=lon,
            alt_m=_number(point.get("@hae")),
            position_source=_position_source(how),
            accuracy_m=_number(point.get("@ce")),
        )


# --------------------------------------------------------------------- parsing


def _parse_cot(text: str) -> dict:
    """CoT XML -> the dict form, xmltodict-style: attributes prefixed `@`, text as the value.

    Repeated sibling elements become a list, so a drawing's many `<link>` elements survive as
    a list rather than the last one winning — silent overwrite in a parser is data loss that
    no later check can see.
    """
    if "<!DOCTYPE" in text.upper():
        raise ValueError(
            "CoT payload carries a DOCTYPE declaration and is refused. A CoT event has no "
            "legitimate use for a DTD, and internal entity expansion is an amplification "
            "attack against any parser that accepts one"
        )
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise ValueError(f"CoT payload is not well-formed XML: {e}") from e
    # Measured BEFORE the walk below, because the walk is what recurses: expat has already built
    # the whole tree without recursing, however deep it is (see COT_MAX_DEPTH, 2026-09-16).
    if sum(1 for _ in root.iter()) > COT_MAX_NODES:
        raise ValueError("CoT element count limit exceeded")
    _refuse_deeper_than(COT_MAX_DEPTH, _tree_depth(root), "element")
    return {root.tag: _element_to_dict(root)}


def _tree_depth(root: ET.Element) -> int:
    """Element nesting of a parsed tree, counted with a stack and never by recursion — a reader
    that recursed to find out whether recursing is safe would answer by crashing."""
    deepest, pending = 1, [(root, 1)]
    while pending:
        element, depth = pending.pop()
        deepest = max(deepest, depth)
        pending.extend((child, depth + 1) for child in element)
    return deepest


def _refuse_deeper_than(bound: int, depth: int, unit: str) -> None:
    """The refusal, worded like `adapter.InputTooLarge`'s: both numbers, and where the bound is
    declared, so a caller who hits it can read the basis rather than guess at it."""
    if depth > bound:
        raise ValueError(
            f"CoT payload nests {depth} {unit}s deep and this adapter declares max_depth = "
            f"{bound}. Refused before anything recurses into it: the declaration is at "
            f"capabilities.limits, its basis at capabilities.limits.declared_because"
            f"['max_depth'], and every walk that follows the parse descends one frame per level"
        )


def _element_to_dict(element: ET.Element) -> Any:
    """One element as a dict of `@attributes` and children, or as its text when it is a leaf."""
    node: dict[str, Any] = {f"@{k}": v for k, v in element.attrib.items()}
    for child in element:
        value = _element_to_dict(child)
        if child.tag in node:
            existing = node[child.tag]
            if isinstance(existing, list):
                existing.append(value)
            else:
                node[child.tag] = [existing, value]
        else:
            node[child.tag] = value
    text = (element.text or "").strip()
    if not node:
        return text
    if text:
        node["#text"] = text
    return node


# ------------------------------------------------------------------ translation


def _number(value: Any) -> float | None:
    """A CoT numeric attribute as a float, with the 9999999 sentinel translated to None.

    Everything arrives as a string from XML. An unparseable value is None rather than an
    exception: a malformed `ce` must not cost the whole contact report, and None states
    "unknown accuracy" honestly. A malformed REQUIRED attribute is caught in to_cdm(), where
    refusing is the right answer.
    """
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if number == COT_UNKNOWN else number


def _affiliation_letter(cot_type: str | None) -> str | None:
    parts = (cot_type or "").split("-")
    return parts[1].lower() if len(parts) >= 2 and parts[1] else None


def _battle_dimension_letter(cot_type: str | None) -> str | None:
    parts = (cot_type or "").split("-")
    return parts[2].upper() if len(parts) >= 3 and parts[2] else None


def _entity_type(cot_type: str | None) -> EntityType:
    """Battle dimension -> EntityType, with one refinement the coverage table's "…" allows.

    `G` means ground, which is a UNIT for a platoon and a FACILITY for a bridge — and CoT says
    which in the next field (`I` for installation). Ignoring it would have this adapter state
    that a bridge is a unit, which is not a coarser truth but a false one. Nothing beyond that
    is inferred from the type hierarchy: the full string is parked for a consumer that wants
    to read it, and interpreting it further would be the translator making judgements.
    """
    parts = (cot_type or "").split("-")
    dimension = _battle_dimension_letter(cot_type)
    if dimension is None:
        return EntityType.UNKNOWN
    if dimension == "G" and len(parts) >= 4 and parts[3].upper() == "I":
        return EntityType.FACILITY
    return BATTLE_DIMENSION.get(dimension, EntityType.UNKNOWN)


def _position_source(how: str | None) -> PositionSource:
    word = (how or "").lower()
    if word in HOW:
        return HOW[word]
    fields = word.split("-")
    if len(fields) >= 2 and f"{fields[0]}-{fields[1]}" in HOW:
        return HOW[f"{fields[0]}-{fields[1]}"]
    return HOW_BY_ORIGIN.get(fields[0] if fields else "", PositionSource.ESTIMATED)


def _how_from_cdm(position: Position | None) -> str:
    """CoT requires a `how`, so an unknown one is "m". It must never be a fix nobody reported."""
    return HOW_FROM_SOURCE.get(position.position_source, "m") if position else "m"


def _kinematics(track: dict) -> Kinematics | None:
    """Motion, or None when CoT stated none. Absent is unknown, never zero."""
    speed = _number(track.get("@speed"))
    course = _number(track.get("@course"))
    if speed is None and course is None:
        return None
    # CoT's 360.0 is due north and so is 0.0; Kinematics.course_deg admits only the second.
    # Reduced rather than rejected, because the two spell one bearing — and declared in
    # TRANSFORMS, because the number on the wire is not the number in the output.
    return Kinematics(speed_mps=speed, course_deg=None if course is None else course % 360.0)


# ---------------------------------------------------------------------- egress


def _drop_empty(attributes: dict[str, str | None]) -> dict[str, str]:
    """Attributes whose value is None are OMITTED, never written as an empty string.

    `stale=""` is not "no expiry" to a receiving client — it is an unparseable timestamp, and
    clients differ on whether that means now, never, or a dropped event.
    """
    return {k: v for k, v in attributes.items() if v is not None}


def _render_number(value: float | None) -> str:
    """A CDM number as a CoT attribute; None becomes CoT's own unknown sentinel."""
    number = float(COT_UNKNOWN if value is None else value)
    if not math.isfinite(number):
        raise ValueError("non-finite CoT number")
    return format(Decimal(str(number)), "f")


def _external_id(obj: CDMBase, *, default: str) -> str:
    """This object's TAK identifier if it has one, so a round trip keeps the same uid."""
    for source_id in obj.source_ids:
        if source_id.system == SYSTEM:
            return source_id.external_id
    return default


def _observed_at_for(entity: Entity, objects: list[CDMBase]):
    """The `observed_at` of an Event about this entity — CoT's `@time` row in the table."""
    for candidate in objects:
        if isinstance(candidate, Event) and entity.entity_id in candidate.related_entities:
            return candidate.observed_at
    return None


def _cot_type_from_cdm(entity: Entity) -> str:
    """A minimal CoT type for an Entity that never came from CoT.

    `a-<affiliation>-<dimension>`, and `I` for an installation. Other function fields are left
    off rather than guessed: a type that LOOKS specific and was invented renders a wrong glyph
    on a client, and a wrong symbol is worse than a generic one for exactly the reason
    `Entity.symbol` is validated at all. The dimension is "Z", unknown, unless the entity type
    states it: until 1.2.0 every PLATFORM went out as air, a vessel included.
    """
    from synapse_cdm.symbology import COT_FROM_AFFILIATION

    letter = COT_FROM_AFFILIATION.get(Affiliation(entity.affiliation), "u")
    return f"a-{letter}-{DIMENSION_FROM_ENTITY.get(EntityType(entity.entity_type), 'Z')}"


def _vertices(geometry: Any) -> list[list[float]]:
    """The drawing's positions as `[lon, lat, alt?]`, in GeoJSON order and geometry order."""
    kind = getattr(geometry, "type", None)
    coordinates = getattr(geometry, "coordinates", None)
    if kind == "Point":
        return [list(coordinates)]
    if kind == "LineString":
        return [list(p) for p in coordinates]
    if kind == "Polygon":
        # The OUTER ring only. Interior rings (holes) have no `u-d-f` representation, and
        # emitting them as more links would draw the hole as part of the outline — a shape
        # that means something different from the one the plan stated.
        return [list(p) for p in coordinates[0]]
    return []


def _style_elements(style: dict[str, Any]) -> list[ET.Element]:
    """Style as CoT drawing elements; anything unrecognised rides on an extension element.

    `<detail>` is an open bag by design in CoT, and an unknown child element is ignored by a
    client rather than rejected — so parking the rest there is using the documented extension
    point, not inventing a construct. Dropping them instead would make egress lossy in exactly
    the way the ingest direction is forbidden to be.
    """
    elements = []
    remainder = {}
    for key, value in sorted(style.items()):
        if key in STYLE_ELEMENTS:
            elements.append(ET.Element(STYLE_ELEMENTS[key], {"value": str(value)}))
        else:
            remainder[key] = value
    if remainder:
        elements.append(ET.Element("synapse_style", {k: str(v) for k, v in remainder.items()}))
    return elements


def _graft_extras(parent: ET.Element, extras: Any) -> None:
    """Rebuild parked source structure as XML under `parent`, without overwriting anything.

    Canonical fields win: an attribute or element this adapter already wrote is left alone.
    There should be no collision at all — `residual()` removed every consumed path — so a
    collision means the consumed list and the writer disagree, and silently preferring one
    would hide that. Preferring the canonical value keeps the OUTPUT correct while the
    disagreement stays visible in the parked bag.
    """
    if not isinstance(extras, dict):
        return
    for key, value in extras.items():
        if key.startswith("@"):
            parent.attrib.setdefault(key[1:], str(value))
        elif key == "#text":
            if not (parent.text or "").strip():
                parent.text = str(value)
        else:
            for item in value if isinstance(value, list) else [value]:
                existing = None if isinstance(value, list) else parent.find(key)
                target = existing if existing is not None else ET.SubElement(parent, key)
                if isinstance(item, dict):
                    _graft_extras(target, item)
                elif item != "":
                    target.text = str(item)


def _extras_attribute(extras: Any, key: str, default: str) -> str:
    """One parked attribute of the `<event>` element, or a default."""
    if isinstance(extras, dict):
        event = extras.get("event")
        if isinstance(event, dict) and event.get(key):
            return str(event[key])
    return default


def _vertex(value: str) -> list[float]:
    if not isinstance(value, str) or len(value.split(",")) not in (2, 3):
        raise ValueError("CoT link point requires lat,lon[,hae]")
    lat, lon, *alt = map(float, value.split(","))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (alt and not math.isfinite(alt[0])):
        raise ValueError("invalid CoT link coordinate")
    return [lon, lat] + ([] if alt == [COT_UNKNOWN] else alt)


def _links(detail: dict) -> list[dict]:
    entries = detail.get("link", [])
    if not isinstance(entries, list):
        entries = [entries]
    if len(entries) > 8192 or not all(isinstance(entry, dict) for entry in entries):
        raise ValueError("invalid CoT links or more than 8192 vertices")
    return entries


def _is_vertex(link: dict, kind: str) -> bool:
    # ATAK rectangle links with a relation refer to another object.
    return ("@point" in link and kind not in POINT_MARKERS
            and not (kind == "u-d-r" and "@relation" in link))


def _route_style(detail: ET.Element) -> None:
    """RouteImporter reads signed Java integers and requires color on link_attr."""
    attrs = detail.findall("link_attr")
    if len(attrs) > 1:
        raise ValueError("multiple CoT route styles")
    color = detail.find("strokeColor")
    if not attrs and color is None:
        return
    target = attrs[0] if attrs else ET.SubElement(detail, "link_attr")
    for key, node in (("color", color), ("stroke", detail.find("strokeWeight"))):
        if node is None and key == "stroke":
            continue
        value = node.get("value") if node is not None else target.get(key)
        try:
            number = float(value)
        except (ValueError, TypeError):
            raise ValueError(f"invalid CoT route {key}") from None
        if not number.is_integer() or not -(2**31) <= number < 2**31:
            raise ValueError(f"invalid CoT route {key}")
        target.set(key, str(int(number)))


def _remove_anchor_link(root: ET.Element) -> None:
    detail = root.find("detail")
    first = detail.find("link[@point]")
    if first is not None:
        detail.remove(first)


def _restore_plan(root: ET.Element, source: dict) -> None:
    """Preserve source-specific detail, with edited geometry, label and style taking priority."""
    if source.get("@type") not in DRAWINGS or source.get("@uid") != root.get("uid"):
        raise ValueError("companion source does not identify this drawing")
    for key in ("type", "time", "start", "how"):
        if "@" + key in source:
            root.set(key, source["@" + key])
    _graft_extras(root, {k: v for k, v in source.items() if k not in ("@stale", "detail")})
    detail = root.find("detail")
    original = source.get("detail") or {}
    kind = source["@type"]
    if kind in POINT_MARKERS:
        if root.find("./detail/synapse_plan").get("geometry") != "Point":
            raise ValueError("cannot send a non-point as a CoT marker")
        _remove_anchor_link(root)
        for key in ("ce", "le"):
            if "@" + key in source["point"]:
                root.find("point").set(key, str(source["point"]["@" + key]))
    if kind == "u-d-r":
        corners = detail.findall("link[@point]")
        if len(corners) != 5 or corners[-1].get("point") != corners[0].get("point"):
            raise ValueError("cannot send changed geometry as a CoT rectangle")
        detail.remove(corners[-1])
    for key, value in original.items():
        if key == "link":
            links = _links(original)
            points = [link for link in links if _is_vertex(link, kind)]
            if kind == "u-d-r" and len(points) == 5:
                points.pop()
            targets = detail.findall("link")
            if len(points) != len(targets) and any(len(link) > 1 for link in points):
                raise ValueError("changed vertex count cannot preserve waypoint metadata")
            for target, attrs in zip(targets, points):
                _graft_extras(target, attrs)
            _graft_extras(detail, {"link": [link for link in links if not _is_vertex(link, kind)]})
        elif key == "link_attr" and kind == "b-m-r" and isinstance(value, dict):
            attrs = dict(value)
            for name, tag in (("@color", "strokeColor"), ("@stroke", "strokeWeight")):
                style = detail.find(tag)
                if name in attrs and style is not None:
                    attrs[name] = style.get("value")
            _graft_extras(detail, {key: attrs})
        elif key == "contact" and isinstance(value, dict):
            extras = {k: v for k, v in value.items() if k != "@callsign"}
            if extras:
                _graft_extras(detail, {key: extras})
        elif key not in (*STYLE_ELEMENTS.values(), "synapse_style", "synapse_plan"):
            _graft_extras(detail, {key: value})
