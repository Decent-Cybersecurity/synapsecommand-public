"""The CAT019 item catalogue: every §5.2 item of Part 18 to a dict and back, and the §5.3 UAP.

Read against SUR.ET1.ST05.2000-STD-18-02 Edition 1.3 of December 2010
(`fixtures/cat019/spec/cat019_pin.json`). The block, the FSPEC and the scaled forms are
`asterix_frame.py`'s. This module holds what only this category states: ten items, Table 2 and the
vocabularies.

EVERY DECODER RETURNS EVERY BIT OF ITS ITEM
-------------------------------------------
Spare bits are returned as read. §4.4 only recommends zeroing them and says a decoder "shall never
assume and rely on specific settings of spare or unused bits", so a conforming encoder may set them
to anything and a decoder that dropped them would not round-trip.

TWO PLACES WHERE THE DOCUMENT DISAGREES WITH ITSELF
---------------------------------------------------
I019/552's second octet is headed "RS Type" (bits 8/5) and "Status" (bits 4/1) and is then laid out
bit by bit: three equipment bits, two status bits and three spares. The bit table is the one that can
be read, and the three equipment bits are what the heading calls the type.

§5.2.1 announces a table of items "present for the four message types" and Table 2 has three
columns, for the three types NOTE 3 standardises. The columns are what is applied.

ONE FIELD WHOSE SIGN CONVENTION IS NOT STATED
---------------------------------------------
I019/620 is one octet at 1 m with "Range= +/- 127 m" and no word on how a negative value is written,
where I019/610 beside it says "in two's complement form". Two's complement and sign-and-magnitude
agree for 0 to 127 and differ for every octet with bit 8 set. `undulation` returns a figure for the
first and None for the second; the octet is carried either way.
"""
from __future__ import annotations

from synapse_cdm.adapters.asterix_frame import (FX, Category, Form, FrameError, Item, bits,
                                                decode_explicit, encode_explicit, explicit,
                                                extensible, fixed, full_width, repetitive, words)

CATEGORY = 19


class Cat019ParseError(FrameError):
    """A CAT019 block or record this adapter refuses."""


_ANGLE = 180.0 / (1 << 30)

FORMS: dict[str, Form] = {
    "latitude": Form(32, True, _ANGLE, -90.0, 90.0, "deg", "§5.2.8"),
    # "Range -180 <= longitude < 180 deg": the upper end is excluded, so the bound is one LSB in.
    "longitude": Form(32, True, _ANGLE, -180.0, 180.0 - _ANGLE, "deg", "§5.2.8"),
    "height": full_width(16, True, 0.25, "m", "§5.2.9"),
    "tod": full_width(24, False, 1.0 / 128.0, "s", "§5.2.3"),
}

# --------------------------------------------------------------------------- vocabularies

#: §5.2.1 NOTE 3. NOTE 2: "All Message Type values are reserved for common standard use."
MESSAGE_TYPE_TEXT: dict[int, str] = {
    1: "Start of Update Cycle",
    2: "Periodic Status Message",
    3: "Event-triggered Status Message",
}

#: §5.2.4 bits 8/7, in the document's words. The fourth value is printed as "undefined".
NOGO_TEXT: dict[int, str] = {0: "Operational", 1: "Degraded", 2: "NOGO"}

#: §5.2.7. `00` is printed with no text beside it, so it has none here.
TRANSPONDER_TEXT: dict[int, str] = {3: "Good", 2: "Faulted", 1: "Warning"}

#: §5.2.1 Table 2, column by column: `M` mandatory, `O` optional, `X` never present.
TABLE_2_ITEMS = ("I019/000", "I019/010", "I019/140", "I019/550", "I019/551", "I019/552",
                 "I019/553", "I019/600", "I019/610", "I019/620")
TABLE_2: dict[int, dict[str, str]] = {
    1: dict(zip(TABLE_2_ITEMS, "MMMOOOOOOO")),
    2: dict(zip(TABLE_2_ITEMS, "MMMMOOOOOO")),
    3: dict(zip(TABLE_2_ITEMS, "MMMMOOOXXX")),
}

#: The NOTE under Table 2 excepts this item from its own `M`: it is present "except in case of
#: failure of all sources of time-stamping".
TIME_ITEM = "I019/140"


def undulation(octet: int) -> int | None:
    """§5.2.10's value in metres, or None where the document does not say how to read the octet."""
    return octet if octet < 0x80 else None


# ---------------------------------------------------------------------------------- items


def _dec_010(b: bytes) -> dict:
    return {"sac": b[0], "sic": b[1]}


def _enc_010(i: dict) -> bytes:
    return bytes([i["sac"], i["sic"]])


def _dec_000(b: bytes) -> dict:
    return {"message_type": b[0]}


def _enc_000(i: dict) -> bytes:
    return bytes([i["message_type"]])


def _dec_550(b: bytes) -> dict:
    return {"nogo": bits(b[0], 8, 7), "ovl": bits(b[0], 6, 6), "tsv": bits(b[0], 5, 5),
            "ttf": bits(b[0], 4, 4), "spare_3_1": bits(b[0], 3, 1)}


