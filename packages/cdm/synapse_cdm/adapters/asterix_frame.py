"""The framing the two multilateration categories share: data block, record, FSPEC, scaled forms.

`asterix_cat020.py` (Part 14, target reports) and `asterix_cat019.py` (Part 18, system status) are
two parts of one specification family and state the same layout in the same words: `CAT | LEN |
FSPEC + items | …`, LEN "indicating the total length in octets of the Data Block, including the CAT
and LEN fields" (Part 14 §4.7.2, Part 18 §4.8.2), items "assembled in the order defined by the Field
Reference Number" (§4.8.1, §4.9.1). What differs between them is the item catalogue, the FRN table
and the number of FSPEC octets, so those are the PARAMETERS of `Category` and no figure of either
category is written in this module. That is the answer to the reason the earlier ASTERIX codecs give
for not sharing an FSPEC reader: a ceiling and a refusal message borrowed from another category
would misstate the cause. Here both come from the category that is being read.

The big-endian integers, the six-bit alphabet and the octal codes are `cat048_codec`'s functions,
imported rather than copied: they carry no category's figures either.

WHAT IS REFUSED, AND WHY IT IS A REFUSAL
----------------------------------------
ASTERIX carries no checksum at any level, so the structure is the gate. LEN must equal the buffer,
the records must tile it exactly, every FSPEC bit must name a defined FRN, the last FSPEC octet's FX
must be clear, every item must end inside the block, and every mandatory item must be present. None
of these can be skipped: an unknown FRN has no length, so everything after it would be read from the
wrong octet and still look like a target.

THE ROUND TRIP IS CHECKED, NOT ASSUMED
--------------------------------------
`build_block` re-encodes every item from its decoded fields and compares the result with the octets
parked on ingest. A spare bit the decoder read and the encoder forgot is therefore an error and not
a silent normalisation. `check_twin` runs the same comparison over a parsed twin handed in as a
dict, so the dict route meets every refusal the octet route meets.
"""
from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass
from typing import Any, Callable

from synapse_cdm.adapters.cat048_codec import (CodecError, read_unsigned, twos_from_raw,
                                               twos_to_raw, write_unsigned)

#: Bit 1 of an FSPEC octet and of every extensible item part.
FX = 0x01

#: FRNs per FSPEC octet: both UAP tables print an `FX` row after every seventh FRN.
FRNS_PER_OCTET = 7

#: CAT (1) + LEN (2). LEN counts both.
BLOCK_HEADER_OCTETS = 3

#: Seconds in a day. A count of this many or more is not a time of day.
SECONDS_PER_DAY = 86400


class FrameError(ValueError):
    """The base of each category's own refusal. Every message quotes the offending octets."""


def bits(value: int, high: int, low: int) -> int:
    """Bits `high`..`low` inclusive, numbered as the documents number them (1 = LSB)."""
    return (value >> (low - 1)) & ((1 << (high - low + 1)) - 1)


# ---------------------------------------------------------------------------- scaled forms


@dataclass(frozen=True)
class Form:
    """One scaled field. `low`/`high` are the DECODED bounds the document supports."""

    bits: int
    signed: bool
    lsb: float
    low: float
    high: float
    unit: str
    locus: str

    def from_raw(self, raw: int) -> float:
        """The decoded value, WITHOUT a range check: what to do with a value the field can carry
        and the document excludes is the item's decision and not this one's."""
        return (twos_from_raw(raw, self.bits) if self.signed else raw) * self.lsb

    def to_raw(self, value: float) -> int:
        """The nearest raw field, and a refusal outside the range. Never a clamp or a wrap."""
        if not self.low <= value <= self.high:
            raise CodecError(
                f"{value!r} {self.unit} is outside [{self.low!r}, {self.high!r}] {self.unit} at "
                f"an LSB of {self.lsb!r} ({self.locus}). Quantising inside the range is the "
                "format's own resolution; moving a value into range would be an invention")
        scaled = value / self.lsb
        nearest = math.floor(abs(scaled) + 0.5)
        nearest = -nearest if scaled < 0 else nearest
        return twos_to_raw(nearest, self.bits) if self.signed else nearest


def full_width(width: int, signed: bool, lsb: float, unit: str, locus: str) -> Form:
    """A form whose bound is the field's own, for an item that states no narrower range."""
    low = -(1 << (width - 1)) if signed else 0
    high = (1 << (width - 1)) - 1 if signed else (1 << width) - 1
    return Form(width, signed, lsb, low * lsb, high * lsb, unit, locus)


