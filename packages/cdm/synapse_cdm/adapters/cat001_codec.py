"""The CAT001 item catalogue: every §5.2 item of Part 2a to a dict and back, and the two UAPs.

Read against EUROCONTROL-SPEC-0149-2a Edition 1.4 of 18 August 2022
(`fixtures/cat001/spec/cat001_pin.json`). The block and the FSPEC are `asterix_frame.py`'s, the
random field sequence and the item forms Part 2b also uses are `asterix_monoradar.py`'s. This module
holds twenty items, two profiles, and the rules of §5.3.2 and §5.4.2 that decide which must be there.

TWO PROFILES, AND A RECORD NAMES ITS OWN
----------------------------------------
§4.2.2.1: one UAP for plots and one for tracks. The CAT octet does not tell them apart. Bit 8 of
I001/020 does, and that item is FRN 2 in both, behind the same first item, so it can be read before
the profile is known (NOTE to §5.3.2.2). `Cat001.profile_at` does that and gives the record to one of
two ordinary categories. One block may hold records of both.

A record whose FSPEC does not set FRN 2 is refused even if I001/020 is in its RFS field: that field's
own number is the same in both profiles and the numbers inside it are not.

THE TIME OF DAY HAS NO DAY AND NO HOUR
--------------------------------------
I001/141 is the low 16 bits of a count of 1/128 s, so it repeats every 512 s. `complete_time` finds
the instant nearest the receipt time. §5.2.15 NOTE 2 resets the count at midnight, and 86400 is not a
multiple of 512: the last run of the day is 384 s long, so the candidates are counted from each
midnight and not back from the receipt time.
"""
from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass

from synapse_cdm.adapters.asterix_frame import (BLOCK_HEADER_OCTETS, SECONDS_PER_DAY, Category,
                                                Form, FrameError, Item, decode_explicit,
                                                encode_explicit, explicit, extensible, full_width,
                                                words, write_unsigned)
from synapse_cdm.adapters.asterix_monoradar import (SP_REF, chain, fields, octet_parts,
                                                    random_sequence)

CATEGORY = 1


class Cat001ParseError(FrameError):
    """A CAT001 block or record this adapter refuses."""


_ANGLE = 360.0 / (1 << 16)
#: The seconds after which I001/141 repeats.
TIME_PERIOD_S = 512.0

FORMS: dict[str, Form] = {
    "rho": full_width(16, False, 1.0 / 128.0, "NM", "§5.2.4"),
    "theta": full_width(16, False, _ANGLE, "deg", "§5.2.4"),
    "x": full_width(16, True, 1.0 / 64.0, "NM", "§5.2.5, f = 0"),
    "y": full_width(16, True, 1.0 / 64.0, "NM", "§5.2.5, f = 0"),
    "height": full_width(14, True, 0.25, "FL", "§5.2.10"),
    "doppler": full_width(8, True, 1.0 / 256.0, "NM/s", "§5.2.12, f = 6"),
    "power": full_width(8, True, 1.0, "dBm", "§5.2.14"),
    "truncated_time": full_width(16, False, 1.0 / 128.0, "s", "§5.2.15"),
    "speed": full_width(16, False, 1.0 / (1 << 14), "NM/s", "§5.2.19"),
    "heading": full_width(16, False, _ANGLE, "deg", "§5.2.19"),
}

# --------------------------------------------------------------------------- vocabularies

#: §5.2.2 bits 6/5, in the document's words.
DETECTION_TEXT: dict[int, str] = {
    0: "No detection", 1: "Sole primary detection", 2: "Sole secondary detection",
    3: "Combined primary and secondary detection"}

#: §5.2.2 first extent bits 7/6. 0 is 'Default'.
EMERGENCY_TEXT: dict[int, str] = {
    1: "Unlawful interference (code 7500)", 2: "Radio-communication failure (code 7600)",
    3: "Emergency (code 7700)"}

#: §5.2.3 NOTES 2 and 3. 0 to 63 are the document's to define and 64 to 127 the application's.
WARNING_TEXT: dict[int, str] = {
    0: "no warning nor error condition", 1: "garbled reply", 2: "reflection", 3: "sidelobe reply",
    4: "split plot", 5: "second time around reply", 6: "angels", 7: "terrestrial vehicles",
    64: "possible wrong code in Mode-3/A", 65: "possible wrong altitude information",
    66: "possible phantom MSSR plot", 80: "fixed PSR plot", 81: "slow PSR plot",
    82: "low quality PSR plot"}
