# ATAK integration: engineering specification

| | |
| --- | --- |
| Date | 25 December 2026 |
| Describes | `synapse-cdm` 3.11.0 (`2be1c92`), `tak` adapter 1.1.0, and `synapse-tak-bridge` 0.1.0 with the fixes of section 13.1 |
| Reference | TAK Product Center `atak-civ` at `9f6893d` |
| Status | Draft for the maintainer's review |

This document specifies how SynapseCommand exchanges data with ATAK devices and TAK Servers: what
is built, what is still missing, and how each point is checked.

## 1. How to read it

**MUST** is mandatory, **SHOULD** is expected unless a reason is recorded, **MAY** is optional.
Every requirement has one status:

| Status | Meaning |
| --- | --- |
| BUILT | In the tree, and covered by the named test |
| CODE | In the tree, confirmed by reading the code or by a probe; no dedicated test is named |
| OPEN (G-n) | Not met today. Section 13 describes gap G-n and its fix |

Test names are shortened: `TA` is `tests/test_cdm_tak_adapter.py`. `P`, `T`, `R`, `M` and `E` are
`test_protocol.py`, `test_transport.py`, `test_recovery.py`, `test_mission.py` and
`test_enrollment.py` in `packages/tak_bridge/tests/`.

## 2. Purpose and scope

The integration gives a SynapseCommand node a shared map with ATAK users. Positions, drawings,
routes, chat messages, deletions and file packages travel in both directions.

In scope:

1. Translation between Cursor-on-Target (CoT) events and the canonical data model (CDM).
2. CoT as XML and as TAK Protocol version 1.
3. TLS and TCP connections to a TAK Server, and UDP on an IPv4 mesh.
4. GeoChat, deletion requests, file offers, receipts and mission packages.
5. Client certificate enrollment and renewal, and recovery of unsent messages after a restart.

Out of scope:

- An ATAK plugin or any Android code. The bridge is a separate Python process.
- Tasking, cueing and engagement messages. The integration defines no such message, assigns nothing
  to a person and controls no effector.
- Any change to the CDM schema.
- IPv6, federation between servers, single sign-on, PKCS#12 enrollment, video, encrypted packages,
  and registered binary detail extensions.
- Any claim of accreditation or of certification against a particular ATAK or server release.

## 3. Sources

| Ref | Source | Used for |
| --- | --- | --- |
| S1 | CoT Base-Event Schema, version 2.0, with the May 2023 `access` amendment, in `takcot/mitre/` of the reference | Event and point rules |
| S2 | `CoTtypes.xml`, the CoT type catalogue, `dB-SPL/cot-types` at `696bb18`, read 24 December 2026 | Meaning of `how` values |
| S3 | `protocol.txt` in `commoncommo/core/impl/protobuf/` of the reference | Framing and negotiation |
| S4 | The `.proto` files in the same directory | Field names and numbers |
| S5 | `contact-rxtx-rules.txt` and `atakcotcaptures.txt` in `commoncommo/core/` of the reference | Addressing and a chat capture |

No file from these sources is in this repository. The licence reading for CoT is in
`packages/cdm/synapse_cdm/fixtures/tak/spec/tak_terms.json`.

## 4. Architecture

```
 CDM side                    synapse-tak-bridge                       TAK side
-----------   JSON Lines   ----------------------   XML or v1   ---------------------
 producer  ->  stdin   ->  outgoing -> queue     -> TLS / TCP -> TAK Server -> devices
                           (tak adapter)         -> UDP       -> mesh devices
 consumer  <-  stdout  <-  incoming <- lifecycle <- any transport
```

| Component | Location | Responsibility | Network code |
| --- | --- | --- | --- |
| `tak` adapter | `packages/cdm/synapse_cdm/adapters/tak.py` | One CoT event to CDM objects and back | None |
| Codec | `synapse_tak_bridge/wire.py`, `messages.py` | XML validation, version 1 payload, framing | None |
| Events | `synapse_tak_bridge/events.py` | Record kinds, marker lifecycle | None |
| Transport | `synapse_tak_bridge/transport.py` | Connections, negotiation, heartbeat | TLS, TCP, UDP |
| Outbox | `synapse_tak_bridge/outbox.py` | Unsent messages on disk | None |
| Packages | `synapse_tak_bridge/mission.py` | Package files, upload, download | HTTPS |
| Enrollment | `synapse_tak_bridge/enrollment.py` | Client certificate | HTTPS |

| ID | Requirement | Status |
| --- | --- | --- |
| ARC-1 | The adapter MUST stay a pure translator with no network code. Transport belongs to the bridge, a separate distribution. | CODE |
| ARC-2 | The bridge MUST depend on `synapse-cdm` and `protobuf` only. Enrollment MAY add `cryptography` as an optional extra and use the OpenSSL command. | CODE |
| ARC-3 | One process serves one endpoint: one server connection or one UDP destination. | CODE |
| ARC-4 | The bridge MUST support Python 3.11 to 3.14 on Linux. | BUILT: `.github/workflows/tak-bridge.yml` |

