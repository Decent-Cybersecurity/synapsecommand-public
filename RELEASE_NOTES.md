# synapse-cdm 3.10.0

**Four adapters land, `tak` reads drawings and routes as plans, and the GeoPackage reader works
under SQLite 3.54.** `cat010`, `cat020` and `cat019` read and write three EUROCONTROL ASTERIX
categories, `iwxxm` reads aviation weather reports, and the roster moves thirty-six to forty.
`MIGRATIONS.md`'s 3.10.0 section is the record.

**If you upgrade from 3.9.1 and use `tak`, read the next section first.** Every other
adapter's objects keep their shape. No model, enum, published CDM schema or member of the `Adapter`
contract moved, and a 3.9.1 reader parses every 3.10.0 object.

**Package version 3.10.0 · CDM `schema_version` 3.2.0 · Adapter API 3.1.0 · manifest schema 2.1.0 ·
evidence schema 2.0.0.** `gates/bump_derivation.py` derives the MINOR from the arc since `v3.9.1`.

## What changes in `TakAdapter.to_cdm` (`tak` 1.1.0)

* **Drawings, rectangles, routes and point markers are plans.** `u-d-f`, `u-d-r`, `b-m-r` and the
  markers `b-m-p-s-m`, `b-m-p-w`, `b-m-p-c` and `b-m-p-i` return a `PlanObject` and a `PLAN_INJECT`
  `Event`; 1.0.0 returned an `Entity` and a `TRACK_UPDATE`. Dispatch on the first object's kind and
  keep the event: it carries the source details.
* **A message of those seven types must describe a valid plan, or it is refused.** 1.0.0 returned a
  generic `Entity` unchecked. Common causes: missing points, unreadable coordinates, a rectangle
  without four distinct corners, a route marked closed, a repeated `detail` or `contact`, over 8192
  links.
* **Two new limits for every type:** 32768 XML elements and two seconds to translate.
* **A type that is not an atom reads UNKNOWN** affiliation and entity type; the type string stays in
  `attributes.cot_type`. 1.0.0 read `t-h-A` as a HOSTILE PLATFORM.
* **Contact atoms are unchanged, with one exception:** for every type, a decoded payload (dict or
  JSON) whose `uid` is not a string is refused. Their twelve goldens, like stored objects, differ only
  in `adapter_version` (1.1.0) and `format_version` (2.0).

`synapse-tak-bridge` 0.1.0, a client for TAK Server and mesh transport, is a separate distribution
under `packages/tak_bridge/`. **It is in the tag and not on the package index (PyPI)**: install it
from the tag's tree. No interoperability is claimed for it or for `tak`.

## The four adapters

* **`cat010`** — ASTERIX category 010, monosensor surface movement data (Part 7, Edition 1.1). A polar
  or Cartesian position is resolved only when you pass the sensor's position.
* **`cat020`** — category 020, multilateration target reports (Part 14, Edition 1.11). A
  Cartesian position is carried in metres and not converted: no record states its origin.
* **`cat019`** — category 019, multilateration system status (Part 18, Edition 1.3).
* **`iwxxm`** — METAR, SPECI and TAF of IWXXM 2025-2, alone or in a WMO Collect 1.2 bulletin, ingest
  only. Other reports, other releases and the text forms are refused by name.

Every fixture of the four is synthetic: no recorded traffic, operational report or other
implementation was read.

## The GeoPackage correction

SQLite 3.54 asks a reader's authorizer about functions in a column's DEFAULT clause, so `geopackage`
refused every conforming package there. It now admits these for the statement that reads that table.

## Forty adapters, all harness-verified

`python -m synapse_cdm.harness --adapter <name> --schemas schemas` over the roster: **931 fixture
verdicts, 0 failed**, against the published 3.2.0 schemas. A row marked **post-3.10.0** landed in the tree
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
| `cat010` | 46 |
| `cat019` | 46 |
| `cat020` | 58 |
| `cat021` | 40 |
| `cat023` | 34 |
| `cat034` | 34 |
| `cat048` | 82 |
| `cat062` | 56 |
| `cat063` | 36 (**post-3.10.0**, in no release) |
| `cat065` | 38 (**post-3.10.0**, in no release) |
| `cat001` | 48 (**post-3.10.0**, in no release) |
| `cat002` | 36 (**post-3.10.0**, in no release) |
| `cesmo_internal` | 12 |
| `cog` | 20 |
| `coops_csv` | 7 |
| `dis7` | 6 |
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
| `fixm` | 22 (**post-3.10.0**, in no release) |

## Published by CI over OIDC

No API token. `.github/workflows/publish.yml` builds the tagged tree, gates that build and uploads
those files through PyPI Trusted Publishing once a reviewer approves. It uploads `synapse-cdm` only;
the siblings under `packages/` stay in the tag.

## Artefacts

An sdist and a wheel, with **SHA-256 digests in `PUBLICATION.md`'s ledger**. The GitHub Release adds
both SBOMs, the evidence set, conformance report and witness record.

```bash
pip install synapse-cdm==3.10.0
```
