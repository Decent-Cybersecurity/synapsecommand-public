"""ASTERIX Category 063 — Sensor Status Reports of an SDPS. Data blocks in, CDM out, and back.

Adapter #42.

INGEST  one ASTERIX data block of category 063 becomes one Entity and one Event per record: every
        Entity first, in record order, and then every Event, in record order.
EGRESS  Entities this adapter made become one data block again, octet for octet. Anything else is
        refused with the missing input named.

Implements the row set in `FORMAT_COVERAGE.md` under "ASTERIX Category 063", read against
EUROCONTROL-SPEC-0149-10 Edition 1.7 (`fixtures/cat063/spec/cat063_pin.json`). The item catalogue is
`cat063_codec.py`; the block, the FSPEC and the round-trip check are `asterix_frame.py`.

THE ENTITY IS THE SENSOR REPORTED ON, NOT THE SYSTEM REPORTING
--------------------------------------------------------------
Every record names two systems. I063/010 is the surveillance data processing system (SDPS) that sends
it and I063/050 is "the Sensor to which the provided information are related". §4.1: "One message
reports the status for one sensor/SDPS." The sensor is the subject, so it is the Entity, under
`ASTERIX_SAC_SIC`, the name the category 034, 023 and 019 stations use: one pair is one station,
whether it reports on itself or a processing system reports on it. The sender is carried beside it
and is part of the Event's identity, so two processing systems reporting on one sensor are two Events
about one Entity.

WHOSE STATUS IT IS
------------------
§5.2.5's NOTES split the item in two. CON is "derived by the SDPS, is implementation dependent and
shall be described in the ICD". The GO bits, the system bits, TTF and SPO come from the sensor's own
service messages "and are only relevant for operational sensors (i.e. CON = 0)". So with any other
CON the bits are carried as read and marked as not relevant, and none of them is acted on.

WHAT RAISES SEVERITY
--------------------
One statement: SPO populated and set, "Potential spoofing attack", from a sensor whose CON is 0. It is
the bit `asterix_cat023.py` raises to WARNING when a ground station states it of itself, and this is
the same statement passed on. It is not `GNSS_INTERFERENCE`, for that adapter's reason. Everything
else is INFO with the bits named: CON because the document makes its meaning a matter for another
document, and the GO bits because `asterix_cat034.py` rules the same way on a radar's own.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

from synapse_cdm import ids, lossless, symbology, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import asterix_frame as frame
from synapse_cdm.adapters.cat063_codec import (CAT063, CON_TEXT, FORMS, GO_BITS, SPO_TEXT,
                                               SYSTEM_BITS, TTF_TEXT, Cat063ParseError, populated)
from synapse_cdm.enums import Affiliation, EntityType, EventType, Severity
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                  FormatRef, LicenseClass, LimitBasis, LimitKind, Limits,
                                  Maturity, MaturityLevel, Residual, UnknownFields, WireBinding)
from synapse_cdm.models import CDMBase, Entity, Event, SourceId
from synapse_cdm.models import Residual as ResidualBlock

#: This adapter's own system name, for `SourceRef.system`.
SYSTEM = "ASTERIX_CAT063"

#: The source id system of a SAC/SIC pair, shared by the station-reporting ASTERIX adapters here.
STATION_SYSTEM = "ASTERIX_SAC_SIC"

#: The bias items, by the field each states and the form that reads it.
_BIASES = (
    ("I063/070", "time_stamping_bias", "time_stamping_bias_ms"),
    ("I063/080", "ssr_range_gain", "ssr_range_gain"),
    ("I063/080", "ssr_range_bias", "ssr_range_bias_nm"),
    ("I063/081", "ssr_azimuth_bias", "ssr_azimuth_bias_deg"),
    ("I063/090", "psr_range_gain", "psr_range_gain"),
    ("I063/090", "psr_range_bias", "psr_range_bias_nm"),
    ("I063/091", "psr_azimuth_bias", "psr_azimuth_bias_deg"),
    ("I063/092", "psr_elevation_bias", "psr_elevation_bias_deg"),
)


def _pair(item: dict) -> str:
    return f"{item['sac']:02X}{item['sic']:02X}"


class AsterixCat063Adapter(Adapter):
    """CAT063 data blocks in, CDM out; Entities of this adapter back out to a data block."""

    name = "cat063"
    version = "1.0.0"
    direction = "bidirectional"
    system = SYSTEM

    metadata = AdapterMetadata(
        id="cat063",
        name="ASTERIX CAT063",
        adapter_version="1.0.0",
        format=FormatRef(name="EUROCONTROL ASTERIX Category 063 — Sensor Status Reports",
                         version="Edition 1.7"),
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
                  "conformance run --adapter cat063` computes E = PASS with D on the ledger "
                  "basis. The adapter's own statement of the round-trip claim is "
                  "tests/test_cdm_asterix_cat063_adapter.py::test_every_fixture_round_trips_byte_exactly. "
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
                "ASTERIX data blocks of category 063",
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
                        "one record is at least eight octets and yields two objects, so the byte "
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
            "the Entity is always a SENSOR: §4.1 lets a record report on another processing "
            "system, and only the Reserved Expansion Field, which is not read, tells the two apart",
            "the sensor's biases are stated in their own units and applied to nothing: this "
            "adapter corrects no position of another category",
            "the connection status is carried and raises no severity: §5.2.5 calls it "
            "implementation dependent",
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
            parsed = CAT063.parse_block(bytes(raw))
        elif isinstance(raw, dict):
            parsed = CAT063.check_twin(raw)
        else:
            raise Cat063ParseError("a CAT063 payload is a data block (bytes) or its parsed twin "
                                   f"(dict), got {type(raw).__name__}")
        received_at = self.now()
        pairs = [self._translate(record, parsed["block"], received_at)
                 for record in parsed["records"]]
        return [entity for entity, _event in pairs] + [event for _entity, event in pairs]

    def _translate(self, record: dict, block: dict,
                   received_at: _dt.datetime) -> tuple[Entity, Event]:
        items = record["items"]
        source = self.source_ref().model_copy(update={"record_index": record["index"]})
        observed_at, time_basis = frame.observed_at(
            CAT063, "I063/030", items, received_at, form=FORMS["tod"],
            absence="unreachable: §5.2.3 makes the item mandatory and a record without it is refused",
            range_basis=("§5.2.3 prints no range; its NOTE says the value 'is reset to zero at "
                         "every midnight', so a day's worth of units is unreachable."))
        sensor, sender = _pair(items["I063/050"]), _pair(items["I063/010"])
        service = (items.get("I063/015") or {}).get("service_identification")
        source_ids = [SourceId(system=STATION_SYSTEM, external_id=sensor)]

        entity = Entity(
            source=source,
            source_ids=source_ids,
            entity_id=ids.derive(STATION_SYSTEM, sensor, kind="entity"),
            entity_type=EntityType.SENSOR,
            affiliation=Affiliation.UNKNOWN,
            symbol=symbology.sidc_from_affiliation(Affiliation.UNKNOWN,
                                                   synthetic=self._synthetic),
            position=None,
            kinematics=None,
            attributes=self._attributes(items, service),
            valid_from=observed_at,
            # Never closed: no item says when a reported status stops holding.
            valid_to=None,
            confidence=None,
            residual=ResidualBlock(namespace=self.metadata.format.name,
                                   data={"block": dict(block), "record": record}),
        )
        severity, severity_basis = self._severity(items.get("I063/060"))
        event = Event(
            source=source,
            source_ids=source_ids,
            event_id=ids.derive(
                STATION_SYSTEM,
                f"{sensor}|CAT063|{sender}|{'-' if service is None else service}|"
                f"{times.render(observed_at)}|{record['index']}", kind="event"),
            event_type=EventType.STATUS_CHANGE,
            severity=severity,
            related_entities=[entity.entity_id],
            geometry=None,
            payload={
                "reported_by": sender,
                "service_identification": service,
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
    def _severity(status: dict | None) -> tuple[Severity, dict]:
        """INFO, and WARNING for a spoofing indication from a sensor the SDPS calls operational."""
        if status is None:
            return Severity.INFO, {
                "raised_by": None, "carried_and_not_raised": [],
                "basis": "INFO: the record carries no I063/060, which §5.2.5 makes optional"}
        first = status["first_part"]
        relevant = first["con"] == 0
        extension = status.get("first_extension") or {}
        second = status.get("second_extension") or {}
        spoofing = populated(second.get("spo_populated", 0), second.get("spo_value", 0))
        raised = relevant and spoofing == 1
        carried = [f"CON = {first['con']}, {CON_TEXT[first['con']]!r}"] if first["con"] else []
        carried += [f"{name.upper()} = 1, '{text} NOGO'" for name, text in GO_BITS if first[name]]
        carried += [f"{name.upper()} = 1, {text!r}" for name, _zero, text in SYSTEM_BITS
                    if extension.get(name)]
        if populated(second.get("ttf_populated", 0), second.get("ttf_value", 0)) == 1:
            carried.append(f"TTF = 1, {TTF_TEXT[1]!r}")
        if spoofing == 1 and not raised:
            carried.append(f"SPO = 1, {SPO_TEXT[1]!r}, not relevant while CON is not 0")
        basis: dict[str, Any] = {
            "raised_by": None,
            "carried_and_not_raised": carried,
            "basis": (
                "what is carried raises nothing. §5.2.5 NOTE 1: CON 'is derived by the SDPS, is "
                "implementation dependent and shall be described in the ICD', so grading it would "
                "grade a meaning this record does not state. The other bits are a sensor "
                "describing its own parts"),
        }
        if raised:
            basis["raised_by"] = {
                "item": "I063/060 SPO", "text": SPO_TEXT[1],
                "reason": (
                    "WARNING: a sensor the SDPS calls operational states an attack on itself, "
                    "which is neither routine nor an emergency in progress. The grade "
                    "asterix_cat023.py gives the same statement. Not EventType.GNSS_INTERFERENCE: "
                    "the document does not say what was spoofed, and that member's payload states "
                    "a band and a signal strength nobody gave")}
        return (Severity.WARNING if raised else Severity.INFO), basis

    # ------------------------------------------------------------------ attributes

    def _attributes(self, items: dict, service: int | None) -> dict:
        """What the CDM has no field for, in units, with the reason it is here and not there.

        Every item as decoded, every spare bit and the octets themselves are in
        `Entity.residual.data.record`; nothing here is the only copy of anything.
        """
        out: dict[str, Any] = {}
        unavailable = ["position (the category has no position item)"]
        sensor, sender = items["I063/050"], items["I063/010"]
        out["sensor_identifier"] = {
            "sac": sensor["sac"], "sic": sensor["sic"],
            "basis": ("I063/050, 'Identification of the Sensor to which the provided information "
                      "are related'. The sensor is the object, so the pair is its SourceId"),
        }
        out["data_source"] = {
            "sac": sender["sac"], "sic": sender["sic"],
            "basis": ("I063/010, 'Identification of the SDPS sending the data'. It names who "
                      "reports and not what is reported on, so it is not a SourceId"),
        }
        out["entity_type_basis"] = (
            "SENSOR. §4.1 also allows the pair to name another SDPS whose tracks are an input, and "
            "says such a record needs the Reserved Expansion Field; this document does not define "
            "that field's contents, so the two cases are not told apart here")
        if service is not None:
            out["service_identification"] = {
                "raw": service,
                "basis": "I063/015. NOTE: 'The service identification is allocated by the SDPS'"}
        out["affiliation_basis"] = "UNKNOWN, always: a status report states no allegiance"
        out["integrity_basis"] = (
            "ASTERIX carries no checksum at any level. What passed is the structure: LEN matched "
            "the buffer, the records tiled it, every FSPEC bit named a defined item, every item "
            "ended inside the block and the mandatory items were present. A bit flipped inside a "
            "fixed-length field passes all of that")
        if "I063/060" in items:
            out["sensor_status"] = self._status(items["I063/060"])
        else:
            unavailable.append("I063/060 (the record states no configuration and no status)")
        biases = {key: FORMS[form].from_raw(items[ref][f"{form}_raw"])
                  for ref, form, key in _BIASES if ref in items}
        if biases:
            out["registration_biases"] = {
                **biases,
                "basis": (
                    "two's complement, in the units each item states. NOTES to §5.2.7 to §5.2.10: "
                    "corrected range = (measured - bias) / (1 + gain) and corrected azimuth = "
                    "measured - bias. They describe how the SDPS corrects this sensor's plots and "
                    "are applied to nothing here"),
            }
        for ref, key in (("RE", "reserved_expansion_field"), ("SP", "special_purpose_field")):
            if ref in items:
                out[key] = {"contents": items[ref]["contents"], "basis": (
                    "carried verbatim and never interpreted: §5.3 Table 1 gives the field an FRN "
                    "and this document defines none of its contents")}
        out["unavailable_fields"] = sorted(unavailable)
        return out

    @staticmethod
    def _status(status: dict) -> dict:
        first = status["first_part"]
        out: dict[str, Any] = {
            "connection": {"raw": first["con"], "text": CON_TEXT[first["con"]]},
            "sensor_statements_relevant": first["con"] == 0,
            "sensor_statements_basis": (
                "§5.2.5 NOTE 2: the bits below 'are derived from the monosensor service message "
                "categories and are only relevant for operational sensors (i.e. CON = 0)'"),
            "go": {text: not first[name] for name, text in GO_BITS},
        }
        extension = status.get("first_extension")
        if extension is not None:
            out["system"] = {name: {"raw": extension[name],
                                    "text": one if extension[name] else zero}
                             for name, zero, one in SYSTEM_BITS}
            out["system"]["tsv"]["about"] = (
                "the sensor's time source. I063/030 is the SDPS's own stamp and does not rest on it")
        second = status.get("second_extension")
        if second is not None:
            for key, name, texts in (("test_target", "ttf", TTF_TEXT),
                                     ("spoofing", "spo", SPO_TEXT)):
                value = populated(second[f"{name}_populated"], second[f"{name}_value"])
                out[key] = {"populated": bool(second[f"{name}_populated"]),
                            "text": None if value is None else texts[value]}
        return out

    # ------------------------------------------------------------------ egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """Entities this adapter made -> one CAT063 data block, in the order given.

        The octets come from the decoded record in `residual`, never from the CDM view.
        """
        entities = [obj for obj in objects if isinstance(obj, Entity)]
        if not entities:
            raise Cat063ParseError(
                f"nothing to emit: {len(objects)} object(s) and no Entity among them. A Track or "
                "an Event carries no reporting SDPS and no sensor identifier, and every record "
                "needs both")
        return CAT063.build_block([self._record(entity) for entity in entities])

    def _record(self, entity: Entity) -> dict:
        data = entity.residual.data if entity.residual is not None else {}
        record = data.get("record")
        if entity.source.adapter != self.name or not isinstance(record, dict) \
                or not {"items", "fspec"} <= set(record):
            raise Cat063ParseError(
                f"Entity {entity.entity_id} did not come from this adapter (source.adapter is "
                f"{entity.source.adapter!r}) or no longer carries its record in residual.data. "
                "There is no reporting SDPS and no time of message to write, and every record "
                "needs both")
        if entity.position is not None:
            raise Cat063ParseError(
                f"Entity {entity.entity_id} states a position and category 063 has no item for "
                "one, so emitting its record would discard the position without a word")
        return record
