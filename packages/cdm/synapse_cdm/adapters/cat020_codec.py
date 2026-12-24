"""The CAT020 item catalogue: every §5.2 item of Part 14 to a dict and back, and the §5.3 UAP.

Read against EUROCONTROL-SPEC-0149-14 Edition 1.11 of 02/07/2025
(`fixtures/cat020/spec/cat020_pin.json`). The block, the FSPEC and the scaled forms are
`asterix_frame.py`'s; the six-bit alphabet, the octal codes and the integers are `cat048_codec`'s.
This module holds what only this category states.

EVERY DECODER RETURNS EVERY BIT OF ITS ITEM
-------------------------------------------
Spare bits are returned as read. §4.4 only recommends zeroing them ("it is recommended to set all
spare bits to zero") and forbids relying on it, so a conforming encoder may set them to anything and
a decoder that dropped them would not round-trip. Raw integers are returned beside nothing: the
scaled value is computed by the adapter from `FORMS`, so a conversion defect can reach the CDM view
and never the wire.

FIGURES THAT ARE THE DOCUMENT'S AND NOT THE FIELD'S
---------------------------------------------------
`latitude` and `longitude` are 32-bit fields at 180/2^25 degrees, so the FIELD reaches ±11 520
degrees. §5.2.4 states "Range -90 <= latitude <= 90 deg" and "Range -180 <= longitude < 180 deg",
and those are the bounds in `FORMS`; the adapter refuses a value outside them.

`tod` is 24 bits at 1/128 s and §5.2.13 prints no range, so the bound here is the width and the
day-long bound is applied by `asterix_frame.observed_at`, where its reasoning is written.

THREE NUMBERS ARE READ AS RAW INTEGERS AND NOT SCALED
-----------------------------------------------------
I020/500's DOP-xy (§5.2.26 subfield #1) states an LSB of 0.25 and does not say whether the field is
signed, while the correlation coefficient beside it says "in two's complement" and states an LSB of
0.25 for a quantity bounded by 1. Both are carried raw, with the document's words beside them, and
the reading is left to a consumer that holds the sender's interface document. I020/100's Mode-C
reply is in Gray notation and is never decoded: the item is sent only when the code is "not
validated or undecodable".
"""
from __future__ import annotations

from synapse_cdm.adapters.asterix_frame import (FX, Category, Form, FrameError, Item, bits,
                                                decode_explicit, decode_words, encode_explicit,
                                                encode_words, explicit, extensible, fixed,
                                                full_width, repetitive, words)
from synapse_cdm.adapters.cat048_codec import (decode_octal, decode_six_bit, read_unsigned,
                                               write_unsigned)

CATEGORY = 20


class Cat020ParseError(FrameError):
    """A CAT020 block or record this adapter refuses."""


_ANGLE = 180.0 / (1 << 25)

FORMS: dict[str, Form] = {
    "latitude": Form(32, True, _ANGLE, -90.0, 90.0, "deg", "§5.2.4"),
    # "Range -180 <= longitude < 180 deg": the upper end is excluded, so the bound is one LSB in.
    "longitude": Form(32, True, _ANGLE, -180.0, 180.0 - _ANGLE, "deg", "§5.2.4"),
    "cartesian": full_width(24, True, 0.5, "m", "§5.2.5"),
    "flight_level": full_width(14, True, 0.25, "FL", "§5.2.9"),
    "geometric_height": full_width(16, True, 6.25, "ft", "§5.2.11"),
    "measured_height": full_width(16, True, 6.25, "ft", "§5.2.12"),
    "tod": full_width(24, False, 1.0 / 128.0, "s", "§5.2.13"),
    "velocity": full_width(16, True, 0.25, "m/s", "§5.2.16"),
    "acceleration": full_width(8, True, 0.25, "m/s2", "§5.2.17"),
    "dop": full_width(16, False, 0.25, "", "§5.2.26 subfield #1"),
    "sigma_position": full_width(16, False, 0.25, "m", "§5.2.26 subfield #2"),
    "sigma_height": full_width(16, False, 0.5, "m", "§5.2.26 subfield #3"),
}

# ---------------------------------------------------------------------------- vocabularies

#: I020/020 first part, bits 8/2, in wire order. Seven independent flags and not one code.
TECHNOLOGY_TEXT: dict[str, str] = {
    "ssr": "Non-Mode S 1090MHz multilateration",
    "ms": "Mode-S 1090 MHz multilateration",
    "hf": "HF multilateration",
    "vdl4": "VDL Mode 4 multilateration",
    "uat": "UAT multilateration",
    "dme": "DME/TACAN multilateration",
    "ot": "Other Technology multilateration",
}

