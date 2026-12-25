"""ASTERIX Category 010 — Monosensor Surface Movement Data -> CDM, and back to the octets.

Adapter #38.

The document is EUROCONTROL SUR.ET1.ST05.2000-STD-07-01, "Surveillance Data Exchange, Part 7:
Category 010, Transmission of Monosensor Surface Movement Data", Edition 1.1 of 27 March 2007,
pinned at `fixtures/cat010/spec/cat010_pin.json`. The octets are read by `cat010_codec.py`; this
module holds what they mean. Every § below is that document's.

ONE CATEGORY, TWO KINDS OF RECORD
---------------------------------
I010/000 tells them apart (§5.2.1) and §4.8.1 gives both one UAP.

* **001 Target Report** -> an Entity for the target and one Event. The `asterix_cat048.py` reading.
* **002 Start of Update Cycle, 003 Periodic Status, 004 Event-triggered Status** -> an Entity for
  the SENSOR and one STATUS_CHANGE Event. The `asterix_cat034.py` reading.
* **Any other value** -> the sensor's Entity and an ADVISORY STATUS_CHANGE, the raw value in
  `attributes.unresolved_raw`. §5.2.1 NOTE 2 reserves every value for common standard use, so an
  undefined one is not a private extension and not a malformed record.

WHAT A TARGET IS
----------------
Surface targets are aircraft, helicopters and ground vehicles, and the record says which only in
I010/020's TOT and, for a vehicle, in I010/300. `Entity.entity_type` is PLATFORM when one of them
states it, FACILITY for a field monitor (RAB: a "fixed transponder"), and UNKNOWN otherwise. A
target with a transponder address is NOT read as an aircraft: ground vehicles carry them too.

WHERE A TARGET IS
-----------------
I010/041 is WGS-84 and is used as stated. I010/040 and I010/042 are relative to the sensor or to
the system's reference point, which no item of the category states, so they give a position only
when the caller supplies `sensor_position` — configuration, never read from another message — and
only when the arithmetic has every input. `_position` holds the order and each refusal's reason.

WHAT THE OUTPUT ORDER IS
------------------------
Every record's Entity in block order, then every record's Event in block order. Entity `n` is record
`n`, which is what lets the preservation ledger hold each record's leaves to its own object.
"""
from __future__ import annotations

import datetime as _dt
import math
from typing import Any

from synapse_cdm import ids, lossless, symbology, times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters import cat010_codec as codec
from synapse_cdm.adapters import cat048_codec as geodesy
from synapse_cdm.enums import Affiliation, EntityType, EventType, PositionSource, Severity
from synapse_cdm.manifest import (AdapterMetadata, Capabilities, ClaimStatus, Direction, Evidence,
                                  FormatRef, LicenseClass, LimitBasis, LimitKind, Limitation,
                                  Limits, Maturity, MaturityLevel, Residual, UnknownFields,
                                  WireBinding)
from synapse_cdm.models import CDMBase, Entity, Event, Kinematics, Position, SourceId

SYSTEM = "ASTERIX_CAT010"

#: I010/220 is the 24-bit address `adsb.py`, `asterix_cat021.py` and `asterix_cat048.py` file under
#: this name, so one airframe derives one entity_id through any of them.
ICAO_SYSTEM = "ICAO24"

#: The namespace of a target report that states no usable address: the id is the REPORT's.
REPORT_SYSTEM = "CAT010_REPORT"

#: The namespace of the SAC/SIC pair. NOT the `ASTERIX_SAC_SIC` that `asterix_cat034.py` uses:
#: that name says the pair is allocated across the ASTERIX family, and §4.5.3 fixes this
#: category's SAC to zero "to indicate a local data flow", so the pair is unique on one airport
#: only and 00/01 is a different sensor on the next one.
STATION_SYSTEM = "ASTERIX_CAT010_LOCAL"

CATEGORY = 10
#: CAT (1) and LEN (2); §4.8.2 makes LEN count both.
BLOCK_HEADER_OCTETS = 3
#: LEN is two octets, so no block is longer.
MAX_BLOCK_OCTETS = 0xFFFF


class Cat010ParseError(ValueError):
    """A block or an object this adapter refuses."""


def _refuse(message: str, data: bytes, offset: int, span: int = 8) -> Cat010ParseError:
    window = data[max(0, offset - 2):offset + span]
    return Cat010ParseError(
        f"{message} (at octet {offset} of {len(data)}; octets here: {window.hex()})")


# ===================================================================== the vocabularies

TARGET_REPORT = 1

#: §5.2.1 NOTE 3.
MESSAGE_TYPE_TEXT = {1: "Target Report", 2: "Start of Update Cycle", 3: "Periodic Status Message",
                     4: "Event-triggered Status Message"}

#: §5.2.3.
TYP_TEXT = {0: "SSR multilateration", 1: "Mode S multilateration", 2: "ADS-B", 3: "PSR",
            4: "Magnetic Loop System", 5: "HF multilateration", 6: "Not defined",
            7: "Other types"}
TYP_ADSB = 2
LOP_TEXT = {0: "Undetermined", 1: "Loop start", 2: "Loop finish"}
TOT_TEXT = {0: "Undetermined", 1: "Aircraft", 2: "Ground vehicle", 3: "Helicopter"}

#: §5.2.13.
CST_TEXT = {0: "No extrapolation",
            1: "Predictable extrapolation due to sensor refresh period",
            2: "Predictable extrapolation in masked area",
            3: "Extrapolation due to unpredictable absence of detection"}
TOM_TEXT = {0: "Unknown type of movement", 1: "Taking-off", 2: "Landing",
            3: "Other types of movement"}
DOU_TEXT = {0: "No doubt", 1: "Doubtful correlation (undetermined reason)",
            2: "Doubtful correlation in clutter", 3: "Loss of accuracy",
            4: "Loss of accuracy in clutter", 5: "Unstable track", 6: "Previously coasted"}
MRS_TEXT = {0: "Merge or split indication undetermined",
            1: "Track merged by association to plot",
            2: "Track merged by non-association to plot", 3: "Split track"}

#: §5.2.19.
STI_TEXT = {0: "Callsign or registration downlinked from transponder",
            1: "Callsign not downlinked from transponder",
            2: "Registration not downlinked from transponder"}