FIRST_APPLICATION_WARNING = 64

#: The pulse each confidence bit is about, from bit 12 down to bit 1. §5.2.7 and §5.2.9 share one
#: order and §5.2.11 has its own.
OCTAL_PULSES = ("A4", "A2", "A1", "B4", "B2", "B1", "C4", "C2", "C1", "D4", "D2", "D1")
GRAY_PULSES = ("C1", "A1", "C2", "A2", "C4", "A4", "B1", "D1", "B2", "D2", "B4", "D4")


def low_quality(quality: int, pulses: tuple[str, ...]) -> list[str]:
    """The pulses whose confidence bit is set. 1 is LOW quality, in all three items."""
    return [pulse for bit, pulse in zip(range(11, -1, -1), pulses) if quality >> bit & 1]


# ---------------------------------------------------------------------------------- items

_DESCRIPTOR = octet_parts(
    ("first_part", (("typ", 8, 8), ("sim", 7, 7), ("ssr_psr", 6, 5), ("ant", 4, 4), ("spi", 3, 3),
                    ("rab", 2, 2))),
    ("first_extent", (("tst", 8, 8), ("ds", 7, 6), ("me", 5, 5), ("mi", 4, 4),
                      ("spare_3_2", 3, 2))))
_STATUS = octet_parts(
    ("first_part", (("con", 8, 8), ("rad", 7, 7), ("man", 6, 6), ("dou", 5, 5), ("rdpc", 4, 4),
                    ("spare_3", 3, 3), ("gho", 2, 2))),
    ("first_extent", (("tre", 8, 8), ("spare_7_2", 7, 2))))
_CODE = (("v", 16, 16), ("g", 15, 15), ("l", 14, 14), ("spare_13", 13, 13), ("code", 12, 1))
_CONFIDENCE = (("spare_16_13", 16, 13), ("quality", 12, 1))

#: Every item once, by reference; each profile gives it its own number.
_ITEMS: tuple[Item, ...] = (
    words(0, "I001/010", "Data Source Identifier", ("sac", 1), ("sic", 1)),
    Item(0, "I001/020", "Target Report Descriptor", extensible(2, "§5.2.2"), *_DESCRIPTOR),
    chain(0, "I001/030", "Warning/Error Conditions", "§5.2.3"),
    words(0, "I001/040", "Measured Position in Polar Coordinates", ("rho_raw", 2),
          ("theta_raw", 2)),
    words(0, "I001/042", "Calculated Position in Cartesian Coordinates", ("x_raw", 2),
          ("y_raw", 2)),
    fields(0, "I001/050", "Mode-2 Code in Octal Representation", 2, *_CODE),
    fields(0, "I001/060", "Mode-2 Code Confidence Indicator", 2, *_CONFIDENCE),
    fields(0, "I001/070", "Mode-3/A Code in Octal Representation", 2, *_CODE),
    fields(0, "I001/080", "Mode-3/A Code Confidence Indicator", 2, *_CONFIDENCE),
    fields(0, "I001/090", "Mode-C Code in Binary Representation", 2,
           ("v", 16, 16), ("g", 15, 15), ("height_raw", 14, 1)),
    fields(0, "I001/100", "Mode-C Code and Code Confidence Indicator", 4,
           ("v", 32, 32), ("g", 31, 31), ("spare_30_29", 30, 29), ("gray", 28, 17),
           ("spare_16_13", 16, 13), ("quality", 12, 1)),
    words(0, "I001/120", "Measured Radial Doppler Speed", ("doppler_raw", 1)),
    chain(0, "I001/130", "Radar Plot Characteristics", "§5.2.13"),
    words(0, "I001/131", "Received Power", ("power_raw", 1)),
    words(0, "I001/141", "Truncated Time of Day", ("truncated_time_raw", 2)),
    fields(0, "I001/150", "Presence of X-Pulse", 1, ("xa", 8, 8), ("spare_7", 7, 7), ("xc", 6, 6),
           ("spare_5_4", 5, 4), ("x2", 3, 3), ("spare_2_1", 2, 1)),
    words(0, "I001/161", "Track/Plot Number", ("track_plot_number", 2)),
    Item(0, "I001/170", "Track Status", extensible(2, "§5.2.18"), *_STATUS),
    words(0, "I001/200", "Calculated Track Velocity in Polar Coordinates", ("speed_raw", 2),
          ("heading_raw", 2)),
    chain(0, "I001/210", "Track Quality", "§5.2.20"),
)
ITEM_REFS: tuple[str, ...] = tuple(item.ref for item in _ITEMS)


