"""ASTERIX Category 065 — SDPS Service Status Reports. Data blocks in, CDM out, and back.

Adapter #43.

INGEST  one ASTERIX data block of category 065 becomes one Entity and one Event per record: every
        Entity first, in record order, and then every Event, in record order.
EGRESS  Entities this adapter made become one data block again, octet for octet. Anything else is
        refused with the missing input named.

Implements the row set in `FORMAT_COVERAGE.md` under "ASTERIX Category 065", read against
EUROCONTROL-SPEC-0149-15 Edition 1.6 (`fixtures/cat065/spec/cat065_pin.json`). The item catalogue is
`cat065_codec.py`; the block, the FSPEC and the round-trip check are `asterix_frame.py`.

THE ENTITY IS THE PROCESSING SYSTEM
-----------------------------------
I065/010 is the "SDPS sending the data", and all three message types are about it or a service it
provides. It has the `ASTERIX_SAC_SIC` identity every ASTERIX station here has, so the system that
category 063 names as a sender is the same external identifier. Its type is UNKNOWN: it senses
nothing, and the CDM has no member for a system that processes.

THE SERVICE IS CARRIED AND IS NOT AN ENTITY
-------------------------------------------
§5.2.3: the number "is allocated by the SDPS". It means nothing without the system, and nothing else
in the category describes it. It is in the payload and is part of the Event's identity.

WHAT RAISES SEVERITY
--------------------
The Service Status Report, by the reasoning `asterix_cat023.py` states for a ground station's
service: not running and not by choice is CRITICAL, impaired or stopped by an operator is WARNING,
running is INFO, undefined is ADVISORY. `REPORT_SEVERITY` holds one row for each of the sixteen
values with its reason. The NOGO status of a type 001 message is carried and raises nothing, the
ruling every other category here makes on that field.

WHAT IS NOT DONE FOR CATEGORY 062
---------------------------------
`asterix_cat062.py` refuses a reference point learned from a category 065 block, because it would be
state carried from one payload to another. This adapter offers it none.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

from synapse_cdm import ids, lossless, symbology, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import asterix_frame as frame
from synapse_cdm.adapters.cat065_codec import (CAT065, FORMS, MESSAGE_TYPE_TEXT, NOGO_TEXT,
                                               PSS_TEXT, REPORT_TEXT, Cat065ParseError,
                                               check_item_table)
from synapse_cdm.enums import Affiliation, EntityType, EventType, Severity
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                  FormatRef, LicenseClass, LimitBasis, LimitKind, Limits,
                                  Maturity, MaturityLevel, Residual, UnknownFields, WireBinding)
from synapse_cdm.models import CDMBase, Entity, Event, SourceId
from synapse_cdm.models import Residual as ResidualBlock

#: This adapter's own system name, for `SourceRef.system`.
SYSTEM = "ASTERIX_CAT065"

#: The source id system of a SAC/SIC pair, shared by the station-reporting ASTERIX adapters here.
STATION_SYSTEM = "ASTERIX_SAC_SIC"

_RUNS = "the service runs"
_IMPAIRED = "the service runs with less than it should have"
_STOPPED = ("a consumer is not receiving the service, by an operator's act, so neither routine nor a "
            "failure")

#: I065/050 REPORT to a severity and the reason for it, one row per value §5.2.7 defines.
REPORT_SEVERITY: dict[int, tuple[Severity, str]] = {
    1: (Severity.WARNING, _IMPAIRED),
    2: (Severity.INFO, _RUNS),
    3: (Severity.WARNING, "a radar the service uses is lost and the service is not said to be"),
    4: (Severity.WARNING, _STOPPED),
    5: (Severity.CRITICAL, "a consumer is not receiving the service, and not by an operator's act"),
    6: (Severity.WARNING, "the service is still not running, and can be restarted"),
    7: (Severity.WARNING, _STOPPED),
    8: (Severity.WARNING, "a radar the service uses is lost and the service is not said to be"),
    9: (Severity.INFO, _RUNS),
    10: (Severity.INFO, "a radar the service uses returns"),
    11: (Severity.WARNING, _IMPAIRED),
    12: (Severity.WARNING, "the link to an adjacent unit is lost and the service is not said to be"),
    13: (Severity.INFO, _RUNS),
    14: (Severity.ADVISORY, "the service runs, on its backup radar"),
    15: (Severity.INFO, _RUNS),
    16: (Severity.CRITICAL, "no radar is left to the service"),
}


class AsterixCat065Adapter(Adapter):
    """CAT065 data blocks in, CDM out; Entities of this adapter back out to a data block."""

    name = "cat065"
    version = "1.0.0"
    direction = "bidirectional"
    system = SYSTEM

    metadata = AdapterMetadata(
        id="cat065",
        name="ASTERIX CAT065",
        adapter_version="1.0.0",
        format=FormatRef(name="EUROCONTROL ASTERIX Category 065 — SDPS Service Status Reports",
                         version="Edition 1.6"),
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
                  "conformance run --adapter cat065` computes E = PASS with D on the ledger "
                  "basis. The adapter's own statement of the round-trip claim is "
                  "tests/test_cdm_asterix_cat065_adapter.py::test_every_fixture_round_trips_byte_exactly. "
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
                "ASTERIX data blocks of category 065",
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
                            "NORMATIVE. §4.4 makes LEN 'a two-octet field indicating the "
                            "total length in octets of the Data Block, including the CAT and LEN "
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
            "the Entity's type is UNKNOWN: the CDM's entity types have no member for a data "
            "processing system",
            "a service is carried under the system that provides it and is not an Entity: the "
            "category gives it a number and no identity of its own",
            "nothing here is handed to category 062: the reference point some systems put in the "
            "Reserved Expansion Field is not read",
            "whether the track numbers were restarted is not stated by one record: the indication "
            "is a toggle and needs the message before it",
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
            parsed = CAT065.parse_block(bytes(raw))
        elif isinstance(raw, dict):
            parsed = CAT065.check_twin(raw)
        else:
            raise Cat065ParseError("a CAT065 payload is a data block (bytes) or its parsed twin "
                                   f"(dict), got {type(raw).__name__}")
        received_at = self.now()
        pairs = [self._translate(record, parsed["block"], received_at)
                 for record in parsed["records"]]
        return [entity for entity, _event in pairs] + [event for _entity, event in pairs]

    def _translate(self, record: dict, block: dict,
                   received_at: _dt.datetime) -> tuple[Entity, Event]:
        items = record["items"]
        table = check_item_table(record)
        source = self.source_ref().model_copy(update={"record_index": record["index"]})
        observed_at, time_basis = frame.observed_at(
            CAT065, "I065/030", items, received_at, form=FORMS["tod"],
            absence=("the record carries no I065/030 and states a message type outside the three "
                     "the §5.2.1 table has a column for, so no rule here makes the item mandatory"),
            range_basis=("§5.2.5 prints no range; its NOTE says the value 'is reset to zero at "
                         "every midnight', so a day's worth of units is unreachable."))
        status = items.get("I065/040")
        if status is not None:
            time_basis["time_source"] = (
                "I065/040 TSV = 1, 'Invalid Time Source'. The time of day is used as stated, with "
                "this beside it" if status["tsv"] else "I065/040 TSV = 0, 'Default'")

        system = items["I065/010"]
        external_id = f"{system['sac']:02X}{system['sic']:02X}"
        source_ids = [SourceId(system=STATION_SYSTEM, external_id=external_id)]
        message_type = items["I065/000"]["message_type"]
        service = (items.get("I065/015") or {}).get("service_identification")
        batch = (items.get("I065/020") or {}).get("batch_number")
        report = (items.get("I065/050") or {}).get("report")

        entity = Entity(
            source=source,
            source_ids=source_ids,
            entity_id=ids.derive(STATION_SYSTEM, external_id, kind="entity"),
            entity_type=EntityType.UNKNOWN,
            affiliation=Affiliation.UNKNOWN,
            symbol=symbology.sidc_from_affiliation(Affiliation.UNKNOWN,
                                                   synthetic=self._synthetic),
            position=None,
            kinematics=None,
            attributes=self._attributes(items, table),
            valid_from=observed_at,
            # Never closed: no item says when a reported status stops holding.
            valid_to=None,
            confidence=None,
            residual=ResidualBlock(namespace=self.metadata.format.name,
                                   data={"block": dict(block), "record": record}),
        )
        severity, severity_basis = self._severity(message_type, report, status)
        stated = [external_id, "CAT065", f"{message_type:03d}",
                  *("-" if value is None else str(value) for value in (service, batch, report)),
                  times.render(observed_at), str(record["index"])]
        event = Event(
            source=source,
            source_ids=source_ids,
            event_id=ids.derive(STATION_SYSTEM, "|".join(stated), kind="event"),
            event_type=EventType.STATUS_CHANGE,
            severity=severity,
            related_entities=[entity.entity_id],
            geometry=None,
            payload={
                "message_type": message_type,
                "message_type_text": MESSAGE_TYPE_TEXT.get(message_type),
                "service_identification": service,
                "batch_number": batch,
                "service_report": None if report is None else {
                    "raw": report, "text": REPORT_TEXT.get(report)},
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
    def _severity(message_type: int, report: int | None,
                  status: dict | None) -> tuple[Severity, dict]:
        """The report's own row, INFO for the other two message types, ADVISORY for an undefined
        value of either."""
        status = status or {}
        carried = []
        if status.get("nogo"):
            carried.append(f"NOGO = {status['nogo']}, {NOGO_TEXT[status['nogo']]!r}")
        carried += [text for key, text in (("ovl", "OVL = 1, 'Overload'"),
                                           ("tsv", "TSV = 1, 'Invalid Time Source'"))
                    if status.get(key)]
        basis: dict[str, Any] = {
            "carried_and_not_raised": carried,
            "why_not_raised": (
                "I065/040 is the system describing itself. NOGO governs what a consumer does with "
                "the system's track reports, and this record is none of them"),
        }
        if message_type not in MESSAGE_TYPE_TEXT:
            basis["basis"] = (
                f"ADVISORY: NOTE 2 of §5.2.1 standardises message types 001 to 003 and this record "
                f"states {message_type:03d}. INFO would call it ordinary and WARNING would make an "
                "alarm of an unknown")
            return Severity.ADVISORY, basis
        if message_type != 3:
            basis["basis"] = ("INFO: a system status and an end of batch are each the system saying "
                              "what it is doing")
            return Severity.INFO, basis
        severity, reason = REPORT_SEVERITY.get(report, (
            Severity.ADVISORY, "§5.2.7 defines the values 1 to 16 and this is none of them"))
        basis["basis"] = f"{severity.value}: I065/050 REPORT = {report}: {reason}"
        return severity, basis

    # ------------------------------------------------------------------ attributes

    @staticmethod
    def _attributes(items: dict, table: dict | None) -> dict:
        """What the CDM has no field for, with the reason it is here and not there.

        Every item as decoded, every spare bit and the octets themselves are in
        `Entity.residual.data.record`; nothing here is the only copy of anything.
        """
        out: dict[str, Any] = {}
        unresolved: dict[str, Any] = {}
        system = items["I065/010"]
        message_type = items["I065/000"]["message_type"]
        out["data_source_identifier"] = {
            "sac": system["sac"], "sic": system["sic"],
            "basis": "I065/010, 'Identification of the SDPS sending the data'"}
        out["entity_type_basis"] = (
            "UNKNOWN: the object is a surveillance data processing system. It is no sensor, and no "
            "member of the CDM's entity types means one")
        out["affiliation_basis"] = "UNKNOWN, always: a status report states no allegiance"
        out["integrity_basis"] = (
            "ASTERIX carries no checksum at any level. What passed is the structure: LEN matched "
            "the buffer, the records tiled it, every FSPEC bit named a defined item, every item "
            "ended inside the block and the mandatory items were present. A bit flipped inside a "
            "fixed-length field passes all of that")
        out["message_type"] = {"raw": message_type, "text": MESSAGE_TYPE_TEXT.get(message_type)}
        if message_type not in MESSAGE_TYPE_TEXT:
            unresolved["I065/000 Message Type"] = {
                "raw": message_type,
                "reason": ("NOTE 2 of §5.2.1 standardises 001 to 003. No column of the item table "
                           "applies, so none was applied")}
        if "I065/015" in items:
            out["service_identification"] = {
                "raw": items["I065/015"]["service_identification"],
                "basis": "I065/015. NOTE: 'the service identification is allocated by the SDPS'"}
        if "I065/020" in items:
            out["batch_number"] = {
                "raw": items["I065/020"]["batch_number"],
                "basis": ("I065/020: from 0 to N-1, N 'being the number of batches used to make one "
                          "complete processing cycle'. No item states N")}
        status = items.get("I065/040")
        if status is not None:
            out["system_status"] = {
                "operational_release": {"raw": status["nogo"], "text": NOGO_TEXT[status["nogo"]]},
                "overload": bool(status["ovl"]),
                "time_source_invalid": bool(status["tsv"]),
                "processing_system_selected": {"raw": status["pss"],
                                               "text": PSS_TEXT[status["pss"]]},
                "track_renumbering": {
                    "raw": status["sttn"],
                    "basis": ("§5.2.6 NOTE: 'a toggle bit that changes its value whenever the SDPS "
                              "system starts re-numbering its tracks'. One record cannot show a "
                              "change, so nothing is claimed from it")}}
        if "I065/050" in items:
            report = items["I065/050"]["report"]
            out["service_report"] = {"raw": report, "text": REPORT_TEXT.get(report)}
            if report not in REPORT_TEXT:
                unresolved["I065/050 REPORT"] = {
                    "raw": report, "reason": "§5.2.7 defines the values 1 to 16"}
        for ref, key in (("RE", "reserved_expansion_field"), ("SP", "special_purpose_field")):
            if ref in items:
                out[key] = {"contents": items[ref]["contents"], "basis": (
                    "carried verbatim and never interpreted: §5.3 Table 1 gives the field an FRN "
                    "and this document defines none of its contents")}
        out["item_table_disposition"] = table
        out["unresolved_raw"] = unresolved
        out["unavailable_fields"] = ["position (the category has no position item)"]
        return out

    # ------------------------------------------------------------------ egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """Entities this adapter made -> one CAT065 data block, in the order given.

        The octets come from the decoded record in `residual`, never from the CDM view.
        """
        entities = [obj for obj in objects if isinstance(obj, Entity)]
        if not entities:
            raise Cat065ParseError(
                f"nothing to emit: {len(objects)} object(s) and no Entity among them. A Track or "
                "an Event carries no source identifier and no message type, and every record "
                "needs both")
        return CAT065.build_block([self._record(entity) for entity in entities])

    def _record(self, entity: Entity) -> dict:
        data = entity.residual.data if entity.residual is not None else {}
        record = data.get("record")
        if entity.source.adapter != self.name or not isinstance(record, dict) \
                or not {"items", "fspec"} <= set(record):
            raise Cat065ParseError(
                f"Entity {entity.entity_id} did not come from this adapter (source.adapter is "
                f"{entity.source.adapter!r}) or no longer carries its record in residual.data. "
                "There is no message type and no service identification to write, and every "
                "message needs both")
        if entity.position is not None:
            raise Cat065ParseError(
                f"Entity {entity.entity_id} states a position and category 065 has no item for "
                "one, so emitting its record would discard the position without a word")
        return record
