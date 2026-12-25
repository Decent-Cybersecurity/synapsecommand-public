"""The CAT063 item catalogue: every §5.2 item of Part 10 to a dict and back, and the §5.3 UAP.

Read against EUROCONTROL-SPEC-0149-10 Edition 1.7 of 5 June 2025
(`fixtures/cat063/spec/cat063_pin.json`). The block, the FSPEC and the scaled forms are
`asterix_frame.py`'s. This module holds what only this category states: eleven items and their
vocabularies.

EVERY DECODER RETURNS EVERY BIT OF ITS ITEM
-------------------------------------------
Spare bits are returned as read. §4.3 only recommends zeroing them and says a decoder "shall never
assume and rely on specific settings of spare or unused Bits", so a conforming encoder may set them
to anything and a decoder that dropped them would not round-trip.

I063/060 HAS THREE OCTETS AND NO FOURTH
---------------------------------------
§5.2.5 lays out a first part and two extensions, and prints "Extension into next extension" beside
the FX bit of the last one. No third extension is laid out, so an FX set there leads to octets whose
meaning the edition does not give, and the record is refused.

TWO SUBFIELDS THAT SAY WHETHER THEY SAY ANYTHING
------------------------------------------------
TTF and SPO are two bits each: an "Element Populated Bit" and a value. `populated` returns the value
only when the first bit is set. A value bit set beside a clear populated bit is still in the record.
"""
from __future__ import annotations

from synapse_cdm.adapters.asterix_frame import (FX, Category, Form, FrameError, Item, bits,
                                                decode_explicit, encode_explicit, explicit,
                                                extensible, full_width, words)

CATEGORY = 63


class Cat063ParseError(FrameError):
    """A CAT063 block or record this adapter refuses."""


_ANGLE = 360.0 / (1 << 16)
_RANGE = 1.0 / 128.0

FORMS: dict[str, Form] = {
    "tod": full_width(24, False, 1.0 / 128.0, "s", "§5.2.3"),
    "time_stamping_bias": full_width(16, True, 1.0, "ms", "§5.2.6"),
    "ssr_range_gain": full_width(16, True, 1e-5, "", "§5.2.7"),
    "ssr_range_bias": full_width(16, True, _RANGE, "NM", "§5.2.7"),
    "ssr_azimuth_bias": full_width(16, True, _ANGLE, "deg", "§5.2.8"),
    "psr_range_gain": full_width(16, True, 1e-5, "", "§5.2.9"),
    "psr_range_bias": full_width(16, True, _RANGE, "NM", "§5.2.9"),
    "psr_azimuth_bias": full_width(16, True, _ANGLE, "deg", "§5.2.10"),
    "psr_elevation_bias": full_width(16, True, _ANGLE, "deg", "§5.2.11"),
}

# --------------------------------------------------------------------------- vocabularies

#: §5.2.5 bits 8/7 of the first part, in the document's words.
CON_TEXT: dict[int, str] = {
    0: "Operational", 1: "Degraded", 2: "Initialization", 3: "Not currently connected"}

#: §5.2.5: each GO/NOGO bit of the first part and what the document calls it.
GO_BITS: tuple[tuple[str, str], ...] = (
    ("psr", "PSR"), ("ssr", "SSR"), ("mds", "Mode S"), ("ads", "ADS-B"), ("mlt", "MLAT"))

#: §5.2.5, first extension: bit name, then the text for 0 and for 1.
SYSTEM_BITS: tuple[tuple[str, str, str], ...] = (
    ("ops", "System is released for operational use", "Operational use of System is inhibited"),
    ("odp", "Default, no overload", "Overload in DP"),
    ("oxt", "Default, no overload", "Overload in transmission subsystem"),
    ("msc", "Monitoring system connected", "Monitoring system disconnected"),
    ("tsv", "Valid", "Invalid"),
    ("npw", "Default (no meaning)", "No plots being received"),
)