def _numbered(order: dict[int, str]) -> tuple[Item, ...]:
    by_ref = {item.ref: item for item in _ITEMS}
    rows = []
    for frn, number in order.items():
        item = by_ref[f"I001/{number}"]
        rows.append(Item(frn, item.ref, item.name, item.length, item.decode, item.encode))
    return tuple(rows)


def _profile(order: dict[int, str], *, max_octets: int, max_frn: int, spare: tuple[int, ...],
             locus: str) -> Category:
    items = _numbered(order) + (
        Item(20, SP_REF, "Special Purpose Field", explicit, decode_explicit, encode_explicit),)
    items += (random_sequence(21, items, "chapter 6"),)
    return Category(
        number=CATEGORY, items=items, max_fspec_octets=max_octets, max_frn=max_frn,
        spare_frns=spare, mandatory=(),
        # Presence is judged on the items wherever they came from: `check_compulsory`.
        mandatory_locus="", block_locus="§4.2.2.2", uap_locus=locus, error=Cat001ParseError)


#: §5.3.1 Table 2.
PLOT = _profile(
    {1: "010", 2: "020", 3: "040", 4: "070", 5: "090", 6: "130", 7: "141",
     8: "050", 9: "120", 10: "131", 11: "080", 12: "100", 13: "060", 14: "030", 15: "150"},
    max_octets=3, max_frn=21, spare=(16, 17, 18, 19), locus="§5.3.1 Table 2")

#: §5.4.1 Table 3. §5.4.1.2: four FSPEC octets, and an "FRN higher than 22 shall be set to zero".
TRACK = _profile(
    {1: "010", 2: "020", 3: "161", 4: "040", 5: "042", 6: "200", 7: "070",
     8: "090", 9: "141", 10: "130", 11: "131", 12: "120", 13: "170", 14: "210",
     15: "050", 16: "080", 17: "100", 18: "060", 19: "030", 22: "150"},
    max_octets=4, max_frn=28, spare=(23, 24, 25, 26, 27, 28), locus="§5.4.1 Table 3")

PROFILES: dict[str, Category] = {"plot": PLOT, "track": TRACK}


@dataclass(frozen=True)
class Cat001(Category):
    """Category 001: the block rules of `Category`, with each record read by its own profile."""

    def profile_at(self, data: bytes, offset: int, index: int) -> str:
        """`plot` or `track`, from the one bit that says so. Both profiles agree on what is before it."""
        frns, _fspec, at = self.read_fspec(data, offset)
        if 2 not in frns:
            raise self.refuse(
                f"record {index}: the FSPEC does not set FRN 2, so I001/020 is missing. §5.3.2.2 "
                "and §5.4.2.2 make it compulsory, and its first bit is what says whether the plot "
                "or the track profile numbers the rest", data, offset)
        at += 2 if 1 in frns else 0
        if at >= len(data):
            raise self.refuse(f"record {index}: I001/020 is past the end of the block", data, at)
        return "track" if data[at] & 0x80 else "plot"

    def _parse_record(self, data: bytes, offset: int, index: int) -> tuple[dict, int]:
        name = self.profile_at(data, offset, index)
        record, end = PROFILES[name]._parse_record(data, offset, index)
        return {"profile": name, **record}, end

    def build_block(self, records: list[dict]) -> bytes:
        body = bytearray()
        for record in records:
            octets = PROFILES[record["profile"]].build_block([record])[BLOCK_HEADER_OCTETS:]
            if self.profile_at(octets, 0, record.get("index", 0)) != record["profile"]:
                raise self.error(f"the record is held as a {record['profile']} and bit 8 of its "
                                 "I001/020 says it is the other kind")
            body += octets
        return bytes([self.number]) + write_unsigned(len(body) + BLOCK_HEADER_OCTETS, 2) + body


CAT001 = Cat001(
    number=CATEGORY, items=(), max_fspec_octets=4, max_frn=28, spare_frns=(), mandatory=(),
    mandatory_locus="", block_locus="§4.2.2.2", uap_locus="§5.3.1 Table 2 and §5.4.1 Table 3",
    error=Cat001ParseError)