#: §5.2.22.
VFI_TEXT = {0: "Unknown", 1: "ATC equipment maintenance", 2: "Airport maintenance", 3: "Fire",
            4: "Bird scarer", 5: "Snow plough", 6: "Runway sweeper", 7: "Emergency", 8: "Police",
            9: "Bus", 10: "Tug (push/tow)", 11: "Grass cutter", 12: "Fuel", 13: "Baggage",
            14: "Catering", 15: "Aircraft maintenance", 16: "Flyco (follow me)"}

#: §5.2.23.
MSG_TEXT = {1: "Towing aircraft", 2: "\"Follow me\" operation", 3: "Runway check",
            4: "Emergency operation (fire, medical…)",
            5: "Work in progress (maintenance, birds scarer, sweepers…)"}

#: §5.2.25.
NOGO_TEXT = {0: "Operational", 1: "Degraded", 2: "NOGO"}
#: `asterix_cat023.py`'s grading of a service status: not running is CRITICAL, degraded is WARNING.
NOGO_SEVERITY = {0: Severity.INFO, 1: Severity.WARNING, 2: Severity.CRITICAL}
SEVERITY_ORDER = (Severity.INFO, Severity.ADVISORY, Severity.WARNING, Severity.CRITICAL)


# ========================================================================= the UAP

#: §5.3 Table 3: FRN -> item. FRN 26 is "Spare" and is absent here, so a set bit refuses.
UAP_BY_FRN: dict[int, str] = {
    1: "I010/010", 2: "I010/000", 3: "I010/020", 4: "I010/140", 5: "I010/041", 6: "I010/040",
    7: "I010/042", 8: "I010/200", 9: "I010/202", 10: "I010/161", 11: "I010/170", 12: "I010/060",
    13: "I010/220", 14: "I010/245", 15: "I010/250", 16: "I010/300", 17: "I010/090",
    18: "I010/091", 19: "I010/270", 20: "I010/550", 21: "I010/310", 22: "I010/500",
    23: "I010/280", 24: "I010/131", 25: "I010/210", 27: "SP", 28: "RE",
}
FRN_BY_ITEM = {item: frn for frn, item in UAP_BY_FRN.items()}
DATA_ITEMS = tuple(sorted(item for item in FRN_BY_ITEM if item.startswith("I010/")))

ALWAYS_MANDATORY = ("I010/000", "I010/010")


def _table_2_column(target: bool, status: str) -> dict[str, str]:
    column = {item: ("O" if target else "X") for item in DATA_ITEMS}
    column.update({"I010/000": "M", "I010/010": "M", "I010/140": "M", "I010/550": status})
    if target:
        column["I010/020"] = "M"
    return column


#: §5.2.1 Table 2, column by column: M mandatory, O optional, X never present.
TABLE_2: dict[int, dict[str, str]] = {
    1: _table_2_column(True, "X"), 2: _table_2_column(False, "O"),
    3: _table_2_column(False, "M"), 4: _table_2_column(False, "M"),
}


# ====================================================================== parsing a block


def _parse_record(data: bytes, offset: int, *, index: int) -> tuple[dict, int]:
    start = offset
    try:
        frns, fspec, at = codec.read_fspec(data, offset)
    except codec.CodecError as exc:
        raise _refuse(f"record {index}: {exc}", data, start) from exc
    items: dict[str, dict] = {}
    octets: dict[str, str] = {}
    for frn in frns:
        item = UAP_BY_FRN.get(frn)
        if item is None:
            raise _refuse(
                f"record {index}: the FSPEC sets FRN {frn}, which Table 3 calls 'Spare'. It has no "
                "item and no length, so it cannot be skipped without losing the place of every "
                "item after it", data, start)
        try:
            length = codec.item_length(item, data, at)
        except codec.CodecError as exc:
            raise _refuse(f"record {index}: {exc}", data, at) from exc
        block = data[at:at + length]
        if len(block) != length:
            raise _refuse(f"record {index}: item {item} needs {length} octet(s) and the block has "
                          f"{len(block)} left", data, at)
        items[item] = codec.decode_item(item, block)
        octets[item] = block.hex()
        at += length

    column = TABLE_2.get((items.get("I010/000") or {}).get("message_type"), {})
    required = set(ALWAYS_MANDATORY) | {item for item, rule in column.items() if rule == "M"}
    missing = sorted(required - set(items))
    if missing:
        raise _refuse(
            f"record {index} is missing {', '.join(missing)}, which §5.2.1's Table 2 makes "
            "mandatory for its message type. The category carries no checksum, so a missing "
            "mandatory item is the only sign of a record that is not what it claims to be",
            data, start)
    return {"index": index, "fspec": fspec.hex(), "items": items, "item_octets": octets}, at


def parse_block(data: bytes) -> dict:
    """One data block into its parsed twin."""
    if len(data) < BLOCK_HEADER_OCTETS:
        raise Cat010ParseError(f"a CAT010 data block is at least {BLOCK_HEADER_OCTETS} octets "
                               f"(CAT and LEN); got {len(data)}: {data.hex()}")
    if data[0] != CATEGORY:
        raise _refuse(f"the CAT octet is {data[0]}, not {CATEGORY}: another category read against "
                      "this UAP gives plausible wrong values and no error", data, 0)
    stated = codec.read_unsigned(data, 1, 2)
    if stated != len(data):
        raise _refuse(f"LEN says {stated} octets and the buffer holds {len(data)}. §4.8.2 makes "
                      "LEN the total length of the Data Block, CAT and LEN included", data, 1)
    records: list[dict] = []
    at = BLOCK_HEADER_OCTETS
    while at < len(data):
        record, at = _parse_record(data, at, index=len(records))
        records.append(record)
    if not records:
        raise Cat010ParseError(f"the block holds no record. Octets: {data.hex()}")
    return {"block": {"category": CATEGORY, "length": stated, "record_count": len(records)},
            "records": records}