## 5. Adapter: CoT to CDM

### 5.1 Routing by event type

| CoT `type` | Result |
| --- | --- |
| `a-…` (contact) | An `Entity` and a `TRACK_UPDATE` event |
| `u-d-f` (free-form drawing), `u-d-r` (rectangle), `b-m-r` (route) | A `PlanObject` and a `PLAN_INJECT` event |
| `b-m-p-s-m`, `b-m-p-w`, `b-m-p-c`, `b-m-p-i` (point markers) | A point `PlanObject` and a `PLAN_INJECT` event |
| Anything else | A generic `Entity` of unknown affiliation and type, and a `TRACK_UPDATE` event |

The bridge does not send the last group to the adapter. It uses the record kinds of section 7.

| ID | Requirement | Status |
| --- | --- | --- |
| ING-1 | Affiliation and entity type MUST be read only from types whose first field is `a`. | BUILT: `TA::test_a_type_outside_contacts_drawings_and_routes_keeps_the_generic_path` |
| ING-2 | An event without `uid`, `type` or `time` MUST be refused, not completed with defaults. | BUILT: `TA::test_a_missing_required_attribute_is_refused_not_defaulted` |
| ING-3 | Every field the adapter does not map MUST be kept with its structure under `source_extras`. | BUILT: `TA::test_fields_the_coverage_table_does_not_map_are_parked_with_their_structure` |
| ING-4 | A malformed drawing, route or point marker MUST be refused. A generic `Entity` in its place would hide the fault. | CODE |

### 5.2 Contact mapping

| CoT | CDM | Rule |
| --- | --- | --- |
| `@uid` | `Entity.source_ids`, and the derived `entity_id` | System `TAK`. Two reports of one uid share an entity |
| `@uid` with `@time` | `Event.event_id` | A repeated report gets the same id; a new report gets a new one |
| `@type` | `Entity.affiliation`, `Entity.entity_type` | Tables below. The original is kept in `attributes.cot_type` |
| `@time` | `Event.observed_at` | Written with three decimals |
| `@start` | `Entity.valid_from` | Falls back to `@time` and records that it did |
| `@stale` | `Entity.valid_to` | Same instant |
| `@how` | `Position.position_source` | Section 5.3. The original is kept in `attributes.cot_how` |
| `point/@lat`, `@lon` | `Position.lat`, `Position.lon` | Both absent means no position. 0/0 is a real position |
| `point/@hae` | `Position.alt_m` | Metres above the WGS84 ellipsoid |
| `point/@ce` | `Position.accuracy_m` | Metres |
| `point/@le` | `attributes.vertical_error_m` | Metres |
| `track/@speed`, `@course` | `Kinematics.speed_mps`, `course_deg` | Course 360 becomes 0 |
| `contact/@callsign` | `attributes.callsign` | |
| `__group/@name` | `attributes.group_name` | A team colour, not an affiliation |
| `remarks` | `attributes.remarks` | |

Affiliation comes from the second field of the type. `f` is FRIENDLY, `h` HOSTILE, `n` NEUTRAL, `j`
and `k` (exercise roles) HOSTILE. Every other letter is UNKNOWN, including `s` (suspect) and `a`
(assumed friend), because neither is an identification.

Entity type comes from the third field. `G` and `F` give UNIT, `A`, `S`, `U` and `P` give PLATFORM,
and `G` followed by `I` gives FACILITY. Everything else is UNKNOWN.

| ID | Requirement | Status |
| --- | --- | --- |
| ING-5 | The value 9999999 in `hae`, `ce`, `le`, `speed` and `course` MUST become "unknown", never a measurement. | BUILT: `TA::test_the_sentinel_becomes_null_and_never_a_measurement` |
| ING-6 | Suspect MUST NOT be translated as hostile. | BUILT: `TA::test_suspect_is_not_translated_as_hostile` |
| ING-7 | A contact read and written again MUST lose no source value. | BUILT: `TA::test_ingest_round_trip_loses_no_source_value` |
| ING-8 | The value 999999 in `hae`, `ce` or `le` of a version 1 payload MUST also become "unknown". The comments in S4 give that value; S5's header file uses 9999999. XML keeps the single value 9999999. | BUILT: `P::test_both_documented_unknown_values_decode_to_unknown` |

### 5.3 The `how` table

Required mapping, as the maintainer ruled on 24 December 2026:

| CoT `how` | `PositionSource` | Today |
| --- | --- | --- |
| `m-g`, `m-g-d`, `m-g-n` | GNSS | Same |
| `m-n` (inertial) | INERTIAL | ESTIMATED |
| `m-i` (mensurated) | SENSOR | INERTIAL |
| `m-a` (tracker), `m-r` and its subtypes (radio) | SENSOR | ESTIMATED |
| Any other `m-` | ESTIMATED | Same |
| Any `h-` | MANUAL | Same |
| Empty or unrecognised | ESTIMATED | Same |

