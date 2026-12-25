# synapse-cdm 3.11.0

**Four ASTERIX adapters and a FIXM reader land, and a sibling distribution receives SWIM messages.**
`cat063`, `cat065`, `cat001` and `cat002` read and write four EUROCONTROL ASTERIX categories, `fixm`
reads FF-ICE flight messages, and the roster moves forty to forty-five. `MIGRATIONS.md`'s 3.11.0
section is the record.

**If you upgrade from 3.10.0, there is nothing to change.** No released adapter reads or writes
anything differently. No model, enum, published CDM schema or member of the `Adapter` contract moved,
and a 3.10.0 reader parses every 3.11.0 object.

**Package version 3.11.0 · CDM `schema_version` 3.2.0 · Adapter API 3.1.0 · manifest schema 2.1.0 ·
evidence schema 2.0.0.** `gates/bump_derivation.py` derives the MINOR from the arc since `v3.10.0`.

## The new adapters

* **`cat063`** — ASTERIX category 063, sensor status reports (Part 10, Edition 1.7). The biases a
  record states are carried and applied to nothing.
* **`cat065`** — category 065, status reports of a surveillance data processing system (Part 15,
  Edition 1.6).
* **`cat001`** — category 001, monoradar plots and tracks (Part 2a, Edition 1.4). A position is
  derived only when you pass the radar's `sensor_position`.
* **`cat002`** — category 002, monoradar service messages (Part 2b, Edition 1.2).
* **`fixm`** — FF-ICE Message 1.1.0 over FIXM Core 4.3.0, ingest only. The Basic Message, trial
  requests and responses, flight data requests and other releases are refused by name.

Every fixture of these five is synthetic: no recorded traffic, operational message or other
implementation was read.

### `cat001` can give a late record the wrong time

The format's time of day repeats every 512 seconds, and the adapter completes it to the instant nearest
the clock you inject. **A record received more than 256 seconds after its stamp, or 192 seconds near
midnight, is timed wrongly**, and nothing in the record can show it. Do not feed it stored or delayed
data without a clock that follows that data.

### `fixm` needs a time

The schema makes the message's timestamp optional, and 11 of the publisher's 12 examples have none.
**A message without a timestamp is refused unless you pass `FixmAdapter(as_of=AsOf(instant, basis))`.**

A route becomes a `PlanObject` only when each of its elements states coordinates. Its waypoints have
the position source `UNKNOWN`, which CDM 3.0.0 does not have, so projecting that object to 3.0.0 is
refused.

## `synapse-swim-bridge` 0.1.0, a separate distribution

It receives messages from an AMQP 1.0 broker over mutual TLS and SASL and hands each payload to
`aixm511` or `iwxxm`. It publishes nothing. **It is in the tag and not on the package index (PyPI)**:
install it from the tag's tree, under `packages/swim_bridge/`.

* It was tested against a loopback peer only, never a real broker or a SWIM service. No conformance or
  interoperability is claimed.
* Installing it needs a C compiler, because its AMQP library is on the index as source only.
* It delivers at least once, so the same message can arrive twice. The message id and the SHA-256 in
  each record show it.
* It does not reconnect by itself. Run it under a supervisor that starts it again.

`synapse-tak-bridge` stays at 0.1.0, with one test corrected and one comment added.

## Known limitations are linked, not repeated

A GitHub Release used to repeat every limitation of every adapter. It now states how many each adapter
has and links the full text at the release's tag. **Read them before you rely on an adapter.**
`synapse release-notes` writes that body, and refuses one over GitHub's limit of 125,000 characters.

## Forty-five adapters, all harness-verified

`python -m synapse_cdm.harness --adapter <name> --schemas schemas` over the roster: **1111 fixture
verdicts, 0 failed**, against the published 3.2.0 schemas. A row marked **post-3.11.0** landed in the tree
after that tag, is in no release and is in no figure above.

| Adapter | Verdicts |
|---|---|
| `adsb` | 32 |
| `airnow_hourly` | 8 |
| `ais` | 22 |
| `aixm511` | 10 |
| `aixm52` | 10 |
| `barentswatch_hais` | 10 |
| `c2sim` | 10 |
| `cat001` | 48 |
| `cat002` | 36 |
| `cat010` | 46 |
| `cat019` | 46 |
| `cat020` | 58 |
| `cat021` | 40 |
| `cat023` | 34 |
| `cat034` | 34 |
| `cat048` | 82 |
| `cat062` | 56 |
| `cat063` | 36 |
| `cat065` | 38 |
| `cesmo_internal` | 12 |
| `cog` | 20 |
| `coops_csv` | 7 |
| `dis7` | 6 |
| `fixm` | 22 |
| `frost_observations` | 10 |
| `geojson` | 4 |
| `geopackage` | 8 |
| `gmti` | 32 |
| `grib2` | 26 |
| `iem_n0q` | 8 |
| `iwxxm` | 16 |
| `legion` | 6 |
| `link16_gateway` | 15 |
| `ndbc_stdmet` | 8 |
| `nexrad2` | 10 |
| `pntmap` | 4 |
| `readsb_trace` | 26 |
| `stanag4559_catalog` | 3 |
| `stanag4559_stream` | 3 |
| `stanag4559_workflow` | 3 |
| `stanag4586` | 24 |
| `stanag4609` | 126 |
| `stanag4676` | 34 |
| `tacticalapi` | 10 |
| `tak` | 12 |
| `aixm45` | 20 (**post-3.11.0**, in no release) |
| `adexp` | 26 (**post-3.11.0**, in no release) |
| `oldi` | 40 (**post-3.11.0**, in no release) |
| `aidc` | 44 (**post-3.11.0**, in no release) |
| `netrid` | 16 (**post-3.11.0**, in no release) |

## Published by CI over OIDC

No API token. `.github/workflows/publish.yml` builds the tagged tree, gates that build and uploads
those files through PyPI Trusted Publishing once a reviewer approves. It uploads `synapse-cdm` only;
the siblings under `packages/` stay in the tag.

## Artefacts

An sdist and a wheel, with **SHA-256 digests in `PUBLICATION.md`'s ledger**. The GitHub Release adds
both SBOMs, the evidence set, conformance report and witness record.

```bash
pip install synapse-cdm==3.11.0
```
