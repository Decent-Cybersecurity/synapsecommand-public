"""ASTERIX Category 019 — Multilateration System Status Messages. Data blocks in, CDM out, and back.

Adapter #40.

INGEST  one ASTERIX data block of category 019 becomes one Entity and one Event per record: every
        Entity first, in record order, and then every Event, in record order.
EGRESS  Entities this adapter made become one data block again, octet for octet. Anything else is
        refused with the missing input named.

Implements the row set in `FORMAT_COVERAGE.md` under "ASTERIX Category 019", read against
SUR.ET1.ST05.2000-STD-18-02 Edition 1.3 (`fixtures/cat019/spec/cat019_pin.json`). The item catalogue
and Table 2 are `cat019_codec.py`; the block, the FSPEC and the round-trip check are
`asterix_frame.py`.

THE ENTITY IS THE MULTILATERATION SYSTEM
----------------------------------------
§4.5.1: a multilateration sensor is "a complex of MLT (transmitter)/receivers and a central
processing system", and §4.5.2: "In the framework of category 019 a System is a Sensor." So a record
is one sensor reporting on itself, and it becomes a `SENSOR` Entity with a `STATUS_CHANGE` Event, as
a category 034 record does. Its remote sensors, tracking processors and reference transponders are
its parts: they are carried under it by the numbers the record gives them and are not Entities,
because no item states where one is or an identity for it outside this system.

ONE NAMESPACE FOR A SAC/SIC PAIR
--------------------------------
`ASTERIX_SAC_SIC`, the name `asterix_cat034.py` and `asterix_cat023.py` use, so the same pair is the
same station through every category. The Event's identity names this category and the message type as
well, so two messages of one station at one instant are two Events.

THE POSITION IS THE REFERENCE POINT'S
-------------------------------------
I019/600 is the "Position of the MLT reference point in WGS-84 Coordinates", the only location the
category states for the system, and it becomes `Entity.position` with source `MANUAL`: a published
site figure is measured by nobody at the moment of the message. It is used for the record that
carries it and kept for no other: a category 020 position in metres from this point stays in metres.

`Position.alt_m` is a height above the ellipsoid. I019/610 is a height above mean sea level, whatever
its structure's heading says ("Height (WGS-84)"), because its definition reads "The height shall use
mean sea level as the zero reference level". I019/620 is the difference between the two, so their sum
is `alt_m` when one record states both, and it is None when it does not.

NOTHING RAISES SEVERITY EXCEPT A MESSAGE TYPE THE EDITION DOES NOT DEFINE
-------------------------------------------------------------------------
I019/550's NOGO is the "Operational Release Status of the System": it governs what a consumer does
with the system's target reports, and this adapter emits none. It is carried, and named in
`severity_basis`, and raises nothing. `asterix_cat034.py` and `asterix_cat023.py` rule the same way
on their own NOGO bits.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

from synapse_cdm import ids, lossless, symbology, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import asterix_frame as frame
from synapse_cdm.adapters.cat019_codec import (CAT019, FORMS, MESSAGE_TYPE_TEXT, NOGO_TEXT,
                                               TRANSPONDER_TEXT, Cat019ParseError, check_table_2,
                                               undulation)
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                  FormatRef, LicenseClass, LimitBasis, LimitKind, Limits,
                                  Maturity, MaturityLevel, Residual, UnknownFields, WireBinding)
from synapse_cdm.models import CDMBase, Entity, Event, Position, SourceId
from synapse_cdm.models import Residual as ResidualBlock

#: This adapter's own system name, for `SourceRef.system`.
SYSTEM = "ASTERIX_CAT019"

#: The source id system of a SAC/SIC pair, shared by the station-reporting ASTERIX adapters here.
STATION_SYSTEM = "ASTERIX_SAC_SIC"


def _position(items: dict) -> tuple[Position | None, dict]:
    """`Entity.position` from I019/600, /610 and /620, and what it rests on."""
    height = items.get("I019/610")
    height_m = FORMS["height"].from_raw(height["height_raw"]) if height else None
    geoid = items.get("I019/620")
    geoid_m = undulation(geoid["undulation_raw"]) if geoid else None
    item = items.get("I019/600")
    basis: dict[str, Any] = {
        "item": "I019/600" if item else None,
        "height_above_mean_sea_level_m": height_m,
        "geoid_undulation_m": geoid_m,
    }
    if item is None:
        basis["reason"] = (
            "the record carries no I019/600. Table 2 makes it optional in two message types and "
            "never present in the third, so its absence is ordinary; a position stated by an "
            "earlier message is not held for this one")
        return None, basis
    lat = FORMS["latitude"].from_raw(item["latitude_raw"])
    lon = FORMS["longitude"].from_raw(item["longitude_raw"])
    for name, value, form in (("latitude", lat, FORMS["latitude"]),
                              ("longitude", lon, FORMS["longitude"])):
        if not form.low <= value <= form.high:
            raise Cat019ParseError(
                f"I019/600 states a {name} of {value!r} degrees and §5.2.8 states the range "
                f"[{form.low!r}, {form.high!r}]. Thirty-two bits at 180/2^30 degrees reach "
                "±360, so the field can carry values the item excludes. Refusing rather than "
                "clamping or wrapping: either would put the system somewhere real")
    alt_m = height_m + geoid_m if height_m is not None and geoid_m is not None else None
    basis.update({
        "lsb_degrees": FORMS["latitude"].lsb,
        "what_it_is": ("the MLT System Reference Point, the one location this category states for "
                       "the system. The receivers and transmitters stand elsewhere and the record "
                       "does not say where"),
        "altitude": (
            "alt_m = I019/610 + I019/620. §5.2.10: the undulation 'is the difference between the "
            "ellipsoidal height and the height above mean sea level'" if alt_m is not None else
            "None: a height above the ellipsoid needs both I019/610 and an I019/620 whose value "
            "the document says how to read, and the record does not state the pair"),
    })
    return Position(lat=lat, lon=lon, alt_m=alt_m, position_source=PositionSource.MANUAL,
                    accuracy_m=None), basis


class AsterixCat019Adapter(Adapter):
    """CAT019 data blocks in, CDM out; Entities of this adapter back out to a data block."""

    name = "cat019"
    version = "1.0.0"
    direction = "bidirectional"
    system = SYSTEM

    metadata = AdapterMetadata(
        id="cat019",
        name="ASTERIX CAT019",
        adapter_version="1.0.0",
        format=FormatRef(name="EUROCONTROL ASTERIX Category 019 — Multilateration System Status "
                              "Messages",
                         version="Edition 1.3"),
        binding=WireBinding.STANDARD,
        direction=Direction.BIDIRECTIONAL,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L4,
            basis="L4 ROUND-TRIP VERIFIED on this repository's own evidence. The harness's "
                  "`translate`, `schema` and `provenance` checks are PASS on every packaged "
                  "fixture (L1 to L3). The `lossless` column rests on the PATH-BOUND LEDGER: "
                  "`MAPPINGS` binds the block envelope and every record of a parsed twin to "
                  "`residual.data` as residual subtrees and the ledger reports no LOST leaf. "
                  "`from_cdm(to_cdm(raw))` reproduces every octet fixture under the declared "
                  "`bytes` tolerance (`ROUNDTRIP_TOLERANCE`), re-encoding every item from its "
                  "decoded fields and comparing it with the octets as read, so `synapse "
                  "conformance run --adapter cat019` computes E = PASS with D on the ledger "
                  "basis. The adapter's own statement of the round-trip claim is "
                  "tests/test_cdm_asterix_cat019_adapter.py::test_every_fixture_round_trips_byte_exactly. "
                  "L5 is NOT declared: the rung above L4 rests on `M` (streaming) being "
                  "inapplicable, and a rung passed vacuously is not a rung declared "
                  "(ARCHITECTURE.md §3.6, rule 4). Every fixture is synthetic and no independent "
                  "implementation has been exercised.",
            external_exercise=None,
        ),
        claim_status=ClaimStatus.VERIFIED,
        claim_external_system=None,
        profiles=[],
        capabilities=Capabilities(
            wire=True,
            directions_exercised=["ingest", "egress"],
            message_types=[
                "ASTERIX data blocks of category 019",
            ],
            limits=Limits(
                max_input_bytes=65535,
                max_depth=None,
                max_objects=None,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_depth":
                        "an ASTERIX data block does not nest: its items are fixed, repeated or "
                        "extended octets",
                    "max_objects":
                        "one record is at least four octets and yields two objects, so the byte "
                        "bound already limits the count; no separate bound is enforced",
                    "max_decompressed_bytes":
                        "this adapter accepts no archived or compressed payload, so there is "
                        "no expansion to bound",
                    "max_parse_seconds":
                        "no wall-clock bound is enforced by this adapter; the decoder is one "
                        "forward pass over an input the byte bound has already limited",
                },
                declared_because={
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.NORMATIVE,
                        source=(
                            "NORMATIVE. §4.8.2 makes LEN 'a two-octet field indicating the total "
                            "length in octets of the Data Block, including the CAT and LEN "
                            "fields', and two octets cannot express more than 65535. The number "
                            "is the standard's and not this repository's."),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time (`adapter.py`, "
                            "`_bind_input_bound`), so the payload is measured and refused "
                            "before any decoder in this module runs"),
                        test="tests/test_cdm_input_bounds.py::test_every_adapter_refuses_one_octet_over_its_declared_bound",
                    ),
                },
            ),
            unknown_fields=UnknownFields.NONE,
            unknown_fields_basis=(
                "ASTERIX is a closed catalogue of data items selected by an FSPEC bitmask: an item "
                "the catalogue does not define cannot be expressed on the wire at all, and a "
                "parsed twin handed in as a dict is re-encoded, re-read and refused if it differs "
                "from what its own octets say, so an added key is a refusal and never a silent "
                "drop"),
        ),
        limitations=[
            "the reference point of I019/600 is used for the record that carries it and handed to "
            "no other: this adapter does not make the Cartesian positions of category 020 usable",
            "Position.alt_m is set only when one record states both I019/610 and an I019/620 "
            "between 0 and 127: the document does not say how a negative undulation is encoded, "
            "so an octet with bit 8 set is carried raw and yields no altitude",
            "remote sensors, tracking processors and reference transponders are carried under the "
            "system's own Entity and are not Entities: no item states a position or an identity "
            "for one outside the system",
            "the system's NOGO status is carried and raises no severity: it governs target reports "
            "this adapter does not read",
            "the Reserved Expansion and Special Purpose fields are carried verbatim and never "
            "interpreted: the pinned document defines the contents of neither",
            "the time of day carries no date: the date comes from the injected clock by the "
            "nearest-midnight rule, so a record received more than twelve hours after it was "
            "stamped is dated wrongly",
            "every packaged fixture is synthetic; no recorded traffic and no other implementation "
            "has been read or exercised",
            "the evidence record for this adapter is not in the distribution: the release pipeline "
            "generates it and attaches it to the GitHub Release of each version. "
            "`evidence.available` is true because every published distribution that carries this "
            "adapter has that Release, and it says nothing about what the wheel contains",
        ],
        limitations_empty_reason=None,
        residual=Residual.STRUCTURED,
        payload_adapter=None,
        constituents=[],
        evidence=Evidence(available=True),
    )

    ROUNDTRIP_TOLERANCE = "bytes"

    #: The whole parsed twin is parked: the block envelope on every Entity and record N on the Nth
    #: object of the output. That is why the Entities are emitted before the Events.
    MAPPINGS = {
        "block": lossless.Mapping("entity:residual.data.block", kind="residual"),
        "records[*]": lossless.Mapping("#[*]:residual.data.record", kind="residual"),
    }

    # ------------------------------------------------------------------ ingest

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One data block -> an Entity per record, then an Event per record, in record order."""
        if isinstance(raw, (bytes, bytearray)):
            parsed = CAT019.parse_block(bytes(raw))
        elif isinstance(raw, dict):
            parsed = CAT019.check_twin(raw)
        else:
            raise Cat019ParseError("a CAT019 payload is a data block (bytes) or its parsed twin "
                                   f"(dict), got {type(raw).__name__}")
        received_at = self.now()
        pairs = [self._translate(record, parsed["block"], received_at)
                 for record in parsed["records"]]
        return [entity for entity, _event in pairs] + [event for _entity, event in pairs]

    def _translate(self, record: dict, block: dict,
                   received_at: _dt.datetime) -> tuple[Entity, Event]:
        items = record["items"]
        table_2 = check_table_2(record)
        source = self.source_ref().model_copy(update={"record_index": record["index"]})
        observed_at, time_basis = frame.observed_at(
            CAT019, "I019/140", items, received_at, form=FORMS["tod"],
            absence=("the record carries no I019/140. The NOTE under Table 2: it 'shall be present "
                     "in every ASTERIX record, except in case of failure of all sources of "
                     "time-stamping', so this is a stated absence and not a defect"),
            range_basis=("§5.2.3 prints no range; its NOTE says the value 'is reset to zero each "
                         "day at midnight', so a day's worth of units is unreachable."))
        status = items.get("I019/550")
        if status is not None:
            time_basis["time_source"] = (
                "I019/550 TSV = 1: the system states its own time source invalid. The time of day "
                "is used as stated, with this beside it" if status["tsv"] else
                "I019/550 TSV = 0: the system states its time source valid")

        station = items["I019/010"]
        external_id = f"{station['sac']:02X}{station['sic']:02X}"
        source_ids = [SourceId(system=STATION_SYSTEM, external_id=external_id)]
        position, position_basis = _position(items)
        message_type = items["I019/000"]["message_type"]

        attributes = self._attributes(items, time_basis)
        attributes["position_basis"] = position_basis
        attributes["table_2_disposition"] = table_2
        entity = Entity(
            source=source,
            source_ids=source_ids,
            entity_id=ids.derive(STATION_SYSTEM, external_id, kind="entity"),
            entity_type=EntityType.SENSOR,
            affiliation=Affiliation.UNKNOWN,
            symbol=symbology.sidc_from_affiliation(Affiliation.UNKNOWN,
                                                   synthetic=self._synthetic),
            position=position,
            kinematics=None,
            attributes=attributes,
            valid_from=observed_at,
            # Never closed: §5.2.4 has a status sent "once every minute", which is a rate and not a
            # statement of when this one stops holding.
            valid_to=None,
            confidence=None,
            residual=ResidualBlock(namespace=self.metadata.format.name,
                                   data={"block": dict(block), "record": record}),
        )
        severity, severity_basis = self._severity(items, message_type)
        event = Event(
            source=source,
            source_ids=source_ids,
            event_id=ids.derive(
                STATION_SYSTEM,
                f"{external_id}|CAT019|{message_type:03d}|{times.render(observed_at)}|"
                f"{record['index']}", kind="event"),
            event_type=EventType.STATUS_CHANGE,
            severity=severity,
            related_entities=[entity.entity_id],
            geometry=None,
            payload={
                "message_type": message_type,
                "message_type_text": MESSAGE_TYPE_TEXT.get(message_type),
                "observed_at_basis": time_basis,
                "severity_basis": severity_basis,
                "record_index": record["index"],
                "record_count": record["record_count"],
            },
            observed_at=observed_at,
            received_at=received_at,
            # The envelope and which record this is. The record itself is on the Entity, once.
            residual=ResidualBlock(namespace=self.metadata.format.name,
                                   data={"block": dict(block), "record_index": record["index"],
                                         "fspec": record["fspec"]}),
        )
        return entity, event

    # ------------------------------------------------------------------ severity

    @staticmethod
    def _severity(items: dict, message_type: int) -> tuple[Severity, dict]:
        """INFO for the three defined message types, ADVISORY for a value the edition leaves out."""
        status = items.get("I019/550") or {}
        carried = []
        if status.get("nogo"):
            carried.append(f"NOGO = {status['nogo']}, {NOGO_TEXT.get(status['nogo'], 'undefined')!r}")
        carried += [text for key, text in (("ovl", "OVL = 1, 'Overload'"),
                                           ("tsv", "TSV = 1, time source 'invalid'"),
                                           ("ttf", "TTF = 1, 'Test Target Failure'"))
                    if status.get(key)]
        basis: dict[str, Any] = {
            "carried_and_not_raised": carried,
            "why_not_raised": (
                "§5.2.4 calls NOGO the 'Operational Release Status of the System'. It governs what "
                "a consumer does with the system's target reports, and this record is none of "
                "them; the other bits are the system describing its own parts"),
        }
        if message_type in MESSAGE_TYPE_TEXT:
            basis["basis"] = ("INFO: a start of cycle, a periodic status and an event-triggered "
                              "status are each the system saying what it is doing, and the message "
                              "type itself is not an alarm")
            return Severity.INFO, basis
        basis["basis"] = (
            f"ADVISORY: NOTE 3 of §5.2.1 standardises message types 001 to 003 and this record "
            f"states {message_type:03d}. INFO would say the message is understood and ordinary and "
            "WARNING would make an alarm of an unknown, so it takes the value that keeps it "
            "visible and claims neither")
        return Severity.ADVISORY, basis

    # ------------------------------------------------------------------ attributes

    def _attributes(self, items: dict, time_basis: dict) -> dict:
        """What the CDM has no field for, in units, with the reason it is here and not there.

        Every item as decoded, every spare bit and the octets themselves are in
        `Entity.residual.data.record`; nothing here is the only copy of anything.
        """
        out: dict[str, Any] = {}
        unavailable: list[str] = []
        unresolved: dict[str, Any] = {}
        if time_basis["item"] is None:
            unavailable.append("I019/140 (the record states no time of day)")
        station = items["I019/010"]
        message_type = items["I019/000"]["message_type"]
        out["data_source"] = {
            "sac": station["sac"], "sic": station["sic"],
            "basis": ("I019/010, 'Identification of the system from which the data is received'. "
                      "The system is the object, so the pair is its SourceId"),
        }
        out["message_type"] = {"raw": message_type, "text": MESSAGE_TYPE_TEXT.get(message_type)}
        if message_type not in MESSAGE_TYPE_TEXT:
            unresolved["I019/000 Message Type"] = {
                "raw": message_type,
                "reason": ("§5.2.1 NOTE 3 standardises 001 to 003, and NOTE 2 reserves every value "
                           "'for common standard use', so this is a value the edition does not "
                           "define and not a private one. Table 2 has no column for it and none "
                           "was applied"),
            }
        out["affiliation_basis"] = "UNKNOWN, always: a status message states no allegiance"
        out["integrity_basis"] = (
            "ASTERIX carries no checksum at any level. What passed is the structure: LEN matched "
            "the buffer, the records tiled it, every FSPEC bit named a defined item, every item "
            "ended inside the block and the mandatory items were present. A bit flipped inside a "
            "fixed-length field passes all of that")
        self._system_status(items, out, unresolved)
        self._parts(items, out, unresolved)
        geoid = items.get("I019/620")
        if geoid is not None and undulation(geoid["undulation_raw"]) is None:
            unresolved["I019/620 WGS-84 Undulation"] = {
                "raw": geoid["undulation_raw"],
                "reason": ("bit 8 is set, §5.2.10 gives 'Range= +/- 127 m' and not how a negative "
                           "value is written, and two's complement and sign-and-magnitude give "
                           "different metres for this octet"),
            }
        for ref, key in (("RE", "reserved_expansion_field"), ("SP", "special_purpose_field")):
            if ref in items:
                out[key] = {"contents": items[ref]["contents"], "basis": (
                    "carried verbatim and never interpreted: §5.3 Table 3 gives the field an FRN "
                    "and this document defines none of its contents")}
        out["unavailable_fields"] = sorted(unavailable)
        out["unresolved_raw"] = unresolved
        return out

    @staticmethod
    def _system_status(items: dict, out: dict, unresolved: dict) -> None:
        status = items.get("I019/550")
        if status is None:
            return
        out["system_status"] = {
            "operational_release_status": {"raw": status["nogo"],
                                           "text": NOGO_TEXT.get(status["nogo"])},
            "overload": bool(status["ovl"]),
            "time_source_valid": not status["tsv"],
            "test_target_operative": not status["ttf"],
        }
        if status["nogo"] not in NOGO_TEXT:
            unresolved["I019/550 NOGO"] = {
                "raw": status["nogo"], "reason": "§5.2.4 prints this value as 'undefined'"}

    @staticmethod
    def _parts(items: dict, out: dict, unresolved: dict) -> None:
        """I019/551, /552 and /553: the parts of the system, by the numbers the record gives them."""
        processors = items.get("I019/551")
        if processors is not None:
            out["tracking_processors"] = [
                {"number": n, "used": bool(p["exec"] or p["good"]),
                 "role": ("Exec" if p["exec"] else "Standby") if p["exec"] or p["good"] else None,
                 "status": ("Good" if p["good"] else "Faulted") if p["exec"] or p["good"] else None}
                for n, p in enumerate(processors["processors"], 1)]
            out["tracking_processors_basis"] = (
                "§5.2.5: 'Both Bits of one TP set to zero means, that this TP is not used in the "
                "system', so a faulted standby processor and an unused one are the same two bits "
                "and are read as the note says")
        sensors = items.get("I019/552")
        if sensors is not None:
            out["remote_sensors"] = [
                {"rs_identification": s["rs_identification"],
                 "receiver_1090_mhz": bool(s["receiver_1090"]),
                 "transmitter_1030_mhz": bool(s["transmitter_1030"]),
                 "transmitter_1090_mhz": bool(s["transmitter_1090"]),
                 "status": "Good" if s["good"] else "Faulted",
                 "operational": "Online" if s["online"] else "Offline"}
                for s in sensors["sensors"]]
        transponders = items.get("I019/553")
        if transponders is not None:
            states = [state for octet in transponders["octets"]
                      for state in (octet["first"], octet["second"])]
            out["reference_transponders"] = [
                {"number": n, "raw": raw, "text": TRANSPONDER_TEXT.get(raw)}
                for n, raw in enumerate(states, 1)]
            blank = [n for n, raw in enumerate(states, 1) if raw not in TRANSPONDER_TEXT]
            if blank:
                unresolved["I019/553 status 00"] = {
                    "transponders": blank,
                    "reason": ("§5.2.7 prints the value 00 with no text beside it. An octet holds "
                               "two transponders, so an odd number of them leaves a last half that "
                               "names none, and the document does not say that 00 marks it")}

    # ------------------------------------------------------------------ egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """Entities this adapter made -> one CAT019 data block, in the order given.

        The octets come from the decoded record in `residual`, never from the CDM view: a latitude
        in degrees is a one-way reading, and re-deriving the field from it would hide a conversion
        defect in both directions at once. An Entity whose position no longer says what its record
        says is refused, because emitting the record would discard the change silently.
        """
        entities = [obj for obj in objects if isinstance(obj, Entity)]
        if not entities:
            raise Cat019ParseError(
                f"nothing to emit: {len(objects)} object(s) and no Entity among them. A Track or "
                "an Event carries no SAC/SIC and no message type, and Table 2 requires both in "
                "every record")
        return CAT019.build_block([self._record(entity) for entity in entities])

    def _record(self, entity: Entity) -> dict:
        data = entity.residual.data if entity.residual is not None else {}
        record = data.get("record")
        if entity.source.adapter != self.name or not isinstance(record, dict) \
                or not {"items", "fspec"} <= set(record):
            raise Cat019ParseError(
                f"Entity {entity.entity_id} did not come from this adapter (source.adapter is "
                f"{entity.source.adapter!r}) or no longer carries its record in residual.data. "
                "There is no SAC/SIC and no message type to write, and Table 2 requires both in "
                "every record")
        if _position(record["items"])[0] != entity.position:
            raise Cat019ParseError(
                f"Entity {entity.entity_id} states a position that its own record does not. The "
                "record is what egress writes, so emitting it would discard the change without a "
                "word, and re-encoding the CDM position would state octets nobody sent")
        return record