# --------------------------------------------------------------------------- item lengths
#
# A length rule takes (category, item reference, data, offset) and returns the octet count.


def fixed(width: int) -> Callable[..., int]:
    def rule(category: "Category", ref: str, data: bytes, offset: int) -> int:
        return width
    return rule


def extensible(max_octets: int | None, locus: str) -> Callable[..., int]:
    """One octet, then one more for each FX that is set, up to what `locus` defines.

    `None` means the document defines a series of any length. A number means the last defined part's
    FX leads to a part that does not exist, which is refused for its own reason rather than by
    running off the end of the block.
    """
    def rule(category: "Category", ref: str, data: bytes, offset: int) -> int:
        length = 1
        while True:
            if offset + length > len(data):
                raise category.refuse(f"{ref}: the FX chain runs past the end of the block",
                                      data, offset)
            if not data[offset + length - 1] & FX:
                return length
            if max_octets is not None and length >= max_octets:
                raise category.refuse(
                    f"{ref}: octet {length} sets its FX bit and {locus} defines {max_octets} "
                    "octet(s) for this item, so the bit leads to a part that does not exist and "
                    "whose length cannot be guessed", data, offset)
            length += 1
    return rule


def repetitive(width: int, locus: str) -> Callable[..., int]:
    """A one-octet REP and then REP groups of `width` octets, at least one."""
    def rule(category: "Category", ref: str, data: bytes, offset: int) -> int:
        if offset >= len(data):
            raise category.refuse(f"{ref}: the REP octet is past the end of the block", data, offset)
        if data[offset] == 0:
            raise category.refuse(
                f"{ref}: REP is 0 and {locus} says the REP octet is 'followed by at least one' "
                "group, so an item with none is not one the document defines", data, offset)
        return 1 + width * data[offset]
    return rule


def explicit(category: "Category", ref: str, data: bytes, offset: int) -> int:
    """RE and SP: a one-octet length that counts itself, then opaque contents."""
    if offset >= len(data):
        raise category.refuse(f"{ref}: the length octet is past the end of the block", data, offset)
    if data[offset] < 1:
        raise category.refuse(f"{ref}: a length of 0, and the length octet counts itself so the "
                              "minimum is 1", data, offset)
    return data[offset]


def decode_explicit(block: bytes) -> dict:
    return {"length": block[0], "contents": block[1:].hex()}


def encode_explicit(item: dict) -> bytes:
    return bytes([item["length"]]) + bytes.fromhex(item["contents"])


# ------------------------------------------------------------------------------ the category


@dataclass(frozen=True)
class Item:
    frn: int
    ref: str
    name: str
    length: Callable[..., int]
    decode: Callable[[bytes], dict]
    encode: Callable[[dict], bytes]


def decode_words(*names_widths: tuple[str, int]):
    """A fixed item that is a run of whole-octet integers, each returned raw and unsigned."""
    def decode(b: bytes) -> dict:
        out, at = {}, 0
        for name, width in names_widths:
            out[name] = read_unsigned(b, at, width)
            at += width
        return out
    return decode


def encode_words(*names_widths: tuple[str, int]):
    def encode(i: dict) -> bytes:
        return b"".join(write_unsigned(i[name], width) for name, width in names_widths)
    return encode


def words(frn: int, ref: str, name: str, *names_widths: tuple[str, int]) -> Item:
    """A UAP row for an item that is a run of whole-octet integers."""
    return Item(frn, ref, name, fixed(sum(width for _name, width in names_widths)),
                decode_words(*names_widths), encode_words(*names_widths))


