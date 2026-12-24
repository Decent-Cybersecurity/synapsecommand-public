"""The CAT010 wire codec: octets to raw integers and back, the FSPEC, the scaled forms.

The document is EUROCONTROL SUR.ET1.ST05.2000-STD-07-01 Edition 1.1 (Part 7, Category 010); every
section number below is that document's. The item semantics are in `asterix_cat010.py`, which never
touches a bit.

TABLES, NOT FUNCTIONS
---------------------
Every fixed item of §5.2 is a row of bit fields read most significant first, and every item with
extents is a row of such rows, so the decoder and the encoder are the same table read in two
directions and cannot disagree about a width. A field whose name starts `spare` is a spare bit
group: §4.4 says decoders "shall never assume and rely on specific settings of spare or unused
bits", so each is carried as sent and written back as sent. The four shapes a table cannot hold —
the two repetitive items and the two explicit-length fields — are functions.

NOT SHARED WITH THE OTHER CATEGORIES
------------------------------------
The FSPEC bounds are this category's: §5.3 Table 3 numbers 28 FRNs in four octets, FRN 26 is
"Spare" and has no length, and FRN 27 is SP and FRN 28 is RE, the reverse of some later categories.
A bound imported from a sibling would refuse with the sibling's reason.

RANGE
-----
`snap` quantises inside a field's range, which is the format's own resolution, and REFUSES a value
outside it: no clamp, no mask, no wrap.
"""
from __future__ import annotations

import math


class CodecError(ValueError):
    """A value or an octet pattern this codec refuses. Every message says what and why."""


# --------------------------------------------------------------------------- the FSPEC

#: FRNs per FSPEC octet; Table 3 puts an FX row after FRN 7, 14, 21 and 28.
FSPEC_GROUPS = 7
#: 28 FRNs and 4 FX bits, from Table 3.
MAX_FSPEC_OCTETS = 4
MAX_FRN = 28
#: Table 3's one "Spare" row. It has no item and no length.
SPARE_FRN = 26
#: Bit 1 of an FSPEC octet and of every octet of an item with extents.
FX = 0x01


def read_fspec(data: bytes, offset: int) -> tuple[list[int], bytes, int]:
    """The set FRNs, the FSPEC octets as sent, and the offset of the first item."""
    start = offset
    frns: list[int] = []
    while True:
        if offset >= len(data):
            raise CodecError(
                f"the FSPEC starting at octet {start} runs past the end of the block "
                f"({len(data)} octets): its last octet sets FX and no octet follows")
        octet = data[offset]
        base = (offset - start) * FSPEC_GROUPS
        frns.extend(base + 8 - bit for bit in range(7, 0, -1) if octet & (1 << bit))
        offset += 1
        if not octet & FX:
            return frns, data[start:offset], offset
        if offset - start >= MAX_FSPEC_OCTETS:
            raise CodecError(
                f"FSPEC octet {MAX_FSPEC_OCTETS} (0x{octet:02X}) sets FX, and Table 3 defines "
                f"{MAX_FRN} FRNs in {MAX_FSPEC_OCTETS} octets: a fifth octet names nothing")


