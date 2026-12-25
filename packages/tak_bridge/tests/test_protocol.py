import asyncio
import hashlib
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from synapse_cdm import times
from synapse_cdm.adapters.tak import TakAdapter
from synapse_cdm.models import PlanObject

from synapse_tak_bridge import events, wire
from synapse_tak_bridge.messages import TakMessage

FIX = Path(__file__).resolve().parents[2] / "cdm/synapse_cdm/fixtures/tak"


def sample():
    return (FIX / "narva_patrol.xml").read_bytes()


def test_binary_roundtrip_and_typed_detail():
    payload = wire.encode(sample())
    msg = TakMessage.FromString(payload)
    assert msg.cotEvent.detail.contact.callsign == "NARVA-2"
    assert msg.cotEvent.detail.group.role == "Team Member"
    assert msg.cotEvent.detail.status.battery == 72
    assert msg.cotEvent.detail.precisionLocation.geopointsrc == "GPS"
    assert msg.cotEvent.detail.track.speed == 3.6
    assert "remarks" in msg.cotEvent.detail.xmlDetail
    xml, control = wire.decode(payload)
    assert control is None
    assert wire.encode(xml) == payload
    assert wire.frame(sample(), binary=True, mesh=True) == b"\xbf\x01\xbf" + payload


def test_detail_fallback_and_xml_precedence():
    root = wire.parse(sample())
    root.find("./detail/contact").set("extra", "new")
    msg = TakMessage.FromString(wire.encode(wire.xml(root)))
    assert not msg.cotEvent.detail.HasField("contact")
    msg.cotEvent.detail.contact.callsign = "ignored"
    decoded = wire.parse(wire.decode(msg.SerializeToString())[0])
    contacts = decoded.findall("./detail/contact")
    assert len(contacts) == 1 and contacts[0].get("extra") == "new"
    assert contacts[0].get("callsign") == "NARVA-2"


def test_unrepresentable_extensions_are_refused():
    root = wire.parse(sample())
    root.set("unmodelled", "value")
    with pytest.raises(ValueError):
        wire.encode(wire.xml(root))


def test_an_unknown_detail_extension_is_delivered_and_marked_incomplete():
    # Until 2026-12-25 decoding refused such a message. TAK's protocol.txt says a receiver should
    # expect extensions it never advertised and report the message as incompletely decoded.
    msg = TakMessage.FromString(wire.encode(sample()))
    for number in (42, 7, 42):
        msg.cotEvent.detail.extensionDetails.add(extensionId=number, data=b"new")
    data = wire.decode(msg.SerializeToString())[0]
    record = events.incoming(data)
    assert record["undecoded_extensions"] == [7, 42]
    assert record["objects"][0]["attributes"]["callsign"] == "NARVA-2"
    # The mark stays with the event when it is stored or forwarded.
    assert events.incoming(wire.decode(wire.encode(data))[0])["undecoded_extensions"] == [7, 42]
    assert "undecoded_extensions" not in events.incoming(sample())
    # A second bridge adds its own mark to the one already there.
    msg = TakMessage.FromString(wire.encode(data))
    msg.cotEvent.detail.extensionDetails.add(extensionId=9, data=b"new")
    again = events.incoming(wire.decode(msg.SerializeToString())[0])
    assert again["undecoded_extensions"] == [7, 9, 42]


def test_both_documented_unknown_values_decode_to_unknown():
    msg = TakMessage.FromString(wire.encode(sample()))
    for unknown in (999999, 9999999):
        msg.cotEvent.hae = msg.cotEvent.ce = msg.cotEvent.le = unknown
        entity = events.incoming(wire.decode(msg.SerializeToString())[0])["objects"][0]
        assert entity["position"]["alt_m"] is None
        assert entity["position"]["accuracy_m"] is None
        assert "vertical_error_m" not in entity["attributes"]
    # Equality, not a threshold: the neighbours are measurements.
    for known in (999998, 1000000):
        msg.cotEvent.hae = known
        entity = events.incoming(wire.decode(msg.SerializeToString())[0])["objects"][0]
        assert entity["position"]["alt_m"] == known
    # XML documents a single unknown value, so 999999 stays a number there.
    root = wire.parse(sample())
    root.find("point").set("hae", "999999")
    assert events.incoming(wire.xml(root))["objects"][0]["position"]["alt_m"] == 999999


