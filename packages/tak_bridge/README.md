# Synapse TAK bridge

`synapse-tak` exchanges Cursor-on-Target (CoT) messages with a TAK Server or IPv4 mesh.
It reads and writes newline-delimited JSON. The adapter in `synapse-cdm` remains offline.
The bridge is a Python process, separate from the Android app. No APK is required to run it.

## Install from this checkout

Use Python 3.11 or later. This package is not on the package index. It needs `synapse-cdm` 3.10.0 or
later, the first release with the `tak` 1.1.0 adapter. Installing both directories together takes
that adapter from this tree.

```sh
python3 -m venv packages/tak_bridge/.venv
. packages/tak_bridge/.venv/bin/activate
python -m pip install ./packages/cdm './packages/tak_bridge[enrollment]'
synapse-tak --help
```

## Try a route offline

Run these commands from the repository root. The example uses synthetic data.
The second command reads a TAK v1 mesh packet and returns a plan and its reporting event.

```sh
synapse-tak encode packages/cdm/synapse_cdm/fixtures/tak/egress/patrol_route_linestring.json \
  --format mesh --lifetime 600 > route.bin
synapse-tak decode route.bin --format mesh
```

`encode` takes a single CDM Entity or PlanObject, or a JSON envelope with
`"kind":"cdm"` and `"objects":[...]`. Supply the companion Event to retain original
times and extensions. For a native waypoint route add `"native_route":true` to the
envelope. A new line or polygon otherwise uses a free-form drawing. A point uses a
Spot Map marker (`b-m-p-s-m`) with its location on the event point. Native rectangles
use four corner links. GeoJSON adds a closing vertex. Route links preserve waypoint and
control point IDs when the companion Event is supplied. Use signed integer colors and
whole-number widths for native route styles. Vertices without altitude use `lat,lon`.

The three input/output formats are `xml`, `mesh` and `payload` (bare v1 Protobuf). Legacy incomplete records
are readable by the CDM adapter. Live encoding rejects an unknown position and
requires an expiry or explicit lifetime in seconds from the message time.
An explicit source expiry takes precedence. The bridge discards expired outgoing events.

## Certificate enrollment and renewal