def write_fspec(frns: list[int]) -> bytes:
    """The shortest FSPEC covering `frns`. Egress of an ingested record re-emits the octets as
    sent instead: §4.9.2 does not forbid a longer FSPEC than the highest FRN needs."""
    if not frns:
        raise CodecError("an ASTERIX record with no items has no FSPEC to write")
    bad = [f for f in frns if not 1 <= f <= MAX_FRN or f == SPARE_FRN]
    if bad:
        raise CodecError(f"FRN(s) {bad} name no item of the category 010 UAP")
    octets = bytearray((max(frns) - 1) // FSPEC_GROUPS + 1)
    for frn in frns:
        octets[(frn - 1) // FSPEC_GROUPS] |= 1 << (7 - (frn - 1) % FSPEC_GROUPS)
    for index in range(len(octets) - 1):
        octets[index] |= FX
    return bytes(octets)


# ------------------------------------------------------------------- integers and fields


def read_unsigned(data: bytes, offset: int, width: int) -> int:
    if offset < 0 or offset + width > len(data):
        raise CodecError(f"reading {width} octet(s) at offset {offset} runs past the end of a "
                         f"{len(data)}-octet buffer")
    return int.from_bytes(data[offset:offset + width], "big")


def write_unsigned(value: int, width: int) -> bytes:
    limit = 1 << (8 * width)
    if not 0 <= value < limit:
        raise CodecError(f"unsigned {8 * width}-bit value {value} is outside 0..{limit - 1}")
    return int(value).to_bytes(width, "big")


Layout = tuple[tuple[str, int], ...]


def layout_bits(layout: Layout) -> int:
    return sum(width for _name, width in layout)


def unpack(raw: int, layout: Layout) -> dict[str, int]:
    """The named fields of `raw`, most significant first, as unsigned integers."""
    shift = layout_bits(layout)
    out = {}
    for name, width in layout:
        shift -= width
        out[name] = (raw >> shift) & ((1 << width) - 1)
    return out


def pack(fields: dict, layout: Layout) -> int:
    """The inverse. A field wider than its width is refused, never masked."""
    raw = 0
    for name, width in layout:
        value = fields[name]
        if not 0 <= value < (1 << width):
            raise CodecError(f"field {name} is {width} bit(s) wide and cannot carry {value!r}")
        raw = (raw << width) | value
    return raw


#: §5.2's fixed-length items, each field in the order its structure diagram draws it.
FIXED: dict[str, Layout] = {
    "I010/000": (("message_type", 8),),
    "I010/010": (("sac", 8), ("sic", 8)),
    "I010/040": (("rho_raw", 16), ("theta_raw", 16)),
    "I010/041": (("latitude_raw", 32), ("longitude_raw", 32)),
    "I010/042": (("x_raw", 16), ("y_raw", 16)),
    "I010/060": (("v", 1), ("g", 1), ("l", 1), ("spare", 1), ("code_raw", 12)),
    "I010/090": (("v", 1), ("g", 1), ("flight_level_raw", 14)),
    "I010/091": (("height_raw", 16),),
    "I010/131": (("pam", 8),),
    "I010/140": (("time_of_day_raw", 24),),
    "I010/161": (("spare", 4), ("track_number", 12)),
    "I010/200": (("ground_speed_raw", 16), ("track_angle_raw", 16)),
    "I010/202": (("vx_raw", 16), ("vy_raw", 16)),
    "I010/210": (("ax_raw", 8), ("ay_raw", 8)),
    "I010/220": (("address_raw", 24),),
    "I010/245": (("sti", 2), ("spare", 6), ("identification_raw", 48)),
    "I010/300": (("vfi", 8),),
    "I010/310": (("trb", 1), ("msg", 7)),
    "I010/500": (("sigma_x_raw", 8), ("sigma_y_raw", 8), ("covariance_raw", 16)),
    "I010/550": (("nogo", 2), ("ovl", 1), ("tsv", 1), ("div", 1), ("ttf", 1), ("spare", 2)),
}

#: §5.2's three items with extents. Each part is seven bits of fields and one FX bit, and each
#: item defines exactly three parts; the third part's FX "Extension into next extent" leads to a
#: part no section defines, so it is refused.
EXTENDED: dict[str, tuple[Layout, ...]] = {
    "I010/020": (
        (("typ", 3), ("dcr", 1), ("chn", 1), ("gbs", 1), ("crt", 1)),
        (("sim", 1), ("tst", 1), ("rab", 1), ("lop", 2), ("tot", 2)),
        (("spi", 1), ("spare", 6)),
    ),
    "I010/170": (
        (("cnf", 1), ("tre", 1), ("cst", 2), ("mah", 1), ("tcc", 1), ("sth", 1)),
        (("tom", 2), ("dou", 3), ("mrs", 2)),
        (("gho", 1), ("spare", 6)),
    ),
    "I010/270": (
        (("length_raw", 7),),
        (("orientation_raw", 7),),
        (("width_raw", 7),),
    ),
}


# ----------------------------------------------------------------------------- the items


def fixed_width(item: str) -> int:
    return layout_bits(FIXED[item]) // 8


def item_length(item: str, data: bytes, offset: int) -> int:
    """The octets `item` occupies at `offset`, by the rule its own §5.2 section states."""
    if item in FIXED:
        return fixed_width(item)
    if item in EXTENDED:
        parts = len(EXTENDED[item])
        for count in range(1, parts + 1):
            if not read_unsigned(data, offset + count - 1, 1) & FX:
                return count
        raise CodecError(
            f"{item}: part {parts} sets FX and §5.2 defines {parts} parts for this item, so the "
            "bit leads to a part that does not exist and nothing states its length")
    head = read_unsigned(data, offset, 1)
    if item == "I010/250":
        if head == 0:
            raise CodecError(
                "I010/250 states REP = 0, and its Format is REP 'followed by at least one BDS "
                "report'")
        return 1 + 8 * head
    if item == "I010/280":
        return 1 + 2 * head
    if item in ("SP", "RE"):
        if head == 0:
            raise CodecError(f"{item} states a length of 0, and the length octet counts itself")
        return head
    raise CodecError(f"unknown item {item!r}")


def decode_item(item: str, block: bytes) -> dict:
    """Raw fields only: no scaling, no text, every spare bit kept."""
    if item in FIXED:
        return unpack(int.from_bytes(block, "big"), FIXED[item])
    if item in EXTENDED:
        return {"parts": [unpack(octet >> 1, layout)
                          for octet, layout in zip(block, EXTENDED[item])]}
    if item == "I010/250":
        return {"rep": block[0], "registers": [
            {"data": block[at:at + 7].hex(), "bds1": block[at + 7] >> 4,
             "bds2": block[at + 7] & 0x0F}
            for at in range(1, len(block), 8)]}
    if item == "I010/280":
        return {"rep": block[0], "presences": [
            {"drho_raw": block[at], "dtheta_raw": block[at + 1]}
            for at in range(1, len(block), 2)]}
    return {"length": block[0], "contents": block[1:].hex()}


def encode_item(item: str, fields: dict) -> bytes:
    """The inverse of `decode_item`, spare bits included."""
    if item in FIXED:
        return write_unsigned(pack(fields, FIXED[item]), fixed_width(item))
    if item in EXTENDED:
        parts, layouts = fields["parts"], EXTENDED[item]
        if not 1 <= len(parts) <= len(layouts):
            raise CodecError(f"{item} has 1 to {len(layouts)} parts, not {len(parts)}")
        return bytes((pack(part, layout) << 1) | (FX if index < len(parts) - 1 else 0)
                     for index, (part, layout) in enumerate(zip(parts, layouts)))
    if item == "I010/250":
        return write_unsigned(fields["rep"], 1) + b"".join(
            bytes.fromhex(r["data"]) + bytes([(r["bds1"] << 4) | r["bds2"]])
            for r in fields["registers"])
    if item == "I010/280":
        return write_unsigned(fields["rep"], 1) + b"".join(
            bytes([p["drho_raw"], p["dtheta_raw"]]) for p in fields["presences"])
    if item in ("SP", "RE"):
        return write_unsigned(fields["length"], 1) + bytes.fromhex(fields["contents"])
    raise CodecError(f"unknown item {item!r}")


# ------------------------------------------------------------------------ scaled forms

#: 1 NM and 1 ft in metres. §3.2: "NM Nautical Mile, unit of distance (1852 metres)".
METRES_PER_NM = 1852.0
FEET_TO_METRES = 0.3048
#: Applied in `asterix_cat010.py`: §5.2.11 states no range, only the reset at midnight.
SECONDS_PER_DAY = 86400

_DEG_32 = 180.0 / (1 << 31)
_DEG_16 = 360.0 / (1 << 16)

#: form: (bits, signed, LSB, low, high, unit, section). The bounds are the field's own, except
#: `latitude` and `presence_*`, whose sections state a range narrower than the field.
FORMS: dict[str, tuple[int, bool, float, float, float, str, str]] = {
    "tod": (24, False, 1 / 128, 0.0, 16777215 / 128, "s", "§5.2.11"),
    "rho": (16, False, 1.0, 0.0, 65535.0, "m", "§5.2.4"),
    "theta": (16, False, _DEG_16, 0.0, 65535 * _DEG_16, "deg", "§5.2.4"),
    "latitude": (32, True, _DEG_32, -90.0, 90.0, "deg", "§5.2.5"),
    "longitude": (32, True, _DEG_32, -180.0, ((1 << 31) - 1) * _DEG_32, "deg", "§5.2.5"),
    "cartesian": (16, True, 1.0, -32768.0, 32767.0, "m", "§5.2.6"),
    "flight_level": (14, True, 0.25, -2048.0, 2047.75, "FL", "§5.2.8"),
    "height": (16, True, 6.25, -204800.0, 204793.75, "ft", "§5.2.9"),
    "ground_speed": (16, False, 2.0 ** -14, 0.0, 65535 * 2.0 ** -14, "NM/s", "§5.2.14"),
    "track_angle": (16, False, _DEG_16, 0.0, 65535 * _DEG_16, "deg", "§5.2.14"),
    "velocity": (16, True, 0.25, -8192.0, 8191.75, "m/s", "§5.2.15"),
    "acceleration": (8, True, 0.25, -32.0, 31.75, "m/s2", "§5.2.16"),
    "size": (7, False, 1.0, 0.0, 127.0, "m", "§5.2.20"),
    "orientation": (7, False, 360.0 / 128, 0.0, 127 * 360.0 / 128, "deg", "§5.2.20"),
    "presence_rho": (8, True, 1.0, -127.0, 127.0, "m", "§5.2.21"),
    "presence_theta": (8, True, 0.15, -127 * 0.15, 127 * 0.15, "deg", "§5.2.21"),
    "sigma": (8, False, 0.25, 0.0, 63.75, "m", "§5.2.24"),
    "covariance": (16, True, 0.25, -8192.0, 8191.75, "m2", "§5.2.24"),
}


def from_raw(form: str, raw: int) -> float:
    """The decoded value of a raw field. Not range checked: the adapter decides what an
    out-of-range pattern is."""
    bits, signed, lsb, *_rest = FORMS[form]
    value = raw - (1 << bits) if signed and raw >> (bits - 1) else raw
    return value * lsb


def to_raw(form: str, value: float) -> int:
    """The raw field nearest to `value`; a value outside the form's range is REFUSED."""
    bits, signed, lsb, low, high, unit, locus = FORMS[form]
    if not low <= value <= high:
        raise CodecError(f"{form} cannot carry {value!r} {unit}: the range is [{low!r}, {high!r}] "
                         f"with an LSB of {lsb!r} ({locus}), and moving a value into range would "
                         "fabricate one")
    # Half away from zero, so the two signs quantise symmetrically.
    nearest = math.floor(abs(value / lsb) + 0.5)
    return (-nearest if value < 0 else nearest) & ((1 << bits) - 1)


def snap(form: str, value: float) -> float:
    """The nearest value the field can carry, or a refusal."""
    return from_raw(form, to_raw(form, value))
