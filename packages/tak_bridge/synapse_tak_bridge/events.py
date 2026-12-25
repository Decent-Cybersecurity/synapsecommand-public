"""Application dispatch. Keep chat, file offers and lifecycle signals out of track history."""

import uuid
import xml.etree.ElementTree as ET
from datetime import timedelta

from synapse_cdm import times
from synapse_cdm.adapters.tak import DRAWINGS, TakAdapter
from synapse_cdm.models import Entity, Event, PlanObject

from . import wire

MODELS = {"entity": Entity, "event": Event, "plan_object": PlanObject}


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


def outgoing(record, *, lifetime=None):
    """One JSON record to one complete CoT XML event."""
    kind = record.get("kind", "cdm")
    if kind == "cdm":
        if not hasattr(TakAdapter, "to_wire"):
            raise RuntimeError("install the companion synapse-cdm checkout with tak 1.1.0")
        items = record.get("objects", [record])
        objects = [MODELS[item["object_kind"]].model_validate(item) for item in items]
        return TakAdapter().to_wire(
            objects,
            lifetime=record.get("lifetime", lifetime),
            native_route=record.get("native_route", False),
        )
    if kind == "xml":
        return wire.xml(wire.parse(record["xml"].encode()))
    if kind not in ("chat", "delete", "offer"):
        raise ValueError("unsupported outgoing message kind")
    fields = {k: v for k, v in record.items() if k != "kind"}
    if lifetime is not None:
        fields.setdefault("lifetime", lifetime)
    return {"chat": chat, "delete": deletion, "offer": offer}[kind](**fields)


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
    if typ.startswith("a-") or typ in DRAWINGS:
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
            raise ValueError("marker capacity exceeded")
        self.state[uid] = observed, stale, deleted
        return True