| ID | Requirement | Status |
| --- | --- | --- |
| ING-9 | The mapping MUST follow the table above. The most serious error today is `m-i`, which S2 defines as mensurated and the adapter reports as an inertial fix. | OPEN (G-4) |

### 5.4 Drawings, routes and point markers

| ID | Requirement | Status |
| --- | --- | --- |
| DRW-1 | Vertices MUST keep their order and convert from CoT's latitude, longitude to GeoJSON's longitude, latitude. | BUILT: `TA::test_drawing_ingest_keeps_geometry_and_never_produces_a_unit` |
| DRW-2 | A rectangle MUST have four distinct corners. It becomes a closed polygon. | BUILT: `TA::test_native_rectangle_keeps_four_corners_and_separate_relationship` |
| DRW-3 | A route MUST have at least two points, and MUST keep waypoint ids, control points and route style. | BUILT: `TA::test_native_route_has_ordered_waypoints_and_preserves_control_points_and_route_style` |
| DRW-4 | A point marker MUST take its position from the event point, not from a link. | BUILT: `TA::test_native_marker_uses_event_position_even_when_there_is_a_related_link` |
| DRW-5 | Details without a CDM field MUST be kept in the companion event, so that a forwarded plan is complete. | BUILT: `TA::test_route_keeps_waypoints_extensions_and_repeated_siblings` |

## 6. Adapter: CDM to CoT

There are two outputs. `from_cdm()` reproduces a stored record, even an incomplete one. `to_wire()`
produces a message fit to transmit, and the bridge uses only `to_wire()`.

| ID | Requirement | Status |
| --- | --- | --- |
| EGR-1 | One call MUST produce one CoT event from one `Entity` or one `PlanObject`. | BUILT: `TA::test_from_cdm_emits_one_document_and_refuses_to_invent_a_container` |
| EGR-2 | `to_wire()` MUST refuse an object without a position. | BUILT: `TA::test_live_egress_requires_coordinates_and_explicit_expiry_policy` |
| EGR-3 | `to_wire()` MUST write an expiry. It uses the object's own, else the caller's lifetime in seconds, else it refuses. | BUILT: same test |
| EGR-4 | A held `cot_type` MUST be used unchanged. | BUILT: `TA::test_the_held_cot_type_wins_over_a_derived_one` |
| EGR-5 | Without a held `cot_type`, the type MUST NOT state a domain nobody reported. UNIT gives `G`, FACILITY gives `G-I`, everything else gives `Z`. Today every PLATFORM is written as air (`A`), including a vessel, and a FACILITY as `Z`. | OPEN (G-6) |
| EGR-6 | Without a held `cot_how`, `how` MUST follow `position_source`: GNSS gives `m-g`, INERTIAL `m-n`, MANUAL `h-e`, everything else `m`. Today it is always `m-g`, which claims a GPS fix. | OPEN (G-5) |
| EGR-7 | A new line or polygon is a `u-d-f` drawing; a new point is a `b-m-p-s-m` marker; a line sent with `native_route` is a `b-m-r` route. | BUILT: `TA::test_live_annotation_uses_a_spot_map_marker` and the route test of DRW-3 |
| EGR-8 | A vertex without altitude MUST be written `lat,lon` in a live message. | CODE |
| EGR-9 | A polygon with holes MUST be refused in a live message, because CoT drawings cannot show them. | CODE |
| EGR-10 | A missing `access` MUST be written as `Undefined`. The software never chooses a marking. | CODE |

## 7. Bridge records

Input and output are JSON Lines: one UTF-8 object per line. An input line above 1 MiB closes the input,
and receiving continues. Output goes to stdout and
diagnostics to stderr.

### 7.1 Records the bridge accepts

| `kind` | Fields | Event sent |
| --- | --- | --- |
| `cdm` (default) | `objects`: a list of `entity`, `event` and `plan_object`; optional `lifetime`, `native_route`. A bare CDM object is also accepted | From `to_wire()` |
| `chat` | `sender`, `callsign`, `room`, `text`, `lat`, `lon`; optional `message_id`, `room_name`, `lifetime` | `b-t-f` |
| `delete` | `target`, `lat`, `lon`; optional `force`, `lifetime` | `t-x-d-d` |
| `offer` | `sender`, `callsign`, `filename`, `url`, `size`, `digest`, `lat`, `lon`; optional `lifetime` | `b-f-t-r` |
| `xml` | `xml`: a complete CoT event | The event as given, after validation |

```jsonl
{"kind":"chat","sender":"demo-1","callsign":"Lake","room":"All Chat Rooms","text":"Test message","lat":45,"lon":4}
{"kind":"delete","target":"demo-marker","lat":45,"lon":4}
```

Chat, delete and offer events live 300 seconds unless `lifetime` says otherwise.

### 7.2 Records the bridge emits

