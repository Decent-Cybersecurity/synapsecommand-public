"""Bounded XML, TAK Protocol v1 payloads and mesh/stream framing."""

import math
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from google.protobuf.message import DecodeError
from synapse_cdm import times
from synapse_cdm.adapters.tak import COT_MAX_DEPTH, COT_MAX_NODES

from .messages import TakMessage

MAX_SIZE = 1 << 20
MESH = b"\xbf\x01\xbf"
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
TIMES = {"time": "sendTime", "start": "startTime", "stale": "staleTime"}
POINT = ("lat", "lon", "hae", "ce", "le")
UNKNOWN = "9999999.0"
# The v1 definitions document 999999 as unknown for these three, while TAK clients write 9999999.
# Compared for equality, and in v1 only: XML documents the single value 9999999.
V1_UNKNOWN = {"hae": 999999.0, "ce": 999999.0, "le": 999999.0}
# The bridge's own mark on an event whose binary detail extensions it could not read.
UNDECODED = "synapse_undecoded"
STRINGS = {
    "type": "type",
    "uid": "uid",
    "how": "how",
    "access": "access",
    "qos": "qos",
    "opex": "opex",
    "caveat": "caveat",
    "releasableTo": "releasableTo",
}
TYPED = {
    "contact": "contact",
    "__group": "group",
    "precisionlocation": "precisionLocation",
    "status": "status",
    "takv": "takv",
    "track": "track",
}


class Rejected(ValueError):
    """The bridge refuses one message.

    `reason` is a fixed code and `field` a name this package defines. Both are safe to log. The
    text of other exceptions is not, because it can repeat a part of the message.
    """

    def __init__(self, message, reason, field=None):
        super().__init__(message)
        self.reason, self.field = reason, field


class BadMessage(Rejected):
    """One message cannot be used, but its frame was complete, so the next one can be read."""


def parse(data: bytes, expected="event"):
    if not 0 < len(data) <= MAX_SIZE:
        raise ValueError("invalid XML size")
    text = data.decode("utf-8")
    if "<!DOCTYPE" in text.upper():
        raise ValueError("DTD refused")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("malformed XML") from exc
    if root.tag != expected:
        raise ValueError(f"expected {expected}")
    count = 0
    stack = [(root, 1)]
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > COT_MAX_NODES or depth > COT_MAX_DEPTH:
            raise ValueError("XML structural limit exceeded")
        stack.extend((child, depth + 1) for child in node)
    return root


def validate(root):
    if root.tag != "event" or not all(
        root.get(k, "").strip() for k in ("uid", "type", "time", "start", "stale", "how")
    ):
        raise ValueError("missing required CoT event attributes")
    if root.get("version") != "2.0":
        raise ValueError("expected CoT version 2.0")
    if not re.fullmatch(r"\w+(-\w+)*(;[^;]*)?", root.get("type")) or not re.fullmatch(
        r"\w(-\w+)*", root.get("how")
    ):
        raise ValueError("invalid CoT type or how")
    if any(
        not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
            r"(?:[.][0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})",
            root.get(key),
        )
        for key in TIMES
    ):
        raise ValueError("live CoT timestamps require a time zone")
    stamps = {k: times.parse(root.get(k)) for k in TIMES}
    if stamps["start"] >= stamps["stale"]:
        raise ValueError("invalid CoT validity interval")
    point = root.find("point")
    if (
        point is None
        or len(root.findall("point")) != 1
        or len(root.findall("detail")) > 1
        or any(c.tag not in ("point", "detail") for c in root)
    ):
        raise ValueError("expected one point and at most one detail")
    for name in POINT:
        value = point.get(name, "")
        if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", value):
            raise ValueError(f"invalid point {name}")
        if not math.isfinite(float(value)):
            raise ValueError("nonfinite point")
    if abs(float(point.get("lat"))) > 90 or abs(float(point.get("lon"))) > 180:
        raise ValueError("out of range position")
    return stamps


def xml(root):
    validate(root)
    if not root.get("access"):
        root.set("access", "Undefined")
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if len(data) > MAX_SIZE or data.count(b"</event>") != 1:
        raise ValueError("ambiguous or oversized CoT event")
    parse(data)
    return data


def _pack_detail(detail, message):
    if detail.attrib or (detail.text or "").strip():
        raise ValueError("v1 cannot encode attributes or text on detail")
    for tag, field in TYPED.items():
        items = detail.findall(tag)
        if len(items) != 1:
            continue
        node = items[0]
        if len(node) or (node.text or "").strip() or (node.tail or "").strip():
            continue
        target = getattr(message, field)
        keys = set(target.DESCRIPTOR.fields_by_name)
        required = keys - ({"endpoint", "altendpoints"} if tag == "contact" else set())
        if not required <= node.attrib.keys() <= keys:
            continue
        try:
            for key, value in node.attrib.items():
                if tag == "status":
                    value = int(value)
                if tag == "track":
                    value = float(value)
                    if not math.isfinite(value):
                        raise ValueError("invalid track")
                setattr(target, key, value)
        except (ValueError, OverflowError):
            message.ClearField(field)
            continue
        detail.remove(node)
    message.xmlDetail = "".join(ET.tostring(c, encoding="unicode") for c in detail)