def build_block(records: list[dict]) -> bytes:
    """Parsed records back to one block. LEN is recomputed; each FSPEC goes out as it came in.

    Every item is ENCODED from its fields and then compared with the octets kept on ingest, so the
    byte-exact round trip is a property of the codec and not of a copy.
    """
    body = bytearray()
    for record in records:
        fspec = bytes.fromhex(record["fspec"])
        frns, _octets, _end = codec.read_fspec(fspec, 0)
        body += fspec
        for frn in frns:
            item = UAP_BY_FRN[frn]
            emitted = codec.encode_item(item, record["items"][item])
            kept = record.get("item_octets", {}).get(item)
            if kept is not None and emitted.hex() != kept:
                raise Cat010ParseError(f"{item} encodes to {emitted.hex()} and arrived as {kept}: "
                                       "the parsed fields and the octets kept beside them disagree")
            body += emitted
    total = len(body) + BLOCK_HEADER_OCTETS
    if total > MAX_BLOCK_OCTETS:
        raise Cat010ParseError(f"these records need {total} octets and LEN reaches "
                               f"{MAX_BLOCK_OCTETS}: emit them as several blocks")
    return bytes([CATEGORY]) + codec.write_unsigned(total, 2) + bytes(body)


def _checked_twin(twin: dict) -> dict:
    """A parsed twin, held to every rule its octets are held to.

    The twin is encoded and parsed again, so a missing mandatory item, a field too wide for its
    bits or a count that disagrees with its list is refused here with the octet path's own reason.
    """
    records = twin.get("records")
    if not isinstance(records, list) or not records:
        raise Cat010ParseError(f"the payload holds no records; its top-level keys are "
                               f"{sorted(map(str, twin))}")
    try:
        reread = parse_block(build_block(records))
    except (KeyError, TypeError, AttributeError, codec.CodecError) as exc:
        raise Cat010ParseError("the parsed twin does not describe a CAT010 data block: "
                               f"{type(exc).__name__}: {exc}") from exc
    if reread != twin:
        raise Cat010ParseError("the parsed twin is not what its own octets parse to: a length, a "
                               "count or an index in it disagrees with its records")
    return twin


# ============================================================================ the time


def _observed_at(items: dict, received_at: _dt.datetime) -> tuple[_dt.datetime, dict]:
    """The instant nearest to receipt that has the stated time of day.

    The format states a time of day and never a date (§5.2.11: "The time of day value is reset to
    zero each day at midnight"), so the date comes from the injected clock.
    """
    item = items.get("I010/140")
    if item is None:
        return received_at, {
            "item": None,
            "reason": "the record states no time of day, and its message type is one Table 2 has "
                      "no column for, so nothing makes I010/140 mandatory; the injected clock's "
                      "instant stands in"}
    seconds = codec.from_raw("tod", item["time_of_day_raw"])
    if seconds >= codec.SECONDS_PER_DAY:
        raise Cat010ParseError(
            f"I010/140 states {seconds!r} s since midnight and a day has {codec.SECONDS_PER_DAY}. "
            "§5.2.11 prints no range, but it resets the value to zero at midnight, so 86400 s and "
            "above are times of no day. Refused rather than reduced modulo a day, which would move "
            "the record by hours and say nothing")
    candidates = []
    for days in (-1, 0, 1):
        midnight = _dt.datetime.combine(received_at.date() + _dt.timedelta(days=days), _dt.time(),
                                        tzinfo=_dt.timezone.utc)
        candidates.append((days, midnight + _dt.timedelta(seconds=seconds)))
    days, instant = min(candidates, key=lambda pair: abs(pair[1] - received_at))
    return instant, {
        "item": "I010/140", "time_of_day_s": seconds,
        "date_from": {-1: "the day before receipt: a midnight rollover was applied",
                      0: "the day of receipt",
                      1: "the day after receipt: a midnight rollover was applied"}[days],
    }


# ======================================================================== the position


def _parts(items: dict, item: str) -> dict:
    """The fields of an item with extents, merged; a part not sent leaves its fields absent."""
    merged: dict[str, int] = {}
    for part in (items.get(item) or {}).get("parts", ()):
        merged.update(part)
    return merged


def _height_difference(items: dict, site_alt_m: float) -> tuple[float | None, str]:
    """The target's height above the sensor, in metres, and where it came from."""
    if "I010/091" in items:
        feet = codec.from_raw("height", items["I010/091"]["height_raw"])
        return feet * codec.FEET_TO_METRES, (
            "I010/091, height above the local 2D co-ordinate reference system (§5.2.9), whose "
            "origin §4.3.2.2 puts at the radar head")
    level = items.get("I010/090")
    if level is not None and not level["v"] and not level["g"]:
        metres = codec.from_raw("flight_level", level["flight_level_raw"]) * 100 \
            * codec.FEET_TO_METRES
        return metres - site_alt_m, (
            "I010/090, a PRESSURE altitude standing in for a geometric height, minus the "
            "injected site's altitude")
    return None, "no I010/091 and no validated, ungarbled I010/090"