CF_TEXT: dict[int, str] = {
    0: "Target with 24-bit ICAO address",
    1: "Target with a non-ICAO 24-bit address",
    2: "Non-ADS-B Message",
    3: "Information not available",
}

#: §5.2.3's table. The codes it leaves out (2, 4 to 9, 13, 14 and 19 up) have no text here either.
WARNING_ERROR_TEXT: dict[int, str] = {
    0: "Not defined; never used.",
    1: "Multipath Reply (Reflection)",
    3: "Split plot",
    10: "Phantom SSR plot",
    11: "Non-Matching Mode-3/A Code",
    12: "Mode C code / Mode S altitude code abnormal value compared to the track",
    15: "Transponder anomaly detected",
    16: "Duplicated or Illegal Mode S Aircraft Address",
    17: "Mode S error correction applied",
    18: "Undecodable Mode C code / Mode S altitude code",
}

CDM_TEXT: dict[int, str] = {0: "Maintaining", 1: "Climbing", 2: "Descending", 3: "Invalid"}

COM_TEXT: dict[int, str] = {
    0: "No communications capability (surveillance only)",
    1: "Comm. A and Comm. B capability",
    2: "Comm. A, Comm. B and Uplink ELM",
    3: "Comm. A, Comm. B, Uplink ELM and Downlink ELM",
    4: "Level 5 Transponder capability",
}

STAT_TEXT: dict[int, str] = {
    0: "No alert, no SPI, aircraft airborne",
    1: "No alert, no SPI, aircraft on ground",
    2: "Alert, no SPI, aircraft airborne",
    3: "Alert, no SPI, aircraft on ground",
    4: "Alert, SPI, aircraft airborne or on ground",
    5: "No alert, SPI, aircraft airborne or on ground",
    7: "Information not yet extracted",
}

CASEVN_TEXT: dict[int, str] = {
    0: "Non-extended version", 1: "ACAS Xa Version 1", 2: "ACAS Xu Version 1",
}

STI_TEXT: dict[int, str] = {
    0: "Callsign or registration not downlinked from transponder",
    1: "Registration downlinked from transponder",
    2: "Callsign downlinked from transponder",
}

VEHICLE_FLEET_TEXT: dict[int, str] = {
    0: "Unknown", 1: "ATC equipment maintenance", 2: "Airport maintenance", 3: "Fire",
    4: "Bird scarer", 5: "Snow plough", 6: "Runway sweeper", 7: "Emergency", 8: "Police", 9: "Bus",
    10: "Tug (push/tow)", 11: "Grass cutter", 12: "Fuel", 13: "Baggage", 14: "Catering",
    15: "Aircraft maintenance", 16: "Flyco (follow me)",
}

VEHICLE_MESSAGE_TEXT: dict[int, str] = {
    1: "Towing aircraft",
    2: "“Follow me” operation",
    3: "Runway check",
    4: "Emergency operation (fire, medical…)",
    5: "Work in progress (maintenance, birds scarer, sweepers…)",
}


# ------------------------------------------------------------------------------- the items


def _dec_010(b: bytes) -> dict:
    return {"sac": b[0], "sic": b[1]}


def _enc_010(i: dict) -> bytes:
    return bytes([i["sac"], i["sic"]])


def _dec_020(b: bytes) -> dict:
    out: dict = {name: bits(b[0], 8 - n, 8 - n) for n, name in enumerate(TECHNOLOGY_TEXT)}
    if len(b) > 1:
        out["first_extension"] = {
            name: bits(b[1], 8 - n, 8 - n)
            for n, name in enumerate(("rab", "spi", "chn", "gbs", "crt", "sim", "tst"))}
    if len(b) > 2:
        cf = bits(b[2], 8, 7)
        out["second_extension"] = {"cf": cf, "cf_text": CF_TEXT[cf],
                                   "spare_bits_6_2": bits(b[2], 6, 2)}
    return out


def _enc_020(i: dict) -> bytes:
    octets = [sum(i[name] << (7 - n) for n, name in enumerate(TECHNOLOGY_TEXT))]
    first, second = i.get("first_extension"), i.get("second_extension")
    if first is not None:
        octets.append(sum(first[name] << (7 - n) for n, name in enumerate(
            ("rab", "spi", "chn", "gbs", "crt", "sim", "tst"))))
    if second is not None:
        octets.append((second["cf"] << 6) | (second["spare_bits_6_2"] << 1))
    return bytes(o | (FX if n < len(octets) - 1 else 0) for n, o in enumerate(octets))


