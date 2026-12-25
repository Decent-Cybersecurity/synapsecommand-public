"""ASTERIX Category 020 — Multilateration Target Reports. Data blocks in, CDM out, and back.

Adapter #39.

INGEST  one ASTERIX data block of category 020 becomes one Entity and one Event per record: every
        Entity first, in record order, and then every Event, in record order.
EGRESS  Entities this adapter made become one data block again, octet for octet. Anything else is
        refused with the missing input named.

Implements the row set in `FORMAT_COVERAGE.md` under "ASTERIX Category 020", read against
EUROCONTROL-SPEC-0149-14 Edition 1.11 (`fixtures/cat020/spec/cat020_pin.json`). The item catalogue is
`cat020_codec.py`; the block, the FSPEC and the round-trip check are `asterix_frame.py`.

WHAT A CATEGORY 020 RECORD IS
-----------------------------
§1.1: "A system of multilateration receivers and, if applicable transmitters, connected to a central
processing system is seen as a single sensor." So a record is what one SENSOR reports about a
transmitter it located by the arrival times of its signals. It is not a self-report, as an ADS-B
record is, and not an echo, as a primary radar plot is: something had to transmit for it to exist.

THE POSITION IS THE WGS-84 ITEM OR NOTHING
------------------------------------------
I020/041 states WGS-84 latitude and longitude and becomes `Entity.position`. I020/042 states metres
from "the MLT System Reference Point as defined in item I019/600 and I019/610 or I025/600 and
I025/610" (§5.2.5): a point that no category 020 record carries and that another category's message
does. Holding it from one payload for the next would make the meaning of a record depend on what
arrived before it, which this package refuses, so the Cartesian position is parked in metres and
never projected. §4.3.1 also names the projection only by example.

THE VELOCITY GIVES A SPEED AND NOT A COURSE
-------------------------------------------
I020/202 is a vector in the same local plane, and §4.3.1 puts that plane's Y-axis on geographical
north AT THE REFERENCE POINT. Its length is a ground speed. Its angle is a bearing from grid north,
which differs from true north at the target by the meridian convergence between the two places, and
`Kinematics.course_deg` is degrees TRUE. So the angle is parked as `grid_bearing_deg` with that
sentence beside it. Category 062 differs in the text and not in this repository's policy: its velocity
item states north "at the location of the target".

NO BIT IN THIS CATEGORY RAISES SEVERITY
---------------------------------------
There is no emergency declaration in the catalogue. Flight-status alerts, an ident pulse, a
Resolution Advisory whose 56 bits this document does not lay out, and a vehicle's TRB bit ("In
Trouble", undefined beyond those words) are each carried and each named in `severity_basis`.

AFFILIATION IS UNKNOWN
----------------------
Always, as in `asterix_cat021.py`: nothing here identifies a side, and a 24-bit address, a callsign
or a Mode code is not an identification.
"""
from __future__ import annotations

import datetime as _dt
import math
from typing import Any

from synapse_cdm import ids, lossless, symbology, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import asterix_frame as frame
from synapse_cdm.adapters.cat020_codec import (CAT020, FORMS, STAT_TEXT, TECHNOLOGY_TEXT,
                                               Cat020ParseError)
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                  FormatRef, LicenseClass, LimitBasis, LimitKind, Limits,
                                  Maturity, MaturityLevel, Residual, UnknownFields, WireBinding)
from synapse_cdm.models import CDMBase, Entity, Event, Kinematics, Position, SourceId
from synapse_cdm.models import Residual as ResidualBlock

#: This adapter's own system name, for `SourceRef.system`.
SYSTEM = "ASTERIX_CAT020"

#: A 24-bit ICAO address, under the string `adsb.py`, `asterix_cat021.py`, `asterix_cat048.py` and
#: `asterix_cat062.py` file it under, so one airframe derives one `entity_id` from all of them.
ICAO_SYSTEM = "ICAO24"

#: A 24-bit address that is not an ICAO airframe address, under the string `adsb.py` and
#: `asterix_cat021.py` use, so that it can never be read as the airframe holding that number.
NONICAO_SYSTEM = "ADSB_NONICAO"

#: A record with no address identifies nothing beyond itself, so its id is scoped to the report.
REPORT_SYSTEM = "CAT020_REPORT"

