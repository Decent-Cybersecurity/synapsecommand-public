"""The CAT002 item catalogue: every §5.2 item of Part 2b to a dict and back, the UAP, the rules.

Read against EUROCONTROL-SPEC-0149-2b Edition 1.2 of 15 March 2024
(`fixtures/cat002/spec/cat002_pin.json`). The block and the FSPEC are `asterix_frame.py`'s. The random
field sequence and the item forms Part 2a also uses are `asterix_monoradar.py`'s. This module holds
eleven items and the rules of §5.3.2 that say which message may carry which.

§5.3.2 IS PROSE AND THIS IS ITS TABLE
-------------------------------------
Each item is "compulsory", "optional" or allowed "only" in some messages. A compulsory item that is
absent is refused. An item in a message the rules do not allow it in is carried and named: its octets
have one reading either way.
"""
from __future__ import annotations

from synapse_cdm.adapters.asterix_frame import (Category, Form, FrameError, Item, bits,
                                                decode_explicit, encode_explicit, explicit,
                                                full_width, read_unsigned, repetitive, words,
                                                write_unsigned)
from synapse_cdm.adapters.asterix_monoradar import SP_REF, chain, random_sequence

CATEGORY = 2


class Cat002ParseError(FrameError):
    """A CAT002 block or record this adapter refuses."""


_ANGLE = 360.0 / (1 << 16)
FORMS: dict[str, Form] = {
    "sector": full_width(8, False, 360.0 / (1 << 8), "deg", "§5.2.3"),
    "tod": full_width(24, False, 1.0 / 128.0, "s", "§5.2.4"),
    "rotation_period": full_width(16, False, 1.0 / 128.0, "s", "§5.2.5"),
    "range_error": full_width(8, True, 1.0 / 128.0, "NM", "§5.2.10"),
    "azimuth_error": full_width(8, True, 360.0 / (1 << 14), "deg", "§5.2.10, f = 2"),
    "rho_start": full_width(16, False, 1.0 / 128.0, "NM", "§5.2.11"),
    "rho_end": full_width(16, False, 1.0 / 128.0, "NM", "§5.2.11"),
    "theta_start": full_width(16, False, _ANGLE, "deg", "§5.2.11"),
    "theta_end": full_width(16, False, _ANGLE, "deg", "§5.2.11"),
}

# --------------------------------------------------------------------------- vocabularies

NORTH, SECTOR, SOUTH, BLIND_ZONE_ON, BLIND_ZONE_OFF = 1, 2, 3, 8, 9

#: §5.2.1 NOTE 3, in the document's words.
MESSAGE_TYPE_TEXT: dict[int, str] = {
    NORTH: "North marker message", SECTOR: "Sector crossing message", SOUTH: "South marker message",
    BLIND_ZONE_ON: "Activation of blind zone filtering", BLIND_ZONE_OFF: "Stop of blind zone filtering"}

#: §5.2.8, in the document's words.
PLOT_CATEGORY_TEXT: dict[int, str] = {
    1: "Sole primary plots", 2: "Sole SSR plots", 3: "Combined plots"}

#: §5.2.9 NOTE: 1 to 63 are the document's to define, which it does not do, and the rest the
#: application's.
FIRST_APPLICATION_WARNING = 64

# ---------------------------------------------------------------------------------- items


def _dec_070(block: bytes) -> dict:
    return {"counters": [
        {"aerial": bits(value, 16, 16), "ident": bits(value, 15, 11), "counter": bits(value, 10, 1)}
        for value in (read_unsigned(block, at, 2) for at in range(1, len(block), 2))]}


def _enc_070(item: dict) -> bytes:
    return bytes([len(item["counters"])]) + b"".join(
        write_unsigned(c["aerial"] << 15 | c["ident"] << 10 | c["counter"], 2)
        for c in item["counters"])