def test_chat_group_carries_the_conversation_id():
    root = wire.parse(events.chat("Lake", "L1", "Room", "hello", 1, 2))
    assert root.find("./detail/__chat").get("id") == "Room"
    assert root.find("./detail/__chat/chatgrp").attrib == {
        "id": "Room",
        "uid0": "Lake",
        "uid1": "Room",
    }


@pytest.mark.parametrize("data", [b"", b"\xbf\0", b"bad", b"\xbf\xff\xff\xff", b"\xbf\x05abc"])
def test_corrupt_frames(data):
    async def receive():
        reader = asyncio.StreamReader()
        reader.feed_data(data)
        reader.feed_eof()
        await wire.read_frame(reader, True)

    with pytest.raises((ValueError, EOFError)):
        asyncio.run(receive())


@pytest.mark.parametrize(
    "data",
    [
        b"<!DOCTYPE event><event/>",
        b"<event>",
        b"<x/>",
        b"<event>" + b"<x>" * 65 + b"</x>" * 65 + b"</event>",
    ],
)
def test_rejects_invalid_xml(data):
    with pytest.raises(ValueError):
        wire.parse(data)


@pytest.mark.parametrize("key,value", [("lon", "181"), ("lat", "NaN"), ("le", "1e-6")])
def test_invalid_points(key, value):
    root = wire.parse(sample())
    root.find("point").set(key, value)
    with pytest.raises(ValueError):
        wire.xml(root)


def test_special_events_are_not_tracks():
    msg = events.chat("Lake", "L1", "Room", "hello & <hi>", 1, 2)
    record = events.incoming(wire.decode(wire.encode(msg))[0])
    assert record["kind"] == "chat" and record["sender"] == "Lake"
    assert record["text"] == "hello & <hi>"
    delete = events.incoming(events.deletion("Lake", 1, 2))
    assert delete["kind"] == "delete" and delete["target"] == "Lake"
    assert not delete["force"]


def test_contact_object_replay_and_source():
    record = events.incoming(sample(), synthetic=False)
    assert not record["objects"][0]["source"]["synthetic"]
    assert events.incoming(events.outgoing(record))["uid"] == record["uid"]


def test_expiry_tombstones_and_new_observations():
    state = events.Lifecycle()
    now = times.utc_now()
    obj = events.incoming(wire.xml(events.envelope("a-f-G", "x", 1, 2, now=now)))
    assert state.accept(obj, now)
    assert not state.accept(obj, now)
    assert state.accept(events.incoming(events.deletion("x", 1, 2, now=now)), now)
    assert not state.accept(obj, now)
    obj["time"] = times.render(now + timedelta(seconds=1))
    assert state.accept(obj, now)
    assert [r["uid"] for r in state.expire(now + timedelta(minutes=6))] == ["x"]
    assert not state.accept(obj, now + timedelta(minutes=6))


def _live_messages():
    a = TakAdapter(clock=times.frozen_clock())
    messages = [
        a.to_wire(a.to_cdm(p.read_bytes()), lifetime=600)
        for p in FIX.glob("*.xml")
        if p.name != "degraded_no_position.xml"
    ]
    messages.extend(
        a.to_wire([PlanObject.model_validate_json(p.read_bytes())], lifetime=600, native_route=True)
        for p in (FIX / "egress").glob("*.json")
        if p.name != "PROVENANCE.json"
    )
    messages += [
        events.chat("uid", "Lake", "Room", "Hello", 1, 2),
        events.deletion("uid", 1, 2),
        events.offer("uid", "Lake", "m.zip", "https://example.org/Marti/a", 10, "a" * 64, 1, 2),
    ]
    route = PlanObject.model_validate_json(
        (FIX / "egress/patrol_route_linestring.json").read_bytes()
    )
    messages.append(a.to_wire([route], lifetime=600))
    rectangle = wire.parse(
        a.to_wire(
            [PlanObject.model_validate_json((FIX / "egress/coa_sketch_polygon.json").read_bytes())]
        )
    )
    rectangle.set("type", "u-d-r")
    detail = rectangle.find("detail")
    detail.remove(detail.findall("link")[-1])
    detail.remove(detail.find("synapse_plan"))
    messages.append(wire.xml(rectangle))
    messages.append(wire.xml(events.envelope("a-f-G", "public", 0, 0, access="Unclassified")))
    assert len(messages) >= 14
    return messages


