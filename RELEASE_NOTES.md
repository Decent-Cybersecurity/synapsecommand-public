# synapse-cdm 3.12.0

**New ingest adapters land: AIXM 4.5, ADEXP, OLDI, AIDC and remote ID display data.** `aixm45`,
`adexp`, `oldi`, `aidc` and `netrid` only read, and the roster moves forty-five to fifty.
`MIGRATIONS.md`'s 3.12.0 section is the record.

**If you upgrade from 3.11.0, there is nothing to change.** No released adapter reads or writes
anything differently. No model, enum, published CDM schema or member of the `Adapter` contract moved,
and a 3.11.0 reader parses every 3.12.0 object.

**Package version 3.12.0 · CDM `schema_version` 3.2.0 · Adapter API 3.1.0 · manifest schema 2.1.0 ·
evidence schema 2.0.0.** `gates/bump_derivation.py` derives the MINOR from the arc since `v3.11.0`.

## The new adapters

* **`aixm45`** reads one AIXM 4.5 snapshot or update document. It draws a border only from straight
  paths stated in WGS-84, converts no datum, and refuses a time without a zone unless you state one.
* **`adexp`** reads one ADEXP message (EUROCONTROL-SPEC-107, Edition 4.0 of 23 April 2026), 24 of its
  87 titles. A message without a TIMESTAMP or SEQUENCEDATA has no day, so you pass the as-of instant.
* **`oldi`** reads one OLDI message (EUROCONTROL-SPEC-106, Edition 6.0 of 23 April 2026). Its times
  have no day, so you pass the as-of instant unless the message carries a TIMESTAMP.
* **`aidc`** reads one message of the Pan Regional (NAT and APAC) ICD for AIDC, Version 1.0. A text
  without its header or with a wrong checksum is refused.
* **`netrid`** reads one response of the InterUSS remote ID display data interface 0.3.0. **It makes
  no claim about ASTM F3411**, which was not read. Operator and aircraft identifiers stay in the
  residual, and removing them is yours to do. A height above the takeoff location is not mapped.

`adexp` and `oldi` carry the route, and the free text of Item 18 such as remarks, as text: their
syntax is in ICAO Doc 4444, which is sold and not pinned. `aidc` carries Fields 8, 9, 10, 15c and 18
as text for the same reason.

**Some examples printed in the pinned documents are refused**, because they break those documents'
own grammar or form: 26 of 91 in OLDI and 7 of 73 in AIDC. Of the 17 ADEXP examples of Annexes E and
F, 4 are read, 7 are refused as messages out of scope and 6 are refused because they state no
identity.

Every fixture of these five is synthetic, and no recorded traffic was read.

### Projection to CDM 3.0.0

A positioned `netrid` Entity and an `adexp` ROUTE have the position source `UNKNOWN`, which CDM 3.0.0
does not have. Projecting either to 3.0.0 is refused by name.

## Known limitations are linked, not repeated

A GitHub Release states how many limitations each adapter has and links the full text at the
release's tag. **Read them before you rely on an adapter.**

## Fifty adapters, all harness-verified

`python -m synapse_cdm.harness --adapter <name> --schemas schemas` over the roster: **1257 fixture
verdicts, 0 failed**, against the published 3.2.0 schemas. A row marked **post-3.12.0** landed in the tree
after that tag, is in no release and is in no figure above.

| Adapter | Verdicts |
|---|---|
| `adexp` | 26 |
| `adsb` | 32 |
| `aidc` | 44 |
| `airnow_hourly` | 8 |
| `ais` | 22 |
| `aixm45` | 20 |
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
| `netrid` | 16 |
| `nexrad2` | 10 |
| `oldi` | 40 |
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
| `gmdss_dsc` | 64 (**post-3.12.0**, in no release) |

## Published by CI over OIDC

No API token. `.github/workflows/publish.yml` builds the tagged tree, gates that build and uploads
those files through PyPI Trusted Publishing once a reviewer approves. It uploads `synapse-cdm` only;
the siblings under `packages/` stay in the tag. Their versions did not move. The `link16_bridge`,
`swim_bridge` and `tak_bridge` copies of the `NOTICE` file were refreshed. The copy in `packages/hla`
is one paragraph behind, so that package's own copy test is red; no workflow runs that suite.

## Artefacts

An sdist and a wheel, with **SHA-256 digests in `PUBLICATION.md`'s ledger**. The GitHub Release adds
both SBOMs, the evidence set, conformance report and witness record.

```bash
pip install synapse-cdm==3.12.0
```