Every record from a CoT event carries `uid`, `time`, `stale`, `cot_type` and `access`. A record with
`undecoded_extensions`, a list of extension numbers, is incomplete: the sender put part of the event in a
binary form the bridge cannot read. The event itself carries the same mark as a `synapse_undecoded`
detail element, so the mark survives storage and forwarding.

| `kind` | Meaning | Extra fields |
| --- | --- | --- |
| `cdm` | A contact, drawing, route or marker | `objects` |
| `chat` | A GeoChat message | `text`, `room`, `room_name`, `callsign`, `sender`, `message_id`, `xml` |
| `delete` | A request to delete a marker | `target`, `force`, `xml` |
| `offer` | A file is available | `fileshare`, `xml` |
| `delivered`, `read` | Chat receipts (`b-t-f-d`, `b-t-f-r`) | `xml` |
| `transfer_ack` | A file transfer acknowledgement (`b-f-t-a`) | `xml` |
| `xml` | Any other valid event | `xml` |
| `expired` | A marker passed its expiry; only `uid` and `stale` are present | None |

| ID | Requirement | Status |
| --- | --- | --- |
| REC-1 | Chat, deletions, offers and receipts MUST NOT appear as tracks. | BUILT: `P::test_special_events_are_not_tracks` |
| REC-2 | An event of a type the bridge does not model MUST be passed on with its XML, never interpreted or dropped. | CODE |
| REC-3 | An invalid input line MUST be reported and skipped, and the process continues. The report SHOULD say what was wrong; today it says only `invalid input record`. | OPEN (G-9) |
| REC-4 | CDM objects from the network MUST be marked synthetic unless the operator passes `--live-source`. | BUILT: `P::test_contact_object_replay_and_source` |
| REC-5 | A chat header's `chatgrp` MUST carry `id`, as ATAK's own capture in S5 does. | BUILT: `P::test_chat_group_carries_the_conversation_id` |
| REC-6 | A record MUST be able to name its recipients, so that a server delivers it to them and not to everyone. S5 defines this as `marti/dest` elements with a `callsign`. Today a caller has to write that XML by hand and use `kind: xml`. | OPEN (G-8) |

The `xml` input kind does not filter event types. Whoever can write to the bridge's stdin can send any
valid CoT event, so access to stdin has to be restricted.

## 8. Wire formats

### 8.1 Event validation

These rules apply to every event sent or received.

| ID | Requirement | Status |
| --- | --- | --- |
| WIR-1 | `uid`, `type`, `time`, `start`, `stale` and `how` MUST be present and `version` MUST be `2.0`. | CODE |
| WIR-2 | Timestamps MUST carry a time zone, and `start` MUST be before `stale`. | BUILT: `P::test_live_timestamp_requires_utc_or_offset` |
| WIR-3 | There MUST be exactly one `point`. Its five values are plain decimals, without an exponent, and latitude and longitude are in range. | BUILT: `P::test_invalid_points` |
| WIR-4 | There MUST be at most one `detail`, and no other child of `event`. | CODE |
| WIR-5 | A document with a DTD MUST be refused before it is parsed. | BUILT: `P::test_rejects_invalid_xml`, `TA::test_a_doctype_is_refused_before_the_parser_sees_it` |

### 8.2 Framing

| Use | Format |
| --- | --- |
| XML on a stream | XML header, newline, event. Nothing follows `</event>` |
| XML on the mesh | One event per datagram |
| Version 1 on a stream | Byte `0xbf`, payload length as a varint, payload |
| Version 1 on the mesh | Bytes `0xbf 0x01 0xbf`, payload |

| ID | Requirement | Status |
| --- | --- | --- |
| FRM-1 | A declared length above the limit MUST be refused before the payload is read. | CODE |
| FRM-2 | Truncated or corrupt frames MUST be refused. | BUILT: `P::test_corrupt_frames` |
| FRM-3 | Whitespace between two XML events on a stream MUST be ignored. | BUILT: `T::test_xml_stream_outlives_a_bad_event` |
| FRM-4 | A broken version 1 frame MUST end the connection, because there is no boundary at which to resume. | BUILT: `T::test_a_broken_v1_frame_still_ends_the_connection_and_the_next_one_stays_in_xml` |

### 8.3 TAK Protocol version 1 payload

The payload is one `TakMessage`, encoded with Protocol Buffers version 3. Fields are listed in number
order, starting at 1.

| Message | Fields |
| --- | --- |
| `TakMessage` | 1 `takControl`, 2 `cotEvent` |
| `TakControl` | 1 `minProtoVersion`, 2 `maxProtoVersion`, 3 `contactUid`, 4 `extensionIds` |
| `CotEvent` | 1 `type`, 2 `access`, 3 `qos`, 4 `opex`, 5 `uid`, 6 `sendTime`, 7 `startTime`, 8 `staleTime`, 9 `how`, 10 `lat`, 11 `lon`, 12 `hae`, 13 `ce`, 14 `le`, 15 `detail`, 16 `caveat`, 17 `releasableTo` |
| `Detail` | 1 `xmlDetail`, 2 `contact`, 3 `group`, 4 `precisionLocation`, 5 `status`, 6 `takv`, 7 `track`, 8 `extensionDetails` |
| `Contact` | 1 `endpoint`, 2 `callsign`, 3 `altendpoints` |
| `Group` | 1 `name`, 2 `role` |
| `PrecisionLocation` | 1 `geopointsrc`, 2 `altsrc` |
| `Status` | 1 `battery` |
| `Takv` | 1 `device`, 2 `platform`, 3 `os`, 4 `version` |
| `Track` | 1 `speed`, 2 `course` |