def test_published_schema():
    if not (path := os.getenv("TAK_EVENT_XSD")):
        pytest.skip("set TAK_EVENT_XSD to the pinned external schema")
    from lxml import etree

    data = Path(path).read_bytes()
    assert (
        hashlib.sha256(data).hexdigest()
        == "4ab1ce0f7e5d3f5396f0b3e19b993e68847dabf5f4e3f37af0b7cb0235d31983"
    )
    schema = etree.XMLSchema(etree.fromstring(data))
    for message in _live_messages():
        schema.assertValid(etree.fromstring(message))
        schema.assertValid(etree.fromstring(wire.decode(wire.encode(message))[0]))


def test_independent_commoncommo_bindings(tmp_path):
    if not (path := os.getenv("TAK_PROTO_DIR")):
        pytest.skip("set TAK_PROTO_DIR to the commoncommo v1 definitions")
    directory = Path(path).resolve()
    subprocess.run(
        [
            "protoc",
            f"-I{directory}",
            f"--python_out={tmp_path}",
            *map(str, directory.glob("*.proto")),
        ],
        check=True,
    )
    sys.path.insert(0, str(tmp_path))
    try:
        from takmessage_pb2 import TakMessage as Reference

        msg = Reference.FromString(wire.encode(sample()))
        assert msg.cotEvent.detail.contact.callsign == "NARVA-2"
        assert msg.cotEvent.detail.track.course == 187.5
        assert msg.cotEvent.lat == 59.3762
        msg.cotEvent.detail.takv.device = "test"
        msg.cotEvent.releasableTo = "example"
        msg.takControl.contactUid = "one"
        xml, control = wire.decode(msg.SerializeToString())
        assert control == ("one", 1, 1)
        assert wire.parse(xml).find("./detail/takv").get("device") == "test"
        assert wire.parse(xml).get("releasableTo") == "example"
    finally:
        sys.path.pop(0)


def test_stale_sweep_does_not_remove_a_refresh_received_mid_sweep():
    state = events.Lifecycle()
    now = times.utc_now()
    for uid in ("one", "two"):
        assert state.accept(
            events.incoming(wire.xml(events.envelope("a-u-G", uid, 0, 0, now=now))), now
        )
    later = now + timedelta(minutes=6)
    sweep = state.expire(later)
    assert next(sweep)["uid"] == "one"
    assert state.accept(
        events.incoming(wire.xml(events.envelope("a-u-G", "two", 0, 0, now=later))), later
    )
    assert not list(sweep)
    assert "two" in state.state


def test_binary_rejects_an_interval_that_would_be_empty_after_rounding():
    root = wire.parse(sample())
    root.set("stale", "2026-04-29T06:11:20.0009Z")
    with pytest.raises(ValueError, match="sub-millisecond"):
        wire.encode(wire.xml(root))


def test_live_timestamp_requires_utc_or_offset():
    root = wire.parse(sample())
    root.set("time", "2026-04-29T06:11:20")
    with pytest.raises(ValueError, match="time zone"):
        wire.xml(root)


def _assert_semantics(expected, actual):
    # Native and Python serializers can differ in decimal precision and XML ordering.
    original, received = wire.parse(expected), wire.parse(actual)
    # CoT v1 omits Undefined. CommonCommo 4.6 leaves the XML attribute absent.
    # Any explicit marking, including Unclassified, must be identical.
    assert received.get("access", "Undefined") == original.get("access", "Undefined")
    for key in ("uid", "type", "how"):
        assert received.get(key) == original.get(key)
    for key in ("time", "start", "stale"):
        assert times.parse(received.get(key)) == times.parse(original.get(key))
    for key in ("lat", "lon", "hae", "ce", "le"):
        assert float(received.find("point").get(key)) == pytest.approx(
            float(original.find("point").get(key)), abs=1e-8
        )
    assert [n.attrib for n in received.findall("./detail/link")] == [
        n.attrib for n in original.findall("./detail/link")
    ]
    before, after = events.incoming(expected), events.incoming(actual)
    for key in ("xml", "time", "stale"):
        before.pop(key, None)
        after.pop(key, None)
    if before["kind"] == "cdm":
        first, second = before.pop("objects")[0], after.pop("objects")[0]
        for key in (
            "object_kind",
            "source_ids",
            "entity_type",
            "affiliation",
            "position",
            "kinematics",
            "object_id",
            "object_type",
            "geometry",
            "label",
            "style",
        ):
            assert first.get(key) == second.get(key), key
        for key in ("callsign", "group_name", "remarks"):
            assert first.get("attributes", {}).get(key) == second.get("attributes", {}).get(key)
    assert after == before