FEET_TO_METRES = 0.3048

_DESCRIPTOR = "I020/020"


# ================================================================== the position and the motion


def _position(items: dict) -> tuple[Position | None, dict]:
    """`Entity.position` from I020/041 (and I020/105 for its height), and from nothing else."""
    item = items.get("I020/041")
    if item is None:
        return None, {
            "item": None,
            "reason": ("the record carries no I020/041. §5.2.4 makes it present 'if available' "
                       "for wide area use and optional for airport use, so its absence is "
                       "ordinary, and an absent Position is what says so"),
            "geometric_height_has_nowhere_to_go": (
                "Position needs a latitude and a longitude, so I020/105 without I020/041 stays "
                "in attributes.geometric_height") if "I020/105" in items else None,
        }
    lat = FORMS["latitude"].from_raw(item["latitude_raw"])
    lon = FORMS["longitude"].from_raw(item["longitude_raw"])
    for name, value, form in (("latitude", lat, FORMS["latitude"]),
                              ("longitude", lon, FORMS["longitude"])):
        if not form.low <= value <= form.high:
            raise Cat020ParseError(
                f"I020/041 states a {name} of {value!r} degrees and §5.2.4 states the range "
                f"[{form.low!r}, {form.high!r}]. Thirty-two bits at 180/2^25 degrees reach "
                "±11520, so the field can carry values the item excludes. Refusing rather than "
                "clamping or wrapping: either would put the target somewhere real")
    status = items.get("I020/170") or {}
    estimated = [text for key, text in (("sth", "STH = 1, 'Smoothed position'"),
                                        ("cst", "CST = 1, 'Coasted'")) if status.get(key)]
    height = items.get("I020/105")
    alt_m = None
    if height is not None:
        alt_m = FORMS["geometric_height"].from_raw(height["geometric_height_raw"]) * FEET_TO_METRES
    return Position(
        lat=lat, lon=lon, alt_m=alt_m,
        position_source=PositionSource.ESTIMATED if estimated else PositionSource.SENSOR,
        accuracy_m=None,
    ), {
        "item": "I020/041",
        "lsb_degrees": FORMS["latitude"].lsb,
        "position_source_basis": (
            "ESTIMATED: I020/170 states " + " and ".join(estimated) + ", so the position is a "
            "tracker's and not a measurement" if estimated else
            "SENSOR: a multilateration solution is a position the sensor computed from the "
            "arrival times of the target's own signals, which is none of GNSS, INERTIAL and "
            "MANUAL, and I020/170 does not state it smoothed or coasted"),
        "altitude": (
            "alt_m is I020/105, the 'Vertical distance between the target and the projection of "
            "its position on the earth’s ellipsoid, as defined by WGS84', at 6.25 ft per unit "
            "and 0.3048 m per foot. §4.3.2 says it is the item to combine with I020/041"
            if alt_m is not None else
            "None: the record carries no I020/105, and the pressure altitude in I020/090 and the "
            "local height in I020/110 are not heights above the ellipsoid"),
        "accuracy": (
            "None. I020/500's standard deviations are per axis of the local Cartesian plane and "
            "come with a correlation, so one horizontal figure would be this adapter's model and "
            "not the source's statement. They are in attributes.position_accuracy"
            if "I020/500" in items else "None: the record carries no I020/500"),
    }


def _kinematics(items: dict) -> tuple[Kinematics | None, dict | None]:
    """`Kinematics.speed_mps` from I020/202. The angle is a grid bearing and is parked."""
    item = items.get("I020/202")
    if item is None:
        return None, None
    vx = FORMS["velocity"].from_raw(item["vx_raw"])
    vy = FORMS["velocity"].from_raw(item["vy_raw"])
    speed = math.hypot(vx, vy)
    return Kinematics(speed_mps=speed, course_deg=None, climb_mps=None), {
        "item": "I020/202",
        "vx_mps": vx, "vy_mps": vy, "speed_arithmetic": "hypot(Vx, Vy)",
        "grid_bearing_deg": math.degrees(math.atan2(vx, vy)) % 360.0 if speed else None,
        "course_declined": (
            "§4.3.1: 'The Y-axis points to the geographical north at that position', the MLT "
            "System Reference Point, which no category 020 record states. The angle is therefore "
            "from grid north and differs from true north at the target by the meridian "
            "convergence, so it is parked here and course_deg, which is degrees true, is None"),
        "climb_declined": ("None: no item states a vertical rate. I020/170's CDM is a four-value "
                           "category and not a figure"),
    }


