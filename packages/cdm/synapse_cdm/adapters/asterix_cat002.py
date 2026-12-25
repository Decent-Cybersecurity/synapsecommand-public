"""ASTERIX Category 002 — Monoradar Service Messages. Data blocks in, CDM out, and back.

Adapter #45.

INGEST  one ASTERIX data block of category 002 becomes one Entity and one Event per record: every
        Entity first, in record order, and then every Event, in record order.
EGRESS  Entities this adapter made become one data block again, octet for octet. Anything else is
        refused with the missing input named.

Implements the row set in `FORMAT_COVERAGE.md` under "ASTERIX Category 002", read against
EUROCONTROL-SPEC-0149-2b Edition 1.2 (`fixtures/cat002/spec/cat002_pin.json`). The item catalogue and
the rules of §5.3.2 are `cat002_codec.py`; the random field sequence is `asterix_monoradar.py`; the
block, the FSPEC and the round-trip check are `asterix_frame.py`. EUROCONTROL's list of categories
calls this one replaced by category 034, which `asterix_cat034.py` reads.

THE ENTITY IS THE RADAR STATION
-------------------------------
Every message is a station saying where its antenna is or what it filters. I002/010 names the station,
and it has the `ASTERIX_SAC_SIC` identity category 034 gives the same pair, so one radar is one Entity
whichever of the two categories it speaks. No item states where it stands.

NO MESSAGE RAISES SEVERITY
--------------------------
The five standard messages are INFO, blind zone filtering included: `asterix_cat034.py` rules the
same on its markers and its geographical filtering. A warning value has no text in the document: it is carried and named beside the severity.
A message type the document does not define is ADVISORY.

NOTHING IS HANDED TO CATEGORY 001
---------------------------------
§5.3.2.5 says these times allow "the reconstruction of the time of detection for each plot or track"
that states none. That is state carried from one payload to another, and `asterix_cat001.py` completes
its times from its own clock.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

from synapse_cdm import ids, lossless, symbology, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters.asterix_frame import observed_at as read_time
from synapse_cdm.adapters.asterix_monoradar import effective_items, sequenced_refs
from synapse_cdm.adapters.cat002_codec import (BLIND_ZONE_OFF, BLIND_ZONE_ON, CAT002,
                                               FIRST_APPLICATION_WARNING, FORMS, MESSAGE_TYPE_TEXT,
                                               NORTH, PLOT_CATEGORY_TEXT, SECTOR, SOUTH,
                                               Cat002ParseError, check_rules)
from synapse_cdm.enums import Affiliation, EntityType, EventType, Severity
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                  FormatRef, LicenseClass, LimitBasis, LimitKind, Limits,
                                  Maturity, MaturityLevel, Residual, UnknownFields, WireBinding)
from synapse_cdm.models import CDMBase, Entity, Event, SourceId
from synapse_cdm.models import Residual as ResidualBlock

#: This adapter's own system name, for `SourceRef.system`.
SYSTEM = "ASTERIX_CAT002"

#: The source id system of a SAC/SIC pair, shared by the station-reporting ASTERIX adapters here.
STATION_SYSTEM = "ASTERIX_SAC_SIC"

#: What I002/030 times, by message type: §5.2.4 NOTE 3 for the first two, and §4.2.1.2.1.
TIMED: dict[int, str] = {
    NORTH: "the antenna crossing local geographical north",
    SECTOR: "the antenna crossing the azimuth at which the sector begins",
    SOUTH: "the antenna crossing local geographical south"}


class AsterixCat002Adapter(Adapter):
    """CAT002 data blocks in, CDM out; Entities of this adapter back out to a data block."""

    name = "cat002"
    version = "1.0.0"
    direction = "bidirectional"
    system = SYSTEM

    metadata = AdapterMetadata(
        id="cat002",
        name="ASTERIX CAT002",
        adapter_version="1.0.0",
        format=FormatRef(name="EUROCONTROL ASTERIX Category 002 — Monoradar Service Messages",
                         version="Edition 1.2"),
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
                  "conformance run --adapter cat002` computes E = PASS with D on the ledger "
                  "basis. The adapter's own statement of the round-trip claim is "
                  "tests/test_cdm_asterix_cat002_adapter.py::test_every_fixture_round_trips_byte_exactly. "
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
                "ASTERIX data blocks of category 002",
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
                        "one record is at least five octets and yields two objects, so the byte "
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
                            "NORMATIVE. §4.2.2.2 makes LEN 'a two-octet field indicating the "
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
            "a blind zone window sets no geometry: it is measured from the station, and no item "
            "states where the station is",
            "the station's configuration, processing mode and warnings are carried as numbers: the "
            "document gives none of their values a meaning",
            "the azimuth collimation error is given at the default scaling factor: no item states "
            "the one that was used",
            "nothing here is handed to category 001: the time of day some of its records lack is "
            "not completed from these messages",
            "the Special Purpose Field is carried verbatim and never interpreted: its contents are "
            "agreed between users",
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
            parsed = CAT002.parse_block(bytes(raw))
        elif isinstance(raw, dict):
            parsed = CAT002.check_twin(raw)
        else:
            raise Cat002ParseError("a CAT002 payload is a data block (bytes) or its parsed twin "
                                   f"(dict), got {type(raw).__name__}")
        received_at = self.now()
        pairs = [self._translate(record, parsed["block"], received_at)
                 for record in parsed["records"]]
        return [entity for entity, _event in pairs] + [event for _entity, event in pairs]

    def _translate(self, record: dict, block: dict,
                   received_at: _dt.datetime) -> tuple[Entity, Event]:
        items = effective_items(CAT002, record)
        disposition = check_rules(record, items)
        source = self.source_ref().model_copy(update={"record_index": record["index"]})
        observed_at, time_basis = read_time(
            CAT002, "I002/030", items, received_at, form=FORMS["tod"],
            absence="the record carries no I002/030, which §5.3.2.5 makes optional",
            range_basis=("§5.2.4 prints no range; its NOTE 1 says the value 'is reset to zero each "
                         "day at midnight', so a day's worth of units is unreachable."))
        message_type = items["I002/000"]["message_type"]
        if "I002/030" in items:
            time_basis["what_it_times"] = TIMED.get(
                message_type, "not stated for this message type (§5.2.4 NOTE 3)")

        station = items["I002/010"]
        external_id = f"{station['sac']:02X}{station['sic']:02X}"
        source_ids = [SourceId(system=STATION_SYSTEM, external_id=external_id)]
        sector = (items.get("I002/020") or {}).get("sector_raw")
        window = items.get("I002/100")
        entity = Entity(
            source=source,
            source_ids=source_ids,
            entity_id=ids.derive(STATION_SYSTEM, external_id, kind="entity"),
            entity_type=EntityType.SENSOR,
            affiliation=Affiliation.UNKNOWN,
            symbol=symbology.sidc_from_affiliation(Affiliation.UNKNOWN,
                                                   synthetic=self._synthetic),
            position=None,
            kinematics=None,
            attributes=self._attributes(record, items, disposition),
            valid_from=observed_at,
            # Never closed: no item says when a reported state stops holding.
            valid_to=None,
            confidence=None,
            residual=ResidualBlock(namespace=self.metadata.format.name,
                                   data={"block": dict(block), "record": record}),
        )
        severity, severity_basis = self._severity(message_type, items)
        stated = [external_id, "CAT002", f"{message_type:03d}",
                  "-" if sector is None else str(sector),
                  "-" if window is None else "/".join(str(value) for value in window.values()),
                  times.render(observed_at), str(record["index"])]
        event = Event(
            source=source,
            source_ids=source_ids,
            event_id=ids.derive(STATION_SYSTEM, "|".join(stated), kind="event"),
            event_type=EventType.STATUS_CHANGE,
            severity=severity,
            related_entities=[entity.entity_id],
            # Never a polygon: the window is measured from a station whose position is not stated.
            geometry=None,
            payload={
                "message_type": message_type,
                "message_type_text": MESSAGE_TYPE_TEXT.get(message_type),
                "sector": None if sector is None else {
                    "raw": sector, "begins_at_deg": FORMS["sector"].from_raw(sector)},
                "polar_window": self._window(message_type, window),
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

    @staticmethod
    def _window(message_type: int, window: dict | None) -> dict | None:
        if window is None:
            return None
        meaning = {BLIND_ZONE_ON: "the area whose plots or tracks the station now filters out",
                   BLIND_ZONE_OFF: "the area whose filtering the station has stopped"}
        return {
            **{f"{name}_{unit}": FORMS[name].from_raw(window[f"{name}_raw"])
               for name, unit in (("rho_start", "nm"), ("rho_end", "nm"),
                                  ("theta_start", "deg"), ("theta_end", "deg"))},
            "meaning": meaning.get(message_type, "not stated for this message type"),
            "basis": ("I002/100, whose 'logical meaning … is defined by its context'. Range and "
                      "azimuth from the station. No item states where that is, so no geometry is "
                      "made of it")}

    # ------------------------------------------------------------------ severity

    @staticmethod
    def _severity(message_type: int, items: dict) -> tuple[Severity, dict]:
        """INFO for a message the document defines, ADVISORY for one it does not."""
        warnings = [value for value in (items.get("I002/080") or {"values": []})["values"] if value]
        basis: dict[str, Any] = {
            "carried_and_not_raised": [f"I002/080 value {value}" for value in warnings],
            "why_not_raised": ("the station reports a warning or an error of its own, and §5.2.9 "
                               "gives no value a meaning, so how bad it is cannot be read")}
        if message_type not in MESSAGE_TYPE_TEXT:
            basis["basis"] = (
                f"ADVISORY: §5.2.1 NOTE 3 standardises five message types and {message_type:03d} is "
                "none of them. INFO would call it ordinary and WARNING would make an alarm of an "
                "unknown")
            return Severity.ADVISORY, basis
        basis["basis"] = ("INFO: the antenna passed an azimuth, or a filter somebody set was switched. "
                          "`asterix_cat034.py` gives its own markers and filters the same")
        return Severity.INFO, basis

    # ------------------------------------------------------------------ attributes

    @staticmethod
    def _attributes(record: dict, items: dict, disposition: dict | None) -> dict:
        """What the CDM has no field for, in units, with the reason it is here and not there.

        Every item as decoded, every spare bit and the octets themselves are in
        `Entity.residual.data.record`; nothing here is the only copy of anything.
        """
        out: dict[str, Any] = {}
        unresolved: dict[str, Any] = {}
        station = items["I002/010"]
        message_type = items["I002/000"]["message_type"]
        out["data_source_identifier"] = {
            "sac": station["sac"], "sic": station["sic"],
            "basis": "I002/010, 'the radar station from which the data are received'"}
        out["entity_type_basis"] = "SENSOR: the object is the radar station that sent the message"
        out["affiliation_basis"] = "UNKNOWN, always: a service message states no allegiance"
        out["integrity_basis"] = (
            "ASTERIX carries no checksum at any level. What passed is the structure: LEN matched "
            "the buffer, the records tiled it, every FSPEC bit named a defined item, every item "
            "ended inside the block and the compulsory items were present. A bit flipped inside a "
            "fixed-length field passes all of that")
        if sequenced_refs(record):
            out["items_in_the_random_field_sequence"] = sequenced_refs(record)
        out["message_type"] = {"raw": message_type, "text": MESSAGE_TYPE_TEXT.get(message_type)}
        if message_type not in MESSAGE_TYPE_TEXT:
            unresolved["I002/000 Message Type"] = {
                "raw": message_type,
                "reason": ("§5.2.1 NOTES 2 and 3: 001, 002, 003, 008 and 009 are defined, the rest "
                           "to 127 are reserved and 128 to 255 are application dependent. No rule "
                           "of §5.3.2 applies, so none was applied")}
        if "I002/041" in items:
            out["antenna_rotation_period_s"] = FORMS["rotation_period"].from_raw(
                items["I002/041"]["rotation_period_raw"])
        for ref, key, basis in (
                ("I002/050", "station_configuration_status",
                 "I002/050: 'it is felt impractical to attempt to define the individual bits'"),
                ("I002/060", "station_processing_mode",
                 "I002/060: 'no attempt is made to standardise its contents'")):
            if ref in items:
                out[key] = {"raw": items[ref]["values"], "basis": basis}
        if "I002/070" in items:
            counters = items["I002/070"]["counters"]
            out["plot_counts"] = [
                {"antenna": counter["aerial"] + 1,
                 "category": {"raw": counter["ident"],
                              "text": PLOT_CATEGORY_TEXT.get(counter["ident"])},
                 "count": counter["counter"]} for counter in counters]
            undefined = [c["ident"] for c in counters if c["ident"] not in PLOT_CATEGORY_TEXT]
            if undefined:
                unresolved["I002/070 IDENT"] = {
                    "raw": undefined, "reason": "§5.2.8 defines the plot categories 1 to 3"}
        if "I002/090" in items:
            error = items["I002/090"]
            out["collimation_error"] = {
                "range_nm": FORMS["range_error"].from_raw(error["range_error_raw"]),
                "azimuth_deg_at_f_2": FORMS["azimuth_error"].from_raw(error["azimuth_error_raw"]),
                "basis": ("I002/090, primary against SSR. The azimuth unit is 360/2^(16-f) and no "
                          "item states f. NOTE 1's default f = 2 is assumed for this number")}
        if "I002/080" in items:
            values = items["I002/080"]["values"]
            out["warning_error_conditions"] = values
            if any(values):
                unresolved["I002/080 Warning/Error Conditions"] = {
                    "raw": [value for value in values if value],
                    "reason": (f"§5.2.9: values below {FIRST_APPLICATION_WARNING} are reserved for "
                               "common standard use and given no text, and the rest are application "
                               "dependent. Zero is no condition (§5.3.2.12)")}
        if "SP" in items:
            out["special_purpose_field"] = {"contents": items["SP"]["contents"], "basis": (
                "carried verbatim and never interpreted: §5.3.2.13 NOTE 4, 'non-standardised, "
                "specific information'")}
        out["encoding_rule_disposition"] = disposition
        out["unresolved_raw"] = unresolved
        out["unavailable_fields"] = ["position (the category has no position item)"]
        return out

    # ------------------------------------------------------------------ egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """Entities this adapter made -> one CAT002 data block, in the order given.

        The octets come from the decoded record in `residual`, never from the CDM view.
        """
        entities = [obj for obj in objects if isinstance(obj, Entity)]
        if not entities:
            raise Cat002ParseError(
                f"nothing to emit: {len(objects)} object(s) and no Entity among them. A Track or "
                "an Event carries no message type, and every record needs one")
        return CAT002.build_block([self._record(entity) for entity in entities])

    def _record(self, entity: Entity) -> dict:
        data = entity.residual.data if entity.residual is not None else {}
        record = data.get("record")
        if entity.source.adapter != self.name or not isinstance(record, dict) \
                or not {"items", "fspec"} <= set(record):
            raise Cat002ParseError(
                f"Entity {entity.entity_id} did not come from this adapter (source.adapter is "
                f"{entity.source.adapter!r}) or no longer carries its record in residual.data. "
                "There is no message type to write, and every message needs one")
        if entity.position is not None:
            raise Cat002ParseError(
                f"Entity {entity.entity_id} states a position and category 002 has no item for "
                "one, so emitting its record would discard the position without a word")
        return record