Times are milliseconds since 1970-01-01 UTC. The message classes are built at run time from the table
in `messages.py`; no `.proto` file is shipped.

| ID | Requirement | Status |
| --- | --- | --- |
| PB-1 | A detail element MUST move to its typed field only if that field can hold all of it. Otherwise it stays in `xmlDetail`. | BUILT: `P::test_binary_roundtrip_and_typed_detail` |
| PB-2 | When an element is in both places, `xmlDetail` MUST win. | BUILT: `P::test_detail_fallback_and_xml_precedence` |
| PB-3 | Attributes on `event` or `point` that version 1 cannot carry MUST be refused, not dropped. | BUILT: `P::test_unrepresentable_extensions_are_refused` |
| PB-4 | Messages MUST agree in both directions with bindings generated from S4 and with the reference codec. | BUILT: `P::test_independent_commoncommo_bindings`, `P::test_native_commoncommo_codec` (both need external files) |
| PB-5 | A message with an unknown binary detail extension MUST be delivered, marked as incompletely decoded, and the connection MUST stay up. S3 tells receivers to expect such messages. | BUILT: `P::test_an_unknown_detail_extension_is_delivered_and_marked_incomplete`, `T::test_v1_stream_outlives_a_bad_message` |

## 9. Transports

### 9.1 Stream to a TAK Server

The connection starts in XML. In `auto` mode the bridge moves to version 1 after this exchange:

| Step | Event | Content of `detail/TakControl` |
| --- | --- | --- |
| Server offers | `t-x-takp-v` | `TakProtocolSupport version="1"` |
| Bridge requests, then sends nothing | `t-x-takp-q`, with the uid of the offer | `TakRequest version="1"` |
| Server answers | `t-x-takp-r`, with the same uid | `TakResponse status="true"` or `"false"` |

| `--protocol` | Behaviour |
| --- | --- |
| `auto` (default) | Version 1 if the server offers and accepts it, else XML |
| `v1` | Sends no application data until version 1 is agreed. A refusal ends the attempt |
| `xml` | Always XML |

| ID | Requirement | Status |
| --- | --- | --- |
| STR-1 | The bridge MUST send nothing between its request and the answer, and MUST keep processing incoming events. | BUILT: `T::test_mutual_tls_negotiation_and_reconnect` |
| STR-2 | After a refusal in `auto` mode, the bridge MUST continue in XML. | BUILT: `T::test_tcp_refusal_resumes_xml` |
| STR-3 | The bridge MUST wait at least 60 seconds for the answer, as S3 requires. In `v1` mode the wait for the offer has the same limit. | BUILT: `T::test_negotiation_waits_the_minute_the_protocol_requires` |
| STR-4 | If a connection ends after a request and before the first version 1 message or a refusal, the next connection in `auto` mode MUST stay in XML. The one after it tries again. `v1` mode never falls back. | BUILT: `T::test_an_unanswered_upgrade_makes_only_the_next_auto_connection_xml`, `T::test_a_failed_connection_attempt_does_not_use_up_the_xml_connection` |
| STR-5 | One event that cannot be used MUST be discarded and counted, and the connection MUST stay up. The count is in the log line and in `Bridge.discarded`. | BUILT: `T::test_xml_stream_outlives_a_bad_event`, `T::test_v1_stream_outlives_a_bad_message` |
| STR-6 | After 15 idle seconds the bridge MUST send a ping (`t-x-c-t`), and MUST reconnect if nothing arrives in the next 15. It answers a peer's ping with `t-x-c-t-r`. `--heartbeat 0` stops its own pings. | BUILT for the ping: `T::test_auth_precedes_traffic_and_heartbeats_stay_out_of_records`; the reconnect and the answer are CODE |
| STR-7 | Reconnection MUST back off from 1 to 30 seconds. It SHOULD add random variation, so that many bridges do not return together. | The back-off is CODE; the variation is OPEN (G-12) |

### 9.2 Mesh

| ID | Requirement | Status |
| --- | --- | --- |
| MSH-1 | One event MUST travel in one datagram of at most 65,507 bytes. | CODE |
| MSH-2 | The bridge MUST announce its supported version at least every 60 seconds, and at once when the version in use changes. It announces every 55 seconds. | CODE |
| MSH-3 | In `auto` mode it MUST send version 1 only while every known contact supports it, else XML. A contact's announcement counts for 120 seconds; after that its last message decides. | BUILT: `T::test_mesh_tracks_legacy_and_control_expiration` |
| MSH-4 | Multicast MUST use the interface the operator names, with a time-to-live of 1. | CODE |
| MSH-5 | A malformed datagram MUST be discarded without stopping the bridge. | CODE |
| MSH-6 | The documentation MUST say that a receive-only bridge still transmits announcements on the mesh in `auto` and `v1` modes. Only `--protocol xml` without `--send-stdin` sends no datagram. | OPEN (G-11) |

