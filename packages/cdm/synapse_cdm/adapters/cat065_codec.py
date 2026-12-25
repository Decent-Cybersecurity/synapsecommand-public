"""The CAT065 item catalogue: every §5.2 item of Part 15 to a dict and back, the item table, the UAP.

Read against EUROCONTROL-SPEC-0149-15 Edition 1.6 of 21 March 2023
(`fixtures/cat065/spec/cat065_pin.json`). The block, the FSPEC and the scaled forms are
`asterix_frame.py`'s. This module holds what only this category states: seven items, their
vocabularies and the table of §5.2.1 that says which message carries which.

EVERY DECODER RETURNS EVERY BIT OF ITS ITEM
-------------------------------------------
Spare bits are returned as read. §4.3 only recommends zeroing them, so a conforming encoder may set
them to anything and a decoder that dropped them would not round-trip.
"""
from __future__ import annotations

from synapse_cdm.adapters.asterix_frame import (Category, Form, FrameError, Item, bits,
                                                decode_explicit, encode_explicit, explicit, fixed,
                                                full_width, words)

CATEGORY = 65


class Cat065ParseError(FrameError):
    """A CAT065 block or record this adapter refuses."""


FORMS: dict[str, Form] = {"tod": full_width(24, False, 1.0 / 128.0, "s", "§5.2.5")}

# --------------------------------------------------------------------------- vocabularies

#: §5.2.1 NOTE 2, in the document's words.
MESSAGE_TYPE_TEXT: dict[int, str] = {
    1: "SDPS Status", 2: "End of Batch", 3: "Service Status Report"}

#: §5.2.6, in the document's words.
NOGO_TEXT: dict[int, str] = {
    0: "operational", 1: "degraded", 2: "not currently connected", 3: "unknown"}
PSS_TEXT: dict[int, str] = {
    0: "not applicable", 1: "SDPS-1 selected", 2: "SDPS-2 selected", 3: "SDPS-3 selected"}

#: §5.2.7, in the document's words. Zero and 17 to 255 are not defined.
REPORT_TEXT: dict[int, str] = {
    1: "service degradation",
    2: "service degradation ended",
    3: "main radar out of service",
    4: "service interrupted by the operator",
    5: "service interrupted due to contingency",
    6: "ready for service restart after contingency",
    7: "service ended by the operator",
    8: "failure of user main radar",
    9: "service restarted by the operator",
    10: "main radar becoming operational",
    11: "main radar becoming degraded",
    12: "service continuity interrupted due to disconnection with adjacent unit",
    13: "service continuity restarted",
    14: "service synchronised on backup radar",
    15: "service synchronised on main radar",
    16: "main and backup radar, if any, failed",
}

#: The unnumbered table of §5.2.1, one column per message type. `M` mandatory, `X` never present.
TABLE_ITEMS = ("I065/000", "I065/010", "I065/015", "I065/020", "I065/030", "I065/040", "I065/050")
ITEM_TABLE: dict[int, dict[str, str]] = {
    1: dict(zip(TABLE_ITEMS, "MMMXMMX")),
    2: dict(zip(TABLE_ITEMS, "MMMMMXX")),
    3: dict(zip(TABLE_ITEMS, "MMMXMXM")),
}

# ---------------------------------------------------------------------------------- items


_STATUS = (("nogo", 8, 7), ("ovl", 6, 6), ("tsv", 5, 5), ("pss", 4, 3), ("sttn", 2, 2),
           ("spare_1", 1, 1))


def _dec_040(b: bytes) -> dict:
    return {name: bits(b[0], high, low) for name, high, low in _STATUS}


def _enc_040(i: dict) -> bytes:
    return bytes([sum(i[name] << (low - 1) for name, _high, low in _STATUS)])


#: §5.3 Table 1: 14 FRNs with an `FX` row after 7 and after 14. FRNs 8 to 12 are spare.
UAP: tuple[Item, ...] = (
    words(1, "I065/010", "Data Source Identifier", ("sac", 1), ("sic", 1)),
    words(2, "I065/000", "Message Type", ("message_type", 1)),
    words(3, "I065/015", "Service Identification", ("service_identification", 1)),
    words(4, "I065/030", "Time of Message", ("time_of_day_raw", 3)),
    words(5, "I065/020", "Batch Number", ("batch_number", 1)),
    Item(6, "I065/040", "SDPS Configuration and Status", fixed(1), _dec_040, _enc_040),
    words(7, "I065/050", "Service Status Report", ("report", 1)),
    Item(13, "RE", "Reserved Expansion Field", explicit, decode_explicit, encode_explicit),
    Item(14, "SP", "Special Purpose Field", explicit, decode_explicit, encode_explicit),
)

CAT065 = Category(
    number=CATEGORY, items=UAP, max_fspec_octets=2, max_frn=14, spare_frns=(8, 9, 10, 11, 12),
    mandatory=("I065/010", "I065/000"),
    mandatory_locus="§5.2.1 says I065/000 'shall be present in every ASTERIX record' and its table "
                    "makes I065/010 mandatory in every message type",
    block_locus="§4.4", uap_locus="§5.3 Table 1", error=Cat065ParseError)


def check_item_table(record: dict) -> dict | None:
    """The §5.2.1 table applied to one record: a missing `M` is refused, a present `X` is reported.

    `cat019_codec.check_table_2` states why the two faults are treated differently. This table states
    no exception, so the time of message is as mandatory as the rest. A message type outside the
    three has no column, and none is applied.
    """
    message_type = record["items"]["I065/000"]["message_type"]
    column = ITEM_TABLE.get(message_type)
    if column is None:
        return None
    missing = [ref for ref, rule in column.items() if rule == "M" and ref not in record["items"]]
    if missing:
        raise Cat065ParseError(
            f"record {record['index']}: I065/000 is {message_type:03d} "
            f"({MESSAGE_TYPE_TEXT[message_type]}) and the table of §5.2.1 makes "
            f"{', '.join(missing)} mandatory for that message type. The record cannot be read as "
            "the message it says it is")
    return {"message_type": message_type,
            "present_and_never_present_by_the_table": [
                ref for ref, rule in column.items() if rule == "X" and ref in record["items"]]}
