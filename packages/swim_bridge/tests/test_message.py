"""The section reader, against octets written by hand from OASIS AMQP 1.0 part 3."""

import uuid

import pytest
from peer import message, symbol
from proton import Message as ProtonMessage
from proton import symbol as proton_symbol
from proton import ulong
from synapse_swim_bridge import PayloadRefused
from synapse_swim_bridge.message import MAX_PROPERTIES_BYTES, read

DATA = b"\x00\x53\x75\xa0\x03one"
EMPTY_MAP = b"\xc1\x01\x00"


def properties(*fields: bytes) -> bytes:
    body = b"".join(fields)
    return b"\x00\x53\x73\xc0" + bytes([len(body) + 1, len(fields)]) + body


def refused(octets: bytes) -> str:
    with pytest.raises(PayloadRefused) as caught:
        read(octets)
    return caught.value.code


def test_the_payload_is_the_octets_of_the_data_section():
    payload = bytes(range(256)) * 300
    assert read(message(payload)).payload == payload
    assert read(message(b"")).payload == b""


def test_every_section_around_the_payload_is_read_past():
    octets = (
        b"\x00\x53\x70\xc0\x02\x01\x41"
        + b"\x00\x53\x71"
        + EMPTY_MAP
        + b"\x00\x53\x72\xd1\x00\x00\x00\x04\x00\x00\x00\x00"
        + b"\x00\x53\x73\x45"
        + b"\x00\x53\x74"
        + EMPTY_MAP
        + DATA
        + b"\x00\x53\x78"
        + EMPTY_MAP
    )
    assert read(octets).payload == b"one"


def test_the_other_forms_of_a_section_descriptor():
    long_form = b"\x00\x80" + (0x75).to_bytes(8, "big") + b"\xa0\x03one"
    assert read(long_form).payload == b"one"
    assert read(b"\x00" + symbol("amqp:data:binary") + b"\xa0\x03one").payload == b"one"


@pytest.mark.parametrize(
    ("value", "stated"),
    [
        ("a", {"type": "string", "value": "a"}),
        (ulong(7), {"type": "ulong", "value": "7"}),
        (b"\x01\xff", {"type": "binary", "value": "01ff"}),
        (uuid.UUID(int=5), {"type": "uuid", "value": str(uuid.UUID(int=5))}),
    ],
)
def test_the_four_types_of_message_id_stay_apart(value, stated):
    encoded = ProtonMessage(body=b"x", inferred=True, id=value).encode()
    assert read(bytes(encoded)).properties()["message_id"] == stated


def test_what_the_sender_did_not_state_stays_absent():
    assert set(read(DATA).properties().values()) == {None}
    zero = ProtonMessage(body=b"x", inferred=True, id="a", creation_time=0, subject="")
    assert read(properties(*[b"\x40"] * 9, b"\x83" + bytes(8)) + DATA).creation_time == 0
    assert read(bytes(zero.encode())).message_id == "a"


def test_a_second_data_section_is_refused_and_not_lost():
    """Proton's own decoder keeps the last one only, which is why this package does not use it."""
    decoded = ProtonMessage()
    decoded.decode(DATA + b"\x00\x53\x75\xa0\x03two")
    assert decoded.body == b"two"
    assert refused(DATA + b"\x00\x53\x75\xa0\x03two") == "several-data-sections"


def test_a_body_that_is_not_data_is_refused():
    assert refused(b"\x00\x53\x77\xa1\x01a") == "body-not-data"
    assert refused(b"\x00\x53\x76\x45") == "body-not-data"


@pytest.mark.parametrize(
    "octets",
    [
        b"",
        b"<xml/>",
        b"\x00\x53\x73\x45",
        b"\x00\x53\x10\x45" + DATA,
        b"\x00" + symbol("amqp:open:list") + b"\x45" + DATA,
        DATA + b"\x00\x53\x73\x45",
        b"\x00\x53\x73\x45" * 2 + DATA,
        b"\x00\x53\x75\xa1\x03one",
        b"\x00\x53\x74\x45" + DATA,
        b"\x00\x53\x75\xb0\xff\xff\xff\xffone",
        DATA + b"\x00",
        properties(b"\xa1\x01\xff") + DATA,
        properties(b"\x54\x05") + DATA,
        properties(*[b"\x40"] * 6, b"\xa1\x01a") + DATA,
        properties(*[b"\x40"] * 14) + DATA,
        b"\x00\x53\x73\xc0\x05\x01\xa1\x01a\x40" + DATA,
        b"\x00\x53\x73\xc0\x04\x02\xa1\x01a" + DATA,
    ],
)
def test_malformed_octets_are_refused_by_name(octets):
    assert refused(octets) == "malformed-message"


def test_every_truncation_of_a_message_is_refused():
    whole = properties(b"\xa1\x01a") + DATA
    for end in range(len(whole)):
        assert refused(whole[:end]) == "malformed-message"


def test_the_properties_section_is_bounded_in_size_and_depth():
    size = MAX_PROPERTIES_BYTES
    field = b"\xb1" + size.to_bytes(4, "big") + b"a" * size
    large = b"\x00\x53\x73\xd0" + (len(field) + 4).to_bytes(4, "big") + b"\0\0\0\x01" + field
    assert refused(large + DATA) == "malformed-message"
    nested = b"\x45"
    while len(nested) < 40_000:
        nested = b"\xd0" + (len(nested) + 4).to_bytes(4, "big") + b"\0\0\0\x01" + nested
    assert refused(b"\x00\x53\x73" + nested + DATA) == "malformed-message"


def test_the_content_type_is_kept_as_written():
    text = "application/xml; charset=UTF-8"
    encoded = ProtonMessage(body=b"x", inferred=True, content_type=proton_symbol(text)).encode()
    assert read(bytes(encoded)).content_type == text