UDP has no encryption, no sender authentication and no delivery confirmation.

A process serves one destination, so a mesh that uses a separate chat group needs a second process.
Direct TCP messages between devices are not supported, and the bridge does not announce itself as a
contact. A producer that wants the node on the map sends an `Entity` for it.

## 10. Lifecycle and delivery

| ID | Requirement | Status |
| --- | --- | --- |
| LIF-1 | For one uid, a marker with the same or an older time than the last one MUST be suppressed. | BUILT: `P::test_expiry_tombstones_and_new_observations` |
| LIF-2 | A marker past its expiry MUST be reported once as `expired`. | BUILT: same test |
| LIF-3 | A deletion MUST block older reports of its target. A newer observation MUST bring the marker back. | BUILT: same test |
| LIF-4 | The bridge MUST NOT delete anything in the consumer's own storage. | CODE |
| LIF-5 | An event already past its expiry MUST be neither emitted nor sent. | CODE |
| DEL-1 | Records MUST NOT be sent unless `--send-stdin` is given. | BUILT for the outbox: `R::test_outbox_requires_explicit_sending`; the rest is CODE |
| DEL-2 | A full queue MUST slow the producer down, not discard messages. | BUILT: `R::test_backpressure_and_expiration` |
| DEL-3 | With `--outbox`, an accepted message MUST survive a process exit and be sent after the restart. | BUILT: `R::test_process_exit_and_reconnect` |
| DEL-4 | A message MUST leave the queue only after a complete write. A failed write MUST be retried. | BUILT: `R::test_failed_drain_replays_the_unacknowledged_head` |
| DEL-5 | An outbox MUST belong to one process and one endpoint, uid, interface and login name. | BUILT for process, endpoint and uid: `R::test_exclusive_outbox_and_destination`; the rest is CODE |
| DEL-6 | When several reports of one marker wait in the queue, only the newest SHOULD be sent. Today they are all sent in order, so after an outage old positions replay until they expire. | OPEN (G-10) |

Delivery is at least once: a crash between the write and its record can send a message twice.
Recipients deduplicate by uid and time. Chat, offers and receipts are not deduplicated on receipt, so
consumers use `message_id` for chat. A completed write does not prove that a device displayed anything.

Marker state is held in memory. After a restart, markers seen before can be reported again.

## 11. Security

| ID | Requirement | Status |
| --- | --- | --- |
| SEC-1 | TLS MUST be the default, at version 1.2 or later, with the server's name and certificate chain checked. | BUILT: `T::test_untrusted_server_fails_closed` |
| SEC-2 | A certificate failure MUST stop the process. It MUST NOT fall back to another transport. | BUILT: same test |
| SEC-3 | Passwords MUST come from the environment (`TAK_USERNAME`, `TAK_PASSWORD`, `TAK_KEY_PASSWORD`), never from the command line. | CODE |
| SEC-4 | A login MUST be refused on a connection without TLS, and MUST be sent before any other data. | BUILT: `T::test_plaintext_login_is_refused`, `T::test_auth_precedes_traffic_and_heartbeats_stay_out_of_records` |
| SEC-5 | Network input MUST be bounded in size, depth and element count before it is translated. | BUILT: `TA::test_a_deeply_nested_document_is_refused_before_anything_recurses_into_it` |
| SEC-6 | The logs of `connect` MUST NOT contain message content, coordinates or credentials. | CODE |
| SEC-7 | The outbox and identity directories MUST be readable by their owner only, and symbolic links are refused. | CODE |

The outbox stores CoT as plain text, so it belongs on an encrypted volume. The sender and callsign
inside a message are the peer's own claim. TLS proves which server the bridge talks to, not who wrote a
message.

### 11.1 Certificate enrollment

`synapse-tak enroll` uses the TAK Server version 2 signing interface over HTTPS.

| ID | Requirement | Status |
| --- | --- | --- |
| ENR-1 | Each enrollment and renewal MUST create a new 3072-bit RSA key. It stays on the host, encrypted. | BUILT: `E::test_automated_enrollment_and_renewal`; the key size is CODE |
| ENR-2 | Before use, the new certificate MUST be checked for its name, its key, its purpose and its chain to the configured issuer. | BUILT for name, key and chain: `E::test_failed_renewal_keeps_the_current_key`; the purpose is CODE |
| ENR-3 | A renewal MUST extend the lifetime. A failed renewal MUST leave the current identity in place. | BUILT: `E::test_failed_renewal_keeps_the_current_key` |
| ENR-4 | The server MUST NOT be able to add a new trusted root through its reply. | CODE |

