"""ASTERIX Category 001 — Monoradar Target Reports, plots and tracks. Data blocks in, CDM out, and back.

Adapter #44.

INGEST  one ASTERIX data block of category 001 becomes one Entity and one Event per record: every
        Entity first, in record order, and then every Event, in record order.
EGRESS  Entities this adapter made become one data block again, octet for octet. Anything else is
        refused with the missing input named.

Implements the row set in `FORMAT_COVERAGE.md` under "ASTERIX Category 001", read against
EUROCONTROL-SPEC-0149-2a Edition 1.4 (`fixtures/cat001/spec/cat001_pin.json`). The item catalogue and
the two profiles are `cat001_codec.py`; the random field sequence is `asterix_monoradar.py`; the
block, the FSPEC and the round-trip check are `asterix_frame.py`. EUROCONTROL's list of categories
calls this one replaced by category 048, which `asterix_cat048.py` reads.

THE POSITION FOLLOWS CATEGORY 048's RULE, WITH LESS TO STAND ON
---------------------------------------------------------------
I001/040 is a range and an azimuth from a radar whose position no item states. `sensor_position` is
the caller's constructor argument, as in `asterix_cat048.py`, and the arithmetic is that adapter's.
Two things category 048's document says and this one does not:

* That the azimuth zero is geographical north. Part 2b says it of the same antenna: sector 0 is "the
  crossing of the North azimuth" (§4.2.1.1.3), and the north marker is "local geographical North"
  (§4.2.1.2.1).
* That the range is slant. Here it is a "Measured Item", one "transmitted without any intermediate
  processing" (§3.1.7), and what a radar measures is slant.

Both readings are written on the object. A pressure altitude is the only height the category has.

THE CALCULATED POSITION IS NOT CONVERTED
----------------------------------------
I001/042 has a scaling factor `f` "modifying the standard quantisation unit", and no item carries it.
The values at `f = 0` are given as what they are. The Doppler speed has the same defect.

THE REPORT IS THE ENTITY
------------------------
The category has no aircraft address. I001/161 is unique "within a particular track/plot file", so an
id made from it would join two aircraft hours apart. The id is scoped to the report, by
`asterix_cat048.py`'s rule for a report without an address, and the number is carried.

WHAT RAISES SEVERITY
--------------------
The four emergency statements of I001/020's first extent: the military emergency bit, and the three
codes the document names an unlawful interference, a radio-communication failure and an emergency.
Each is `CRITICAL` with an `ALERT`, which is where `asterix_cat048.py` and `adsb.py` draw the line.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

from synapse_cdm import ids, lossless, symbology, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters.asterix_monoradar import effective_items, sequenced_refs
from synapse_cdm.adapters.cat001_codec import (CAT001, DETECTION_TEXT, EMERGENCY_TEXT,
                                               FIRST_APPLICATION_WARNING, FORMS, GRAY_PULSES,
                                               ITEM_REFS, OCTAL_PULSES, PROFILES, WARNING_TEXT,
                                               Cat001ParseError, check_compulsory, complete_time,
                                               is_cancellation, low_quality, sources)
from synapse_cdm.adapters.cat048_codec import (EARTH_MODEL, FEET_TO_METRES, METRES_PER_NM, direct,
                                               ground_range_m)
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                  FormatRef, LicenseClass, LimitBasis, LimitKind, Limits,
                                  Maturity, MaturityLevel, Residual, UnknownFields, WireBinding)
from synapse_cdm.models import CDMBase, Entity, Event, Kinematics, Position, SourceId
from synapse_cdm.models import Residual as ResidualBlock

#: This adapter's own system name, for `SourceRef.system`.
SYSTEM = "ASTERIX_CAT001"

#: The source id system of a report: scoped to one record and never to a target.
REPORT_SYSTEM = "CAT001_REPORT"

Site = tuple[float, float, float]


def _pair(source: dict) -> str:
    return f"{source['sac']:02X}{source['sic']:02X}"


# ================================================================================ the position


def derive_position(items: dict, site: Site | None) -> tuple[Position | None, dict]:
    """`Entity.position` from I001/040 and the caller's site, or None, with the basis either way."""
    basis: dict[str, Any] = {"derived": False}
    measured = items.get("I001/040")
    if measured is None:
        basis["reason"] = "the record carries no I001/040, so there is no measured position"
        return None, basis
    if site is None:
        basis["reason"] = ("no sensor_position was injected at construction, and no item of the "
                           "category states where the radar stands")
        return None, basis
    mode_c = items.get("I001/090")
    if mode_c is None or mode_c["v"] or mode_c["g"]:
        basis["reason"] = (
            "no usable height: " + ("the record carries no I001/090" if mode_c is None else
                                    "I001/090 says its code is not validated or is garbled")
            + ". A slant range needs one, and assuming none is refused: a target at FL350 above the "
            "antenna has a slant range of 5.76 NM and a ground range near zero")
        return None, basis
    rho_nm = FORMS["rho"].from_raw(measured["rho_raw"])
    theta_deg = FORMS["theta"].from_raw(measured["theta_raw"])
    lat, lon, alt_m = site
    height_m = FORMS["height"].from_raw(mode_c["height_raw"]) * 100.0 * FEET_TO_METRES
    delta_h = height_m - alt_m
    ground_m = ground_range_m(rho_nm, delta_h)
    if ground_m is None:
        basis["reason"] = (
            f"the geometry is impossible: |height difference| = {abs(delta_h):.1f} m exceeds the "
            f"slant range {rho_nm * METRES_PER_NM:.1f} m. It happens when a pressure altitude "
            "stands in for a height. Nothing is derived (`asterix_cat048.py` rules the same)")
        return None, basis
    basis.update({
        "derived": True,
        "reason": None,
        "sensor_position": {"lat": lat, "lon": lon, "alt_m_msl": alt_m},
        "earth_model": EARTH_MODEL,
        "arithmetic_source": ("this adapter and not the specification: the geodesic direct solution "
                              "from the site, at the ground range, on the bearing THETA"),
        "range_reading": ("SLANT, a reading: §3.1.7 calls a measured item one 'transmitted without "
                          "any intermediate processing', and the document does not use the word"),
        "azimuth_reading": ("from local geographical north, a reading taken from Part 2b of the same "
                            "standard, §4.2.1.1.3 and §4.2.1.2.1. This part states no reference"),
        "height_reading": ("I001/090 is a pressure altitude and is compared with the site's height "
                           "above mean sea level"),
        "height_difference_m": delta_h,
        "ground_range_m": ground_m,
    })
    if items["I001/020"]["first_part"]["ssr_psr"] == 0:
        basis["extrapolated"] = (
            "I001/020 says 'No detection' in the last scan. §5.4.2.4, recommendation 3: the item "
            "'should be interpreted as a calculated position in polar coordinates'")
    target_lat, target_lon = direct(lat, lon, theta_deg, ground_m)
    return Position(
        lat=target_lat, lon=target_lon,
        # The only height is a pressure altitude, and `alt_m` is above the ellipsoid.
        alt_m=None,
        # The member `asterix_cat048.py` gives the same product, for the same reason: it is computed
        # from a measurement, an injected site and a pressure altitude.
        position_source=PositionSource.ESTIMATED,
        accuracy_m=None,
    ), basis