def _position(items: dict, site: tuple[float, float, float] | None) -> tuple[Position | None, dict]:
    """`Entity.position` and its basis. The first of these that has every input:

    1. I010/041, WGS-84, as stated.
    2. I010/042 when I010/170 TCC = 1: a ground-plane vector from the reference point.
    3. I010/040: a slant range and azimuth from the sensor, with a height to correct it by.
    4. I010/042 when TCC = 0: §4.3.2.1's X = RHO sin(THETA), Y = RHO cos(THETA), a slant range
       again, so the same height is needed.

    2 to 4 need the injected site. Without I010/170 nothing says which plane I010/042 is in
    (§4.3.2.2: "signalled by a flag within the Track Status Data Item"), so it is left parked.
    """
    track = _parts(items, "I010/170")
    extrapolated = bool(track.get("cst"))
    declined: list[str] = []

    stated = items.get("I010/041")
    if stated is not None:
        lat = codec.from_raw("latitude", stated["latitude_raw"])
        lon = codec.from_raw("longitude", stated["longitude_raw"])
        if not -90.0 <= lat <= 90.0:
            raise Cat010ParseError(
                f"I010/041 states a latitude of {lat!r} degrees and §5.2.5 states 'Range -90 <= "
                "latitude <= 90 deg.'. Refused rather than clamped: a clamped target is a target "
                "somewhere real")
        adsb = _parts(items, "I010/020").get("typ") == TYP_ADSB
        source = (PositionSource.ESTIMATED if extrapolated
                  else PositionSource.GNSS if adsb else PositionSource.SENSOR)
        return Position(lat=lat, lon=lon, position_source=source), {
            "item": "I010/041", "derived": False,
            "position_source": "ESTIMATED: I010/170 CST says the track is extrapolated"
                               if extrapolated else
                               "GNSS: I010/020 TYP = ADS-B, the target's own report" if adsb else
                               "SENSOR: the surveillance system's own solution",
        }

    basis: dict[str, Any] = {"item": None, "derived": False}
    cartesian, polar = items.get("I010/042"), items.get("I010/040")
    if cartesian is None and polar is None:
        basis["reason"] = "the record states no position in any of its three forms"
        return None, basis
    if site is None:
        basis["reason"] = ("the position is relative to the sensor or to the system's reference "
                           "point, no item of the category states where that is, and no "
                           "sensor_position was injected")
        return None, basis

    lat0, lon0, alt0 = site
    delta, height_basis = _height_difference(items, alt0)

    def ground(slant_m: float, item: str) -> float | None:
        if delta is None:
            declined.append(f"{item} is a slant range and there is no height to correct it by "
                            f"({height_basis}); a height of zero is not assumed")
            return None
        if abs(delta) > slant_m:
            declined.append(f"{item}: the height difference {delta:.1f} m exceeds the slant range "
                            f"{slant_m:.1f} m, so no ground range exists")
            return None
        return math.sqrt(slant_m * slant_m - delta * delta)

    distance = azimuth = item = None
    x = y = 0.0
    if cartesian is not None:
        x = codec.from_raw("cartesian", cartesian["x_raw"])
        y = codec.from_raw("cartesian", cartesian["y_raw"])
    if cartesian is not None and track.get("tcc") == 1:
        item, distance, azimuth = "I010/042", math.hypot(x, y), math.degrees(math.atan2(x, y))
    if distance is None and polar is not None:
        distance = ground(codec.from_raw("rho", polar["rho_raw"]), "I010/040")
        item, azimuth = "I010/040", codec.from_raw("theta", polar["theta_raw"])
    if distance is None and cartesian is not None:
        if track.get("tcc") == 0:
            distance = ground(math.hypot(x, y), "I010/042")
            item, azimuth = "I010/042", math.degrees(math.atan2(x, y))
        else:
            declined.append("I010/042: the record carries no I010/170, and its TCC bit is what "
                            "says whether X and Y are slant or ground components (§4.3.2.2)")
    if declined:
        basis["declined"] = declined
    if distance is None:
        basis["reason"] = "no relative position in the record has every input a conversion needs"
        return None, basis

    lat, lon = geodesy.direct(lat0, lon0, azimuth % 360.0, distance)
    basis.update({
        "item": item, "derived": True,
        "arithmetic": "THIS ADAPTER'S, not the document's: the WGS-84 geodesic direct solution "
                      "from the injected site. §4.3.2.2 names the ellipsoid and leaves the "
                      "projection to 'a suitable projection technique'",
        "sensor_position": {"lat": lat0, "lon": lon0, "alt_m": alt0},
        "ground_range_m": round(distance, 3), "azimuth_deg": round(azimuth % 360.0, 6),
        "height_difference": None if item == "I010/042" and track.get("tcc") == 1
        else {"metres": round(delta, 3), "from": height_basis},
    })
    return Position(lat=lat, lon=lon,
                    position_source=PositionSource.ESTIMATED if extrapolated
                    else PositionSource.SENSOR), basis


def _kinematics(items: dict) -> tuple[Kinematics | None, dict | None]:
    """I010/200 when present, else I010/202. No item states a vertical rate."""
    polar, cartesian = items.get("I010/200"), items.get("I010/202")
    if polar is not None:
        speed = codec.from_raw("ground_speed", polar["ground_speed_raw"]) * codec.METRES_PER_NM
        course = codec.from_raw("track_angle", polar["track_angle_raw"])
        item = "I010/200"
    elif cartesian is not None:
        vx = codec.from_raw("velocity", cartesian["vx_raw"])
        vy = codec.from_raw("velocity", cartesian["vy_raw"])
        speed = round(math.hypot(vx, vy), 6)
        # A vector of length zero has no direction, and 0 degrees would be a course due north.
        course = round(math.degrees(math.atan2(vx, vy)), 6) % 360.0 if speed else None
        item = "I010/202"
    else:
        return None, None
    return Kinematics(speed_mps=speed, course_deg=course), {
        "item": item,
        "north": "local geographical north at the sensor or reference point: §4.3 states it for "
                 "azimuths and for the Y axis, and neither velocity item repeats it",
    }


# ======================================================================== the adapter