### 11.2 Mission packages

| ID | Requirement | Status |
| --- | --- | --- |
| PKG-1 | A package MUST have a version 2 manifest that lists exactly the files it contains. | BUILT: `M::test_manifest_must_match` |
| PKG-2 | Unsafe paths, symbolic links, encrypted members and duplicates MUST be refused. | BUILT for paths: `M::test_no_unsafe_package_paths`; the rest is CODE |
| PKG-3 | Transfers MUST use only the configured HTTPS server and MUST NOT follow redirects. | BUILT for the server: `M::test_origin_boundary`; redirects are CODE |
| PKG-4 | A download MUST match the expected size and SHA-256 value, and MUST NOT overwrite a file or unpack anything. | BUILT: `M::test_https_upload_and_download`, `M::test_package_cli_does_not_overwrite`; the size check is CODE |

## 12. Commands and limits

| Command | Purpose |
| --- | --- |
| `synapse-tak connect HOST PORT` | Exchange records with a server or mesh |
| `synapse-tak encode FILE`, `decode FILE` | Convert one message offline (`--format xml`, `mesh` or `payload`) |
| `synapse-tak enroll SERVER DIRECTORY` | Obtain or renew a client certificate |
| `synapse-tak pack`, `inspect` | Build or check a mission package |
| `synapse-tak upload`, `download` | Transfer a package |

| `connect` option | Default | Meaning |
| --- | --- | --- |
| `--transport` | `tls` | `tls`, `tcp` or `udp` |
| `--protocol` | `auto` | `auto`, `v1` or `xml` |
| `--uid` | `synapse-bridge` | The bridge's identity. It must be unique on a mesh |
| `--ca`, `--cert`, `--key` | System trust, none, none | PEM files |
| `--login` | Off | Send the TAK login over TLS |
| `--heartbeat` | 15 | Idle seconds before a ping; 0 turns it off |
| `--interface`, `--bind-port` | `0.0.0.0`, the destination port | Mesh interface and local port |
| `--send-stdin` | Off | Accept outgoing records |
| `--lifetime` | None | Seconds until expiry for objects that carry none |
| `--outbox`, `--capacity` | None, 128 | Persistent queue directory, and queue size |
| `--live-source` | Off | Mark received objects as not synthetic |

Exit codes: 0 for success, 1 for an error, 2 for wrong command-line arguments, 130 for an interrupt.

| Limit | Value |
| --- | --- |
| One event, as XML or version 1 | 1 MiB |
| One datagram | 65,507 bytes |
| XML depth, XML elements | 64, 32,768 |
| Link entries in one drawing | 8,192 |
| Translation time for one event | 2 seconds, checked between steps |
| Markers remembered | 10,000 |
| Mesh contacts remembered | 4,096 |
| Package: compressed, unpacked, files | 32 MiB, 128 MiB, 256 |
| Enrollment reply | 256 KiB |

## 13. Gaps

### 13.1 Closed on 25 December 2026

Each fix began with a test that failed on the old code. All bridge tests passed afterwards, including
the five that need external reference files. No device or TAK Server was used.

| Gap | What was wrong | What changed |
| --- | --- | --- |
| G-1 | Outgoing chat lacked `chatgrp/@id`. | The header carries the room id (REC-5). |
| G-2 | A newline between events, one malformed event or one unknown binary extension ended the stream connection, and the events behind it were lost. | The next event is read. A bad event is still refused (FRM-3, PB-5, STR-5). |
| G-3 | The bridge waited 15 seconds for the version answer, not 60, and repeated an unanswered request on every connection. | It waits 60 seconds, then uses one connection in XML (STR-3, STR-4). |
| G-7 | 999999 in a version 1 payload was read as a measurement. | It is read as unknown (ING-8). |

Contract change, for G-2: until this date the decoder refused a message with an unknown binary detail
extension, and `P::test_unrepresentable_extensions_are_refused` asserted that. S3 says a receiver should
expect such messages and report them as incompletely decoded. The refusal was replaced by delivery with
the mark of section 7.2, and the assertion by the test PB-5 names. Encoding still refuses what version 1
cannot carry, and the original test still asserts that.

### 13.2 Open

Ordered by effect on a real deployment. G-4, G-5, G-6 and G-11 were reproduced on 25 December 2026 with
local probes; G-8, G-9, G-10 and G-12 were found by reading the code. No fix has been started.

