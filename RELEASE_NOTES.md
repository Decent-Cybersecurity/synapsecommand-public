# synapse-cdm 3.13.0

**One new ingest adapter lands: maritime digital selective calls.** `gmdss_dsc` only reads, and the
roster moves fifty to fifty-one. `MIGRATIONS.md`'s 3.13.0 section is the record.

**If you upgrade from 3.12.0, there is nothing to change.** No released adapter reads or writes
anything differently. No model, enum, published CDM schema or member of the `Adapter` contract moved,
and a 3.12.0 reader parses every 3.13.0 object.

**Package version 3.13.0 · CDM `schema_version` 3.2.0 · Adapter API 3.1.0 · manifest schema 2.1.0 ·
evidence schema 2.0.0.** `gates/bump_derivation.py` derives the MINOR from the arc since `v3.12.0`.

## The new adapter

`gmdss_dsc` reads one maritime digital selective call, as Recommendation ITU-R M.493-16 (12/2023)
lays it out. The input is the call as its symbol numbers, or its parsed twin.

* The sentence form that devices use is refused, because the standard that defines it is sold and not
  held.
* Calls of the automatic telephone service (format specifier 123) are refused.
* Only a distress alert or its relay is an `ALERT`. An acknowledgement, a self-cancel, a test and
  every other call are not, and no severity is above the category the call states.
* No call is paired with another.
* A call whose error check fails is refused and never repaired.
* A damaged expansion sequence behind a sound call does not refuse the call. The call is read alone,
  and the block says that the expansion is damaged.
* The call states no date, so you pass the as-of instant, or the call is refused.
* A position is what the caller stated, in whole minutes unless an expansion refines it.
* The document names no datum, so WGS 84 is assumed and recorded.

Every fixture is synthetic, and no recorded call was read.

## Known limitations are linked, not repeated

A GitHub Release states how many limitations each adapter has and links the full text at the
release's tag. **Read them before you rely on an adapter.**

## The TAK bridge

The sibling `synapse-tak-bridge` ships in the tag and not on the package index (PyPI), and its
version stays 0.1.0. Outgoing records can now name recipients with `to`. Its behaviour changes:

* A record that names recipients is refused on a multicast mesh.
* After an outage, only the newest waiting report of a marker is sent.
* Errors on stderr are JSON lines.
* A message with an unknown binary detail extension is delivered with a mark, where it was refused.

## Fifty-one adapters, all harness-verified

`python -m synapse_cdm.harness --adapter <name> --schemas schemas` over the roster: **1321 fixture
verdicts, 0 failed**, against the published 3.2.0 schemas.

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
| `gmdss_dsc` | 64 |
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

## Published by CI over OIDC

No API token. `.github/workflows/publish.yml` builds the tagged tree, gates that build and uploads
those files through PyPI Trusted Publishing once a reviewer approves. It uploads `synapse-cdm` only;
the siblings under `packages/` stay in the tag. Their versions did not move. The copy of the `NOTICE`
file in `packages/hla` is still one paragraph behind, so that package's own copy test is red; no
workflow runs that suite.

## Artefacts

An sdist and a wheel, with **SHA-256 digests in `PUBLICATION.md`'s ledger**. The GitHub Release adds
both SBOMs, the evidence set, conformance report and witness record.

```bash
pip install synapse-cdm==3.13.0
```