If the operator provides a certificate, skip enrollment. The optional `enrollment`
extra uses the OpenSSL CLI and Python cryptography. It supports the
[TAK Server v2 signing API](https://github.com/TAK-Product-Center/Server/blob/5187abd46d827d37cfc5708805eced197a837e49/src/takserver-core/takserver-war/src/main/java/com/bbn/tak/tls/CertManagerApi.java)
with HTTPS Basic authentication. Configure `TAK_USERNAME`, `TAK_PASSWORD` and
`TAK_KEY_PASSWORD` in the enrollment process environment using your secret manager.
Use a dedicated private directory outside the checkout and a trusted PEM CA obtained
from your server operator. Supply `--issuer` separately if the client issuer differs.

```sh
synapse-tak enroll https://tak.example.org:8446 /private/path/identity \
  --uid demo-1 --ca ca.pem --renew-before 7
synapse-tak connect tak.example.org 8089 --uid demo-1 --ca ca.pem \
  --cert /private/path/identity/client.pem
```

Run enrollment once on a schedule or append `--watch` to check every 12 hours in a
separate process. Run one writer per directory. A current certificate outside the
renewal window produces a local status check with no signing request. Choose a
window shorter than the certificate lifetime and longer than your check interval.
Enrollment errors return nonzero, so supervise the process and alert on failure.
The client requests a fresh key for each renewal. It checks the subject, matching
key, certificate lifetime and issuer chain before replacing the combined PEM file.
The encrypted private key stays local. The stream loads the replacement on the
next connection. Keep only `TAK_KEY_PASSWORD` in the stream environment unless
the server also requires `--login`. Legacy PKCS#12 enrollment and SSO are unsupported.

## Connect

The default is receive-only over TLS: without `--send-stdin` the bridge sends no records. It still
sends what the connection itself needs. On a stream that is the login, the version request, pings
and their answers. On a mesh, `auto` and `v1` announce the bridge's UID and version about every
minute, so other participants can see it. Only `--protocol xml` without `--send-stdin` sends no
datagram on a mesh. For a multicast address the operating system still reports the group membership
to the local network. Replace the example names with your own
trusted endpoint and PEM files. A combined client certificate and key can use
`--cert` alone. Set `TAK_KEY_PASSWORD` in the process environment for an encrypted key.
The TLS client validates server identity and chain and reloads credentials on reconnect.
With no custom CA it uses system trust. Add `--login` for servers that also require TAK username/password authentication.
The client reads `TAK_USERNAME` and `TAK_PASSWORD` from the environment and sends the
login document first, over verified TLS only.
Idle streams send a ping after 15 seconds and reconnect after 15 more seconds without a
response. Use `--heartbeat 0` for an XML peer that cannot answer pings.

```sh
synapse-tak connect tak.example.org 8089 --ca ca.pem --cert client.pem --key client.key
synapse-tak connect 127.0.0.1 8087 --transport tcp --protocol xml
synapse-tak connect 239.2.3.1 6969 --transport udp --interface 192.0.2.5 --uid demo-1
```

TCP and UDP are plaintext. Use them only on a suitable isolated network.
Set a unique mesh UID. UDP listens on the destination port unless `--bind-port` overrides it.
Multicast uses the selected local IPv4 interface and TTL 1. Auto mode advertises v1,
accepts XML and v1, and falls back to XML for known legacy peers. Explicit `--protocol v1`
forces binary mesh output for a known v1 network. Streams start as XML. Auto mode upgrades
after a successful TAK negotiation. Required v1 waits for a successful offer/response before
sending application data. Each wait is limited to 60 seconds, the minimum the protocol sets.
If an auto connection ends before the upgrade has worked, the next connection stays in XML
and the one after it tries again. Use `--protocol xml` to stay in XML.

Use `--live-source` only for real input. Otherwise CDM provenance is synthetic. Each
accepted record goes to stdout. Diagnostics go to stderr. Use Ctrl-C to stop.
`--send-stdin` enables outgoing JSON lines. End-of-file closes only the sender.
These examples are individual input lines for a private test network.

```jsonl
{"kind":"chat","sender":"demo-1","callsign":"Lake","room":"All Chat Rooms","text":"Test message","lat":45,"lon":4}
{"kind":"delete","target":"demo-marker","lat":45,"lon":4}
{"kind":"chat","sender":"demo-1","callsign":"Lake","room":"demo-2","room_name":"Hill","to":["Hill"],"text":"For one device","lat":45,"lon":4}
```

Any record can carry `to`, a list of callsigns. A server then delivers it to those clients only. An
empty or malformed list is refused and never means everyone. `to` asks the server for a delivery and
hides nothing: anyone who can read the connection can read the message. A server may route a chat by
its room instead, so for one device also set `room` to the device's UID, as in the last line above.
A multicast mesh delivers to everyone, so there the bridge refuses a record that names recipients.

Deletion is a standard CoT request. The default omits forced deletion. Use
`"force":true` only when the client should process the explicit force flag.
Incoming chat, delivery/read receipts, deletes, file offers and transfer acknowledgements
have their own record kinds. Other valid events retain their XML. Consumers can forward a
specific raw event with `{"kind":"xml","xml":"..."}`. Do not loop received records back
to their origin. The receiver suppresses duplicate and older marker updates, emits
`expired` at the end of validity and retains deletion timestamps until the later of the
old and deletion expiries. It does not delete external application data.

One invalid event is discarded and counted, and does not end the connection.
The default queue holds 128 messages and the local marker cache holds 10,000 UIDs.
Connections retry after 1–30 seconds, with a random part so that many bridges do not return at once.
Of several waiting reports of one marker for the same recipients, only the newest is sent. Chat,
deletions, offers and other events are never merged. A failed write can be retried, so a recipient
may see a duplicate. A completed socket write does not prove remote display.
The default queue and marker state live in memory. UDP has no delivery acknowledgement.
The XML and binary limits are 1 MiB per frame and 65,507 bytes per UDP datagram.

### Diagnostics

While `connect` runs, each failure is one JSON line on stderr. A line holds fixed codes and numbers,
never message text, positions or passwords:

```json
{"time":"2026-12-25T18:43:11.503Z","event":"rejected_input","reason":"missing_field","count":1,"line":2,"field":"sender"}
```

`event` is `discarded` (received), `not_sent` (outgoing), `rejected_input` (a line on stdin),
`incomplete`, `disconnected` or `stopped`. `count` is the total for that `reason` since the start.
Two reasons are normal traffic and only counted: `not_newer`, an older or repeated report of a known
marker, and `replaced`, a waiting report that a newer one made obsolete. Programs that embed the
bridge read all totals from `Bridge.discarded`. If `expired_on_arrival` grows quickly, compare the
clocks of the sender and this host. An input line that cannot be used is skipped, also when it is
too long. The [specification](https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/main/docs/atak-integration-specification.md) lists every reason.

### Restart recovery

For persistent outgoing messages use a private directory on an encrypted local volume.
The SQLite file contains plaintext CoT records. Keep the directory outside the checkout.
On POSIX the directory must be owner-only. The bridge creates it with mode 0700 if absent.

```sh
synapse-tak connect tak.example.org 8089 --uid demo-1 --ca ca.pem \
  --cert /private/path/identity/client.pem --send-stdin \
  --outbox /private/path/outgoing --capacity 256
```

An accepted send commits to the queue before returning. Full queues apply backpressure.
Restart with the same endpoint, transport, UID, interface and login name to replay.
Only one process can own the queue. Replay requires explicit `--send-stdin`, including
when stdin is already at EOF. After a failed write the head remains available for retry.
Expired or unrepresentable events are discarded. A crash between handing bytes to the
socket and retiring a record may cause duplicate delivery. Recipients should deduplicate
by the event identifier and timestamp. Marker state still resets on restart.

## Mission packages

The package tools support version 2 ZIP manifests. Use a new output path.
The illustrative commands that contact a server require an explicitly configured HTTPS origin.

```sh
synapse-tak pack demo.zip --name Demo note.txt marker.cot
synapse-tak inspect demo.zip
synapse-tak upload https://tak.example.org:8443 demo.zip --uid demo-1 \
  --ca ca.pem --cert client.pem --key client.key
```

Upload returns `url`, `filename`, `size` and `digest`. To send an offer, add
`kind` set to `offer`, `sender`, `callsign`, `lat` and `lon` to those fields and submit
one line to the connected sender. The receiver reports the fileshare metadata.
Fetch only an expected package from the configured origin, with its expected byte count
and SHA-256 value. Hash matching checks integrity and cannot establish sender identity.

```sh
synapse-tak download https://tak.example.org:8443 received.zip \
  --url "$OFFER_URL" --digest "$EXPECTED_SHA256" --size "$EXPECTED_SIZE" \
  --ca ca.pem --cert client.pem --key client.key
```

Downloads never follow redirects, unzip files or overwrite an existing file. The limits are
32 MiB compressed, 128 MiB expanded and 256 payload files. The portable subset requires
a root MANIFEST/manifest.xml, a matching file list and ordinary relative filenames.
Encrypted archives, symlinks, peer-hosted transfers and automatic imports are unsupported.

## Verification and scope

```sh
python -m pip install pytest lxml
python -m pytest packages/tak_bridge/tests
python -m pytest tests/test_cdm_tak_adapter.py
synapse conformance run --adapter tak
```

The loopback tests require the OpenSSL CLI. Three protocol tests use externally supplied
reference files. Set `TAK_EVENT_XSD` to the CoT Base-Event Schema with the May 2023 amendment
(SHA-256 `4ab1ce0f7e5d3f5396f0b3e19b993e68847dabf5f4e3f37af0b7cb0235d31983`).
Set `TAK_PROTO_DIR` to the directory of v1 .proto files and install a matching protoc.
The reference tests check messages in both directions with independently generated bindings
and validate live XML before and after binary conversion.

The third test runs the native CommonCommo codec as a separate process. It checks
both directions against 14 synthetic messages, comparing times, coordinates, IDs,
ordered links, styles, labels, chat, deletion and package metadata. To build the
optional probe, use a separate checkout of the reference revision below. The helper
requires Bash, a C++20 compiler, protoc, pkg-config, Protobuf Lite, libxml2, OpenSSL
and libcurl development files. Build in a fresh directory outside the repository.
Use matching Protobuf C++ headers and compiler. Set PKG_CONFIG_PATH for nonstandard
library locations.

```sh
core=/path/to/atak-civ/commoncommo/core
build_dir=$(mktemp -d)
bash packages/tak_bridge/tests/build_commoncommo_probe.sh "$core" "$build_dir/native"
export TAK_COMMONCOMMO_PROBE="$build_dir/native/probe"
export TAK_PROTO_DIR="$core/impl/protobuf"
python -m pytest packages/tak_bridge/tests/test_protocol.py
```

The helper only builds the codec and its dependencies. It makes no network connections.
The bridge wheel contains no native probe, third-party codec or reference files.

The helper also supports [CommonCommo from ATAK 4.6.0.5](https://github.com/deptofdefense/AndroidTacticalAssaultKit-CIV/tree/889eee292c43d3d2eafdd1f2fbf378ad5cd89ecc/commoncommo/core).
For this older codec, set only `TAK_COMMONCOMMO_PROBE` to the older build and keep the
schema and generated Python bindings pinned to the current reference. The native test
treats omitted access as Undefined and compares explicit access markings exactly.
The current reference revision is [TAK Product Center atak-civ 9f6893d](https://github.com/TAK-Product-Center/atak-civ/tree/9f6893dd657feacc35ec5de03dad721c2e44170e).
See [protocol and wire definitions](https://github.com/TAK-Product-Center/atak-civ/tree/9f6893dd657feacc35ec5de03dad721c2e44170e/commoncommo/core/impl/protobuf)
and [CoT schemas](https://github.com/TAK-Product-Center/atak-civ/tree/9f6893dd657feacc35ec5de03dad721c2e44170e/takcot/mitre).
The bridge does not negotiate registered binary detail extensions. A message that carries one is
delivered with `undecoded_extensions`, a list of the extension numbers, and part of it is missing.
Unknown XML detail children remain XML. Unrepresentable event and point extensions are refused on
binary export.

### Server and endurance tests

Set `TAK_TAKY` to an absolute path to a separately installed [taky](https://github.com/tkuester/taky)
executable to exercise clients through a local server, including a message that only one of three
clients may receive. The tests use ephemeral
loopback ports and temporary identities for TCP and mutual TLS. Use a separate
environment for each desired version. Versions 0.9 and 0.10 require pkg_resources.
The v1 endurance test uses a separate mutual TLS echo peer and a queue of eight.
It checks the exact order of every returned message. Set `TAK_SOAK_SECONDS` to
extend the normal 128-message test for up to 24 hours.

```sh
TAK_TAKY=/path/to/taky python -m pytest -q packages/tak_bridge/tests/test_recovery.py
TAK_SOAK_SECONDS=300 python -m pytest -q -s packages/tak_bridge/tests/test_transport.py -k sustained
```

### Deployment acceptance

Local tests do not certify a particular ATAK or server release. Before deployment, use
an isolated test server and two test clients. Record client/server builds and negotiated mode.
Check a known position update, a route and drawing, duplicate and stale markers, chat in
both directions, a delete, and a small package upload/download with matching digest.
Interrupt and restore the connection and verify resumption. Confirm that a wrong trust
bundle fails before exchanging data. Keep certificates and operational captures outside Git.