| Gap | Problem | Fix | Where | Closed when |
| --- | --- | --- | --- | --- |
| G-8 | No field addresses a message to named recipients. | Add an optional `to` list of callsigns that writes `marti/dest`. | `events.py` | Unit test, and LA-6 with a second device that must not receive the message |
| G-4 | `how` values are misread (section 5.3). | Apply the table. | `tak.py` | Table test, one row per value; regenerated goldens reviewed |
| G-5 | Outgoing `how` always claims GPS when none is held. | Derive it from `position_source`. | `tak.py` | Test per `PositionSource` value |
| G-6 | An outgoing PLATFORM is always written as air. | Use the neutral dimension unless a type is held. | `tak.py` | Test per entity type |
| G-9 | Failures appear only as short text lines. A full marker table is logged as an invalid event. The operator cannot see how much was lost or why. | Count each discard by reason; today there is one total, and it leaves out datagrams the mesh cannot decode. Write one JSON log line per failure, without message content. Give the capacity limit its own reason. | All bridge modules | Every discard path increases exactly one counter |
| G-10 | Old positions replay after an outage. | Keep only the newest waiting report for each marker uid. It replaces the older one, so DEL-3 then applies to the newest. Never merge chat, deletions or offers. | `transport.py`, `outbox.py` | Test with a stopped connection and ten reports of one uid |
| G-11 | The README calls the default receive-only, but a mesh bridge transmits announcements. | State it, with the `--protocol xml` alternative. | `README.md` | Text present, and a test that XML receive-only sends nothing |
| G-12 | Reconnection has no random variation. | Add it. | `transport.py` | Test with a fixed random source |

G-8 changes what is exchanged with other products, so it comes before a deployment that addresses single
devices. G-4 to G-6 change adapter output and goldens, so they land together with one adapter version.

## 14. Verification

### 14.1 Automated tests

```sh
python -m pytest packages/tak_bridge/tests
python -m pytest tests/test_cdm_tak_adapter.py
synapse conformance run --adapter tak
```

Five bridge tests are skipped unless external reference files are supplied: the event schema, generated
bindings, the reference codec, and a `taky` server over TCP and over TLS. The bridge's README explains
how to supply them. They MUST pass before a bridge release, and the release record MUST name the
revisions used.

### 14.2 Live acceptance

`MIGRATIONS.md` records the maintainer's statement that a live test was done. The tree holds no record
of that test, and the adapter manifest names no external exercise. The table below is the procedure for
a recorded one.

Equipment: two Android devices with the same ATAK build, one test TAK Server, the bridge host and an
isolated network. Use synthetic data only. Record the software versions, the negotiated protocol, the
bridge output and a screen recording. Keep recordings, addresses and certificates outside the
repository.

| ID | Test | Pass condition |
| --- | --- | --- |
| LA-1 | Send a synthetic contact through the server over mutual TLS | It appears at the right place with the right symbol and callsign |
| LA-2 | Update it every second for a minute, then stop | It moves, then shows as stale at its expiry |
| LA-3 | Repeat LA-1 on the mesh in `auto` and in `xml` mode | Same result. A capture shows the expected encoding |
| LA-4 | Send a point, a line, a polygon, a rectangle and a route | Each appears with its shape, label and style, and the route can be followed |
| LA-5 | Exchange chat in both directions in a group room | Text, sender and room are right on both sides, and receipts are recorded |
| LA-6 | Send a chat message to one device (needs G-8) | Only that device receives it |
| LA-7 | Move a device | The bridge emits its position with the right position source |
| LA-8 | Delete a marker from the bridge and from a device | It disappears on the device; the bridge emits `delete` |
| LA-9 | Upload a small package, offer it, then download it on a device | The content and its SHA-256 value match |
| LA-10 | Cut the network for two minutes, then restore it | The bridge reconnects. No old position is shown as current |
| LA-11 | Stop the bridge with messages in the outbox, then restart it | Every unexpired message arrives |
| LA-12 | Connect with a wrong trust file | The process stops before it exchanges data |

A test that was not run is recorded as `NOT_RUN`. A test that needs equipment nobody has is
`BLOCKED_EXTERNAL_EVIDENCE`. Neither counts as passed.

## 15. Order of work

| Step | Work | Done when |
| --- | --- | --- |
| 1 | G-1, G-2, G-3, G-7: interoperability of the bridge | Done on 25 December 2026 (section 13.1) |
| 2 | G-4, G-5, G-6: adapter statements about position and type | Adapter tests and the conformance run pass, and the golden changes contain only what section 13 names |
| 3 | G-8, G-9, G-10: addressing, counters, queue behaviour | Bridge tests pass |
| 4 | G-11, G-12 | README corrected, test passes |
| 5 | Live acceptance | LA-1 to LA-12 recorded |
| 6 | Release | The maintainer decides. Version numbers come from the repository's bump gate |

`synapse-tak-bridge` is not on the package index. Whether to publish it there is the maintainer's
decision and does not depend on any gap above.

## 16. Terms

| Term | Meaning |
| --- | --- |
| ATAK | Android Team Awareness Kit, the map application on the user's device |
| CDM | The SynapseCommand canonical data model |
| CoT | Cursor on Target, the event format that TAK products exchange |
| GeoChat | ATAK's chat, carried as CoT events |
| Golden | A stored expected output that a test compares with |
| Mesh | TAK devices that exchange events directly, with no server |
| Stream | A TCP or TLS connection to a TAK Server |
| TAK Protocol version 1 | CoT encoded with Protocol Buffers. Version 0 is plain XML |