def _dec_030(b: bytes) -> dict:
    return {"codes": [{"code": bits(o, 8, 2), "text": WARNING_ERROR_TEXT.get(bits(o, 8, 2))}
                      for o in b]}


def _enc_030(i: dict) -> bytes:
    codes = i["codes"]
    return bytes((c["code"] << 1) | (FX if n < len(codes) - 1 else 0)
                 for n, c in enumerate(codes))


_W041 = (("latitude_raw", 4), ("longitude_raw", 4))
_W042 = (("x_raw", 3), ("y_raw", 3))
_W105 = (("geometric_height_raw", 2),)
_W110 = (("measured_height_raw", 2),)
_W140 = (("time_of_day_raw", 3),)
_W202 = (("vx_raw", 2), ("vy_raw", 2))
_W210 = (("ax_raw", 1), ("ay_raw", 1))


def _dec_mode_code(b: bytes) -> dict:
    raw = read_unsigned(b, 0, 2)
    return {"v": bits(raw, 16, 16), "g": bits(raw, 15, 15), "l": bits(raw, 14, 14),
            "spare_bit_13": bits(raw, 13, 13), "code_raw": bits(raw, 12, 1),
            "code": decode_octal(bits(raw, 12, 1))}


def _enc_mode_code(i: dict) -> bytes:
    return write_unsigned((i["v"] << 15) | (i["g"] << 14) | (i["l"] << 13)
                          | (i["spare_bit_13"] << 12) | i["code_raw"], 2)


def _dec_055(b: bytes) -> dict:
    # A4 A2 A1 B2 B1: the B digit has two pulses, so its octal digit is 0 to 3.
    raw = bits(b[0], 5, 1)
    return {"v": bits(b[0], 8, 8), "g": bits(b[0], 7, 7), "l": bits(b[0], 6, 6),
            "code_raw": raw, "code": f"{raw >> 2}{raw & 0b11}"}


def _enc_055(i: dict) -> bytes:
    return bytes([(i["v"] << 7) | (i["g"] << 6) | (i["l"] << 5) | i["code_raw"]])


def _dec_090(b: bytes) -> dict:
    raw = read_unsigned(b, 0, 2)
    return {"v": bits(raw, 16, 16), "g": bits(raw, 15, 15), "flight_level_raw": bits(raw, 14, 1)}


def _enc_090(i: dict) -> bytes:
    return write_unsigned((i["v"] << 15) | (i["g"] << 14) | i["flight_level_raw"], 2)


def _dec_100(b: bytes) -> dict:
    raw = read_unsigned(b, 0, 4)
    return {"v": bits(raw, 32, 32), "g": bits(raw, 31, 31),
            "spare_bits_30_29": bits(raw, 30, 29), "mode_c_gray_raw": bits(raw, 28, 17),
            "spare_bits_16_13": bits(raw, 16, 13), "low_quality_pulses_raw": bits(raw, 12, 1)}


def _enc_100(i: dict) -> bytes:
    return write_unsigned((i["v"] << 31) | (i["g"] << 30) | (i["spare_bits_30_29"] << 28)
                          | (i["mode_c_gray_raw"] << 16) | (i["spare_bits_16_13"] << 12)
                          | i["low_quality_pulses_raw"], 4)


def _dec_161(b: bytes) -> dict:
    raw = read_unsigned(b, 0, 2)
    return {"spare_bits_16_13": bits(raw, 16, 13), "track_number": bits(raw, 12, 1)}


def _enc_161(i: dict) -> bytes:
    return write_unsigned((i["spare_bits_16_13"] << 12) | i["track_number"], 2)


def _dec_170(b: bytes) -> dict:
    out: dict = {"cnf": bits(b[0], 8, 8), "tre": bits(b[0], 7, 7), "cst": bits(b[0], 6, 6),
                 "cdm": bits(b[0], 5, 4), "cdm_text": CDM_TEXT[bits(b[0], 5, 4)],
                 "mah": bits(b[0], 3, 3), "sth": bits(b[0], 2, 2)}
    if len(b) > 1:
        out["first_extent"] = {"gho": bits(b[1], 8, 8), "spare_bits_7_2": bits(b[1], 7, 2)}
    return out


def _enc_170(i: dict) -> bytes:
    extent = i.get("first_extent")
    first = (i["cnf"] << 7) | (i["tre"] << 6) | (i["cst"] << 5) | (i["cdm"] << 3) \
        | (i["mah"] << 2) | (i["sth"] << 1) | (FX if extent is not None else 0)
    if extent is None:
        return bytes([first])
    return bytes([first, (extent["gho"] << 7) | (extent["spare_bits_7_2"] << 1)])