class AsterixCat010Adapter(Adapter):
    """CAT010 data blocks in, CDM out; CAT010-origin Entities back out to one data block."""

    name = "cat010"
    version = "1.0.0"
    direction = "bidirectional"
    system = SYSTEM

    metadata = AdapterMetadata(
        id="cat010",
        name="ASTERIX CAT010",
        adapter_version="1.0.0",
        format=FormatRef(name="EUROCONTROL ASTERIX Category 010 — Monosensor Surface Movement Data",
                         version="Edition 1.1"),
        binding=WireBinding.STANDARD,
        direction=Direction.BIDIRECTIONAL,
        license_class=LicenseClass.PUBLIC_GOVERNMENT,
        maturity=Maturity(
            level=MaturityLevel.L4,
            basis="L4 ROUND-TRIP VERIFIED, from evidence that runs today. The harness's "
                  "`translate`, `schema` and `provenance` checks are PASS on every fixture of this "
                  "adapter (L1 to L3). Its `lossless` column rests on the PATH-BOUND LEDGER: this "
                  "adapter declares `MAPPINGS` that hold every leaf of record n to Entity n's "
                  "structured residual, and the ledger reports no LOST leaf on any fixture. Its "
                  "`roundtrip` column is PASS: `from_cdm(to_cdm(raw))` reproduces every byte "
                  "fixture octet for octet under the declared `bytes` tolerance "
                  "(`ROUNDTRIP_TOLERANCE`), each item re-encoded from its fields, so `synapse "
                  "conformance run --adapter cat010` computes E = PASS. The adapter's own statement "
                  "of the round-trip claim is "
                  "tests/test_cdm_asterix_cat010_adapter.py::test_every_fixture_round_trips_byte_for_byte. "
                  "L5 is NOT declared: the rung above L4 rests on `M` (streaming) being "
                  "inapplicable, and a rung passed vacuously is not a rung declared "
                  "(ARCHITECTURE.md §3.6, rule 4).",
            external_exercise=None,
        ),
        claim_status=ClaimStatus.VERIFIED,
        claim_external_system=None,
        profiles=[],
        capabilities=Capabilities(
            wire=True,
            directions_exercised=["ingest", "egress"],
            message_types=[
                "001 Target Report — an Entity for the target and one Event",
                "002 Start of Update Cycle, 003 Periodic Status Message, 004 Event-triggered "
                "Status Message — an Entity for the sensor and one STATUS_CHANGE Event",
            ],
            limits=Limits(
                max_input_bytes=MAX_BLOCK_OCTETS,
                max_depth=None,
                max_objects=None,
                max_decompressed_bytes=None,
                max_parse_seconds=None,
                absent_because={
                    "max_depth":
                        "an ASTERIX data block nests only through its items, to a depth the UAP "
                        "fixes",
                    "max_objects":
                        "no separate bound is declared: the shortest record is four octets (one "
                        "of FSPEC, two of I010/010, one of I010/000), so the byte bound admits at "
                        "most 16383 records and two objects each",
                    "max_decompressed_bytes":
                        "this adapter accepts no archived or compressed payload, so there is no "
                        "expansion to bound",
                    "max_parse_seconds":
                        "no wall-clock bound is enforced by this adapter; every step is linear in "
                        "a bounded input",
                },
                declared_because={
                    "max_input_bytes": LimitBasis(
                        kind=LimitKind.NORMATIVE,
                        source=(
                            "NORMATIVE. §4.8.2 lays a data block out as CAT, LEN and records and "
                            "makes LEN 'a two-octet field indicating the total length in octets of "
                            "the Data Block, including the CAT and LEN fields'. Two octets reach "
                            "65535 (`MAX_BLOCK_OCTETS`, `adapters/asterix_cat010.py`), so no "
                            "conforming block is longer. The number is the document's and not "
                            "this repository's."),
                        enforced_at=(
                            "`Adapter.__init_subclass__` wraps this class's own `to_cdm` with "
                            "`enforce_input_bound` at class-definition time (`adapter.py`, "
                            "`_bind_input_bound`), so the payload is measured and refused before "
                            "any decoder in this module runs"),
                        test="tests/test_cdm_input_bounds.py::test_every_adapter_refuses_one_octet_over_its_declared_bound",
                    ),
                },
            ),
            unknown_fields=UnknownFields.NONE,
            unknown_fields_basis=(
                "ASTERIX is a closed catalogue of data items selected by an FSPEC bitmask: an item "
                "the catalogue does not define cannot be expressed on the wire, and the parsed "
                "twin this adapter also accepts is a rendering of that closed record. Every "
                "defined item is kept in the structured residual whether it is mapped or not"),
        ),
        limitations=[
            Limitation(
                id="relative-positions-need-a-site",
                summary="I010/040 and I010/042 are relative to the sensor or to the system's "
                        "reference point, which no item of the category states. They become a "
                        "position only with `sensor_position=(lat, lon, alt_m)` injected, and then "
                        "only when the record states what the conversion needs: TCC = 1 for a "
                        "ground-plane vector, a height for a slant range. Otherwise the raw "
                        "values are kept and `attributes.position_basis` names what is missing",
                unsupported_paths=[],
            ),
            Limitation(
                id="airport-local-identity",
                summary="§4.5.3 fixes the SAC to zero, so a SAC/SIC pair names a sensor on one "
                        "airport only: two airports' sensors with one SIC derive one entity_id. A "
                        "consumer merging airports separates the feeds before it merges the objects",
                unsupported_paths=[],
            ),
            Limitation(
                id="no-track-continuity-without-an-address",
                summary="a target report with no usable I010/220 is one observation with an id "
                        "of its own. I010/161 is a recycled 12-bit number and is kept as a "
                        "statement, never used as an identity, so successive reports of one "
                        "track are not joined here",
                unsupported_paths=[],
            ),
            Limitation(
                id="opaque-contents",
                summary="the SP and RE fields and the 56-bit Mode S registers of I010/250 are "
                        "carried verbatim and never interpreted: the pinned document defines the "
                        "contents of none of them. The one-octet length of SP and RE that counts "
                        "itself is the ASTERIX family's convention, taken from the sibling "
                        "adapters, because Part 7 describes neither field",
                unsupported_paths=[],
            ),
            "heights reach no canonical field: I010/091 is above a local plane and I010/090 is a "
            "pressure level, and neither is metres above the ellipsoid. `Position.accuracy_m` is "
            "null as well, because I010/500 states two axes and a covariance, not one radius",
            "`from_cdm` emits Entities this adapter produced and refuses any other object: no "
            "other object states a data source, a message type or an FSPEC",
            "every packaged fixture is synthetic; nothing here was compared with another decoder "
            "or with recorded traffic",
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

    #: Nothing is excused: every value of the parsed twin is in the residual unchanged.
    TRANSFORMS: dict[str, str] = {}

    #: Record n's leaves are held to object n, which is record n's Entity (see the module
    #: docstring's output order); the block header is on every Entity and is held on the first.
    MAPPINGS = {
        "records[*]": lossless.Mapping("#[*]:residual.data.record", kind="residual"),
        "block": lossless.Mapping("#0:residual.data.block", kind="residual"),
    }

    def __init__(self, clock: times.Clock | None = None, *, synthetic: bool = True,
                 sensor_position: tuple[float, float, float] | None = None) -> None:
        """`sensor_position` is `(lat, lon, alt_m)` of the sensor, or of the system's reference
        point for a system that is not a radar; `alt_m` is above mean sea level and is read only
        when a flight level stands in for a height.

        CONFIGURATION, like the clock: a constant of the deployment, never read from a message.
        """
        super().__init__(clock, synthetic=synthetic)
        if sensor_position is not None:
            if len(sensor_position) != 3:
                raise ValueError(f"sensor_position must be (lat, lon, alt_m), got "
                                 f"{sensor_position!r}")
            lat, lon, alt = (float(value) for value in sensor_position)
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0 and math.isfinite(alt)):
                raise ValueError(f"sensor_position {sensor_position!r} is not a WGS-84 position")
            sensor_position = (lat, lon, alt)
        self._site = sensor_position

    # ------------------------------------------------------------------ ingest

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        """One data block -> every record's Entity, then every record's Event, in block order."""
        if isinstance(raw, (bytes, bytearray)):
            parsed = parse_block(bytes(raw))
        elif isinstance(raw, dict):
            parsed = _checked_twin(raw)
        else:
            raise Cat010ParseError("a CAT010 payload is a data block (bytes) or its parsed twin "
                                   f"(dict), got {type(raw).__name__}")
        received_at = self.now()
        source = self.source_ref()
        pairs = [self._translate(record, parsed["block"], received_at, source)
                 for record in parsed["records"]]
        return [entity for entity, _event in pairs] + [event for _entity, event in pairs]

    def _translate(self, record: dict, block: dict, received_at: _dt.datetime,
                   source: Any) -> tuple[Entity, Event]:
        items = record["items"]
        message_type = items["I010/000"]["message_type"]
        is_target = message_type == TARGET_REPORT
        observed_at, time_basis = _observed_at(items, received_at)
        unresolved: dict[str, Any] = {}
        decoded = self._decoded(items, unresolved)

        station = items["I010/010"]
        station_id = f"{station['sac']:02X}{station['sic']:02X}"
        attributes: dict[str, Any] = {
            "message_type": {"raw": message_type, "text": MESSAGE_TYPE_TEXT.get(message_type)},
            "data_source": {
                "sac": station["sac"], "sic": station["sic"],
                "basis": "I010/010, the system the data came from (§5.2.2)" + (
                    "" if station["sac"] == 0 else
                    f". The SAC is {station['sac']} and §4.5.3 fixes it to zero for this "
                    "category; carried as sent"),
            },
            "affiliation_basis": "UNKNOWN: no item of the category states an allegiance",
            "integrity_basis": "the category has no checksum at any level. What passed is "
                               "structure: LEN, the FSPEC, every item's length and Table 2's "
                               "mandatory items",
            "items": decoded,
        }
        if is_target:
            source_ids, identity_basis = self._target_identity(record, items, station_id)
            entity_type, type_basis = self._target_type(items)
            position, position_basis = _position(items, self._site)
            kinematics, kinematics_basis = _kinematics(items)
            event_type, severity, event_basis = self._target_event(items)
            attributes["position_basis"] = position_basis
            if kinematics_basis:
                attributes["kinematics_basis"] = kinematics_basis
        else:
            source_ids = [SourceId(system=STATION_SYSTEM, external_id=station_id)]
            identity_basis = ("the SAC/SIC pair, in a namespace of this category's own because "
                              "§4.5.3 makes the pair local to one airport")
            entity_type = EntityType.SENSOR
            type_basis = ("a service message is about the system that sends it, and §4.5.2 says "
                          "'a System is a Sensor'")
            position = kinematics = None
            attributes["position_basis"] = {
                "item": None, "derived": False,
                "reason": "no service message states where its sensor is"}
            event_type = EventType.STATUS_CHANGE
            severity, event_basis = self._service_severity(message_type, items, unresolved)
        attributes["identity_basis"] = identity_basis
        attributes["entity_type_basis"] = type_basis

        column = TABLE_2.get(message_type)
        attributes["items_never_present_for_this_type"] = None if column is None else sorted(
            item for item in items if column.get(item) == "X")
        attributes["unresolved_raw"] = unresolved

        identity = source_ids[0]
        entity = Entity(
            source=source,
            source_ids=source_ids,
            entity_id=ids.derive(identity.system, identity.external_id, kind="entity"),
            entity_type=entity_type,
            affiliation=Affiliation.UNKNOWN,
            symbol=symbology.sidc_from_affiliation(Affiliation.UNKNOWN, synthetic=self._synthetic),
            position=position,
            kinematics=kinematics,
            attributes=attributes,
            valid_from=observed_at,
            # Null on a track's last report too: TRE ends a track record, not the target.
            valid_to=None,
            confidence=None,
            residual=lossless.residual_block(self, {"block": block, "record": record}, ()),
        )
        payload = {
            "message_type": attributes["message_type"],
            "observed_at_basis": time_basis,
            "event_basis": event_basis,
            "record_index": record["index"],
            "record_count": block.get("record_count"),
        }
        for key in ("system_status", "pre_programmed_message"):
            if key in decoded:
                payload[key] = decoded[key]
        event = Event(
            source=source,
            source_ids=source_ids,
            event_id=ids.derive(
                SYSTEM, "|".join((station_id, identity.system, identity.external_id,
                                  times.render(observed_at), str(record["index"]))), kind="event"),
            event_type=event_type,
            severity=severity,
            related_entities=[entity.entity_id],
            geometry=None,
            payload=payload,
            observed_at=observed_at,
            received_at=received_at,
            # The record itself is on the Entity, once; an Event read alone says which one it was.
            residual=lossless.residual_block(self, {
                "block": block, "record_index": record["index"],
                "record_entity_id": str(entity.entity_id)}, ()),
        )
        return entity, event

    # ------------------------------------------------------------------ a target report

    @staticmethod
    def _target_identity(record: dict, items: dict,
                         station_id: str) -> tuple[list[SourceId], str]:
        address = (items.get("I010/220") or {}).get("address_raw")
        if address not in (None, 0, 0xFFFFFF):
            return [SourceId(system=ICAO_SYSTEM, external_id=f"{address:06X}")], (
                "I010/220, the 24-bit target address, under the name the other address-carrying "
                "adapters file it under, so one target derives one entity_id through any of them")
        octets = record.get("item_octets") or {}
        external_id = "|".join([station_id] + [
            octets.get(item, "-") for item in ("I010/140", "I010/041", "I010/040", "I010/042")
        ] + [str(record["index"])])
        reason = ("the record states no I010/220" if address is None else
                  f"I010/220 is {address:06X}, all zeros or all ones, which names no target and "
                  "would merge every target that sends it")
        return [SourceId(system=REPORT_SYSTEM, external_id=external_id)], (
            f"{reason}, so the id is this REPORT's: the data source, the time of day, the stated "
            "position and the record index. I010/161 is a recycled number of one track file and "
            "is not used")

    @staticmethod
    def _target_type(items: dict) -> tuple[EntityType, str]:
        report = _parts(items, "I010/020")
        if report.get("rab"):
            return EntityType.FACILITY, ("I010/020 RAB = 1, 'Report from field monitor (fixed "
                                         "transponder)': an installation, not a moving target")
        if report.get("tot"):
            return EntityType.PLATFORM, f"I010/020 TOT = {TOT_TEXT[report['tot']]}"
        fleet = (items.get("I010/300") or {}).get("vfi")
        if fleet and fleet in VFI_TEXT:
            return EntityType.PLATFORM, (f"I010/300 states a vehicle fleet, {VFI_TEXT[fleet]}, so "
                                         "the target is a ground vehicle; I010/020 states no type "
                                         "of target")
        return EntityType.UNKNOWN, ("neither I010/020 TOT nor I010/300 states what the target is. "
                                    "Not read as an aircraft: ground vehicles are surface targets "
                                    "too, and carry transponders")

    @staticmethod
    def _target_event(items: dict) -> tuple[EventType, Severity, dict]:
        report, track = _parts(items, "I010/020"), _parts(items, "I010/170")
        if track.get("tre"):
            event_type, why = EventType.STATUS_CHANGE, "I010/170 TRE = 1, 'Last report for a track'"
        elif track.get("cst"):
            event_type, why = EventType.TRACK_UPDATE, (
                f"I010/170 CST = {track['cst']}, {CST_TEXT[track['cst']]}: no detection is behind "
                "this report")
        elif report.get("typ") == TYP_ADSB:
            event_type, why = EventType.TRACK_UPDATE, (
                "I010/020 TYP = ADS-B: the target reports itself and nothing detected it")
        else:
            event_type, why = EventType.DETECTION, "a sensor's report of a target it detected"
        basis: dict[str, Any] = {"event_type": why, "severity": "INFO: a routine report"}
        message = items.get("I010/310")
        if message and message["trb"]:
            basis["event_type"] = f"I010/310 TRB = 1, 'In Trouble'. Otherwise: {why}"
            basis["severity"] = ("WARNING: I010/310 TRB = 1, 'In Trouble', the vehicle's own call. "
                                 "The document does not grade it, so it is not CRITICAL")
            return EventType.ALERT, Severity.WARNING, basis
        if message and message["msg"] == 4:
            basis["not_raised_by"] = ("I010/310 MSG = 4, 'Emergency operation': the vehicle is "
                                      "doing emergency work, which is not a vehicle in distress")
        if report.get("spi"):
            basis["spi"] = "I010/020 SPI is an identification a controller asks for, not an alarm"
        return event_type, Severity.INFO, basis

    # ------------------------------------------------------------------ a service message

    @staticmethod
    def _service_severity(message_type: int, items: dict,
                          unresolved: dict[str, Any]) -> tuple[Severity, dict]:
        severity, raised = Severity.INFO, []

        def raise_to(level: Severity, reason: str) -> None:
            nonlocal severity
            raised.append(f"{level.value}: {reason}")
            severity = max(severity, level, key=SEVERITY_ORDER.index)

        if message_type not in MESSAGE_TYPE_TEXT:
            unresolved["I010/000"] = {
                "raw": message_type,
                "reason": "Edition 1.1 defines message types 001 to 004, and §5.2.1 NOTE 2 "
                          "reserves every value for common standard use"}
            raise_to(Severity.ADVISORY, "the message type is one this edition does not define, so "
                                        "it is neither ordinary nor an alarm")
        status = items.get("I010/550")
        if status is not None:
            nogo = status["nogo"]
            if nogo:
                raise_to(NOGO_SEVERITY.get(nogo, Severity.ADVISORY),
                         f"I010/550 NOGO = {nogo}, {NOGO_TEXT.get(nogo, 'not defined')}")
            for bit, text in (("ovl", "Overload"), ("tsv", "Time Source Validity: invalid"),
                              ("div", "Diversity degraded"), ("ttf", "Test Target Failure")):
                if status[bit]:
                    raise_to(Severity.WARNING, f"I010/550 {bit.upper()} = 1, {text}")
        return severity, {
            "event_type": "STATUS_CHANGE: the system states what it is doing",
            "severity": raised or "INFO: nothing in the message reports a fault"}

    # ------------------------------------------------------------------ the readable view

    @staticmethod
    def _decoded(items: dict, unresolved: dict[str, Any]) -> dict:
        """Every item scaled and worded. The raw integers are in the residual and not repeated."""
        out: dict[str, Any] = {}

        def text(item: str, field: str, table: dict[int, str], raw: int) -> str | None:
            if raw not in table:
                unresolved[f"{item} {field}"] = {
                    "raw": raw, "reason": "a value the pinned edition assigns no meaning"}
            return table.get(raw)

        report = _parts(items, "I010/020")
        if report:
            view: dict[str, Any] = {
                "type": text("I010/020", "TYP", TYP_TEXT, report["typ"]),
                "differential_correction": bool(report["dcr"]), "chain": report["chn"] + 1,
                "transponder_ground_bit": bool(report["gbs"]),
                "corrupted_replies": bool(report["crt"])}
            if "tot" in report:
                view.update({
                    "simulated": bool(report["sim"]), "test_target": bool(report["tst"]),
                    "field_monitor": bool(report["rab"]),
                    "loop": text("I010/020", "LOP", LOP_TEXT, report["lop"]),
                    "target_type": TOT_TEXT[report["tot"]]})
            if "spi" in report:
                view["special_position_identification"] = bool(report["spi"])
            out["target_report"] = view
        if (item := items.get("I010/040")) is not None:
            out["polar_position"] = {"rho_m": codec.from_raw("rho", item["rho_raw"]),
                                     "theta_deg": codec.from_raw("theta", item["theta_raw"])}
        if (item := items.get("I010/042")) is not None:
            out["cartesian_position"] = {"x_m": codec.from_raw("cartesian", item["x_raw"]),
                                         "y_m": codec.from_raw("cartesian", item["y_raw"])}
        if (item := items.get("I010/060")) is not None:
            out["mode_3a"] = {"code": f"{item['code_raw']:04o}", "validated": not item["v"],
                              "garbled": bool(item["g"]), "extracted_last_scan": not item["l"]}
        if (item := items.get("I010/090")) is not None:
            out["flight_level"] = {
                "fl": codec.from_raw("flight_level", item["flight_level_raw"]),
                "validated": not item["v"], "garbled": bool(item["g"])}
        if (item := items.get("I010/091")) is not None:
            out["measured_height"] = {
                "ft": codec.from_raw("height", item["height_raw"]),
                "datum": "the local 2D co-ordinate reference system; not barometric"}
        if (item := items.get("I010/131")) is not None:
            out["primary_plot_amplitude"] = {
                "value": item["pam"], "unit": None,
                "basis": "§5.2.10: 'radar-dependent, 0 being the minimum detectable level'. "
                         "Table 1 gives the item a resolution of 1 dBm, which that sentence "
                         "contradicts, so no unit is claimed"}
        if (item := items.get("I010/161")) is not None:
            out["track_number"] = item["track_number"]
        track = _parts(items, "I010/170")
        if track:
            view = {"confirmed": not track["cnf"], "last_report": bool(track["tre"]),
                    "extrapolation": CST_TEXT[track["cst"]],
                    "horizontal_manoeuvre": bool(track["mah"]),
                    "plane": "2D reference plane" if track["tcc"] else "Sensor Plane",
                    "position": "Smoothed" if track["sth"] else "Measured"}
            if "tom" in track:
                view.update({"movement": TOM_TEXT[track["tom"]],
                             "doubt": text("I010/170", "DOU", DOU_TEXT, track["dou"]),
                             "merge_or_split": MRS_TEXT[track["mrs"]]})
            if "gho" in track:
                view["ghost"] = bool(track["gho"])
            out["track_status"] = view
        if (item := items.get("I010/200")) is not None:
            out["polar_velocity"] = {
                "ground_speed_nm_s": codec.from_raw("ground_speed", item["ground_speed_raw"]),
                "track_angle_deg": codec.from_raw("track_angle", item["track_angle_raw"])}
        if (item := items.get("I010/202")) is not None:
            out["cartesian_velocity"] = {"vx_mps": codec.from_raw("velocity", item["vx_raw"]),
                                         "vy_mps": codec.from_raw("velocity", item["vy_raw"])}
        if (item := items.get("I010/210")) is not None:
            out["acceleration"] = {"ax_mps2": codec.from_raw("acceleration", item["ax_raw"]),
                                   "ay_mps2": codec.from_raw("acceleration", item["ay_raw"])}
        if (item := items.get("I010/220")) is not None:
            out["target_address"] = f"{item['address_raw']:06X}"
        if (item := items.get("I010/245")) is not None:
            out["target_identification"] = {
                "text": geodesy.decode_six_bit(item["identification_raw"], 8),
                "source": text("I010/245", "STI", STI_TEXT, item["sti"])}
        if (item := items.get("I010/250")) is not None:
            out["mode_s_registers"] = [
                {"register": f"{r['bds1']:X},{r['bds2']:X}", "data": r["data"]}
                for r in item["registers"]]
        size = _parts(items, "I010/270")
        if size:
            out["target_size"] = {
                "length_m": codec.from_raw("size", size["length_raw"]),
                "orientation_deg": codec.from_raw("orientation", size["orientation_raw"])
                if "orientation_raw" in size else None,
                "width_m": codec.from_raw("size", size["width_raw"])
                if "width_raw" in size else None,
                "basis": "the orientation is where the nose points and not where the target is "
                         "going, so it is not a course"}
        if (item := items.get("I010/280")) is not None:
            out["presences"] = [
                {"drho_m": codec.from_raw("presence_rho", p["drho_raw"]),
                 "dtheta_deg": round(codec.from_raw("presence_theta", p["dtheta_raw"]), 2)}
                for p in item["presences"]]
            if any(0x80 in (p["drho_raw"], p["dtheta_raw"]) for p in item["presences"]):
                unresolved["I010/280"] = {
                    "raw": 0x80, "reason": "the pattern 80 is one step below the item's stated "
                                           "minimum of -127 units"}
        if (item := items.get("I010/300")) is not None:
            out["vehicle_fleet"] = text("I010/300", "VFI", VFI_TEXT, item["vfi"])
        if (item := items.get("I010/310")) is not None:
            out["pre_programmed_message"] = {
                "in_trouble": bool(item["trb"]),
                "message": text("I010/310", "MSG", MSG_TEXT, item["msg"])}
        if (item := items.get("I010/500")) is not None:
            out["position_standard_deviation"] = {
                "sigma_x_m": codec.from_raw("sigma", item["sigma_x_raw"]),
                "sigma_y_m": codec.from_raw("sigma", item["sigma_y_raw"]),
                "covariance_m2": codec.from_raw("covariance", item["covariance_raw"])}
        if (item := items.get("I010/550")) is not None:
            out["system_status"] = {
                "operational_status": text("I010/550", "NOGO", NOGO_TEXT, item["nogo"]),
                "overload": bool(item["ovl"]), "time_source_valid": not item["tsv"],
                "diversity_degraded": bool(item["div"]), "test_target_failure": bool(item["ttf"])}
        for field in ("SP", "RE"):
            if field in items:
                out[{"SP": "special_purpose_field", "RE": "reserved_expansion_field"}[field]] = {
                    "contents": items[field]["contents"],
                    "basis": "opaque: the pinned document defines no part of it"}
        return out

    # ------------------------------------------------------------------ egress

    def from_cdm(self, objects: list[CDMBase]) -> bytes:
        """The Entities this adapter produced, back to one data block, byte for byte.

        The octets come from the residual's raw integers and never from a scaled or derived
        value, so a conversion defect can reach the CDM view and never the wire.
        """
        entities = [obj for obj in objects if isinstance(obj, Entity)]
        if not entities:
            raise Cat010ParseError(f"nothing to emit: {len(objects)} object(s) and no Entity")
        return build_block([self._record_of(entity) for entity in entities])

    def _record_of(self, entity: Entity) -> dict:
        residual = entity.residual
        record = residual.data.get("record") if residual is not None \
            and residual.namespace == self.metadata.format.name else None
        if not isinstance(record, dict) or not record.get("items") or not record.get("fspec"):
            raise Cat010ParseError(
                f"Entity {entity.entity_id} did not come from CAT010: it carries no residual record "
                "of this format, so there is no data source, no message type and no FSPEC to write, "
                "and none is invented")
        return record