TTF_TEXT: dict[int, str] = {0: "Test Target Operative", 1: "Test Target Failure"}
SPO_TEXT: dict[int, str] = {0: "No spoofing detected", 1: "Potential spoofing attack"}


def populated(element_populated: int, value: int) -> int | None:
    """The value of a subfield whose populated bit is set, and None where the source states none."""
    return value if element_populated else None


# ---------------------------------------------------------------------------------- items

_FIRST = (("con", 8, 7), ("psr", 6, 6), ("ssr", 5, 5), ("mds", 4, 4), ("ads", 3, 3), ("mlt", 2, 2))
_SECOND = (("ops", 8, 8), ("odp", 7, 7), ("oxt", 6, 6), ("msc", 5, 5), ("tsv", 4, 4),
           ("npw", 3, 3), ("spare_2", 2, 2))
_THIRD = (("ttf_populated", 8, 8), ("ttf_value", 7, 7), ("spo_populated", 6, 6),
          ("spo_value", 5, 5), ("spare_4_2", 4, 2))

#: The three octets of I063/060, by the name each is returned under.
STATUS_PARTS = (("first_part", _FIRST), ("first_extension", _SECOND), ("second_extension", _THIRD))


def _dec_060(b: bytes) -> dict:
    return {name: {field: bits(octet, high, low) for field, high, low in layout}
            for octet, (name, layout) in zip(b, STATUS_PARTS)}


def _enc_060(i: dict) -> bytes:
    present = [(name, layout) for name, layout in STATUS_PARTS if name in i]
    out = bytearray()
    for n, (name, layout) in enumerate(present, 1):
        octet = sum(i[name][field] << (low - 1) for field, _high, low in layout)
        out.append(octet | (FX if n < len(present) else 0))
    return bytes(out)


#: §5.3 Table 1: 14 FRNs with an `FX` row after 7 and after 14. FRN 12 is spare.
UAP: tuple[Item, ...] = (
    words(1, "I063/010", "Data Source Identifier", ("sac", 1), ("sic", 1)),
    words(2, "I063/015", "Service Identification", ("service_identification", 1)),
    words(3, "I063/030", "Time of Message", ("time_of_day_raw", 3)),
    words(4, "I063/050", "Sensor Identifier", ("sac", 1), ("sic", 1)),
    Item(5, "I063/060", "Sensor Configuration and Status", extensible(3, "§5.2.5"),
         _dec_060, _enc_060),
    words(6, "I063/070", "Time Stamping Bias", ("time_stamping_bias_raw", 2)),
    words(7, "I063/080", "SSR / Mode S Range Gain and Bias",
          ("ssr_range_gain_raw", 2), ("ssr_range_bias_raw", 2)),
    words(8, "I063/081", "SSR / Mode S Azimuth Bias", ("ssr_azimuth_bias_raw", 2)),
    words(9, "I063/090", "PSR Range Gain and Bias",
          ("psr_range_gain_raw", 2), ("psr_range_bias_raw", 2)),
    words(10, "I063/091", "PSR Azimuth Bias", ("psr_azimuth_bias_raw", 2)),
    words(11, "I063/092", "PSR Elevation Bias", ("psr_elevation_bias_raw", 2)),
    Item(13, "RE", "Reserved Expansion Field", explicit, decode_explicit, encode_explicit),
    Item(14, "SP", "Special Purpose Field", explicit, decode_explicit, encode_explicit),
)

CAT063 = Category(
    number=CATEGORY, items=UAP, max_fspec_octets=2, max_frn=14, spare_frns=(12,),
    mandatory=("I063/010", "I063/030", "I063/050"),
    mandatory_locus="§5.2.1, §5.2.3 and §5.2.4 each say the item 'shall be present in every "
                    "ASTERIX record'",
    block_locus="§4.4", uap_locus="§5.3 Table 1", error=Cat063ParseError)