def derive_kinematics(items: dict) -> Kinematics | None:
    """The ground speed of I001/200. Its heading has no stated reference and sets no course."""
    velocity = items.get("I001/200")
    if velocity is None:
        return None
    return Kinematics(
        speed_mps=FORMS["speed"].from_raw(velocity["speed_raw"]) * METRES_PER_NM,
        course_deg=None, climb_mps=None)


# ================================================================================= the adapter


class AsterixCat001Adapter(Adapter):
    """CAT001 data blocks in, CDM out; Entities of this adapter back out to a data block."""

    name = "cat001"
    version = "1.0.0"
    direction = "bidirectional"
    system = SYSTEM

    metadata = AdapterMetadata(
        id="cat001",
        name="ASTERIX CAT001",
        adapter_version="1.0.0",
        format=FormatRef(name="EUROCONTROL ASTERIX Category 001 — Monoradar Target Reports",
                         version="Edition 1.4"),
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
                  "conformance run --adapter cat001` computes E = PASS with D on the ledger "
                  "basis. The adapter's own statement of the round-trip claim is "
                  "tests/test_cdm_asterix_cat001_adapter.py::test_every_fixture_round_trips_byte_exactly. "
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
                "ASTERIX data blocks of category 001",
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
                        "one record is at least six octets and yields two objects, so the byte "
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
            "no position without `sensor_position`: no item states where the radar stands, so "
            "without it the polar measurement is carried and not converted",
            "a derived position reads the range as slant and the azimuth from geographical north: "
            "Part 2b gives the north and neither part says slant",
            "the calculated Cartesian position and the Doppler speed are carried and not "
            "converted: each has a scaling factor that no item states",
            "a track's heading is carried and sets no course: the document does not say what it is "
            "measured from",
            "the time of day repeats every 512 seconds and is completed from the injected clock, "
            "so a record received more than 256 seconds after its stamp, or 192 near midnight, is "
            "timed wrongly",
            "each report is its own Entity: the category has no aircraft address, and a track "
            "number is unique only within one track file",
            "the Special Purpose Field is carried verbatim and never interpreted: its contents are "
            "agreed between users",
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

    def __init__(self, clock: times.Clock | None = None, *, synthetic: bool = True,
                 sensor_position: Site | None = None) -> None:
        """`sensor_position` is `(lat, lon, alt_m)` for the radar, the height above mean sea level.

        A constant of the deployment, like the clock: supplied here, never read from a payload.
        `asterix_cat048.py` takes the same argument with the same meaning.
        """
        super().__init__(clock, synthetic=synthetic)
        if sensor_position is not None:
            if len(sensor_position) != 3:
                raise ValueError(f"sensor_position must be (lat, lon, alt_m), got "
                                 f"{sensor_position!r}")
            lat, lon, alt_m = (float(value) for value in sensor_position)
            if not -90.0 <= lat <= 90.0 or not -180.0 <= lon <= 180.0:
                raise ValueError(
                    f"sensor_position ({lat}, {lon}) is not a WGS-84 coordinate. Every position "
                    "here is measured from it, so a wrong site moves every contact by one error")
            sensor_position = (lat, lon, alt_m)
        self._site = sensor_position

    # ------------------------------------------------------------------ ingest

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One data block -> an Entity per record, then an Event per record, in record order."""
        if isinstance(raw, (bytes, bytearray)):
            parsed = CAT001.parse_block(bytes(raw))
        elif isinstance(raw, dict):
            parsed = CAT001.check_twin(raw)
        else:
            raise Cat001ParseError("a CAT001 payload is a data block (bytes) or its parsed twin "
                                   f"(dict), got {type(raw).__name__}")
        records = parsed["records"]
        item_sets = [effective_items(CAT001, record) for record in records]
        for record, items in zip(records, item_sets):
            check_compulsory(record, items)
        received_at = self.now()
        pairs = [self._translate(record, items, source, parsed["block"], received_at)
                 for record, items, source in zip(records, item_sets, sources(item_sets))]
        return [entity for entity, _event in pairs] + [event for _entity, event in pairs]

    def _translate(self, record: dict, items: dict, station: dict, block: dict,
                   received_at: _dt.datetime) -> tuple[Entity, Event]:
        source = self.source_ref().model_copy(update={"record_index": record["index"]})
        time = items.get("I001/141")
        if time is None:
            observed_at, time_basis = received_at, {
                "item": None, "date_from": "the injected clock",
                "time_of_day_from": "the injected clock; the record states none",
                "reason": "the record carries no I001/141, which §5.3.2.7 and §5.4.2.8 make optional"}
        else:
            observed_at, time_basis = complete_time(time["truncated_time_raw"], received_at)

        polar, plane = items.get("I001/040") or {}, items.get("I001/042") or {}
        external_id = "|".join(str(part) for part in (
            _pair(station), times.render(observed_at),
            polar.get("rho_raw", "no-rho"), polar.get("theta_raw", "no-theta"),
            plane.get("x_raw", "no-x"), plane.get("y_raw", "no-y"), record["index"]))
        source_ids = [SourceId(system=REPORT_SYSTEM, external_id=external_id)]
        position, position_basis = derive_position(items, self._site)
        entity_type, type_basis = self._entity_type(items)

        attributes = self._attributes(record, items, station)
        attributes["position_basis"] = position_basis
        attributes["entity_type_basis"] = type_basis
        entity = Entity(
            source=source,
            source_ids=source_ids,
            entity_id=ids.derive(REPORT_SYSTEM, external_id, kind="entity"),
            entity_type=entity_type,
            affiliation=Affiliation.UNKNOWN,
            symbol=symbology.sidc_from_affiliation(Affiliation.UNKNOWN,
                                                   synthetic=self._synthetic),
            position=position,
            kinematics=derive_kinematics(items),
            attributes=attributes,
            valid_from=observed_at,
            valid_to=None,
            confidence=None,
            residual=ResidualBlock(namespace=self.metadata.format.name,
                                   data={"block": dict(block), "record": record,
                                         "source_identifier": station}),
        )
        severity, event_type, severity_basis = self._severity(items)
        descriptor = items["I001/020"]
        event = Event(
            source=source,
            source_ids=source_ids,
            event_id=ids.derive(REPORT_SYSTEM, external_id, kind="event"),
            event_type=event_type,
            severity=severity,
            related_entities=[entity.entity_id],
            geometry=None,
            payload={
                "report": record["profile"],
                "reported_by": _pair(station),
                "track_plot_number": (items.get("I001/161") or {}).get("track_plot_number"),
                "detection": DETECTION_TEXT[descriptor["first_part"]["ssr_psr"]],
                "simulated": bool(descriptor["first_part"]["sim"]),
                "test_target": bool((descriptor.get("first_extent") or {}).get("tst")),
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
    def _entity_type(items: dict) -> tuple[EntityType, str]:
        """PLATFORM when a transponder answered; a primary echo alone can be anything."""
        first = items["I001/020"]["first_part"]
        if first["rab"]:
            return EntityType.UNKNOWN, ("UNKNOWN: I001/020 RAB = 1, 'Plot or track from a fixed "
                                        "transponder', so what answered is not a vehicle")
        if first["ssr_psr"] in (2, 3):
            return EntityType.PLATFORM, ("PLATFORM: a transponder answered in the last scan "
                                         "(I001/020 bits 6/5)")
        if ((items.get("I001/170") or {}).get("first_part") or {}).get("rad"):
            return EntityType.PLATFORM, "PLATFORM: I001/170 RAD = 1, 'SSR/Combined track'"
        return EntityType.UNKNOWN, ("UNKNOWN: no transponder reply is stated. A primary echo is not "
                                    "identified as a vehicle, and §5.2.3 lists angels among them")

    # ------------------------------------------------------------------ severity

    @staticmethod
    def _severity(items: dict) -> tuple[Severity, EventType, dict]:
        descriptor = items["I001/020"]
        extent = descriptor.get("first_extent") or {}
        raised = [EMERGENCY_TEXT[extent["ds"]]] if extent.get("ds") else []
        raised += ["Military emergency"] if extent.get("me") else []
        if is_cancellation(items):
            event_type, note = EventType.STATUS_CHANGE, (
                "I001/170 TRE = 1, 'Last report for a track': the fact reported is its end")
        elif descriptor["first_part"]["ssr_psr"] == 0:
            event_type, note = EventType.TRACK_UPDATE, (
                "I001/020 says 'No detection' in the last scan, so this is no detection")
        else:
            event_type, note = EventType.DETECTION, "the radar detected the target in the last scan"
        basis = {
            "event_type_basis": note,
            "raised_by": raised,
            "carried_and_not_raised": (
                ["I001/020 SPI, 'Special Position Identification': an identification a controller "
                 "asks for"] if descriptor["first_part"]["spi"] else []),
        }
        if not raised:
            basis["basis"] = "INFO: a routine report. No emergency statement is set in I001/020"
            return Severity.INFO, event_type, basis
        basis["basis"] = ("CRITICAL: the first extent of I001/020 states an emergency in the "
                          "document's own words. `simulated` and `test_target` beside this say "
                          "whether the target is real")
        return Severity.CRITICAL, EventType.ALERT, basis

    # ------------------------------------------------------------------ attributes

    def _attributes(self, record: dict, items: dict, station: dict) -> dict:
        """What the CDM has no field for, in units, with the reason it is here and not there.

        Every item as decoded, every spare bit and the octets themselves are in
        `Entity.residual.data.record`; nothing here is the only copy of anything.
        """
        out: dict[str, Any] = {"report": record["profile"]}
        unresolved: dict[str, Any] = {}
        inherited = station["stated_by_record"] != record["index"]
        out["data_source"] = {
            **station,
            "basis": ("I001/010, 'the radar station from which the data are received'. It names the "
                      "radar and not the target, so it is not a SourceId"
                      + (". The record states none and belongs to the sequence before it, by "
                         "§5.3.2.1 and §5.4.2.1" if inherited else ""))}
        out["identity_basis"] = (
            "the id is scoped to THIS REPORT: the station, the completed time, the raw positions and "
            "the record index. The category has no aircraft address, and I001/161 is unique only "
            "'within a particular track/plot file', so an id made from it would join two aircraft")
        out["affiliation_basis"] = (
            "UNKNOWN, always. 'Military identification' in I001/020 is a transponder function and "
            "states no allegiance")
        out["integrity_basis"] = (
            "ASTERIX carries no checksum at any level. What passed is the structure: LEN matched "
            "the buffer, the records tiled it, every FSPEC bit named a defined item, every item "
            "ended inside the block and the compulsory items were present. A bit flipped inside a "
            "fixed-length field passes all of that")
        if sequenced_refs(record):
            out["items_in_the_random_field_sequence"] = sequenced_refs(record)
        out["target_report"] = self._descriptor(items["I001/020"])
        if "I001/161" in items:
            out["track_plot_number"] = items["I001/161"]["track_plot_number"]
        self._positions(items, out)
        self._codes(items, out)
        self._signal(items, out, unresolved)
        self._track(items, out)
        if "SP" in items:
            out["special_purpose_field"] = {"contents": items["SP"]["contents"], "basis": (
                "carried verbatim and never interpreted: 'the contents of such a field being agreed "
                "between the users concerned'")}
        out["unresolved_raw"] = unresolved
        profile_refs = {item.ref for item in PROFILES[record["profile"]].items}
        out["unavailable_fields"] = [ref for ref in ITEM_REFS
                                     if ref in profile_refs and ref not in items]
        return out

    @staticmethod
    def _descriptor(descriptor: dict) -> dict:
        first, extent = descriptor["first_part"], descriptor.get("first_extent")
        out = {
            "detection_in_last_scan": {"raw": first["ssr_psr"],
                                       "text": DETECTION_TEXT[first["ssr_psr"]]},
            "simulated": bool(first["sim"]), "antenna": first["ant"] + 1,
            "special_position_identification": bool(first["spi"]),
            "fixed_transponder": bool(first["rab"])}
        if extent is not None:
            out.update({
                "test_target": bool(extent["tst"]),
                "emergency_code": None if not extent["ds"] else {
                    "raw": extent["ds"], "text": EMERGENCY_TEXT[extent["ds"]]},
                "military_emergency": bool(extent["me"]),
                "military_identification": bool(extent["mi"])})
        return out

    @staticmethod
    def _positions(items: dict, out: dict) -> None:
        polar, plane = items.get("I001/040"), items.get("I001/042")
        if polar is not None:
            out["measured_position_polar"] = {
                "rho_nm": FORMS["rho"].from_raw(polar["rho_raw"]),
                "theta_deg": FORMS["theta"].from_raw(polar["theta_raw"]),
                "basis": "I001/040, from the radar station"}
        if plane is not None:
            out["calculated_position_cartesian"] = {
                "x_nm_at_f_0": FORMS["x"].from_raw(plane["x_raw"]),
                "y_nm_at_f_0": FORMS["y"].from_raw(plane["y_raw"]),
                "basis": ("I001/042, 'where f is the scaling factor applied, modifying the standard "
                          "quantisation unit'. No item states f. The default f = 0 is assumed for "
                          "these two numbers and for nothing else, and no position is made of them")}

    @staticmethod
    def _codes(items: dict, out: dict) -> None:
        for ref, quality_ref, key in (("I001/070", "I001/080", "mode_3a"),
                                      ("I001/050", "I001/060", "mode_2")):
            code = items.get(ref)
            if code is not None:
                out[key] = {"code": f"{code['code']:04o}", "smoothed_by_a_local_tracker":
                            bool(code["l"])}
                if not code["l"]:
                    # NOTES 2 and 3: the two bits "have no meaning in the case of a smoothed" code.
                    out[key].update(validated=not code["v"], garbled=bool(code["g"]))
            if quality_ref in items:
                out[f"{key}_low_quality_pulses"] = low_quality(items[quality_ref]["quality"],
                                                               OCTAL_PULSES)
        height, gray = items.get("I001/090"), items.get("I001/100")
        if height is not None:
            out["mode_c"] = {
                "flight_level": FORMS["height"].from_raw(height["height_raw"]),
                "validated": not height["v"], "garbled": bool(height["g"]),
                "basis": ("I001/090, a pressure altitude. `Position.alt_m` is above the ellipsoid "
                          "and is not filled from it")}
        if gray is not None:
            out["mode_c_gray"] = {
                "code": f"{gray['gray']:012b}", "validated": not gray["v"],
                "garbled": bool(gray["g"]),
                "low_quality_pulses": low_quality(gray["quality"], GRAY_PULSES),
                "basis": "I001/100, 'as received from the transponder', and not converted here"}
        if "I001/150" in items:
            pulse = items["I001/150"]
            out["x_pulse_received_in"] = [text for name, text in (
                ("xa", "Mode-3/A"), ("xc", "Mode-C"), ("x2", "Mode-2")) if pulse[name]]

    @staticmethod
    def _signal(items: dict, out: dict, unresolved: dict) -> None:
        if "I001/120" in items:
            out["radial_doppler_speed"] = {
                "nm_per_s_at_f_6": FORMS["doppler"].from_raw(items["I001/120"]["doppler_raw"]),
                "basis": ("I001/120: the unit is 2^(-14+f) NM/s and no item states f. NOTE 1's "
                          "default f = 6 is assumed for this number. The sign convention is not "
                          "stated, so it sets no motion")}
        if "I001/131" in items:
            out["received_power_dbm"] = FORMS["power"].from_raw(items["I001/131"]["power_raw"])
        if "I001/030" in items:
            values = items["I001/030"]["values"]
            out["warning_error_conditions"] = [
                {"raw": value, "text": WARNING_TEXT.get(value)} for value in values]
            undefined = [value for value in values if value not in WARNING_TEXT]
            if undefined:
                unresolved["I001/030 Warning/Error Conditions"] = {
                    "raw": undefined,
                    "reason": ("NOTES 1 to 3 of §5.2.3 give these no text: values below "
                               f"{FIRST_APPLICATION_WARNING} are reserved for common standard use "
                               "and the rest are application dependent")}
        if "I001/130" in items:
            out["radar_plot_characteristics"] = {
                "raw": items["I001/130"]["values"],
                "basis": "I001/130. 'The actual meaning of the bits is application dependent'"}

    @staticmethod
    def _track(items: dict, out: dict) -> None:
        status, velocity = items.get("I001/170"), items.get("I001/200")
        if status is not None:
            first = status["first_part"]
            out["track_status"] = {
                "confirmed": not first["con"], "ssr_or_combined": bool(first["rad"]),
                "manoeuvring": bool(first["man"]), "doubtful_association": bool(first["dou"]),
                "processing_chain": first["rdpc"] + 1, "suspected_ghost": bool(first["gho"]),
                "last_report": is_cancellation(items)}
        if velocity is not None:
            out["calculated_velocity"] = {
                "speed_nm_per_s": FORMS["speed"].from_raw(velocity["speed_raw"]),
                "heading_deg": FORMS["heading"].from_raw(velocity["heading_raw"]),
                "basis": ("I001/200. The speed is `Kinematics.speed_mps`. The heading is carried "
                          "only: the document does not say what it is measured from, and "
                          "`course_deg` is from true north")}
        if "I001/210" in items:
            out["track_quality"] = {
                "raw": items["I001/210"]["values"],
                "basis": "I001/210. 'Actual bit signification is application dependent'"}

    # ------------------------------------------------------------------ egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """Entities this adapter made -> one CAT001 data block, in the order given.

        The octets come from the decoded record in `residual`, never from the CDM view.
        """
        entities = [obj for obj in objects if isinstance(obj, Entity)]
        if not entities:
            raise Cat001ParseError(
                f"nothing to emit: {len(objects)} object(s) and no Entity among them. A Track or "
                "an Event carries no target report descriptor, and every record needs one")
        records = [self._record(entity) for entity in entities]
        given = sources([effective_items(CAT001, record) for record in records])
        for entity, now in zip(entities, given):
            read = entity.residual.data.get("source_identifier") or {}
            if (read.get("sac"), read.get("sic")) != (now["sac"], now["sic"]):
                raise Cat001ParseError(
                    f"Entity {entity.entity_id} was read from station {read} and its record states "
                    "no I001/010. In this order it would follow a record of another station and be "
                    "read as that station's (§5.3.2.1). Give the Entities in the order they were "
                    "read, with the one that states the station first")
        return CAT001.build_block(records)

    def _record(self, entity: Entity) -> dict:
        data = entity.residual.data if entity.residual is not None else {}
        record = data.get("record")
        if entity.source.adapter != self.name or not isinstance(record, dict) \
                or not {"items", "fspec", "profile"} <= set(record):
            raise Cat001ParseError(
                f"Entity {entity.entity_id} did not come from this adapter (source.adapter is "
                f"{entity.source.adapter!r}) or no longer carries its record in residual.data. "
                "There is no target report descriptor and no polar measurement to write")
        items = effective_items(CAT001, record)
        used = (entity.attributes.get("position_basis") or {}).get("sensor_position")
        site = None if used is None else (used["lat"], used["lon"], used["alt_m_msl"])
        if entity.position != derive_position(items, site)[0] \
                or entity.kinematics != derive_kinematics(items):
            raise Cat001ParseError(
                f"Entity {entity.entity_id} states a position or a motion that its own record does "
                "not give. The octets are written from the record, so the change would be discarded "
                "without a word")
        return record
