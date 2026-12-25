"""One AMQP 1.0 message, read into its sections (OASIS AMQP 1.0 part 3, 3.2).

Proton's own message decoder keeps the last of several data sections and reports an absent
creation time as 0, so the section boundaries are read here: the payload is a slice of the octets
received, and an absent property stays absent. Proton's codec reads the values of the one section
that has values this bridge carries, the properties.
"""

from dataclasses import dataclass
from uuid import UUID

import proton

from .errors import PayloadRefused

HEADER, DELIVERY_ANNOTATIONS, MESSAGE_ANNOTATIONS, PROPERTIES = 0x70, 0x71, 0x72, 0x73
APPLICATION_PROPERTIES, DATA, SEQUENCE, VALUE, FOOTER = 0x74, 0x75, 0x76, 0x77, 0x78
#: The symbolic descriptors of the same nine sections, which a sender may write instead.
SYMBOLS = {
    b"amqp:header:list": HEADER,
    b"amqp:delivery-annotations:map": DELIVERY_ANNOTATIONS,
    b"amqp:message-annotations:map": MESSAGE_ANNOTATIONS,
    b"amqp:properties:list": PROPERTIES,
    b"amqp:application-properties:map": APPLICATION_PROPERTIES,
    b"amqp:data:binary": DATA,
    b"amqp:amqp-sequence:list": SEQUENCE,
    b"amqp:amqp-value:*": VALUE,
    b"amqp:footer:map": FOOTER,
}
#: Constructor code to the width of the size field after it, for the types a section may have.
LISTS = {0x45: 0, 0xC0: 1, 0xD0: 4}
MAPS = {0xC1: 1, 0xD1: 4}
BINARIES = {0xA0: 1, 0xB0: 4}
PROPERTY_FIELDS = 13
MAX_PROPERTIES_BYTES = 64 * 1024


@dataclass(frozen=True)
class Message:
    payload: bytes
    message_id: int | str | bytes | UUID | None = None
    subject: str | None = None
    content_type: str | None = None
    content_encoding: str | None = None
    #: Milliseconds since the Unix epoch, as the sender wrote them.
    creation_time: int | None = None

    def properties(self) -> dict:
        """The properties as provenance: what the sender stated, and null where it stated nothing."""
        identifier = self.message_id
        kind = None
        if identifier is not None:
            kind = {str: "string", bytes: "binary", UUID: "uuid"}.get(type(identifier), "ulong")
            identifier = identifier.hex() if kind == "binary" else str(identifier)
        return {
            "message_id": None if kind is None else {"type": kind, "value": identifier},
            "subject": self.subject,
            "content_type": self.content_type,
            "content_encoding": self.content_encoding,
            "creation_time_ms": self.creation_time,
        }


def _malformed(text: str) -> PayloadRefused:
    return PayloadRefused("malformed-message", text)


def _take(raw: memoryview, at: int, count: int) -> memoryview:
    if at + count > len(raw):
        raise _malformed("the message ends inside a section")
    return raw[at : at + count]


def _descriptor(raw: memoryview, at: int) -> tuple[int, int]:
    """The section's code and the offset after its descriptor."""
    lead = bytes(_take(raw, at, 2))
    if lead == b"\x00\x53":
        code, end = _take(raw, at + 2, 1)[0], at + 3
    elif lead == b"\x00\x80":
        code, end = int.from_bytes(_take(raw, at + 2, 8), "big"), at + 10
    elif lead == b"\x00\xa3":
        size = _take(raw, at + 2, 1)[0]
        code, end = SYMBOLS.get(bytes(_take(raw, at + 3, size)), 0), at + 3 + size
    else:
        raise _malformed("a section does not start with a descriptor")
    if not HEADER <= code <= FOOTER:
        raise _malformed("a section is not one of the nine AMQP 1.0 message sections")
    return code, end


def _value(raw: memoryview, at: int, forms: dict[int, int]) -> tuple[int, int]:
    """Where the value at `at` has its content, and where it ends."""
    width = forms.get(_take(raw, at, 1)[0])
    if width is None:
        raise _malformed("a section has a type AMQP 1.0 does not give it")
    start = at + 1 + width
    size = int.from_bytes(_take(raw, at + 1, width), "big")
    _take(raw, start, size)
    return start, start + size


def read(octets: bytes) -> Message:
    """The one data section and the stated properties, or a refusal by name."""
    raw = memoryview(octets)
    at = previous = 0
    payload = None
    properties: dict = {}
    while at < len(raw):
        code, start = _descriptor(raw, at)
        if code in (SEQUENCE, VALUE):
            raise PayloadRefused(
                "body-not-data", "the body is an AMQP value or sequence and not a data section"
            )
        if code == previous == DATA:
            raise PayloadRefused(
                "several-data-sections",
                "the body has more than one data section, and AMQP 1.0 does not say how to join them",
            )
        if code <= previous:
            raise _malformed("the sections are repeated or out of order")
        forms = BINARIES if code == DATA else LISTS if code in (HEADER, PROPERTIES) else MAPS
        content, end = _value(raw, start, forms)
        if code == DATA:
            payload = bytes(raw[content:end])
        elif code == PROPERTIES:
            properties = _properties(bytes(raw[start:end]))
        at, previous = end, code
    if payload is None:
        raise _malformed("the message has no body")
    return Message(payload=payload, **properties)


def _properties(encoded: bytes) -> dict:
    if len(encoded) > MAX_PROPERTIES_BYTES:
        raise _malformed(f"the properties section is larger than {MAX_PROPERTIES_BYTES} bytes")
    data = proton.Data()
    try:
        whole = data.decode(encoded) == len(encoded)
        data.rewind()
        data.next()
        values = data.get_object() if whole else None
    except (proton.ProtonException, ValueError, RecursionError) as exc:
        raise _malformed("the properties section cannot be decoded") from exc
    if not isinstance(values, list) or len(values) > PROPERTY_FIELDS:
        raise _malformed("the properties section is not a list of at most thirteen fields")
    values += [None] * (PROPERTY_FIELDS - len(values))

    def field(index: int, name: str, *types: type):
        value = values[index]
        if isinstance(value, memoryview):
            value = bytes(value)
        if value is not None and type(value) not in types:
            raise _malformed(f"the property {name} has a type AMQP 1.0 does not give it")
        if isinstance(value, str) and not value.isascii():
            try:
                value.encode("utf-8")  # Proton turns octets that are not UTF-8 into surrogates
            except UnicodeEncodeError:
                raise _malformed(f"the property {name} is not UTF-8 text") from None
        return value

    message_id = field(0, "message-id", proton.ulong, str, bytes, UUID)
    created = field(9, "creation-time", proton.timestamp)
    content_type = field(6, "content-type", proton.symbol)
    content_encoding = field(7, "content-encoding", proton.symbol)
    return {
        "message_id": int(message_id) if type(message_id) is proton.ulong else message_id,
        "subject": field(3, "subject", str),
        "content_type": None if content_type is None else str(content_type),
        "content_encoding": None if content_encoding is None else str(content_encoding),
        "creation_time": None if created is None else int(created),
    }