def _enc_550(i: dict) -> bytes:
    return bytes([i["nogo"] << 6 | i["ovl"] << 5 | i["tsv"] << 4 | i["ttf"] << 3 | i["spare_3_1"]])


def _dec_551(b: bytes) -> dict:
    return {"processors": [{"exec": bits(b[0], high, high), "good": bits(b[0], high - 1, high - 1)}
                           for high in (8, 6, 4, 2)]}


def _enc_551(i: dict) -> bytes:
    octet = 0
    for processor in i["processors"]:
        octet = octet << 2 | processor["exec"] << 1 | processor["good"]
    return bytes([octet])


#: §5.2.6 octet 3, high bit first: the name of each bit and its width.
_SENSOR_BITS = (("spare_8", 8), ("receiver_1090", 7), ("transmitter_1030", 6),
                ("transmitter_1090", 5), ("good", 4), ("online", 3), ("spare_2", 2),
                ("spare_1", 1))


def _dec_552(b: bytes) -> dict:
    return {"rep": b[0], "sensors": [
        {"rs_identification": b[at], **{n: bits(b[at + 1], bit, bit) for n, bit in _SENSOR_BITS}}
        for at in range(1, len(b), 2)]}


def _enc_552(i: dict) -> bytes:
    return bytes([i["rep"]]) + b"".join(
        bytes([s["rs_identification"], sum(s[n] << (bit - 1) for n, bit in _SENSOR_BITS)])
        for s in i["sensors"])


def _dec_553(b: bytes) -> dict:
    return {"octets": [{"first": bits(o, 8, 7), "spare_6_5": bits(o, 6, 5),
                        "second": bits(o, 4, 3), "spare_2": bits(o, 2, 2)} for o in b]}


def _enc_553(i: dict) -> bytes:
    last = len(i["octets"]) - 1
    return bytes(o["first"] << 6 | o["spare_6_5"] << 4 | o["second"] << 2 | o["spare_2"] << 1
                 | (0 if n == last else FX) for n, o in enumerate(i["octets"]))


def _dec_620(b: bytes) -> dict:
    return {"undulation_raw": b[0]}


def _enc_620(i: dict) -> bytes:
    return bytes([i["undulation_raw"]])


#: §5.3.1 Table 3: 14 FRNs with an `FX` row after 7 and after 14. FRNs 11 and 12 are spare.
UAP: tuple[Item, ...] = (
    Item(1, "I019/010", "Data Source Identifier", fixed(2), _dec_010, _enc_010),
    Item(2, "I019/000", "Message Type", fixed(1), _dec_000, _enc_000),
    words(3, "I019/140", "Time of Day", ("time_of_day_raw", 3)),
    Item(4, "I019/550", "System Status", fixed(1), _dec_550, _enc_550),
    Item(5, "I019/551", "Tracking Processor Detailed Status", fixed(1), _dec_551, _enc_551),
    Item(6, "I019/552", "Remote Sensor Detailed Status", repetitive(2, "§5.2.6"),
         _dec_552, _enc_552),
    Item(7, "I019/553", "Reference Transponder Detailed Status", extensible(None, "§5.2.7"),
         _dec_553, _enc_553),
    words(8, "I019/600", "Position of the MLT System Reference Point",
          ("latitude_raw", 4), ("longitude_raw", 4)),
    words(9, "I019/610", "Height of the MLT System Reference Point", ("height_raw", 2)),
    Item(10, "I019/620", "WGS-84 Undulation", fixed(1), _dec_620, _enc_620),
    Item(13, "RE", "Reserved Expansion Field", explicit, decode_explicit, encode_explicit),
    Item(14, "SP", "Special Purpose Field", explicit, decode_explicit, encode_explicit),
)

CAT019 = Category(
    number=CATEGORY, items=UAP, max_fspec_octets=2, max_frn=14, spare_frns=(11, 12),
    mandatory=("I019/010", "I019/000"),
    mandatory_locus="§5.2.1 Table 2 prints M for both in every column",
    block_locus="§4.8.2", uap_locus="§5.3.1 Table 3", error=Cat019ParseError)


def check_table_2(record: dict) -> dict | None:
    """Table 2 applied to one record: a missing `M` is refused, a present `X` is reported.

    The two are different faults. A status message with no system status cannot be read as what it
    says it is, and ASTERIX has no checksum that would have caught the truncation. An item its
    column says is never present is still decodable, its length known, so it is carried and named.
    This is the rule `asterix_cat034.py` applies to its own Table 2.
    """
    message_type = record["items"]["I019/000"]["message_type"]
    column = TABLE_2.get(message_type)
    if column is None:
        return None
    missing = [ref for ref, rule in column.items()
               if rule == "M" and ref != TIME_ITEM and ref not in record["items"]]
    if missing:
        raise Cat019ParseError(
            f"record {record['index']}: I019/000 is {message_type:03d} "
            f"({MESSAGE_TYPE_TEXT[message_type]}) and Table 2 of §5.2.1 makes "
            f"{', '.join(missing)} mandatory for that message type. The record cannot be read as "
            "the message it says it is")
    return {"message_type": message_type,
            "present_and_never_present_by_the_table": [
                ref for ref, rule in column.items() if rule == "X" and ref in record["items"]]}