# --------------------------------------------------------------- what the encoding rules require


def is_cancellation(items: dict) -> bool:
    """I001/170 TRE = 1, 'Last report for a track': the message §5.4.2.4 excuses from a position."""
    return bool(((items.get("I001/170") or {}).get("first_extent") or {}).get("tre"))


def check_compulsory(record: dict, items: dict) -> None:
    """§5.3.2 and §5.4.2 on one record's items, wherever in the record they came from.

    Refused: a plot with no measured position, a track with no number, and a track with no position
    that is not a cancellation. The Mode 3/A code, the Mode C height and the track status are also
    called compulsory, and "shall be transmitted when available" or only when a bit is set, so the
    absence of one says something and is not a fault.
    """
    if record["profile"] == "plot":
        if "I001/040" not in items:
            raise Cat001ParseError(
                f"record {record['index']} is a plot without I001/040. §5.3.2.3: it 'is compulsory "
                "and shall always be transmitted for plot information'")
        return
    if "I001/161" not in items:
        raise Cat001ParseError(
            f"record {record['index']} is a track without I001/161. §5.4.2.3: it 'is compulsory and "
            "shall always be transmitted for each track'")
    if not {"I001/040", "I001/042"} & set(items) and not is_cancellation(items):
        raise Cat001ParseError(
            f"record {record['index']} is a track with neither I001/040 nor I001/042. §5.4.2.4: one "
            "position 'shall always be transmitted in a target report, except in a track "
            "cancellation message', and I001/170 does not say this is the last report")


def sources(item_sets: list[dict]) -> list[dict]:
    """Each record's SAC and SIC, and which record stated them.

    §5.3.2.1 and §5.4.2.1 require I001/010 "at least in the first Record of a sequence of Records
    originating from the same data source", so a record without one belongs to the sequence before it.
    A first record without one belongs to nothing and is refused.
    """
    out: list[dict] = []
    for index, items in enumerate(item_sets):
        stated = items.get("I001/010")
        if stated is not None:
            out.append({"sac": stated["sac"], "sic": stated["sic"], "stated_by_record": index})
        elif out:
            out.append(dict(out[-1]))
        else:
            raise Cat001ParseError(
                "record 0 is missing I001/010. §5.3.2.1 and §5.4.2.1 require it 'at least in the "
                "first Record of a sequence of Records originating from the same data source', and "
                "there is no record before this one to take it from")
    return out


# ------------------------------------------------------------------------------------ the time


def complete_time(raw: int, received_at: _dt.datetime) -> tuple[_dt.datetime, dict]:
    """The instant nearest `received_at` whose truncated time of day is `raw`, and how it was found.

    The family's nearest-candidate rule (`asterix_frame.resolve_time_of_day`) with one candidate per
    512 s of each day instead of one per day. A tie goes to the earlier instant.
    """
    truncated = FORMS["truncated_time"].from_raw(raw)
    last = math.ceil((SECONDS_PER_DAY - truncated) / TIME_PERIOD_S) - 1
    candidates = []
    for days in (-1, 0, 1):
        midnight = _dt.datetime.combine(received_at.date() + _dt.timedelta(days=days), _dt.time(),
                                        tzinfo=_dt.timezone.utc)
        run = math.floor(((received_at - midnight).total_seconds() - truncated) / TIME_PERIOD_S)
        for number in {min(max(at, 0), last) for at in (run, run + 1)}:
            seconds = number * TIME_PERIOD_S + truncated
            candidates.append((midnight + _dt.timedelta(seconds=seconds), seconds))
    instant, seconds = min(candidates, key=lambda c: (abs(c[0] - received_at), c[0]))
    return instant, {
        "item": "I001/141", "truncated_time_raw": raw, "truncated_time_s": truncated,
        "repeats_every_s": TIME_PERIOD_S, "completed_time_of_day_s": seconds,
        "distance_from_receipt_s": (instant - received_at).total_seconds(),
        "completed_from": (
            "the injected clock: the instant nearest the receipt time whose time of day has these "
            "16 low bits. §5.2.15 NOTE 1 allows the derivation while the clocks differ by less than "
            "512 s. Which 512 s the record belongs to, and the date, are not in the record"),
    }