_ITEMS: tuple[Item, ...] = (
    words(1, "I002/010", "Data Source Identifier", ("sac", 1), ("sic", 1)),
    words(2, "I002/000", "Message Type", ("message_type", 1)),
    words(3, "I002/020", "Sector Number", ("sector_raw", 1)),
    words(4, "I002/030", "Time of Day", ("time_of_day_raw", 3)),
    words(5, "I002/041", "Antenna Rotation Speed", ("rotation_period_raw", 2)),
    chain(6, "I002/050", "Station Configuration Status", "§5.2.6"),
    chain(7, "I002/060", "Station Processing Mode", "§5.2.7"),
    Item(8, "I002/070", "Plot Count Values", repetitive(2, "§5.2.8"), _dec_070, _enc_070),
    words(9, "I002/100", "Dynamic Window - Type 1", ("rho_start_raw", 2), ("rho_end_raw", 2),
          ("theta_start_raw", 2), ("theta_end_raw", 2)),
    words(10, "I002/090", "Collimation Error", ("range_error_raw", 1), ("azimuth_error_raw", 1)),
    chain(11, "I002/080", "Warning/Error Conditions", "§5.2.9"),
    Item(13, SP_REF, "Special Purpose Field", explicit, decode_explicit, encode_explicit),
)

#: §5.3.1 Table 2. §5.3.1.2: two FSPEC octets.
CAT002 = Category(
    number=CATEGORY, items=_ITEMS + (random_sequence(14, _ITEMS, "section 6"),), max_fspec_octets=2,
    max_frn=14, spare_frns=(12,), mandatory=(),
    # Presence is judged on the items wherever they came from: `check_rules`.
    mandatory_locus="", block_locus="§4.2.2.2", uap_locus="§5.3.1 Table 2",
    error=Cat002ParseError)

# ------------------------------------------------------------------------- the rules of §5.3.2

#: Which messages each restricted item belongs in, and the clause. "north" stands for the two that
#: mark the antenna at north: the North marker and the sector 0 crossing.
ONLY_IN: dict[str, tuple[str, str]] = {
    "I002/020": ("sector", "§5.3.2.4"), "I002/041": ("north", "§5.3.2.6"),
    "I002/050": ("antenna", "§5.3.2.7"), "I002/060": ("antenna", "§5.3.2.8"),
    "I002/070": ("north", "§5.3.2.9"), "I002/090": ("north", "§5.3.2.11"),
    "I002/080": ("antenna", "§5.3.2.12")}


def check_rules(record: dict, items: dict) -> dict | None:
    """Refuse a record without a compulsory item, and name each item its message may not carry.

    None for a message type NOTE 3 of §5.2.1 does not name: no rule says what it holds.
    """
    def need(ref: str, clause: str, why: str) -> None:
        if ref not in items:
            raise Cat002ParseError(f"record {record['index']} is missing {ref}, and {clause} makes "
                                   f"it compulsory {why}")

    need("I002/010", "§5.3.2.2", "'for each type of service messages'")
    need("I002/000", "§5.3.2.3", "'for each type of service messages'")
    message_type = items["I002/000"]["message_type"]
    if message_type not in MESSAGE_TYPE_TEXT:
        return None
    if message_type == SECTOR:
        need("I002/020", "§5.3.2.4", "in a sector crossing message")
    if message_type == BLIND_ZONE_ON:
        need("I002/100", "§5.3.2.10", "in a blind zone filtering activation message")
    sector = (items.get("I002/020") or {}).get("sector_raw")
    kinds = {"sector": message_type == SECTOR,
             "north": message_type == NORTH or (message_type == SECTOR and sector == 0),
             "antenna": message_type in (NORTH, SECTOR, SOUTH)}
    return {"message_type": message_type, "present_and_not_allowed_here": [
        {"item": ref, "rule": clause} for ref, (kind, clause) in ONLY_IN.items()
        if ref in items and not kinds[kind]]}