def _dec_220(b: bytes) -> dict:
    return {"address_raw": read_unsigned(b, 0, 3), "address": b.hex().upper()}


def _enc_220(i: dict) -> bytes:
    return write_unsigned(i["address_raw"], 3)


def _dec_230(b: bytes) -> dict:
    raw = read_unsigned(b, 0, 2)
    com, stat, casevn = bits(raw, 16, 14), bits(raw, 13, 11), bits(raw, 10, 9)
    return {"com": com, "com_text": COM_TEXT.get(com), "stat": stat,
            "stat_text": STAT_TEXT.get(stat), "casevn": casevn,
            "casevn_text": CASEVN_TEXT.get(casevn), "mssc": bits(raw, 8, 8),
            "arc": bits(raw, 7, 7), "aic": bits(raw, 6, 6), "b1a": bits(raw, 5, 5),
            "b1b": bits(raw, 4, 1)}


def _enc_230(i: dict) -> bytes:
    return write_unsigned((i["com"] << 13) | (i["stat"] << 10) | (i["casevn"] << 8)
                          | (i["mssc"] << 7) | (i["arc"] << 6) | (i["aic"] << 5)
                          | (i["b1a"] << 4) | i["b1b"], 2)


def _dec_245(b: bytes) -> dict:
    raw = read_unsigned(b, 1, 6)
    return {"sti": bits(b[0], 8, 7), "sti_text": STI_TEXT.get(bits(b[0], 8, 7)),
            "spare_bits_54_49": bits(b[0], 6, 1), "identification_raw": raw,
            "identification": decode_six_bit(raw)}


def _enc_245(i: dict) -> bytes:
    return bytes([(i["sti"] << 6) | i["spare_bits_54_49"]]) + \
        write_unsigned(i["identification_raw"], 6)


def _dec_250(b: bytes) -> dict:
    return {"rep": b[0], "registers": [
        {"data": b[at:at + 7].hex(), "bds1": b[at + 7] >> 4, "bds2": b[at + 7] & 0x0F}
        for at in range(1, len(b), 8)]}


def _enc_250(i: dict) -> bytes:
    return bytes([i["rep"]]) + b"".join(
        bytes.fromhex(r["data"]) + bytes([(r["bds1"] << 4) | r["bds2"]]) for r in i["registers"])


def _dec_260(b: bytes) -> dict:
    return {"acas_ra": b.hex()}


def _enc_260(i: dict) -> bytes:
    return bytes.fromhex(i["acas_ra"])


def _dec_300(b: bytes) -> dict:
    return {"vfi": b[0], "vfi_text": VEHICLE_FLEET_TEXT.get(b[0])}


def _enc_300(i: dict) -> bytes:
    return bytes([i["vfi"]])


def _dec_310(b: bytes) -> dict:
    return {"trb": bits(b[0], 8, 8), "msg": bits(b[0], 7, 1),
            "msg_text": VEHICLE_MESSAGE_TEXT.get(bits(b[0], 7, 1))}


def _enc_310(i: dict) -> bytes:
    return bytes([(i["trb"] << 7) | i["msg"]])


def _dec_400(b: bytes) -> dict:
    # §5.2.25's note numbers the devices from right to left across the whole list, so bit 1 of the
    # LAST octet is device 1. Its example (devices 1, 7 and 14) is a test.
    raw = int.from_bytes(b[1:], "big")
    return {"rep": b[0], "units": b[1:].hex(),
            "contributing_devices": [n + 1 for n in range(8 * b[0]) if raw >> n & 1]}


def _enc_400(i: dict) -> bytes:
    return bytes([i["rep"]]) + bytes.fromhex(i["units"])


_SF1 = (("dop_x_raw", 2), ("dop_y_raw", 2), ("dop_xy_raw", 2))
_SF2 = (("sigma_x_raw", 2), ("sigma_y_raw", 2), ("correlation_raw", 2))
_SF3 = (("sigma_height_raw", 2),)
_500 = (("dop", 0x80, _SF1, 6), ("sdp", 0x40, _SF2, 6), ("sdh", 0x20, _SF3, 2))