def test_native_commoncommo_codec():
    if not (probe := os.getenv("TAK_COMMONCOMMO_PROBE")):
        pytest.skip("set TAK_COMMONCOMMO_PROBE to the compiled CommonCommo test probe")

    def native(mode, data):
        return subprocess.run(
            [probe, mode], input=data, capture_output=True, check=True, timeout=10
        ).stdout

    for cot in _live_messages():
        outbound = wire.frame(cot, binary=True, mesh=True)
        _assert_semantics(cot, native("xml", outbound))
        inbound = native("mesh", cot)
        assert inbound.startswith(wire.MESH)
        _assert_semantics(cot, wire.decode(inbound[len(wire.MESH) :])[0])


CHAT = {
    "kind": "chat",
    "sender": "s",
    "callsign": "Lake",
    "room": "R",
    "text": "t",
    "lat": 1,
    "lon": 2,
}


def recipients(data):
    return [d.attrib for d in wire.parse(data).iterfind("./detail/marti/dest")]


def test_every_record_kind_can_name_its_recipients():
    route = json.loads((FIX / "egress/patrol_route_linestring.json").read_bytes())
    raw = events.address(wire.xml(events.envelope("b-a-o-tbl", "alert", 1, 2)), ["Old"])
    offer = {
        "kind": "offer",
        "sender": "s",
        "callsign": "Lake",
        "filename": "a.zip",
        "url": "https://tak.example.org:8443/Marti/sync/content?hash=" + "a" * 64,
        "size": 3,
        "digest": "a" * 64,
        "lat": 1,
        "lon": 2,
    }
    for record in (
        CHAT,
        {"kind": "delete", "target": "x", "lat": 1, "lon": 2},
        offer,
        {"objects": [route]},
        route,
        {"kind": "xml", "xml": raw.decode()},
    ):
        before = json.dumps(record)
        data = events.outgoing({**record, "to": ["Hill", "Søren & Co"]}, lifetime=60)
        named = [{"callsign": "Hill"}, {"callsign": "Søren & Co"}]
        assert recipients(data) == named
        assert recipients(wire.decode(wire.encode(data))[0]) == named
        assert json.dumps(record) == before
    assert recipients(events.outgoing(CHAT)) == []
    assert recipients(events.outgoing({"kind": "xml", "xml": raw.decode()})) == [
        {"callsign": "Old"}
    ]


@pytest.mark.parametrize("to", [[], None, "Hill", [""], [" "], ["Hill", 7], ["Hill", "Hill"], {}])
def test_unusable_recipients_never_mean_everyone(to):
    with pytest.raises(wire.Rejected) as caught:
        events.outgoing({**CHAT, "to": to})
    assert caught.value.reason == "invalid_recipients"


@pytest.mark.parametrize(
    "record,reason,field",
    [
        ([1], "not_an_object", None),
        ({**CHAT, "kind": "shout"}, "unsupported_kind", None),
        ({k: v for k, v in CHAT.items() if k != "text"}, "missing_field", "text"),
        ({**CHAT, "txet": "private words"}, "unknown_field", None),
        ({**CHAT, "uid": "private words"}, "unknown_field", None),
        ({"kind": "xml"}, "missing_field", "xml"),
        ({"objects": [{}]}, "missing_field", "object_kind"),
        ({"objects": [{"object_kind": "private words"}]}, "unsupported_object", None),
        ({"objects": [{"object_kind": "entity", "a": "private words"}]}, "invalid_object", None),
    ],
)
def test_a_refused_record_says_what_is_wrong_without_repeating_it(record, reason, field):
    with pytest.raises(wire.Rejected) as caught:
        events.outgoing(record)
    assert (caught.value.reason, caught.value.field) == (reason, field)
    assert "private words" not in str(caught.value)