# ================================================================================== the adapter


class AsterixCat020Adapter(Adapter):
    """CAT020 data blocks in, CDM out; Entities of this adapter back out to a data block."""

    name = "cat020"
    version = "1.0.0"
    direction = "bidirectional"
    system = SYSTEM

    metadata = AdapterMetadata(
        id="cat020",
        name="ASTERIX CAT020",
        adapter_version="1.0.0",
        format=FormatRef(name="EUROCONTROL ASTERIX Category 020 — Multilateration Target Reports",
                         version="Edition 1.11"),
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
                  "conformance run --adapter cat020` computes E = PASS with D on the ledger "
                  "basis. The adapter's own statement of the round-trip claim is "
                  "tests/test_cdm_asterix_cat020_adapter.py::test_every_fixture_round_trips_byte_exactly. "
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
                "ASTERIX data blocks of category 020",
            ],
            limits=Limits(
                max_input_bytes=65535,
                max_depth=None,
                max_objects=None,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_depth":
                        "an ASTERIX data block nests only through compound items, to a depth "
                        "the UAP fixes",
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
                            "NORMATIVE. §4.7.2 makes LEN 'a two-octet field indicating the total "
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
            "the position is I020/041's WGS-84 position or it is absent: a record that states "
            "only the Cartesian position of I020/042 yields an Entity with no Position, because "
            "the reference point it is measured from is stated by another category's message",
            "I020/202 yields a speed and no course: its axes are the local plane's and north is "
            "geographical north at the reference point, not at the target",
            "the Reserved Expansion and Special Purpose fields are carried verbatim and never "
            "interpreted: the pinned document defines the contents of neither",
            "the BDS registers of I020/250, the Resolution Advisory of I020/260 and the Gray-coded "
            "Mode-C reply of I020/100 are carried undecoded, because their layouts are in "
            "documents this repository does not pin",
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
        """One data block -> an Entity per record, then an Event per record, in record order.

        Several records in one block are several reports and may name several targets. Associating
        them is a tracker's work and is not done here.
        """
        if isinstance(raw, (bytes, bytearray)):
            parsed = CAT020.parse_block(bytes(raw))
        elif isinstance(raw, dict):
            parsed = CAT020.check_twin(raw)
        else:
            raise Cat020ParseError("a CAT020 payload is a data block (bytes) or its parsed twin "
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
            CAT020, "I020/140", items, received_at, form=FORMS["tod"],
            absence=("the record carries no I020/140. §5.2.13: it 'shall be present in every "
                     "ASTERIX record, except in case of failure of all sources of "
                     "time-stamping', so this is a stated absence and not a defect"),
            range_basis=("§5.2.13 prints no range; its NOTE says the value 'is reset to zero each "
                         "day at midnight', so a day's worth of units is unreachable."))
        system, external_id, identity_basis = self._identity(record, items)
        source_ids = [SourceId(system=system, external_id=external_id)]
        position, position_basis = _position(items)
        kinematics, velocity_basis = _kinematics(items)

        attributes = self._attributes(items, time_basis)
        attributes["identity_basis"] = identity_basis
        attributes["position_basis"] = position_basis
        if velocity_basis is not None:
            attributes["velocity_basis"] = velocity_basis

        descriptor = items[_DESCRIPTOR]
        technologies = [name for name in TECHNOLOGY_TEXT if descriptor[name]]
        entity = Entity(
            source=source,
            source_ids=source_ids,
            entity_id=ids.derive(system, external_id, kind="entity"),
            # A located transmitter is something that carries one. With no technology bit set the
            # record does not say that a signal was located at all.
            entity_type=EntityType.PLATFORM if technologies else EntityType.UNKNOWN,
            affiliation=Affiliation.UNKNOWN,
            symbol=symbology.sidc_from_affiliation(Affiliation.UNKNOWN,
                                                   synthetic=self._synthetic),
            position=position,
            kinematics=kinematics,
            attributes=attributes,
            valid_from=observed_at,
            # Never closed: I020/170's TRE ends a track record in the sensor's file and not the
            # platform the identity names.
            valid_to=None,
            confidence=None,
            residual=ResidualBlock(namespace=self.metadata.format.name,
                                   data={"block": dict(block), "record": record}),
        )
        event_type, event_type_basis = self._event_type(items)
        event = Event(
            source=source,
            source_ids=source_ids,
            event_id=ids.derive(
                system, f"{external_id}|{times.render(observed_at)}|{record['index']}",
                kind="event"),
            event_type=event_type,
            severity=Severity.INFO,
            related_entities=[entity.entity_id],
            geometry=None,
            payload={
                "observed_at_basis": time_basis,
                "event_type_basis": event_type_basis,
                "severity_basis": self._severity_basis(items),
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

    # ------------------------------------------------------------------ identity

    @staticmethod
    def _identity(record: dict, items: dict) -> tuple[str, str, dict]:
        """The 24-bit address, filed by what I020/020's CF says it is; else the report itself."""
        address = (items.get("I020/220") or {}).get("address")
        basis: dict[str, Any] = {}
        if any(code["code"] == 16 for code in (items.get("I020/030") or {"codes": []})["codes"]):
            basis["caveat"] = ("I020/030 code 16, 'Duplicated or Illegal Mode S Aircraft Address': "
                               "the source says the address may not be unique, so this entity may "
                               "stand for two targets")
        if address is not None:
            cf = (items[_DESCRIPTOR].get("second_extension") or {}).get("cf")
            if cf in (1, 2):
                basis["note"] = (
                    f"I020/220, with I020/020 CF = {cf}. "
                    + ("§5.2.2 calls that a 'self-assigned “anonymous” address, a ground vehicle "
                       "address, or a surface obstruction address'" if cf == 1 else
                       "§5.2.2 calls that 'a Non-ADS-B Message received from the ADS-B system' "
                       "and does not say whose address it carries")
                    + f", so it is filed under {NONICAO_SYSTEM} and can never be fused with the "
                    "airframe that holds the same number")
                return NONICAO_SYSTEM, address, basis
            basis["note"] = (
                "I020/220, the 24-bit target address, filed under ICAO24 as every other adapter "
                "here files it, so one airframe derives one entity_id from each of them. "
                + ("I020/020 CF = 0 states a 24-bit ICAO address" if cf == 0 else
                   "I020/020 states no CF" if cf is None else
                   "I020/020 CF = 3 is 'information … not available, set for targets not providing "
                   "DF-18 messages', which is what a Mode S reply is")
            )
            return ICAO_SYSTEM, address, basis
        source = items["I020/010"]
        wgs84 = items.get("I020/041") or {}
        local = items.get("I020/042") or {}
        external_id = "|".join(str(part) for part in (
            f"{source['sac']:02X}{source['sic']:02X}",
            (items.get("I020/140") or {}).get("time_of_day_raw", "no-time"),
            wgs84.get("latitude_raw", "no-lat"), wgs84.get("longitude_raw", "no-lon"),
            local.get("x_raw", "no-x"), local.get("y_raw", "no-y"),
            record["index"]))
        basis["note"] = (
            "the record states no target address, so the id is scoped to THIS REPORT: SAC/SIC, the "
            "raw time of day, the raw positions and the record index. Not I020/161, a 12-bit track "
            "number the sensor reuses: keyed on it, two targets hours apart would become one "
            "entity. The cost is that successive reports of one such target have different ids")
        return REPORT_SYSTEM, external_id, basis

    # ------------------------------------------------------------------ the event

    @staticmethod
    def _event_type(items: dict) -> tuple[EventType, str]:
        status = items.get("I020/170") or {}
        if status.get("tre"):
            return EventType.STATUS_CHANGE, (
                "I020/170 TRE = 1, 'Last report for a track': the reportable fact is that the "
                "track ended")
        if status.get("cst"):
            return EventType.TRACK_UPDATE, (
                "I020/170 CST = 1, 'Coasted': the track was carried forward without a new "
                "measurement, so DETECTION would claim one that was not made")
        return EventType.DETECTION, ("a multilateration target report is a sensor's detection of a "
                                     "transmitter")

    @staticmethod
    def _severity_basis(items: dict) -> dict:
        """INFO always, with every statement a reader might expect to raise it named."""
        declined = []
        stat = (items.get("I020/230") or {}).get("stat")
        if stat in (2, 3, 4):
            declined.append(f"I020/230 STAT = {stat} ({STAT_TEXT[stat]}): a flight-status alert "
                            "also fires on a Mode 3/A code change")
        if (items[_DESCRIPTOR].get("first_extension") or {}).get("spi"):
            declined.append("I020/020 SPI: an ident pulse a controller asked for")
        if "I020/260" in items:
            declined.append(
                "I020/260: its Definition says 'Currently active Resolution Advisory (RA), if "
                "any' and its Encoding Rule says one 'has been generated in the last update "
                "period', and the 56 bits that would settle which are not laid out in this "
                "document")
        if (items.get("I020/310") or {}).get("trb"):
            declined.append("I020/310 TRB = 1, 'In Trouble': the document defines nothing beyond "
                            "those two words, so grading it is a consumer's act")
        return {"severity": "INFO: this category defines no emergency declaration",
                "declined": declined}

    # ------------------------------------------------------------------ attributes

    def _attributes(self, items: dict, time_basis: dict) -> dict:
        """The readings a consumer would otherwise have to compute, each with its basis.

        Every item as decoded, every spare bit and the octets themselves are in
        `Entity.residual.data.record`; nothing here is the only copy of anything.
        """
        out: dict[str, Any] = {}
        unavailable: list[str] = []
        unresolved: dict[str, Any] = {}
        if time_basis["item"] is None:
            unavailable.append("I020/140 (the record states no time of day)")

        source = items["I020/010"]
        out["data_source"] = {
            "sac": source["sac"], "sic": source["sic"],
            "basis": ("I020/010, 'Identification of the system from which the data are received'. "
                      "It names the SENSOR and not the target, so it is not a SourceId"),
        }
        out["affiliation_basis"] = (
            "UNKNOWN, always. No item states an identity, and an address, a callsign or a Mode "
            "code is not one")
        out["integrity_basis"] = (
            "ASTERIX carries no checksum at any level. What passed is the structure: LEN matched "
            "the buffer, the records tiled it, every FSPEC bit named a defined item, every item "
            "ended inside the block and the mandatory items were present. A bit flipped inside a "
            "fixed-length field passes all of that")
        self._descriptor(items, out, unavailable)
        self._heights(items, out, unresolved)
        self._cartesian(items, out)
        self._codes(items, out, unresolved)
        self._track(items, out, unresolved)
        self._vehicle(items, out, unresolved)
        self._transponder(items, out, unavailable, unresolved)
        self._accuracy(items, out)
        for ref, key in (("RE", "reserved_expansion_field"), ("SP", "special_purpose_field")):
            if ref in items:
                out[key] = {"contents": items[ref]["contents"], "basis": (
                    "carried verbatim and never interpreted: §5.3 Table 3 gives the field an FRN "
                    "and this document defines none of its contents")}
        out["unavailable_fields"] = sorted(unavailable)
        out["unresolved_raw"] = unresolved
        return out

    @staticmethod
    def _descriptor(items: dict, out: dict, unavailable: list[str]) -> None:
        descriptor = items[_DESCRIPTOR]
        technologies = [text for name, text in TECHNOLOGY_TEXT.items() if descriptor[name]]
        out["detection_technologies"] = technologies
        out["entity_type_basis"] = (
            "PLATFORM: I020/020 states at least one multilateration technology, so a transmitter "
            "was located, and a transmitter is carried by something. A field monitor (RAB) and a "
            "surface vehicle (I020/300) read PLATFORM too, and their own items say which they are"
            if technologies else
            "UNKNOWN: I020/020 sets no technology bit, so the record does not say what was located")
        first = descriptor.get("first_extension")
        if first is not None:
            out["report_flags"] = {
                "field_monitor": bool(first["rab"]),
                "special_position_identification": bool(first["spi"]),
                "chain": 2 if first["chn"] else 1,
                "transponder_ground_bit": bool(first["gbs"]),
                "corrupted_replies": bool(first["crt"]),
                "simulated_target": bool(first["sim"]),
                "test_target": bool(first["tst"]),
                "basis": ("I020/020 first extension. SIM and TST are the sensor's statements about "
                          "one report and never change source.synthetic, which is a declaration "
                          "about the feed"),
            }
        second = descriptor.get("second_extension")
        if second is not None:
            out["address_kind"] = {"cf": second["cf"], "text": second["cf_text"]}
            if second["cf"] == 3:
                unavailable.append("I020/020 CF ('Information not available')")

    @staticmethod
    def _heights(items: dict, out: dict, unresolved: dict) -> None:
        level = items.get("I020/090")
        if level is not None:
            out["flight_level"] = {
                "flight_level": FORMS["flight_level"].from_raw(level["flight_level_raw"]),
                "not_validated": bool(level["v"]), "garbled": bool(level["g"]),
                "basis": ("I020/090, 1/4 FL per unit in two's complement: a pressure altitude and "
                          "never Position.alt_m"),
            }
        height = items.get("I020/105")
        if height is not None:
            out["geometric_height"] = {
                "feet": FORMS["geometric_height"].from_raw(height["geometric_height_raw"]),
                "basis": "I020/105, above the WGS-84 ellipsoid, 6.25 ft per unit",
            }
        measured = items.get("I020/110")
        if measured is not None:
            out["measured_height"] = {
                "feet": FORMS["measured_height"].from_raw(measured["measured_height_raw"]),
                "basis": ("I020/110, 'Height above local 2D co-ordinate system in reference to the "
                          "MLT System Reference Point': a height above a point the record does not "
                          "state, so it is not Position.alt_m"),
            }
        mode_c = items.get("I020/100")
        if mode_c is not None:
            unresolved["I020/100 Mode-C reply"] = {
                "gray_raw": mode_c["mode_c_gray_raw"],
                "reason": ("not decoded. §5.2.10 sends the item only when 'a not validated or "
                           "undecodable Mode C has been received', so a decoded altitude would be "
                           "the value the item exists to say is not available"),
            }

    @staticmethod
    def _cartesian(items: dict, out: dict) -> None:
        local = items.get("I020/042")
        if local is not None:
            out["cartesian_position"] = {
                "x_metres": FORMS["cartesian"].from_raw(local["x_raw"]),
                "y_metres": FORMS["cartesian"].from_raw(local["y_raw"]),
                "cartesian_basis": (
                    "I020/042, never converted. It is measured from the MLT System Reference "
                    "Point, which I019/600 or I025/600 states and no category 020 item does, and "
                    "§4.3.1 names the projection only by example ('e.g. a stereographical "
                    "projection')"),
            }
        acceleration = items.get("I020/210")
        if acceleration is not None:
            out["acceleration"] = {
                "ax_mps2": FORMS["acceleration"].from_raw(acceleration["ax_raw"]),
                "ay_mps2": FORMS["acceleration"].from_raw(acceleration["ay_raw"]),
                "basis": ("I020/210, in the same local plane. Its NOTE says 'Maximum value means "
                          "“maximum value or above”', so a figure at either end is a bound"),
            }

    @staticmethod
    def _codes(items: dict, out: dict, unresolved: dict) -> None:
        for ref, key, smoothed in (
                ("I020/070", "mode_3a_code", "the code was not extracted during the last update "
                                             "period"),
                ("I020/050", "mode_2_code", "a local tracker smoothed the code"),
                ("I020/055", "mode_1_code", "a local tracker smoothed the code")):
            item = items.get(ref)
            if item is not None:
                out[key] = {"code": item["code"], "not_validated": bool(item["v"]),
                            "garbled": bool(item["g"]), "l": item["l"],
                            "l_meaning": f"when set, {smoothed}",
                            "basis": f"{ref}, octal. An assigned and reused code, not an identity"}
        warning = items.get("I020/030")
        if warning is not None:
            out["warning_error_conditions"] = {
                "codes": warning["codes"],
                "basis": ("I020/030 in wire order, repeats kept: 'a series of one or more W/E "
                          "conditions can be reported per target report'"),
            }
            undefined = [c["code"] for c in warning["codes"] if c["text"] is None or c["code"] == 0]
            if undefined:
                unresolved["I020/030"] = {
                    "raw": undefined,
                    "reason": ("§5.2.3's table gives these codes no meaning; it spells 0 'Not "
                               "defined; never used.'")}
        identification = items.get("I020/245")
        if identification is not None:
            out["target_identification"] = {
                "identification": identification["identification"],
                "sti": identification["sti"], "sti_text": identification["sti_text"],
                "basis": ("I020/245, eight six-bit characters by the ICAO Annex 10 alphabet its "
                          "NOTE cites. '#' marks a code that alphabet does not define"),
            }
            if "#" in identification["identification"]:
                unresolved["I020/245 characters"] = {
                    "raw": identification["identification_raw"],
                    "reason": "a six-bit code the ICAO alphabet does not define, kept as '#'"}
            if identification["sti_text"] is None:
                unresolved["I020/245 STI"] = {"raw": identification["sti"],
                                              "reason": "§5.2.20 spells the value 'Not defined'"}

    @staticmethod
    def _track(items: dict, out: dict, unresolved: dict) -> None:
        number = items.get("I020/161")
        if number is not None:
            out["track_number"] = {
                "track_number": number["track_number"],
                "basis": ("I020/161, 'a unique reference to a track record within a particular "
                          "track file': the sensor's own number, reused, and never an identity"),
            }
        status = items.get("I020/170")
        if status is not None:
            extent = status.get("first_extent") or {}
            out["track_status"] = {
                "in_initiation": bool(status["cnf"]), "last_report": bool(status["tre"]),
                "coasted": bool(status["cst"]), "vertical_mode": status["cdm_text"],
                "horizontal_manoeuvre": bool(status["mah"]),
                "smoothed_position": bool(status["sth"]),
                "ghost_track": bool(extent["gho"]) if extent else None,
                "basis": ("I020/170. A tracker's own states: none is a probability, so confidence "
                          "stays None, and a ghost track is emitted in full with the sensor's "
                          "verdict beside it"),
            }
            if status["cdm"] == 3:
                unresolved["I020/170 CDM"] = {"raw": 3, "reason": "§5.2.15 spells the value "
                                                                  "'Invalid'"}

    @staticmethod
    def _vehicle(items: dict, out: dict, unresolved: dict) -> None:
        fleet = items.get("I020/300")
        if fleet is not None:
            out["vehicle_fleet"] = {"vfi": fleet["vfi"], "text": fleet["vfi_text"],
                                    "basis": "I020/300, a surface vehicle's fleet"}
            if fleet["vfi_text"] is None:
                unresolved["I020/300 VFI"] = {"raw": fleet["vfi"],
                                              "reason": "§5.2.23 defines 0 to 16"}
        message = items.get("I020/310")
        if message is not None:
            out["vehicle_message"] = {
                "in_trouble": bool(message["trb"]), "msg": message["msg"],
                "text": message["msg_text"],
                "basis": "I020/310, a message the vehicle's crew selected"}
            if message["msg_text"] is None:
                unresolved["I020/310 MSG"] = {"raw": message["msg"],
                                              "reason": "§5.2.24 defines 1 to 5"}

    @staticmethod
    def _transponder(items: dict, out: dict, unavailable: list[str], unresolved: dict) -> None:
        comms = items.get("I020/230")
        if comms is not None:
            out["transponder_status"] = {
                "communications": comms["com_text"], "flight_status": comms["stat_text"],
                "cas_extended_version": comms["casevn_text"],
                "basis": ("I020/230. COM = 0 is also what is sent when 'the datalink capability "
                          "has not been extracted yet', and CASEVN has a meaning only when the two "
                          "low bits of B1B are 11"),
            }
            for field, value, text in (("COM", comms["com"], comms["com_text"]),
                                       ("CASEVN", comms["casevn"], comms["casevn_text"]),
                                       ("STAT", comms["stat"], comms["stat_text"])):
                if text is None:
                    unresolved[f"I020/230 {field}"] = {
                        "raw": value, "reason": "§5.2.19 does not assign the value"}
            if comms["stat"] == 7:
                unavailable.append("I020/230 STAT ('Information not yet extracted')")
        elif items[_DESCRIPTOR]["ms"]:
            unavailable.append(
                "I020/230: §5.2.19 has it 'present in every ASTERIX record conveying data related "
                "to a Mode S target', I020/020 states Mode-S multilateration and the item is "
                "absent. Recorded and not refused: no item states whether the target itself is a "
                "Mode S target")
        if "I020/250" in items:
            out["bds_registers"] = {
                "registers": items["I020/250"]["registers"],
                "basis": ("I020/250, 56 bits each and not decoded: the register layouts are in "
                          "EUROCAE ED-73F, which is not pinned here"),
            }
        if "I020/260" in items:
            out["acas_resolution_advisory"] = {
                "acas_ra": items["I020/260"]["acas_ra"],
                "basis": ("I020/260, the contents of BDS register 3,0, not decoded: this document "
                          "lays out none of the 56 bits. For ACAS Xu the second half is BDS "
                          "register 3,1 in I020/250"),
            }

    @staticmethod
    def _accuracy(items: dict, out: dict) -> None:
        accuracy = items.get("I020/500")
        if accuracy is not None:
            figures: dict[str, Any] = {}
            if "dop" in accuracy:
                figures["dop"] = {
                    "x": FORMS["dop"].from_raw(accuracy["dop"]["dop_x_raw"]),
                    "y": FORMS["dop"].from_raw(accuracy["dop"]["dop_y_raw"]),
                    "xy_raw": accuracy["dop"]["dop_xy_raw"],
                }
            if "sdp" in accuracy:
                figures["standard_deviation"] = {
                    "x_metres": FORMS["sigma_position"].from_raw(accuracy["sdp"]["sigma_x_raw"]),
                    "y_metres": FORMS["sigma_position"].from_raw(accuracy["sdp"]["sigma_y_raw"]),
                    "correlation_raw": accuracy["sdp"]["correlation_raw"],
                }
            if "sdh" in accuracy:
                figures["standard_deviation_of_geometric_height_metres"] = \
                    FORMS["sigma_height"].from_raw(accuracy["sdh"]["sigma_height_raw"])
            out["position_accuracy"] = {
                **figures,
                "basis": ("I020/500, on the axes of the local plane. DOP-xy and the correlation "
                          "are given raw: §5.2.26 does not say whether DOP-xy is signed, and it "
                          "states an LSB of 0.25 for a correlation coefficient, whose magnitude "
                          "cannot exceed 1. Its NOTE recommends the Reserved Expansion Field's "
                          "accuracy item instead, which this document does not define"),
            }
        devices = items.get("I020/400")
        if devices is not None:
            out["contributing_devices"] = {
                "device_numbers": devices["contributing_devices"],
                "basis": ("I020/400, numbered from right to left. 'The actual meaning of the "
                          "individual bits is implementation dependent', so a number names a "
                          "receiver or a transmitter only to the system that sent it"),
            }

    # ------------------------------------------------------------------ egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """Entities this adapter made, back to one data block, octet for octet.

        The octets come from the decoded record in `residual`, never from the CDM view: a latitude
        in degrees is a one-way reading, and re-deriving the field from it would hide a conversion
        defect in both directions at once. An Entity whose position or motion no longer says what
        its record says is refused, because emitting the record would discard the change silently.
        """
        entities = [obj for obj in objects if isinstance(obj, Entity)]
        if not entities:
            raise Cat020ParseError(
                f"nothing to emit: {len(objects)} object(s) and no Entity among them. A Track or "
                "an Event carries no SAC/SIC and no target report descriptor, and §5.2.1 and "
                "§5.2.2 require both in every record")
        return CAT020.build_block([self._record(entity) for entity in entities])

    def _record(self, entity: Entity) -> dict:
        data = entity.residual.data if entity.residual is not None else {}
        record = data.get("record")
        if entity.source.adapter != self.name or not isinstance(record, dict) \
                or not {"items", "fspec"} <= set(record):
            raise Cat020ParseError(
                f"Entity {entity.entity_id} did not come from this adapter (source.adapter is "
                f"{entity.source.adapter!r}) or no longer carries its record in residual.data. "
                "There is no SAC/SIC and no target report descriptor to write, and §5.2.1 and "
                "§5.2.2 require both in every record")
        items = record["items"]
        if _position(items)[0] != entity.position or _kinematics(items)[0] != entity.kinematics:
            raise Cat020ParseError(
                f"Entity {entity.entity_id} was changed after it was read: its position or motion "
                "is not what its own record states. This adapter re-emits a record and does not "
                "write a new measurement in a sensor's name")
        return record