def _len_500(category: Category, ref: str, data: bytes, offset: int) -> int:
    if offset >= len(data):
        raise category.refuse(f"{ref}: the primary subfield is past the end of the block",
                              data, offset)
    primary = data[offset]
    if primary & 0x1F:
        raise category.refuse(
            f"{ref}: the primary subfield 0x{primary:02X} sets one of bits 5/1, which §5.2.26 "
            "prints as spare subfields: a presence bit for a subfield with no definition has no "
            "length either", data, offset)
    if not primary:
        raise category.refuse(
            f"{ref}: the primary subfield sets no presence bit, and §5.2.26 says it is 'followed "
            "by one or more defined subfields'", data, offset)
    return 1 + sum(width for _n, mask, _w, width in _500 if primary & mask)


def _dec_500(b: bytes) -> dict:
    out, at = {}, 1
    for name, mask, fields, width in _500:
        if b[0] & mask:
            out[name] = decode_words(*fields)(b[at:at + width])
            at += width
    return out


def _enc_500(i: dict) -> bytes:
    primary = sum(mask for name, mask, _w, _n in _500 if name in i)
    return bytes([primary]) + b"".join(
        encode_words(*fields)(i[name]) for name, _m, fields, _n in _500 if name in i)


# ---------------------------------------------------------------------------------- the UAP


#: §5.3.1 Table 3: 28 FRNs with an `FX` row after 7, 14, 21 and 28. Names are §5.2's headings.
UAP: tuple[Item, ...] = (
    Item(1, "I020/010", "Data Source Identifier", fixed(2), _dec_010, _enc_010),
    Item(2, "I020/020", "Target Report Descriptor",
         extensible(3, "§5.2.2 (a first part and two extensions)"), _dec_020, _enc_020),
    words(3, "I020/140", "Time of Day", *_W140),
    words(4, "I020/041", "Position in WGS-84 Coordinates", *_W041),
    words(5, "I020/042", "Position in Cartesian Coordinates", *_W042),
    Item(6, "I020/161", "Track Number", fixed(2), _dec_161, _enc_161),
    Item(7, "I020/170", "Track Status",
         extensible(2, "§5.2.15 (a first part and one extent)"), _dec_170, _enc_170),
    Item(8, "I020/070", "Mode-3/A Code in Octal Representation", fixed(2),
         _dec_mode_code, _enc_mode_code),
    words(9, "I020/202", "Calculated Track Velocity in Cartesian Coordinates", *_W202),
    Item(10, "I020/090", "Flight Level in Binary Representation", fixed(2), _dec_090, _enc_090),
    Item(11, "I020/100", "Mode-C Code", fixed(4), _dec_100, _enc_100),
    Item(12, "I020/220", "Target Address", fixed(3), _dec_220, _enc_220),
    Item(13, "I020/245", "Target Identification", fixed(7), _dec_245, _enc_245),
    words(14, "I020/110", "Measured Height (Local Cartesian Coordinates)", *_W110),
    words(15, "I020/105", "Geometric Height (WGS-84)", *_W105),
    words(16, "I020/210", "Calculated Acceleration", *_W210),
    Item(17, "I020/300", "Vehicle Fleet Identification", fixed(1), _dec_300, _enc_300),
    Item(18, "I020/310", "Pre-programmed Message", fixed(1), _dec_310, _enc_310),
    Item(19, "I020/500", "Position Accuracy", _len_500, _dec_500, _enc_500),
    Item(20, "I020/400", "Contributing Devices", repetitive(1, "§5.2.25"), _dec_400, _enc_400),
    Item(21, "I020/250", "BDS Register Data", repetitive(8, "§5.2.21"), _dec_250, _enc_250),
    Item(22, "I020/230", "Communications/ACAS Capability and Flight Status", fixed(2),
         _dec_230, _enc_230),
    Item(23, "I020/260", "ACAS Resolution Advisory Report", fixed(7), _dec_260, _enc_260),
    Item(24, "I020/030", "Warning/Error Conditions", extensible(None, "§5.2.3"),
         _dec_030, _enc_030),
    Item(25, "I020/055", "Mode-1 Code in Octal Representation", fixed(1), _dec_055, _enc_055),
    Item(26, "I020/050", "Mode-2 Code in Octal Representation", fixed(2),
         _dec_mode_code, _enc_mode_code),
    Item(27, "RE", "Reserved Expansion Field", explicit, decode_explicit, encode_explicit),
    Item(28, "SP", "Special Purpose Field", explicit, decode_explicit, encode_explicit),
)

CAT020 = Category(
    number=CATEGORY, items=UAP, max_fspec_octets=4, max_frn=28, spare_frns=(),
    mandatory=("I020/010", "I020/020"),
    mandatory_locus="§5.2.1 and §5.2.2 each say 'This data item shall be present in each ASTERIX "
                    "record'",
    block_locus="§4.7.2", uap_locus="§5.3.1 Table 3", error=Cat020ParseError)
