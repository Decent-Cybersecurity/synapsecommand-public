"""Application dispatch. Keep chat, file offers and lifecycle signals out of track history."""

import inspect
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from datetime import timedelta

from synapse_cdm import times
from synapse_cdm.adapters.tak import DRAWINGS, TakAdapter
from synapse_cdm.models import Entity, Event, PlanObject

from . import wire

MODELS = {"entity": Entity, "event": Event, "plan_object": PlanObject}


def is_marker(kind):
    """Whether an event of this type is an observation of one object on the map."""
    return kind.startswith("a-") or kind in DRAWINGS


def envelope(kind, uid, lat, lon, *, now=None, lifetime=300, how="h-e", access="Undefined"):
    instant = now or times.utc_now()
    root = ET.Element(
        "event",
        version="2.0",
        uid=uid,
        type=kind,
        how=how,
        access=access,
        time=times.render(instant),
        start=times.render(instant),
        stale=times.render(instant + timedelta(seconds=lifetime)),
    )
    ET.SubElement(
        root, "point", lat=str(lat), lon=str(lon), hae="9999999", ce="9999999", le="9999999"
    )
    ET.SubElement(root, "detail")
    return root


def chat(sender, callsign, room, text, lat, lon, *, message_id=None, room_name=None, **options):
    if not all(s.strip() for s in (sender, callsign, room, text)):
        raise ValueError("chat requires sender, callsign, room and text")
    mid = message_id or str(uuid.uuid4())
    root = envelope("b-t-f", f"GeoChat.{sender}.{room}.{mid}", lat, lon, how="h-g-i-g-o", **options)
    detail = root.find("detail")
    node = ET.SubElement(
        detail,
        "__chat",
        parent="RootContactGroup",
        groupOwner="false",
        messageId=mid,
        chatroom=room_name or room,
        id=room,
        senderCallsign=callsign,
    )
    ET.SubElement(node, "chatgrp", id=room, uid0=sender, uid1=room)
    ET.SubElement(detail, "link", uid=sender, type="a-f-G", relation="p-p")
    ET.SubElement(
        detail, "remarks", source="BAO.F.ATAK." + sender, to=room, time=root.get("time")
    ).text = text
    return wire.xml(root)


def deletion(target, lat, lon, *, force=False, **options):
    if not target.strip():
        raise ValueError("missing deletion target")
    root = envelope("t-x-d-d", str(uuid.uuid4()), lat, lon, **options)
    detail = root.find("detail")
    ET.SubElement(detail, "link", uid=target, type="none", relation="none")
    if force:
        ET.SubElement(detail, "__forcedelete")
    return wire.xml(root)


def offer(sender, callsign, filename, url, size, digest, lat, lon, **options):
    from .mission import check_offer

    root = envelope("b-f-t-r", str(uuid.uuid4()), lat, lon, **options)
    node = ET.SubElement(
        root.find("detail"),
        "fileshare",
        filename=filename,
        name=filename,
        senderUid=sender,
        senderCallsign=callsign,
        senderUrl=url,
        sizeInBytes=str(size),
        sha256=digest,
    )
    check_offer(node.attrib)
    return wire.xml(root)


def address(data, to):
    """Name the callsigns a server delivers this event to, in place of any named before.

    This is a request to the server. It does not hide the event from anyone who can read the
    connection, and a multicast mesh has no server to act on it.
    """
    if (
        not isinstance(to, list)
        or not to
        or not all(isinstance(name, str) and name.strip() for name in to)
        or len(set(to)) != len(to)
    ):
        # An empty list must not become a message to everyone.
        raise wire.Rejected(
            "recipients must be a list of different callsigns", "invalid_recipients", "to"
        )
    root = wire.parse(data)
    detail = root.find("detail")
    if detail is None:
        detail = ET.SubElement(root, "detail")
    for old in detail.findall("marti"):
        detail.remove(old)
    marti = ET.SubElement(detail, "marti")
    for name in to:
        ET.SubElement(marti, "dest", callsign=name)
    return wire.xml(root)


def outgoing(record, *, lifetime=None):
    """One JSON record to one complete CoT XML event."""
    if not isinstance(record, Mapping):
        raise wire.Rejected("a record must be a JSON object", "not_an_object")
    fields = dict(record)
    addressed, to = "to" in fields, fields.pop("to", None)
    kind = fields.pop("kind", "cdm")
    if kind == "cdm":
        data = _objects(fields, lifetime)
    elif kind == "xml":
        if "xml" not in fields:
            raise wire.Rejected("missing field: xml", "missing_field", "xml")
        data = wire.xml(wire.parse(fields["xml"].encode()))
    elif kind in ("chat", "delete", "offer"):
        if lifetime is not None:
            fields.setdefault("lifetime", lifetime)
        build = {"chat": chat, "delete": deletion, "offer": offer}[kind]
        _check_fields(build, fields)
        data = build(**fields)
    else:
        raise wire.Rejected("unsupported outgoing message kind", "unsupported_kind")
    return address(data, to) if addressed else data