def encode(data: bytes) -> bytes:
    root = parse(data)
    stamps = validate(root)
    msg = TakMessage()
    event = msg.cotEvent
    if "releasableto" in root.attrib and "releasableTo" not in root.attrib:
        root.set("releasableTo", root.attrib.pop("releasableto"))
    point = root.find("point")
    if (
        set(root.attrib) - STRINGS.keys() - TIMES.keys() - {"version"}
        or set(point.attrib) - set(POINT)
        or len(point)
    ):
        raise ValueError("event or point extension cannot be represented in TAK v1")
    for key, field in STRINGS.items():
        value = root.get(key)
        if value and not (key == "access" and value == "Undefined"):
            setattr(event, field, value)
    for key, field in TIMES.items():
        setattr(event, field, (stamps[key] - EPOCH) // timedelta(milliseconds=1))
    if event.staleTime <= event.startTime:
        raise ValueError("TAK v1 cannot represent sub-millisecond validity")
    for key in POINT:
        setattr(event, key, float(point.attrib[key]))
    detail = root.find("detail")
    if detail is not None:
        _pack_detail(detail, event.detail)
    return msg.SerializeToString()


def decode(payload: bytes):
    """Return XML or None, plus optional peer capability data."""
    if not 0 < len(payload) <= MAX_SIZE:
        raise ValueError("invalid protobuf size")
    try:
        msg = TakMessage.FromString(payload)
    except DecodeError as exc:
        raise ValueError("invalid TAK v1 payload") from exc
    control = None
    if msg.HasField("takControl"):
        c = msg.takControl
        control = (c.contactUid or msg.cotEvent.uid, c.minProtoVersion or 1, c.maxProtoVersion or 1)
    if not msg.HasField("cotEvent"):
        if not control or not control[0]:
            raise ValueError("empty TAK message")
        return None, control
    event = msg.cotEvent
    root = ET.Element("event", {"version": "2.0"})
    for key, field in STRINGS.items():
        if value := getattr(event, field):
            root.set(key, value)
    try:
        for key, field in TIMES.items():
            root.set(key, times.render(EPOCH + timedelta(milliseconds=getattr(event, field))))
    except OverflowError as exc:
        raise ValueError("invalid TAK v1 timestamp") from exc
    ET.SubElement(
        root,
        "point",
        {
            k: UNKNOWN
            if getattr(event, k) == V1_UNKNOWN.get(k)
            else format(Decimal(str(getattr(event, k))), "f")
            for k in POINT
        },
    )
    if event.HasField("detail"):
        d = event.detail
        detail = parse(("<detail>" + d.xmlDetail + "</detail>").encode(), "detail")
        for tag, field in TYPED.items():
            if not d.HasField(field) or detail.find(tag) is not None:
                continue
            item = getattr(d, field)
            ET.SubElement(
                detail,
                tag,
                {
                    key: str(getattr(item, key))
                    for key in item.DESCRIPTOR.fields_by_name
                    if key not in ("endpoint", "altendpoints") or getattr(item, key)
                },
            )
        if d.extensionDetails:
            # protocol.txt: expect extensions that were never advertised, and report the message
            # as incompletely decoded. The mark is in the event so that it is stored with it.
            numbers = sorted({item.extensionId for item in d.extensionDetails})
            ET.SubElement(detail, UNDECODED, extensions=" ".join(map(str, numbers)))
        root.append(detail)
    return xml(root), control


def control_frame(uid: str):
    msg = TakMessage()
    msg.takControl.contactUid = uid
    msg.takControl.minProtoVersion = msg.takControl.maxProtoVersion = 1
    return MESH + msg.SerializeToString()


def frame(data: bytes, *, binary: bool, mesh: bool = False):
    if not binary:
        return xml(parse(data))
    payload = encode(data)
    if not 0 < len(payload) <= MAX_SIZE:
        raise ValueError("invalid protobuf size")
    if mesh:
        return MESH + payload
    length = len(payload)
    header = bytearray([191])
    while length >= 128:
        header.append(128 | (length & 127))
        length >>= 7
    header.append(length)
    return bytes(header) + payload


async def read_frame(reader, binary):
    """StreamReader must have limit=MAX_SIZE. Consume exactly one frame per call.

    BadMessage means the frame was complete and only its content is unusable. Any other error
    means the frame boundary is lost, and the connection with it.
    """
    if not binary:
        # An XML declaration must be the first thing in a document, and some peers put a newline
        # between two events.
        return (await reader.readuntil(b"</event>")).lstrip(b" \t\r\n")
    if await reader.readexactly(1) != b"\xbf":
        raise ValueError("missing TAK stream magic")
    length = 0
    for shift in (0, 7, 14):
        byte = (await reader.readexactly(1))[0]
        length |= (byte & 127) << shift
        if byte < 128:
            if not 0 < length <= MAX_SIZE:
                raise ValueError("invalid TAK frame size")
            payload = await reader.readexactly(length)
            try:
                return decode(payload)[0]
            except ValueError as exc:
                raise BadMessage("undecodable TAK v1 message", "undecodable_message") from exc
    raise ValueError("invalid TAK frame length")
