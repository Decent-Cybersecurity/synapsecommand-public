"""What ASTERIX Parts 2a and 2b (categories 001 and 002) share and no later category here has.

RANDOM FIELD SEQUENCING
-----------------------
Both parts reserve an FRN for a field that holds other items out of their order, so that an FSPEC can
stay short: "the first octet provides the number, N, of Data Fields following", then N times "a
one-octet FRN immediately followed by the contents of the Data Item" (chapter 6 of Part 2a). An item
that arrives this way is the same item, so `effective_items` merges the two and every rule about
presence is applied to the result.

Three things inside the field are refused, because each leaves no single reading: an item the record
already holds, the field inside itself, and the Special Purpose Field, which the encoding notes keep
out ("Non-standardised, specific information are transmitted using the SP field and not the RFS
field(s)").

`asterix_frame.py` holds everything else about a block. This module changes none of it.
"""
from __future__ import annotations

from typing import Callable

from synapse_cdm.adapters.asterix_frame import (FX, Category, Item, bits, extensible, fixed,
                                                read_unsigned, write_unsigned)

RFS_REF = "RFS"
SP_REF = "SP"


def fields(frn: int, ref: str, name: str, width: int, *layout: tuple[str, int, int]) -> Item:
    """A UAP row for a fixed item of `width` octets cut into named bit fields: (name, high, low)."""
    def decode(block: bytes) -> dict:
        value = read_unsigned(block, 0, width)
        return {field: bits(value, high, low) for field, high, low in layout}

    def encode(item: dict) -> bytes:
        return write_unsigned(sum(item[field] << (low - 1) for field, _high, low in layout), width)

    return Item(frn, ref, name, fixed(width), decode, encode)


def octet_parts(*parts: tuple[str, tuple[tuple[str, int, int], ...]]) -> tuple[Callable, Callable]:
    """(decode, encode) for an item whose octets are chained by FX and named one by one."""
    def decode(block: bytes) -> dict:
        return {part: {field: bits(octet, high, low) for field, high, low in layout}
                for octet, (part, layout) in zip(block, parts)}

    def encode(item: dict) -> bytes:
        present = [(part, layout) for part, layout in parts if part in item]
        return bytes(sum(item[part][field] << (low - 1) for field, _high, low in layout)
                     | (FX if at < len(present) else 0)
                     for at, (part, layout) in enumerate(present, 1))

    return decode, encode


def chain(frn: int, ref: str, name: str, locus: str) -> Item:
    """A UAP row for a series of seven-bit values of any length, each octet's FX leading on."""
    def decode(block: bytes) -> dict:
        return {"values": [octet >> 1 for octet in block]}

    def encode(item: dict) -> bytes:
        values = item["values"]
        return bytes(value << 1 | (FX if at < len(values) else 0)
                     for at, value in enumerate(values, 1))

    return Item(frn, ref, name, extensible(None, locus), decode, encode)


def random_sequence(frn: int, items: tuple[Item, ...], locus: str) -> Item:
    """The RFS row of a UAP whose other rows are `items`."""
    by_frn = {item.frn: item for item in items}

    def length(category: Category, ref: str, data: bytes, offset: int) -> int:
        if offset >= len(data):
            raise category.refuse("RFS: the count octet is past the end of the block", data, offset)
        at, seen = offset + 1, set()
        for number in range(1, data[offset] + 1):
            if at >= len(data):
                raise category.refuse(f"RFS: field {number} of {data[offset]} is past the end of "
                                      "the block", data, offset)
            item = by_frn.get(data[at])
            if item is None or item.ref == SP_REF:
                raise category.refuse(
                    f"RFS: field {number} names FRN {data[at]}, and {locus} lets the field hold "
                    "the Data Items of this UAP only: not a spare number, not the field itself and "
                    "not the Special Purpose Field", data, at)
            if item.ref in seen:
                raise category.refuse(f"RFS: {item.ref} is in the field twice", data, at)
            seen.add(item.ref)
            end = at + 1 + item.length(category, item.ref, data, at + 1)
            if end > len(data):
                raise category.refuse(f"RFS: {item.ref} runs past the end of the block", data, at)
            at = end
        return at - offset

    def decode(block: bytes) -> dict:
        found, at = [], 1
        while at < len(block):
            item = by_frn[block[at]]
            # `length` above has accepted these octets, so no rule has anything left to refuse.
            end = at + 1 + item.length(None, item.ref, block, at + 1)
            found.append({"frn": item.frn, "ref": item.ref, "item": item.decode(block[at + 1:end])})
            at = end
        return {"fields": found}

    def encode(value: dict) -> bytes:
        out = bytearray([len(value["fields"])])
        for field in value["fields"]:
            out += bytes([field["frn"]]) + by_frn[field["frn"]].encode(field["item"])
        return bytes(out)

    return Item(frn, RFS_REF, "Random Field Sequencing", length, decode, encode)


def effective_items(category: Category, record: dict) -> dict:
    """The record's items whether they came in their UAP order or inside the RFS field."""
    items = {ref: item for ref, item in record["items"].items() if ref != RFS_REF}
    for field in (record["items"].get(RFS_REF) or {"fields": []})["fields"]:
        if field["ref"] in items:
            raise category.error(
                f"record {record['index']}: {field['ref']} is in the record's own sequence and in "
                "its RFS field. Nothing says which of the two is the value")
        items[field["ref"]] = field["item"]
    return items


def sequenced_refs(record: dict) -> list[str]:
    """The items that arrived inside the RFS field, in the order they came."""
    return [field["ref"] for field in (record["items"].get(RFS_REF) or {"fields": []})["fields"]]