def _check_fields(build, fields):
    known = dict(inspect.signature(build).parameters)
    del known["options"]
    for name, parameter in known.items():
        if parameter.default is parameter.empty and name not in fields:
            raise wire.Rejected("missing field: " + name, "missing_field", name)
    shared = inspect.signature(envelope).parameters.values()
    if not fields.keys() <= known.keys() | {p.name for p in shared if p.kind is p.KEYWORD_ONLY}:
        raise wire.Rejected("unknown field in record", "unknown_field")


def _objects(fields, lifetime):
    if not hasattr(TakAdapter, "to_wire"):
        raise RuntimeError("install the companion synapse-cdm checkout with tak 1.1.0")
    objects = []
    for item in fields.get("objects", [fields]):
        if "object_kind" not in item:
            raise wire.Rejected("missing field: object_kind", "missing_field", "object_kind")
        if item["object_kind"] not in MODELS:
            raise wire.Rejected("unsupported object kind", "unsupported_object")
        try:
            objects.append(MODELS[item["object_kind"]].model_validate(item))
        except ValueError as exc:
            raise wire.Rejected("invalid CDM object", "invalid_object") from exc
    return TakAdapter().to_wire(
        objects,
        lifetime=fields.get("lifetime", lifetime),
        native_route=fields.get("native_route", False),
    )


def incoming(data, *, synthetic=True):
    root = wire.parse(data)
    wire.validate(root)
    typ = root.get("type")
    result = {
        "uid": root.get("uid"),
        "time": root.get("time"),
        "stale": root.get("stale"),
        "cot_type": typ,
        "access": root.get("access", "Undefined"),
    }
    if marks := root.findall("./detail/" + wire.UNDECODED):
        result["undecoded_extensions"] = sorted(
            {int(n) for mark in marks for n in mark.get("extensions", "").split()}
        )
    if is_marker(typ):
        objects = TakAdapter(synthetic=synthetic).to_cdm(data)
        result.update(kind="cdm", objects=[obj.model_dump(mode="json") for obj in objects])
        return result
    # Unmodelled details remain available to the consuming application.
    result["xml"] = data.decode()
    if typ == "b-t-f":
        node = root.find("./detail/__chat")
        text = root.findtext("./detail/remarks")
        if node is None or not text:
            raise ValueError("missing GeoChat header or text")
        group = node.find("chatgrp")
        link = root.find("./detail/link")
        result.update(
            kind="chat",
            text=text,
            room=node.get("id"),
            room_name=node.get("chatroom"),
            callsign=node.get("senderCallsign"),
            message_id=node.get("messageId"),
            sender=group.get("uid0")
            if group is not None
            else (link.get("uid") if link is not None else None),
        )
    elif typ == "t-x-d-d":
        link = root.find("./detail/link")
        if link is None or not link.get("uid"):
            raise ValueError("missing deletion target")
        result.update(
            kind="delete",
            target=link.get("uid"),
            force=root.find("./detail/__forcedelete") is not None,
        )
    elif typ == "b-f-t-r":
        from .mission import check_offer

        node = root.find("./detail/fileshare")
        if node is None:
            raise ValueError("missing fileshare")
        check_offer(node.attrib)
        result.update(kind="offer", fileshare=dict(node.attrib))
    else:
        result["kind"] = {"b-t-f-d": "delivered", "b-t-f-r": "read", "b-f-t-a": "transfer_ack"}.get(
            typ, "xml"
        )
    return result


class Lifecycle:
    """Bounded process-local marker state. A newer observation can supersede a deletion."""

    def __init__(self, capacity=10000):
        self.capacity = capacity
        self.state = {}

    def expire(self, now):
        # A consumer can await between notifications. Re-read each entry so a
        # refresh received during that await is never removed by this sweep.
        for uid in list(self.state):
            current = self.state.get(uid)
            if current is None:
                continue
            _, until, deleted = current
            if now >= until:
                del self.state[uid]
                if not deleted:
                    yield {"kind": "expired", "uid": uid, "stale": times.render(until)}

    def accept(self, record, now):
        stale = times.parse(record["stale"])
        if stale <= now:
            return False
        if record["kind"] not in ("cdm", "delete"):
            return True
        deleted = record["kind"] == "delete"
        uid = record["target"] if deleted else record["uid"]
        observed = times.parse(record["time"])
        old = self.state.get(uid)
        if old:
            if observed < old[0] or (observed == old[0] and (old[2] or not deleted)):
                return False
            if deleted:
                stale = max(stale, old[1])
        elif len(self.state) >= self.capacity:
            raise wire.Rejected("marker capacity exceeded", "marker_capacity")
        self.state[uid] = observed, stale, deleted
        return True