@dataclass(frozen=True)
class Category:
    """One category's UAP and what its document says about the block around it."""

    number: int
    items: tuple[Item, ...]
    #: FSPEC octets the UAP table's own `FX` rows give, and the highest FRN it numbers.
    max_fspec_octets: int
    max_frn: int
    #: FRNs the table prints as spare: numbered, with no item and no length.
    spare_frns: tuple[int, ...]
    mandatory: tuple[str, ...]
    mandatory_locus: str
    block_locus: str
    uap_locus: str
    error: type[FrameError]

    # ................................................................. lookups and refusals

    def by_frn(self, frn: int) -> Item | None:
        return next((item for item in self.items if item.frn == frn), None)

    def by_ref(self, ref: str) -> Item:
        return next(item for item in self.items if item.ref == ref)

    def refuse(self, message: str, data: bytes, offset: int) -> FrameError:
        window = data[max(0, offset - 2):offset + 8]
        return self.error(f"{message} (at octet {offset} of {len(data)}; octets here: "
                          f"{window.hex()})")

    # ................................................................................ FSPEC

    def read_fspec(self, data: bytes, offset: int) -> tuple[list[int], bytes, int]:
        """The set FRNs, the octets as read, and the offset of the first item.

        The octets are kept because a longer FSPEC than the items need is not forbidden, and the
        round trip is byte-exact only if what was read is what goes back out.
        """
        start = offset
        frns: list[int] = []
        while True:
            if offset >= len(data):
                raise self.refuse("the FSPEC's FX chain runs past the end of the block",
                                  data, start)
            octet = data[offset]
            base = (offset - start) * FRNS_PER_OCTET
            frns.extend(base + (8 - bit) for bit in range(7, 0, -1) if octet & (1 << bit))
            offset += 1
            if not octet & FX:
                return frns, data[start:offset], offset
            if offset - start >= self.max_fspec_octets:
                raise self.refuse(
                    f"FSPEC octet {self.max_fspec_octets} sets its FX bit and the category "
                    f"{self.number:03d} UAP ({self.uap_locus}) numbers {self.max_frn} FRNs in "
                    f"{self.max_fspec_octets} octets, so there is no FRN {self.max_frn + 1} to "
                    "read", data, start)

    def write_fspec(self, frns: list[int]) -> bytes:
        """The shortest FSPEC covering `frns`. For a record built from scratch only."""
        if not frns or any(self.by_frn(frn) is None for frn in frns):
            raise self.error(f"FRNs {frns} are not all items of the category "
                             f"{self.number:03d} UAP ({self.uap_locus})")
        octets = bytearray((max(frns) - 1) // FRNS_PER_OCTET + 1)
        for frn in frns:
            octets[(frn - 1) // FRNS_PER_OCTET] |= 1 << (7 - (frn - 1) % FRNS_PER_OCTET)
        for index in range(len(octets) - 1):
            octets[index] |= FX
        return bytes(octets)

    # .............................................................................. parsing

    def _parse_record(self, data: bytes, offset: int, index: int) -> tuple[dict, int]:
        start = offset
        frns, fspec, at = self.read_fspec(data, offset)
        items: dict[str, Any] = {}
        octets: dict[str, str] = {}
        for frn in frns:
            item = self.by_frn(frn)
            if item is None:
                kind = "prints as spare" if frn in self.spare_frns else "does not number"
                raise self.refuse(
                    f"record {index}: the FSPEC sets FRN {frn}, which {self.uap_locus} {kind}. It "
                    "has no item and no length, so it cannot be skipped", data, start)
            length = item.length(self, item.ref, data, at)
            block = data[at:at + length]
            if len(block) != length:
                raise self.refuse(f"record {index}: {item.ref} needs {length} octet(s) and the "
                                  f"block has {len(block)} left", data, at)
            octets[item.ref] = block.hex()
            items[item.ref] = item.decode(block)
            at += length
        missing = [ref for ref in self.mandatory if ref not in items]
        if missing:
            raise self.refuse(f"record {index} is missing {', '.join(missing)}: "
                              f"{self.mandatory_locus}", data, start)
        return {"index": index, "fspec": fspec.hex(), "items": items, "item_octets": octets}, at

    def parse_block(self, data: bytes) -> dict:
        """One data block into the parsed form."""
        if len(data) < BLOCK_HEADER_OCTETS:
            raise self.error(f"a data block is at least {BLOCK_HEADER_OCTETS} octets (CAT + LEN); "
                             f"got {len(data)}: {data.hex()}")
        if data[0] != self.number:
            raise self.refuse(
                f"the CAT octet is {data[0]} and this adapter speaks category {self.number:03d} "
                "only. Another category's block read against this UAP would yield plausible wrong "
                "values and no error", data, 0)
        stated = read_unsigned(data, 1, 2)
        if stated != len(data):
            raise self.refuse(
                f"LEN states {stated} octets and the buffer holds {len(data)}. {self.block_locus} "
                "makes LEN the total length of the block including CAT and LEN", data, 1)
        records: list[dict] = []
        at = BLOCK_HEADER_OCTETS
        while at < len(data):
            record, at = self._parse_record(data, at, len(records))
            records.append(record)
        if not records:
            raise self.refuse(f"the block holds no record, and {self.block_locus} lays out at "
                              "least one", data, 0)
        for record in records:
            record["record_count"] = len(records)
        return {"block": {"category": self.number, "length": stated,
                          "record_count": len(records)},
                "records": records}

    # ............................................................................. building

    def build_block(self, records: list[dict]) -> bytes:
        """The parsed form back to octets. LEN is recomputed; the FSPEC goes out as parked."""
        body = bytearray()
        for record in records:
            fspec = bytes.fromhex(record["fspec"])
            frns, _octets, _end = self.read_fspec(fspec, 0)
            body += fspec
            named = {item.ref for item in map(self.by_frn, frns) if item is not None}
            if len(named) != len(frns) or named != set(record["items"]):
                raise self.error(f"the parked FSPEC {fspec.hex()} names FRNs {frns} and the "
                                 f"record holds {sorted(record['items'])}: the two disagree")
            for frn in frns:
                item = self.by_frn(frn)
                emitted = item.encode(record["items"][item.ref])
                parked = (record.get("item_octets") or {}).get(item.ref)
                if parked is not None and emitted.hex() != parked:
                    raise self.error(
                        f"re-encoding {item.ref} gives {emitted.hex()} and the octets parked on "
                        f"ingest are {parked}. Every bit read, spare bits included, has to be a "
                        "bit written back")
                body += emitted
        return bytes([self.number]) + write_unsigned(len(body) + BLOCK_HEADER_OCTETS, 2) + body

    def check_twin(self, twin: dict) -> dict:
        """A parsed twin handed in as a dict, held to the octets it claims to be a reading of."""
        try:
            octets = self.build_block(twin["records"])
        except FrameError:
            raise
        except (KeyError, TypeError, AttributeError, IndexError, ValueError, OverflowError) as exc:
            raise self.error(
                f"the parsed twin is not a reading of a category {self.number:03d} data block: "
                f"{type(exc).__name__}: {exc}") from exc
        parsed = self.parse_block(octets)
        if parsed != twin:
            raise self.error(
                f"the parsed twin does not agree with the octets it encodes to ({octets.hex()}): "
                "a field was edited, added or removed after it was read")
        return parsed


# ----------------------------------------------------------------------------- time of day


def resolve_time_of_day(seconds: float, received_at: _dt.datetime) -> tuple[_dt.datetime, str]:
    """A time of day plus the receipt date, resolved to the nearest candidate instant.

    The rule `asterix_cat021.py`, `asterix_cat048.py` and `asterix_cat034.py` apply: the format
    states a time of day and never a date, so the candidates are that time on the receipt date and
    on the days either side, and the nearest to the receipt instant wins.
    """
    candidates = []
    for offset in (-1, 0, 1):
        base = _dt.datetime.combine(received_at.date() + _dt.timedelta(days=offset), _dt.time(),
                                    tzinfo=_dt.timezone.utc)
        candidates.append((offset, base + _dt.timedelta(seconds=seconds)))
    offset, instant = min(candidates, key=lambda pair: abs(pair[1] - received_at))
    if offset == 0:
        return instant, "the receipt date, the nearest of the three candidate days"
    direction = "previous" if offset < 0 else "next"
    return instant, (f"the {direction} day relative to the receipt date: a midnight ROLLOVER was "
                     "applied, because that candidate is nearer the receipt instant")


def observed_at(category: Category, ref: str, items: dict, received_at: _dt.datetime, *,
                form: Form, absence: str, range_basis: str) -> tuple[_dt.datetime, dict]:
    """`Event.observed_at` and its basis. An absent item is a stated absence, not an error."""
    item = items.get(ref)
    if item is None:
        return received_at, {"item": None, "reason": absence,
                             "date_from": "the injected clock",
                             "time_of_day_from": "the injected clock; the record states none"}
    raw = item["time_of_day_raw"]
    seconds = form.from_raw(raw)
    if seconds >= SECONDS_PER_DAY:
        raise category.error(
            f"{ref} states {raw} units of 1/128 s = {seconds:.7f} s and a day is "
            f"{SECONDS_PER_DAY} s. {range_basis} Refusing rather than reducing it modulo a day, "
            "which would move the record by hours and leave every other check passing")
    instant, note = resolve_time_of_day(seconds, received_at)
    return instant, {"item": ref, "time_of_day_raw": raw, "time_of_day_s": seconds,
                     "lsb_seconds": form.lsb, "date_from": note}
