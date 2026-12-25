# SOIF Part 1 release-readiness report — 2026-09-11

Written by round P8 (attempt 8) of the SOIF Part 1 campaign (spec §56–§58). Every figure below is
a reading taken on the commit named in section 18, with the command that produced it. Nothing is
carried from a brief or from an earlier attempt: where an earlier report's figure and this tree's
disagree, this tree's is what is written and the disagreement is named.

This report **replaces** the one round P8 wrote as attempt 6 on 2026-09-09 at commit `f2d1c4a`.
That report certified a tree, the release round PR acted on it, and **the release it certified did
not complete**: `main` was fast-forwarded to `4409115`, `v2.1.1` was tagged and pushed, and the
release pipeline refused its own tag at gate step 16 — the CodeQL gate asked the API for an
analysis on `refs/tags/v2.1.1`, and no workflow in this repository can ever produce one on a tag
ref. Nothing was uploaded and no Release was created. That was the second tag lost this way; the
first, `v2.1.0`, died one step earlier at `pip-audit`. Round PP repaired the first gate and round
PQ the second, and this report is the qualification of the twice-repaired machinery.

**Release status: ready for PR (corrective 2.1.2).** Every §56 item is green in a fresh clone of
this commit, the release pipeline is green end to end through `attest` on this exact commit, and
section 20 is empty.

`PACKAGE_VERSION` is `2.1.1` and does not move in this round. M's ruling of 2026-09-08T20:56:31Z
stands: the version, the release heading and `RELEASE_NOTES.md` move in the release round,
atomically with the tag. The corrective number is **2.1.2**, and it is the release round that
types it. `tests/test_cdm_readiness.py` (round PT, amended by PP) is what holds this report to
that rule, and it reads this tree in its **pre-release** mode: the tag `v2.1.1` exists, and it does
not contain the commit this report describes.

**One sentence about what the pipeline run below does and does not prove**, because two releases
were lost to the difference. A `workflow_dispatch` on a branch ref exercises `gate`, `build` and
`attest` over the exact bytes the release round will tag — which is new here, and is why the branch
was pushed before this qualification rather than after it — but it does **not** exercise the
tag-only path. Gate step 16 passed on a branch ref both before round PQ's repair and after it; that
is precisely how `v2.1.0` and `v2.1.1` were both lost. The pre-push proof of the repair is
`gates/release_ref_rehearsal.py`, run against the tag that was refused, and section 17 records it
as such.

**Re-qualified 2026-09-17 for the 2.2.0 release — appended, and not a rewrite.** The 2.1.2 release
this report certified completed on 2026-09-12 (`PUBLICATION.md` entry 19), and the twenty-eight
commits since `v2.1.2` — three witness-side rounds and twenty-five audit commits — are the pending arc
this re-qualification reads: `gates/bump_derivation.py
--json` derives **MINOR**, number **2.2.0**, `unruled` **`[]`** over eighty-three rulings in
`MIGRATIONS.md`'s pending section, `PACKAGE_VERSION` is still `2.1.2` and moves in the release
round with the tag, and section 20 is still empty. Sections 18, 19 and 20 each carry a dated
paragraph of the same date with the readings; every other section stands as corrected through
2026-09-16, because the audit's own commits appended those corrections as they went.

---

## 1. Baseline

| what | reading | command |
|---|---|---|
| version the index serves | `2.0.0` | `curl pypi.org/pypi/synapse-cdm/json` → `info.version` `2.0.0`; `"2.1.0" in releases` → `False`; `"2.1.1" in releases` → `False`; `"2.1.2"` → `False` |
| newest tag | `v2.1.1`, on `4409115ba9f762868a08244b97a0a64e55643744` | `git tag --sort=-creatordate \| head -1`; `git rev-list -n1 v2.1.1` |
| `main` | `4409115ba9f762868a08244b97a0a64e55643744`, fast-forwarded by round PR on 2026-09-10 | `git rev-parse origin/main` |
| branch under review | `soif/1.0`, **24 commits** ahead of `v2.0.0`, **1** ahead of `origin/main` | `git rev-list --count v2.0.0..HEAD` → 24; `… origin/main..HEAD` → 1 |
| arc size | **800 files changed, 54341 insertions(+), 4036 deletions(-)** | `git diff --shortstat v2.0.0..HEAD` |
| tags | 14 local, 14 distinct remote (28 raw `ls-remote` lines with peels) | `git tag \| wc -l`; `git ls-remote --tags origin \| grep -v '\^{}' \| wc -l` |

The arc by top-level directory (`git diff --numstat v2.0.0..HEAD`, grouped):

| directory | files | + | − |
|---|---|---|---|
| `packages/` | 673 | 32546 | 3630 |
| `tests/` | 38 | 7355 | 52 |
| `schemas/` | 8 | 3915 | 39 |
| `docs/` | 26 | 3668 | 85 |
| `.github/` | 7 | 2042 | 39 |
| root files | 9 | 1795 | 125 |
| `gates/` | 4 | 1134 | 2 |
| `manifests/` | 14 | 1089 | 0 |
| `examples/` | 14 | 442 | 64 |
| `security/` | 5 | 268 | 0 |
| `releases/` | 1 | 71 | 0 |
| `spec/` | 1 | 16 | 0 |

The twenty-four commits, oldest first: `a9ea68c` (the 2.0.0 witness commit), `5209c1e` P0,
`f28d58e` PA, `441a509` P1, `606e844` P2, `6351fe1` P3, `9069fa9` P4, `e37cf20` P5, `c52e496` P6,
`e540de8` PC, `4ee2788` P7, `a9c0660` P8 (the first qualification), `b9ccb2c` PB, `a214192` P8
(attempt 2), `cca0ec8` PS, `248743d` PT, `a0d5db1` P8 (attempt 4), `1a26576` PD, `b8ec0c5` P8
(attempt 5), `b69a267` PR (the 2.1.0 release transition, and the commit `v2.1.0` names), `870913c`
PP (the repaired pip-audit gate), `f2d1c4a` P8 (attempt 6), `4409115` PR (the 2.1.1 release
transition, and the commit `main` and `v2.1.1` both name), `78b9b4a` PQ (the commit-scoped CodeQL
gate and the pre-push rehearsal module — the commit this report describes).

## 2. Resulting architecture

`ARCHITECTURE.md` (560 lines, round P0) is the frozen contract, in nine sections: Adapter API v2
(§1), direction model (§2), capability and metadata model (§3), core rules 1–6 (§4), residual-field
policy (§5), deterministic behaviour (§6), CI layout (§7), conformance namespaces (§8), and §9's
statement of what the freeze did *not* decide. `VERSIONING.md` (266 lines, P0, §5.1 added by P7)
holds the version model; `INTEROPERABILITY.md` (198 lines, P0) holds the contract a third party
builds against.

One known staleness, carried and not repaired: `ARCHITECTURE.md:487` says
"`.github/workflows/` holds exactly one workflow, `publish.yml`". There are five
(`ci.yml`, `codeql.yml`, `dependency-review.yml`, `publish.yml`, `rc-build.yml`). It has been false
since P1 and is section 15's, not this round's. (**Corrected 2026-09-16:** repaired on this date,
by the audit that rewrote `ARCHITECTURE.md` §7 rather than by a section 15 round. The section now
opens with a paragraph that names all five files and each one's triggers and says why the
one-workflow paragraph was replaced; its job table is `ci.yml`'s job set; and
`tests/test_cdm_architecture_docs.py` derives the file list, each file's triggers and the table
from `.github/workflows/` since the same date. The citation `ARCHITECTURE.md:487` is the line at
the commit section 18 names and the sentence it cited no longer exists; the paragraph is kept as
the reading this report took.)

## 3. Adapter API

`packages/cdm/synapse_cdm/adapter.py` (516 lines, round P1 over P0's design). v2 is ADDITIVE over
the v1 surface: `metadata`, `detect()`, `validate_source()`, `capabilities()` are added;
`decode()`/`encode()` are the v2 names of `to_cdm`/`from_cdm` and **neither v1 name is removed** in
Part 1. The contract stays enforced at class-definition time in `__init_subclass__`.
`ADAPTER_API_VERSION` is `2.0.0` (`version.py:300`).

Direction model, re-derived from the fourteen `manifests/*.json` this round: `bidirectional` ×11
and `ingest` ×3. MODEL, TRANSPORT and COMPOSITE exist in the model and are declared by none.

## 4. CDM changes

`SCHEMA_VERSION` `2.0.0` → **`2.1.0`** (round P3, `version.py:262`), a MINOR: every added path is
optional or is reached only through an optional one, so a 2.0.0 reader keeps working and 2.0.0 data
keeps validating. `PACKAGE_VERSION` is `2.1.1` (`version.py:283`), moved by round PR with the
`v2.1.1` tag.

Added, in `geo.py` and `models.py`: `MultiPoint`/`MultiLineString`/`MultiPolygon` (the geometry
union widened to six), `VerticalPosition`, `VerticalExtent`, `BoundingBox` and the CRS policy;
`SourceHash`, `Period`, `TemporalValidity`, `Waypoint`, `RouteLeg`, `Route`, `Area`, `Quality`,
`OperationalStatus`, `Residual`; seven optional `SourceRef` fields; `Position.vertical`;
`CDMBase.quality`/`status`/`residual`; `PlanObject.validity`/`route`/`area`;
`lossless.residual_block()`; `enums.VerticalUnit` and `VerticalReference`.

Published schemas: `python -m synapse_cdm.schemas --check --out schemas` (from the repository root)
→ `CURRENT: schemas vs models at 2.1.0`, in the working tree and in the fresh clone alike.
`git diff --shortstat v2.0.0..HEAD -- schemas/` → **8 files changed, 3915 insertions(+), 39
deletions(-)**, and both `git diff v2.1.0..HEAD -- schemas/` and `git diff v2.1.1..HEAD -- schemas/`
are **empty**: nothing a consumer validates against has moved since either tag, which is the shape
a corrective release must have.

Backwards compatibility, derived and not asserted — see section 14 for the goldens.

## 5. Manifests

`manifest.py` (595 lines) and `manifests.py` (round P1, `MANIFEST_SCHEMA_VERSION` `1.0.0` → `1.1.0`
in P4 → **`1.2.0`** now, `version.py:335`), the schema at
`schemas/manifests/adapter-manifest.schema.json`, and fourteen generated records under `manifests/`.

`python -m synapse_cdm.manifests --check --out manifests` →
`CURRENT: manifests vs 14 shipped adapters at manifest schema 1.2.0`.
`pytest -q tests/test_cdm_manifests.py` → **42 passed**.

Declared across the fourteen, re-derived from `manifests/*.json` this round: `claim_status`
`VERIFIED` ×14; `license_class` `PUBLIC_GOVERNMENT` ×10, `LICENSED` ×3, `OPEN` ×1;
`residual` `legacy` ×14; `evidence.available` `false` ×14 with `artifact_hashes` empty on all
fourteen; **four null `format.version`** (adsb, ais, pntmap, tak); **73** declared limitations in
total.

## 6. Maturity model

Seven levels L0–L6 and six claim statuses (spec §14–§15), computed in `manifest.py` and
`suite.py` from the checks that actually ran. Declared, re-read from the sweep this round:
**L4 ×11, L3 ×3**.

Two facts about the ceiling, both readings rather than omissions. The harness's `roundtrip`
column is SKIP for **all fourteen** — `harness.py` cannot compare non-JSON egress bytes and says
so — so an L4 declaration rests on the adapter's own byte-exact round-trip test in `tests/`, named
in each manifest's `maturity.basis`. And L5 is declared by none: the sweep's own
`maturity_eligible` field computes **L3 for the eleven bidirectional ones and L5 for the three
ingest-only ones** — the inversion P2 recorded, because a declared inapplicability does not block a
rung while an undeclared SKIP does. Not resolved here; section 15.

## 7. Conformance

`suite.py` (1140 lines, rounds P2 and PB): fifteen checks A–O, SKIP semantics, `--format json`,
`--require`, and the `synapse` console script.

`synapse conformance run --all --require A,B,C,D,F,G,H,J,K,L,O --format json` → **exit 0,
fourteen CONFORMANT, no FAIL on any check for any adapter**. That is the required set CI and the
release pipeline use, and the pipeline's own run of it on this commit printed
`14 of 14 CONFORMANT` (section 13).

The full verdict table, from one `--all` sweep over all fifteen checks:

| check | PASS | SKIP | FAIL |
|---|---|---|---|
| A translate | 14 | 0 | 0 |
| B schema | 14 | 0 | 0 |
| C provenance | 14 | 0 | 0 |
| D lossless | 14 | 0 | 0 |
| E roundtrip | 0 | **14** | 0 |
| F golden | 14 | 0 | 0 |
| G deterministic | 14 | 0 | 0 |
| H malformed-input | 14 | 0 | 0 |
| I unknown-field-preservation | 7 | **7** | 0 |
| J temporal | 14 | 0 | 0 |
| K identity | 14 | 0 | 0 |
| L version | 14 | 0 | 0 |
| M streaming | 0 | **14** | 0 |
| N parser robustness | 12 | **2** | 0 |
| O resource limits | 14 | 0 | 0 |

Requiring `E` or `N` makes exit 0 unreachable, by §17's own SKIP rule and not by a defect: with
`--require A,B,C,D,E,F,G,H,J,K,L,N,O` the sweep exits **1** while still reporting fourteen
CONFORMANT and zero FAIL. E is SKIP everywhere because `from_cdm` returns non-JSON bytes that the
check cannot compare structurally; I is SKIP for the seven binary-ingress ones (cat021, cat023,
cat034, cat048, cat062, stanag4586, stanag4609); N is SKIP for `legion` and `pntmap`, whose
fixtures are parsed dicts with nothing to truncate, and both declare the inapplicability.

**The sweep's record is deterministic.** Two consecutive sweeps with the same arguments, written to
two files, are **byte-identical** (`cmp` reports no difference, exit 0). That is the property round
PB's change to check H was for, and it is the property this report tests rather than the weaker
"no clock-shaped substring".

The sweep's `generated_with` block names what produced it: `adapter_api` 2.0.0, **`package`
2.1.1**, `schema` 2.1.0. The package number is the one figure in this section that moved since
attempt 6, and it moved because PR's 2.1.1 release commit moved `PACKAGE_VERSION`.

## 8. Evidence

`evidence.py` (767 lines, rounds P4 and PB), `EVIDENCE_SCHEMA_VERSION` `1.0.0` (`version.py:349`),
with §34's six loss categories in `lossless.classify` and §33's `PROVENANCE.json` per fixture
directory (39 tracked).

* `synapse evidence provenance` → `COMPLETE: 39 fixture directories under §33`.
* `synapse evidence generate --all`, twice into two directories → **14 records each**; comparing
  the two generations leaf by leaf, **the only leaves that differ are the two `evidence.MASKED`
  names** — `generated_at` and `test_run.duration_s`, 14 each, **28** differing leaves over 14
  records and nothing else. The masked comparison is therefore empty for all fourteen.
* `synapse evidence verify` over all fourteen records → **14 REPRODUCED, exit 0**.
* `evidence.MASKED` is exactly `("generated_at", "test_run.duration_s")` (`evidence.py:96`) —
  **two** entries. The third candidate, the refusal record's wall clock, was removed at the source
  by PB rather than masked.
* Loss report, summed over the fourteen: `DROPPED` **0**, `UNSUPPORTED` **0**, `DERIVED` **0**,
  `NORMALIZED` 38, `PRESERVED` 187, `RESIDUAL` 2877; **274** fixtures classified and **264**
  skipped as non-JSON payloads.
* Badges derive from a record and from nothing else: run from a directory with no record,
  `synapse evidence badges` refuses with its reason and **exits 2**.
* Each record names the commit it was generated from: `source_commit`
  `78b9b4a0aa4899ff56ebcf553a65a34cd1c93d0c`, and `package_version` `2.1.1`.

## 9. Security

`SECURITY.md` (162 lines, round P5): supported versions, reporting, scope, "Telemetry: none",
the controls table, and handling. `.gitleaks.toml` and a `secrets` CI job carry secret scanning;
platform secret scanning and push protection were enabled in P5; the parser-safety policy's
bounds are declared per adapter in each manifest's `capabilities.limits`, with
`absent_because` where no bound is enforced.

* `gitleaks git --log-opts "origin/main..HEAD" --redact --no-banner` → **1 commit scanned, no
  leaks found** (~71.17 KB). One commit is the whole arc between `origin/main` and this branch now
  that PR fast-forwarded `main` to `4409115`. The pipeline's own gitleaks step, which reads the
  full history the ref carries, also reads `no leaks found`.
* `gates/codeql_gate.py` over both SARIFs of the CodeQL run on **this** commit (`codeql.yml` run
  **34646157784**, created 20:48:36Z, **success** on both languages; analyses **1764027170**
  python and **1764024626** javascript-typescript, each `results_count` **0**, each on
  `refs/heads/soif/1.0`) → **0 result(s), 0 blocking, exit 0** for each. The release pipeline's own
  CodeQL gate step, now commit-scoped by round PQ, read the same two analyses: `analyses on
  78b9b4a0aa4899ff56ebcf553a65a34cd1c93d0c: 2 (examined 34 record(s) over 1 page(s); bound 5 x
  100)` then `0 result(s), 0 blocking`.
* `gh api …/code-scanning/alerts?ref=refs/heads/soif/1.0&state=open` → **zero open**.
* `security/exceptions/` → two exception files (`GHSA-5p2g-fcmc-qvqq.json`,
  `GHSA-w3rx-r6r6-pgpr.json`), `README.md` and `schema.json`. Both files carry all eleven required
  keys, including PB's `mitigation` and `upstream_status`, and both carry `expiry` `2026-11-07` — a
  date the gate reads, after which the exception is dropped rather than honoured.
  (**Corrected 2026-09-16:** neither file exists since this date. `image-size` 2.0.3 and 2.0.4
  were published on 2026-09-14, and 2.0.3 carries the fix for exactly the three parsers the two
  advisories cover — the removal trigger both files' `upstream_status` named, on which M's ruling
  of 2026-09-08 requires deletion and an upgrade rather than a wait for `expiry`. Both files were
  deleted on 2026-09-16, `docs/package.json` pins `image-size` at `^2.0.4` in `overrides`, and
  `docs/package-lock.json` resolves 2.0.4. The directory holds `README.md` and `schema.json` only;
  `MIGRATIONS.md`'s npm record of 2026-09-16 is the full account. The bullet is kept as the
  reading this report took.)
* No-network proof: `pytest -k "no_network or network"` → **66 passed**, 5158 deselected.

## 10. Dependencies

`.github/dependabot.yml` (pip, github-actions, npm — three ecosystems; weekly; minor+patch
grouped), `dependency-review.yml` at `fail-on-severity: high`, a `supply-chain` CI job running
`pip-audit --strict` twice — over the installed environment and over the wheel's own frozen
closure in a clean venv (round P6) — and a **`docs-audit`** job that runs `npm audit` over `docs/`
at `--audit-level=high` with its allowlist derived from `security/exceptions/` and nothing typed
into the workflow.

**Python: clean, and clean through the mechanism round PP had to build.** This is the item that
stopped the 2.1.0 release, so the reading is taken in full rather than summarised.

The audit runs over an environment that contains the project under release, installed from the
tree. Its version is whatever `version.py` says — at a release commit, the number being released —
and `pip-audit` resolves every distribution against PyPI. Under `--strict` a distribution it cannot
resolve is a collection failure and exit 1, by the tool's own design. So a release commit's audit
asks the index about a version the index cannot have yet, and refuses. Reproduced here, on this
commit, with the ignores the gate derives:

```text
pip-audit --strict --ignore-vuln GHSA-5p2g-fcmc-qvqq --ignore-vuln GHSA-w3rx-r6r6-pgpr \
          -r <the unfiltered frozen list>
  → exit 1
  ERROR: Could not find a version that satisfies the requirement synapse-cdm==2.1.1
         (from versions: 1.0.0, 1.1.0, 1.2.0, 1.2.1, 1.3.0, 1.4.0, 1.4.1, 1.5.0, 1.6.0, 1.7.0,
          1.8.0, 2.0.0)
  ERROR: No matching distribution found for synapse-cdm==2.1.1
```

Round PP's repair is to audit the **third-party closure** and to exclude exactly one distribution
by name — the project under release — by filtering the frozen list and auditing that file:

```text
pip list --format=freeze | grep -v -E '^synapse[-_]cdm=='   →  19 lines → 18
pip-audit --strict --ignore-vuln … -r <the filtered file>   →  exit 0
No known vulnerabilities found
```

`--skip-editable` is **not** the mechanism and cannot be: it does not compose with `--strict`,
which counts a skipped distribution as a collection failure and exits 1 on the very distribution it
was told to skip. That was PP's fork FP.1, taken with the tool in front of it, and it is why the
filter is a line-level exclusion of one name rather than a flag.

**And the gate itself says so, on this commit, in the pipeline.** Step 15 of the `gate` job —
`Security gate — pip-audit, strict`, the step that failed the `v2.1.0` tag run — is **success** in
this round's dispatch, and printed its own two lists before auditing: `--- the installed
environment ---`, `removed 1 line(s) naming the project under release`, `--- the third-party set
being audited ---`, then `No known vulnerabilities found`. The derived allowlist is printed before
it is used: `derived: [--ignore-vuln GHSA-5p2g-fcmc-qvqq --ignore-vuln GHSA-w3rx-r6r6-pgpr]`. The
same repair is in `ci.yml`'s two audits, and the CI run on this commit (**34646157837**) is
**success in all six jobs**.

**npm: clean at the floor the gate enforces.** Read by the `docs-audit` job's own logic —
`npm audit --json` over `docs/`, one advisory per object-valued `via` entry, keyed by GHSA id —
**three advisories**:

| advisory | package | npm severity | excepted | first patched |
|---|---|---|---|---|
| `GHSA-5p2g-fcmc-qvqq` | image-size | high | **yes** | none published |
| `GHSA-w3rx-r6r6-pgpr` | image-size | high | **yes** | none published |
| `GHSA-w5hq-g745-h8pq` | uuid | moderate | no | 11.1.1 |

The gate's blocking set is the high-or-critical ones that are not excepted, and that set is
**empty**: `advisories: 3; excepted and present: ['GHSA-5p2g-fcmc-qvqq', 'GHSA-w3rx-r6r6-pgpr'];
excepted and absent: []`. The bare `npm audit --audit-level=high` still exits **1** —
`20 vulnerabilities (3 moderate, 17 high)` — here and on the runner, and always will while either
`image-size` exception is outstanding; the step that decides is the one above, and the `docs-audit`
job is green on this commit. (**Corrected 2026-09-16:** the table and the two sentences after it
describe the lock as it stood on 2026-09-11, when `image-size` had published no fix. It has one
since 2026-09-14 — 2.0.3, with 2.0.4 the same day — and since 2026-09-16 the lock resolves 2.0.4
through an `overrides` entry in `docs/package.json` and both exception files are deleted. The
same derivation over the committed lock now reads `advisories: 1; excepted and present: [];
excepted and absent: []` — the `uuid` moderate alone — and the bare
`npm audit --audit-level=high` exits **0**, `17 moderate`, high 0, critical 0: "always will while
either `image-size` exception is outstanding" ended the day neither was. No code, lock, test or
CI change is outstanding. The table is kept as the reading this report took.)

**Open Dependabot alerts: three, and they are exactly the excepted pair plus one moderate.**
`gh api …/dependabot/alerts?state=open` → **3**: `#5` and `#4` `image-size` (high, both excepted,
no fix published) and `#2` `uuid` (moderate, below the gate's floor). Nothing open is a HIGH with
an available fix, and the set is identical to the baseline every prior attempt and both release
attempts recorded. (**Corrected 2026-09-16:** "no fix published" stopped being true on
2026-09-14, when `image-size` 2.0.3 shipped, and "both excepted" on 2026-09-16, when both
exception files were deleted and the tree took 2.0.4. The two alerts themselves still read open
on 2026-09-16: Dependabot reads the lock the remote holds, and this branch has not been pushed
since the change — the advisory range is `<= 2.0.2`, which 2.0.4 is outside. The set is kept as
the reading this report took.)

## 11. SBOM

The pipeline produces both SBOM formats in its `build` job: SPDX-JSON and CycloneDX-JSON from one
`anchore/sbom-action` (syft, pinned) run **over the clean-install environment** the previous step
built, plus a `cyclonedx-py` cross-check over that same environment. §46 asks for both formats
"where supported by tooling" and makes the SBOM a release artefact.

**Green on this commit, in this round's own dispatch.** The `workflow_dispatch` run of
`publish.yml` on `soif/1.0` (run
[34646168965](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/34646168965),
`head_sha` `78b9b4a0aa4899ff56ebcf553a65a34cd1c93d0c`, created 20:48:43Z, concluded 21:02:39Z
**success**) ran all four SBOM steps green and printed, from its own assertion step:
`SPDX: 19 packages. CycloneDX: 50 components. synapse-cdm at 2.1.1 in both, and in the
cross-check.`

Both documents were downloaded from the run (`gh run download 34646168965`) and re-counted here
rather than trusted:

* `synapse_cdm.spdx.json` → **SPDX-2.3, 19 packages**, with `synapse-cdm 2.1.1` present.
* `synapse_cdm.cdx.json` → **CycloneDX 1.7, 50 components** — 12 `library`, 32 `file`,
  6 `application` — with `synapse-cdm 2.1.1` a `library`, and **12 of 50** declaring a licence.
* **All six** `SHA256SUMS` entries re-derived locally from the downloaded bytes and compared, not
  just the two SBOMs: `d6297c30…` wheel, `8b6f0393…` sdist, `b2292bd2…` cdx, `04713810…` spdx,
  `aa7d680a…` `conformance-2.1.1.json`, `60012f69…` `evidence-2.1.1.tar.gz`. Every one equals the
  run's own entry. `SHA256SUMS` covers **six** artefacts and no more.

## 12. Build provenance

`publish.yml`'s `attest` job (round P7) takes Sigstore build provenance over the wheel, the sdist,
both SBOM files and the evidence archive, then runs `gh attestation verify` against each.
`id-token: write` and `attestations: write` are scoped to that job alone and to no other.
(**Corrected 2026-09-16:** true of `attestations: write`; `id-token: write` is also on the
`publish` job, which mints the PyPI Trusted Publishing token with it, and on `rc-build.yml`'s
`attest` job. The sentence is kept as the reading this report took.)

**Proven on this commit.** In run 34646168965 the `attest` job is **success** (21:02:08Z→21:02:38Z),
all seven steps: `Attestation created for 5 subjects`, published at
`https://github.com/Decent-Cybersecurity/synapsecommand-public/attestations/46964151`, and the
verification step opened five `verify` groups — `synapse_cdm-2.1.1-py3-none-any.whl`, the sdist,
`sbom/synapse_cdm.cdx.json`, `sbom/synapse_cdm.spdx.json` and `evidence-2.1.1.tar.gz` — under
`set -euo pipefail`, so the job's green is each verification's exit 0.

`rc-build.yml` (round P6), the other workflow that composes the same artefact set, still cannot be
dispatched at all until it is on the default branch: its first run is necessarily post-release,
which `SECURITY.md` records beside the sentence that assumed otherwise.

## 13. Release procedure

`publish.yml`, 1112 lines, **six jobs, one per §50 stage boundary**, each `needs:` the one before,
so the order is enforced by the dependency graph: `gate` (`:182`) → `build` (`:495`) → `attest`
(`:819`) → `publish` (`:889`) → `release` (`:941`) → `witness` (`:1027`). Conditions 1–4 of
`MIGRATIONS.md`'s "What a release requires" are the same text in a different job (1, 3 and the
annotated-tag check in `gate`; 2 and 4 in `build`, because both read `dist/`), and
`tests/test_cdm_trusted_publishing.py` holds them to that. Every `uses:` is a full commit SHA with
a version comment. `publish`, `release` and `witness` are each guarded by
`if: startsWith(github.ref, 'refs/tags/v')`, which is why a branch dispatch cannot upload.

**Two tags stand tagged-and-never-published, and both are recorded here because they are what this
qualification exists to answer.**

| tag | commit | instant | run | died at | why |
|---|---|---|---|---|---|
| `v2.1.0` | `b69a267e3ac7636c25cf878ef2b3cd5163b1b42a` | 2026-09-09T09:01:45Z (run created) | `34332384035` | `gate` **step 15 of 17**, `Security gate — pip-audit, strict` | `synapse-cdm: Dependency not found on PyPI and could not be audited: synapse-cdm (2.1.0)` — the audit asked the index about the version being released. Repaired by round PP. |
| `v2.1.1` | `4409115ba9f762868a08244b97a0a64e55643744` | 2026-09-10T07:59:24Z (tag pushed) | `34452755466` | `gate` **step 16 of 17**, `Security gate — CodeQL` | the step queried `…/code-scanning/analyses?ref=${GITHUB_REF}` — `refs/tags/v2.1.1` — and no workflow in this repository scans a tag ref. The commit HAD two analyses, on `refs/heads/main`, four minutes before the query. Repaired by round PQ. |

For each: `build`, `attest`, `publish`, `release` and `witness` were all skipped, nothing was
uploaded, no GitHub Release was created, `pending_deployments` was `0` so no approval hold ever
existed, and the index still serves 2.0.0. Neither tag is moved or deleted; the recovery is a
corrective **2.1.2** from this commit.

**This round's dispatch on the twice-repaired commit, stage by stage — every step of every job a
branch can reach is success, and no step of any job failed:**

| §50 stage | job | conclusion |
|---|---|---|
| gate — lint, suite, conformance, security gates, annotated-tag check | `gate` | **success**, 17 steps (Condition 3 and the annotated-tag check `skipped`: they are tag-only) |
| package build, clean install, package test, SBOM ×3, hash, Condition 4 | `build` | **success — all 18 steps** |
| Sigstore build provenance and its verification | `attest` | **success — 5 subjects created and verified** |
| PyPI upload / GitHub Release / witness | `publish`, `release`, `witness` | `skipped` — the tag guard |

Readings the run took of itself, quoted from its log:

* Lint (`ruff`, the narrowed rule set): `All checks passed!`
* Condition 1 — the suite: **5147 passed, 77 skipped** in 347.63s.
* Schemas: `CURRENT: schemas vs models at 2.1.0`. Manifests:
  `CURRENT: manifests vs 14 shipped adapters at manifest schema 1.2.0`.
* Conformance, as one artefact: **14 of 14 CONFORMANT**. Evidence:
  `COMPLETE: 39 fixture directories under §33`.
* Security gates: gitleaks `no leaks found`; **`pip-audit` `No known vulnerabilities found` with
  one line removed**; **CodeQL `analyses on 78b9b4a0…: 2` then `0 result(s), 0 blocking`** — the
  step that refused `v2.1.1`, now selecting on the commit.
* Condition 2 — `gates/wheel_install.py` on the runner: **13 checks, 0 failed**, slice
  **3116 passed, 7 skipped**.
* `twine check --strict` on the gated bytes: `PASSED` for the wheel and for the sdist.
* Package test: **14 adapters CONFORMANT from the installed wheel**.
* Condition 4's own re-run of the suite: **5147 passed, 77 skipped** in 266.11s.

**What this dispatch does not prove, stated here so no later reader mistakes it.** Gate step 16
passes on a **branch** ref both before round PQ's repair and after it — the query the old step made
was satisfiable for a branch and unsatisfiable for a tag — so a green branch dispatch is not a test
of the repair. It is a test of every other thing: the exact bytes PR will tag, gated, built,
installed clean, SBOM'd, hashed and attested. The pre-push proof of the repair is
`gates/release_ref_rehearsal.py` (section 17), and the release round runs it against `v2.1.2`
before the tag is pushed.

CI-side readings on this same commit: `ci.yml` run **34646157837 success** (six jobs — suite/gates/
manifests, conformance, evidence, gitleaks, supply-chain, docs-audit), `codeql.yml` run
**34646157784 success** (two languages, 0 results each). Both were triggered by the branch push
that carried this commit.

* Notes: `synapse release-notes` (`release_notes.py`, 387 lines) renders nine of §52's ten fields
  from the tree and **quotes** the tenth, *major changes*, from `RELEASE_NOTES.md` — refusing when
  that file's heading names another version. Condition 4 stays a person's.
* Witness: `.github/scripts/build_witness.py` builds §53's record in the `witness` job **after**
  the upload, from PyPI's JSON API and the Release API; `gates/witness_verify.py` re-derives every
  digest in it and exits non-zero on any disagreement. `releases/witness/` holds `README.md` and
  no record: a workflow does not commit, so the first record lands in the witness round after the
  release. (**Corrected 2026-09-16:** at the time of this report the verifier re-derived the PyPI
  digests, checked the Release's id and instant, and checked the SBOM, evidence and conformance
  digests for shape only; it re-derives those three, and the Release's `SHA256SUMS`, since this
  date. The sentence is kept as the reading this report took.)
* Main advancement: `VERSIONING.md` §5.1 and `MIGRATIONS.md`'s pipeline section carry the same
  commands — `git merge --ff-only soif/1.0`, then the annotated tag on `main`'s new tip. Round PR
  ran both twice, and the second fast-forward is why section 1 reads `main` at `4409115`.

## 14. Existing-adapter regressions

**All fourteen public adapters continue to work, and the CDM change is additive in the goldens as
well as in the schemas.** Derived this round by comparing every golden at `v2.0.0` against the same
file at this commit, leaf by leaf (`git show v2.0.0:<path>` versus `git show HEAD:<path>`, JSON
paths flattened and list indices normalised), and not carried from any earlier report:

| reading | value |
|---|---|
| goldens at `v2.0.0` / at HEAD | 538 / 538 |
| goldens added / removed | 0 / 0 |
| objects compared | 1308 |
| JSON paths **removed** | **0** |
| JSON values **moved** | **1** — `schema_version`, on all 1308 objects |
| JSON paths added | 11: `source.source_hash`, `source.format_name`, `source.format_version`, `source.observed_at`, `source.original_id`, `source.record_index`, `status`, `quality`, `residual` (1308 objects each); `position.vertical` (259) and `samples.position.vertical` (89) |

The two counts in that last row are per OBJECT, which is the figure comparable across reports.

`git diff --name-only v2.1.1..HEAD -- packages/cdm` → **one file**,
`packages/cdm/synapse_cdm/MIGRATIONS.md`: no golden, no model and no adapter has moved since the
newest tag, which is what a corrective release to the release machinery ought to look like.

Fixture verdicts: `gates/wheel_install.py` reports **1076** over the roster (14 adapters × 2 schema
modes), 0 failed, 13 checks 0 failed, manifest 1424 files, resources 14 adapters / 552 fixture
files; the conformance sweep reports fourteen CONFORMANT with zero FAIL (section 7).

## 15. Known limitations

Everything the campaign deferred, each with where it is recorded. None of these is a blocker;
blockers are section 20, and section 20 is empty.

1. **`v2.1.0` and `v2.1.1` are both tagged, both on `main`'s history, and the index still serves
   2.0.0.** Section 13 has the table: what each run did, the step it died at, and the round that
   repaired that step. No artefact was uploaded and no GitHub Release exists for either. Round PR's
   `## Stop` made a red job before the hold a STOP, and a pushed tag is never moved or deleted, so
   the recovery is a **corrective 2.1.2** from this commit.
2. **A branch dispatch cannot exercise the tag-only path.** Gate step 16 is green on a branch ref
   with the old code and with the new; the same was true of nothing else, which is why step 15's
   defect survived one release and step 16's survived two. The mitigation is
   `gates/release_ref_rehearsal.py`, which replays every ref-dependent step against a real tag
   before it is pushed, and whose coverage assertion fails if a new ref use appears uncovered.
3. **48 ruff `F` findings, and no mypy configuration** (round P7). Re-derived this round with
   ruff 0.16.6: **12** in `packages/cdm`, **3** in `gates/`, **33** in `tests/`. The workflow's own
   command, `ruff check --config packages/cdm/pyproject.toml packages/cdm gates tests`, prints
   `All checks passed!`: the configured rule set selects `E9`, which finds nothing, while `F` finds
   48 and fixing them means editing shipped modules. Widening the rule set is a round of its own.
4. **`ARCHITECTURE.md:487`'s one-workflow sentence is false** (five workflows exist). §7's job
   table is otherwise satisfied. (**Corrected 2026-09-16:** no longer false — §7 was rewritten on
   this date and `tests/test_cdm_architecture_docs.py` derives its inventory and its job table
   from `.github/workflows/`; section 2's correction of the same date has the detail. The
   limitation is kept as the reading this report took.)
5. **`evidence.available` is `false` on all fourteen** and `artifact_hashes` is empty. Both flip
   only when release evidence is generated from a release commit, attached to a Release and
   retrievable by a third party — the release round's, and a test asserts the declared set is
   exactly `{false}` today so the flip cannot happen silently.
6. **Four null `format.version`** (adsb, ais, pntmap, tak). Readings, not omissions: no document
   in the tree names the edition each was written against, and each manifest carries the
   limitation.
7. **L5 is declared by no adapter, and the eligibility inversion of section 6 stands** — the sweep
   computes L3 for the eleven bidirectional ones and L5 for the three ingest-only ones.
8. **The harness's `roundtrip` check is SKIP for all fourteen** — a structural comparison cannot
   compare non-JSON egress bytes. Every L4 claim therefore rests on a per-adapter byte-exact test
   named in the manifest.
9. **Checks E and M are SKIP for all fourteen; I for seven; N for two.** Correct SKIP semantics
   (spec §17: a non-applicable check is never PASS). `publish.yml`'s comment at the step that runs
   the sweep names E, I and M as the excluded set and omits N, which is excluded too — a comment
   one name short of the list beside it.
10. **The determinism/hash collision, still open.** `ARCHITECTURE.md` §4.4 says the determinism
    check hashes and §6.2 fixes sha256; `tests/test_cdm_boundary.py` forbids `hashlib` under
    `synapse_cdm/`. Check G compares canonical serialisations instead, and `evidence.py` is the one
    name the boundary gate allows, narrowed to it by name with two tests policing the allowance.
11. **The fourteen keep legacy residual parking** (`residual: legacy` ×14), by ruling: no golden was
    rewritten for placement.
12. **`defusedxml` is not a dependency**; an entity bomb is refused by libexpat and not by this
    package, which `SECURITY.md` states.
13. **`rc-build.yml` has never run**, and cannot until it is on the default branch.
14. **`gitleaks/gitleaks-action` stays declined** because it requires a paid licence for an
    organisation repository — the CI job runs the binary directly instead.
15. **`security-severity` on `actions` as a third CodeQL language** is available and not enabled;
    two languages are analysed.
16. **This report is not a page of the documentation site.** §57 fixes its path at `docs/`, and
    the site's content root is `docs/docs/`; the sidebar is autogenerated from that directory by
    each page's `sidebar_position`, so no `docs/*.md` report — including
    `docs/sc-oes-release-readiness-report.md`, the precedent — appears in it, and none is linked
    from any page under `docs/docs/`.
17. **A local apparatus directory reds five suite tests in the working tree only.** It is excluded
    at `.git/info/exclude`, so it is invisible to a clone and to every commit, and the tests that
    see it walk the filesystem rather than the git index. A fresh clone of this commit is **0
    failed** (section 17). (**Corrected 2026-09-16:** since this date the three modules those
    five tests live in — `test_cdm_changelog_claim.py`, `test_cdm_consumer_path.py` and
    `test_cdm_deploy_workflow.py` — enumerate `git ls-files` instead of walking the filesystem,
    and the directory is ignored by the tracked `.gitignore` rather than by `.git/info/exclude`
    alone, so a working tree that carries it reads **0 failed** in those modules too. The first
    sentence's mechanism is therefore the superseded one: `.git/info/exclude` does not travel with
    the repository, and since this date the rule is `rounds/` at `.gitignore:241`, with `.claude/`
    at `.gitignore:242` beside it, which every clone receives and
    `tests/test_cdm_pins.py` holds to those lines. The limitation is kept as the reading this
    report took.)
18. **Two advisories have no taken fix**: the `image-size` pair, HIGH, excepted because
    `first_patched_version` is `null` and npm's `latest` for that package is the installed version.
    The `uuid` moderate is below the floor the `docs-audit` gate enforces. (**Corrected
    2026-09-16:** no longer a limitation. `image-size` 2.0.3 and 2.0.4 were published on
    2026-09-14, the first carrying the fix, and npm's `latest` has read 2.0.4 since; the tree takes
    2.0.4 through `docs/package.json`'s `overrides`, `docs/package-lock.json` resolves it, and both
    exception files were deleted on 2026-09-16 on the trigger their own `upstream_status` named.
    `first_patched_version` is still `null` on GitHub's records — the advisories clear because
    their range `<= 2.0.2` excludes 2.0.4, not because anyone set it. No code, lock, test or CI
    change is outstanding; the item is kept as the reading this report took.)
19. **`docs/docs/security/supply-chain.mdx` under-describes the two pip-audit layers** as they
    stand after round PP. No test reads those sentences; PP's review named it and no round has been
    authorised to touch it since.
20. **The local environment was rebuilt on 2026-09-10** and this repository pins no lock file for
    it, so the rebuild is a re-resolution: `Python 3.14.7`, `pytest 9.1.1`, and `pip-audit`,
    `build`, `twine`, `ruff` and `cyclonedx-py` provisioned into a throwaway virtual environment
    beside it. Skip counts from this environment are therefore **not** comparable with any figure
    taken before that date; the binding invariant is the failure set, and it is named in section 17.
    (**Corrected 2026-09-16:** since this date that set is empty — the correction of the same
    date in section 17 says why — and the invariant is that it stays empty.)

## 16. Intentionally deferred work

The spec's own §2 non-goals, and what Part 1 deliberately left to Part 2:

* **No new adapter portfolio.** Spec §55: the release "does NOT claim the new adapter portfolio
  exists". **Fourteen adapters**, the same fourteen as 2.0.0, is what this arc ships — no adapter
  was added, removed, or had its translation changed to move a conformance verdict.
* **Part 2's formats** — GeoJSON, KML/KMZ, GeoPackage, AIXM 5.1 and the rest of §59's list — are
  not begun.
* **CRS names for projected sources**, **curved geometry** (arcs and circles by centre/radius),
  **altitude bands on a waypoint**, and **`GeometryCollection`**: named in P3's record with the
  format that will want each, and deliberately absent. An approximation would be data the source
  did not send.
* **`Timestamp` documentation-only change**: it still accepts the epoch instant.
* **No migration tooling.** Migration in this repository is documented rather than executable.
* **No certification programme.** A conformance verdict is evidence, not a certificate.

## 17. Test commands

Every command run for this report, in the order the sections use them. `<clone>` is a fresh
`git clone --no-local -b soif/1.0` of this commit, run on the same interpreter, which sits outside
it.

```bash
# 0  the clone
git clone --no-local -b soif/1.0 <repo> <clone>
# 1  unit + adapter tests
python -m pytest -q                                  # in <clone>, and in the working tree
# 2  conformance
synapse conformance run --all --require A,B,C,D,F,G,H,J,K,L,O --format json   # twice, then cmp
synapse conformance run --all --require A,B,C,D,E,F,G,H,J,K,L,N,O --format json  # the §17 SKIP proof
# 3  packaging
python -m build packages/cdm --outdir dist && twine check --strict dist/*
# 4  clean install
python gates/wheel_install.py
# 5  schema drift  (from the repository ROOT)
python -m synapse_cdm.schemas --check --out schemas
# 6  manifest validation
python -m synapse_cdm.manifests --check --out manifests
python -m pytest -q tests/test_cdm_manifests.py
# 7  evidence
synapse evidence provenance
synapse evidence generate --all --out ev1 && synapse evidence generate --all --out ev2  # then diff
synapse evidence verify ev1/*/*/evidence.json
synapse evidence badges                              # from a directory with no record: exits 2
# 8  security
gitleaks git --log-opts "origin/main..HEAD" --redact --no-banner
gh api repos/<owner>/<repo>/code-scanning/analyses/<id> -H 'Accept: application/sarif+json' \
  | python gates/codeql_gate.py /dev/stdin           # both languages of this commit's run
gh api "repos/<owner>/<repo>/code-scanning/alerts?ref=refs/heads/soif/1.0&state=open"
python -m pytest -q -k "no_network or network"
# 9  dependencies — the layer round PP repaired, both halves
python gates/codeql_gate.py --emit-pip-audit-ignores
pip list --format=freeze > all.txt
pip-audit --strict $(… ignores) -r all.txt                       # exit 1, by design
grep -v -E '^synapse[-_]cdm==' all.txt > frozen.txt
pip-audit --strict $(… ignores) -r frozen.txt                    # exit 0
npm audit --prefix docs --audit-level=high           # for the log; its status is not the verdict
npm audit --prefix docs --json                       # the verdict, by the docs-audit job's logic
gh api repos/<owner>/<repo>/dependabot/alerts?state=open
# 10 SBOM and provenance
gh workflow run publish.yml --ref soif/1.0 && gh run watch <run>
gh run download <run> && shasum -a 256 <every artefact> # against the run's own SHA256SUMS
# 11 documentation
cd <clone>/docs && npm ci && npm run build
# 12 the pipeline itself
gh run view <run> --json jobs                        # every step of every job
gh api repos/<owner>/<repo>/actions/jobs/<job>/logs  # the lines each gate printed
# 13 the ref-dependent steps, before any tag is pushed
python gates/release_ref_rehearsal.py --tag v2.1.1 --commit 4409115ba9f762868a08244b97a0a64e55643744
# 14 lint, for section 15
ruff check --config packages/cdm/pyproject.toml packages/cdm gates tests
ruff check --select F --config packages/cdm/pyproject.toml packages/cdm gates tests
```

Suite figures, at the commit of section 18: **fresh clone → 0 failed, 5148 passed, 76 skipped**
(158.67s), collection 5224. The clone's is the citable figure.

The working tree's run of the same suite reads **5 failed, 5144 passed, 75 skipped** (170.65s), and
both reconcile to the same collection of 5224. The five failures are in three modules —
`test_cdm_changelog_claim.py`'s sweep for the retired copy-claim about the changelog page (its id
is described rather than quoted: the id itself carries the pairing that check bans, and this
document is inside the sweep, so `MIGRATIONS.md`'s elision of its own pending-arc heading token is
followed here),
`test_cdm_consumer_path.py` ×3 and
`test_cdm_deploy_workflow.py::test_the_site_list_is_exactly_the_files_that_state_the_mechanism` —
every one of them naming a file in the local apparatus directory of limitation 17 and no tracked
file. **The binding invariant is that failure set: those five and no sixth.** The pass/skip
difference between the two runs is the same apparatus plus the virtual environment sitting inside
the tree and outside the clone, and neither skip count is comparable with a figure taken before the
2026-09-10 environment rebuild (limitation 20). (**Corrected 2026-09-16:** the mechanism behind
those five failures is gone since this date, and the in-tree failure set is empty; the second
correction below has the reading. The paragraph is kept as the reading this report took.)

**Correction, 2026-09-11, appended by the round that repairs this file.** The paragraph above was
true of the commit section 18 names and was NOT true of the commit that first carried this report.
That commit quoted whole the id of the check the paragraph describes, and the id itself carries the
pairing that check bans — so this report became the one TRACKED offender against it, at this file's
line 621 as it then stood. Measured, not inferred: a fresh clone of that commit read **1 failed,
5147 passed, 76 skipped** with `docs/soif-part1-release-readiness.md:621` the whole offender list,
`git log -S` put the pairing in that commit and in no earlier one, and the push run 34649439341 was
red on its `Suite, gates and manifests` job for that line alone. The sentence "and no tracked file"
above is corrected to read: no tracked file other than this one, and only until this repair. The
line is now narrowed to describe the check instead of quoting it, and the sweep over the tracked
tree is empty again; the in-tree run still reports the failure, because the apparatus directory of
limitation 17 is untracked yet sits inside the repository and inside the sweep. (**Corrected
2026-09-16:** it no longer does; the correction below says why.)

**Correction, 2026-09-16, appended by the audit that repaired the sweeps.** Both paragraphs above
describe a mechanism that no longer exists. Since this date the three modules that carried the
five failures — `test_cdm_changelog_claim.py`, `test_cdm_consumer_path.py` and
`test_cdm_deploy_workflow.py` — enumerate `git ls-files` rather than walking the filesystem behind
a hand-written skip set, as the repository's other sweep modules already did; and the apparatus
directory of limitation 17 is ignored by the tracked `.gitignore` rather than by
`.git/info/exclude` alone, so the exclusion travels with the repository instead of with one
checkout. Measured on the working tree that still carries the directory: those three modules read
**33 passed, 0 failed**, and `git check-ignore -v` on a file inside it names the `.gitignore` line
rather than the local exclude file. The in-tree failure set is therefore **empty**, and the
binding invariant since this date is that it stays empty — "those five and no sixth" is the
reading of the commit section 18 names, kept as taken. No §56 figure, no gate and no schema moves
with this correction; the clone figure above stands.

**The ref-dependent steps, rehearsed against a real tag.** `gates/release_ref_rehearsal.py`
(484 lines, round PQ) replays each step of `publish.yml` whose behaviour depends on the ref, against
a tag and the live API, before that tag is pushed. Against `v2.1.1` and `4409115b…` — the tag the
pipeline refused on 2026-09-10 — it runs **7 checks, 0 failed, exit 0**:

```text
PASS  tag guard           v2.1.1 satisfies startsWith(github.ref, 'refs/tags/v')
PASS  condition 3         tag=v2.1.1  PACKAGE_VERSION=2.1.1
PASS  annotated tag       v2.1.1 is a tag object 68d3a3c4
PASS  codeql gate         analyses on 4409115b…: 2 (1753266107, 1753264364); 0 result(s), 0 blocking
PASS  version sites       5 site(s) derive ${GITHUB_REF_NAME#v}; v2.1.1[1:] == 2.1.1
PASS  release name free   no GitHub Release is named v2.1.1 yet
PASS  ref use coverage    22 ref use(s) over 14 covered-use entries, 0 uncovered
```

That run is the proof of the repair, because it asks the API the question the tag run asked and
gets the answer the tag run could not. Run against a tag that does not exist yet
(`--tag v2.1.2 --commit 78b9b4a0…`) the module stops at its second check —
`condition 3: v2.1.2 points at a tree whose PACKAGE_VERSION is 2.1.1` — and says `the tag is still
local; do NOT push it`. That red is expected at qualification time and is not a blocker: the
version moves in the release round, with the tag, and the release round's own mandatory act is to
run this module again, green, before it pushes.

Documentation check (§56's last item, F8.3 = build only): `npm ci` then `npm run build` in the
fresh clone → `npm ci` exit 0 (1297 packages added from the committed lock, 1298 audited), then
**`[SUCCESS] Generated static files in "build".`, exit 0**, with the `prebuild` schema generator
reporting `0 written, 9 already current (9 files from ../schemas)`.

## 18. Commit

This report describes **`78b9b4a0aa4899ff56ebcf553a65a34cd1c93d0c`** — round PQ's commit and the tip
of `soif/1.0`, pushed to `origin/soif/1.0` at 2026-09-11T20:48:34Z (`f2d1c4a..78b9b4a`, a
fast-forward, no force, no tags) so that the pipeline could be dispatched at the exact bytes this
report certifies. `origin/main` is at `4409115ba9f762868a08244b97a0a64e55643744`;
`git merge-base HEAD origin/main` is that same commit, so a fast-forward is available. The tag
`v2.1.1` names `4409115` and does **not** contain this commit:
`git merge-base --is-ancestor 78b9b4a v2.1.1` exits 1.

The commit that carries **this file** is the round-P8 commit immediately after it, whose subject
begins `SOIF P8`. Its hash is deliberately not written here: a hash cannot name the commit that
carries it, and a number written before the commit exists is a number nobody re-derived.

**Re-qualification, 2026-09-17.** This report also describes **`2baf6fb0d8434e75c109791bbd1e9b70c5d8c27b`** — the
tip of `soif/1.0` at the end of the audit of 2026-09-16/17, twenty-eight commits after `v2.1.2`,
every one pushed to `origin/soif/1.0` and none to `main`. `origin/main` is at
`41f2141822c3d15d89b531c8f936a56e7209baa2`, the 2.1.2 witness commit; `git merge-base HEAD
origin/main` is that same commit, so a fast-forward is available. The tag `v2.1.2` names `5ab80f5`
and does **not** contain this commit. The commit that carries this re-qualification is the one
immediately after it, whose subject begins `Audit readiness`; the release transition is the one
after that, and the tag that names 2.2.0 contains all three.

**Re-qualification, 2026-09-20, the 3.0.0 release commit.** This report also describes the audit
remediation's release commit on `remediation/audit-c3f70c5` — the commit that carries this
paragraph, whose subject begins `Release 3.0.0` and whose parent is
`5a345dd` (the F01–F09 remediation commit). Its hash is deliberately not written here, for the
reason the paragraph above gives. The tag that names 3.0.0 is to be placed on it and contains it
and every commit named above.

**Re-qualification, 2026-09-20, the 3.0.1 corrective release commit.** `v3.0.0` was placed on
`ca445c6` — the CodeQL fix on `main`, which contains the release commit above — and pushed, and
its `Release` run refused it in the build job at condition 4: the environment that job built
around its second run of the suite, not the tree; `MIGRATIONS.md`'s 3.0.1 section is the record.
This report also describes the corrective release commit on `main`, whose subject begins
`Release 3.0.1`; its hash is deliberately not written here, for the reason the paragraph above
gives. The tag that names 3.0.1 is to be placed on it and contains every commit named above.

**Re-qualification, 2026-09-21, the 3.1.0 release commit.** `v3.0.1` was placed on `89d2c70`
and published (`PUBLICATION.md` entry 21). This report also describes the adapter expansion's
arc on `main` — `3c359f7` (phases 0 to 7, adapters #16 to #20) and
**`c4caab5bfd33b29aadbe954763e8b55f62658534`** (the AIXM 24:00:00 reading), the tip of `main` at
the time of writing, on which `CI` run 35591088608 (a `push` event, 2026-09-21T10:53:00Z) read
`success` on all eleven jobs: the suite, gates and manifests on Python 3.11, 3.12, 3.13 and
3.14; lint; the wheel gate; the conformance sweep; evidence records, provenance and badges;
gitleaks over the reachable history; pip-audit over the environment and the wheel's closure; and
`npm audit` over `docs/`. The release commit itself sits on `soif/release-3.1.0`, a branch created
from that tip; its subject begins `Release 3.1.0` and its hash is deliberately not written here,
for the reason the paragraph above gives. The tag that names 3.1.0 is to be placed on it after
`main` is fast-forwarded to it, and contains every commit named in this paragraph.

**Re-qualification, 2026-09-21, the 3.1.1 corrective release commit.** `v3.1.0` was placed on
**`328737d26fd0adc39878310b902c4d7bdbb14204`** — the 3.1.0 release commit above, `main`'s tip —
and pushed, and its `Release` run 35640088433 refused it in the build job at the package test:
the conformance sweep run from the installed wheel with check J still required, where the gate
job's sweep on the same commit holds J per adapter and had passed; `MIGRATIONS.md`'s 3.1.1
section is the record and `PUBLICATION.md` entry 22 is the burned tag's. This report also
describes the corrective release commit on `soif/release-3.1.1`, a branch created from that tip,
whose subject begins `Release 3.1.1`; its hash is deliberately not written here, for the reason
the paragraph above gives. The tag that names 3.1.1 is to be placed on it after `main` is
fast-forwarded to it, and contains every commit named above.

**Re-qualification, 2026-10-06, the 3.2.0 release commit.** `v3.1.1` was placed on `184a1e3`
and published (`PUBLICATION.md` entry 23). This report also describes the DIS 7 arc on
`soif/dis7-1.0`, seven commits after `c4bba1b` (`main`'s tip, the 3.1.1 witness commit) and none
on `main`: `b7ac176dcec54ec70f79e8232ef836381080d072` (WP1a, the contract freeze),
`179cb49fdebe12f2fde2c8b8b0669b56119c7d59` (WP1b, the SDK freeze),
`1c4f83b6dc1bd45be625297e4055b98db2b68908` (WP2, the codec),
`0407e31f81a827c2212663051271c589daa4c6e7` (WP3, time, identity and projection),
`9ed9aceec07e27c78119bc95abf88f944664c7a9` (WP4 to WP6, the adapter, its command and the roster),
`f9343529d347e67dcace24bdcd3905f7e448f6b2` (WP7, the review follow-up) and
**`6fe32fb847d40702240f61ef3da858a0138bc388`** (WP8, the F-39 fix and the docs audit), the tip of
that branch at the time of writing, on which `CI` run 37383304553 (a `push` event,
2026-10-05T22:34:12Z) read `success` on all eleven jobs — the suite, gates and manifests on Python
3.11, 3.12, 3.13 and 3.14; lint; the wheel gate; the conformance sweep; evidence records,
provenance and badges; gitleaks; pip-audit; and `npm audit` over `docs/` — and `CodeQL` run
37383304435 succeeded. `git merge-base --is-ancestor c4bba1b 6fe32fb` exits 0, so `main` can be
fast-forwarded to it. The release commit itself sits on `soif/release-3.2.0`, a
branch created from that tip; its subject begins `Release 3.2.0` and its hash is deliberately not
written here, for the reason the paragraph above gives. The tag that names 3.2.0 is to be placed
on it after `main` is fast-forwarded to it, and contains every commit named in this paragraph.

**Re-qualification, 2026-10-06, the docs audit at the release.** The release commit exists now:
**`12f0a3e88277f0ef35c2ad5a0a36617251724249`** (`Release 3.2.0`), pushed on `soif/release-3.2.0`.
On it `CI` run 37425184014 read the four suite, gates and manifests jobs red on the nine
tag-conditional tests only, nine failed in each, and the job `npm audit over docs/` red on five
high or critical advisories that the GitHub advisory database reviewed between
2026-10-05T22:49Z and 2026-10-05T23:31Z, after run 37383304553's audit job had passed:
`GHSA-85c8-ppgw-ccpr` and `GHSA-5gmw-xhrv-c9v3` (`tinypool`), `GHSA-jqcg-44mw-7w3h` (`proxy-addr`),
`GHSA-vc2v-76pw-4v95` (`compression`) and `GHSA-68fv-2mgg-jv7q` (`source-map-js`); `CodeQL` run
37425183962 on the same commit succeeded. So the sentence above that places the tag on the release
commit is corrected by this one: on the maintainer's answer of 2026-10-06, the tag that names
3.2.0 is to be placed on the commit that carries this paragraph, one after the release commit,
which adds the four `overrides` floors that clear those advisories and corrects the texts that
called the audit clear (`MIGRATIONS.md`'s 3.2.0 section, the paragraph that begins THE DOCS AUDIT
AT THE RELEASE); that tag contains every commit named in this section. The release commit is not
rewritten, and its hash is written here because it is no longer the commit that carries this file.

**Re-qualification, 2026-10-07, the 3.3.0 release commit.** `v3.2.0` was placed on `298ed9b`
and published (`PUBLICATION.md` entry 24). `main` then moved twice by fast-forward, through the
3.2.0 witness round **`00f2c91c4045c810a9cabe72bdbaf18350c20534`** and the dependency unit
**`6bc4805c2a200bec326359ec064e47480586d62d`**, the five Dependabot proposals landed by hand as
one signed-off commit, which is the tip of `main` and of `origin/main` at the time of writing.
This report also describes the TacticalAPI arc on `soif/tacticalapi-1.0`, one commit after
`6bc4805` and none on `main`: **`d5e19ae4e14ff49e58d1d183bd783e5f66aee54a`** (the landing of
`tacticalapi`, the roster twenty to twenty-one), the tip of that branch at the time of writing, on
which `CI` run 37609462483 (a `push` event, 2026-10-07T10:45:07Z) read `success` on all eleven
jobs — the suite, gates and manifests on Python 3.11, 3.12, 3.13 and 3.14; lint; the wheel gate;
the conformance sweep; evidence records, provenance and badges; gitleaks; pip-audit; and
`npm audit` over `docs/` — and `CodeQL` run 37609462487 succeeded.
`git merge-base --is-ancestor 6bc4805 d5e19ae` exits 0, so `main` can be fast-forwarded to it.
The release commit itself sits on `soif/release-3.3.0`, a branch created from that tip; its
subject begins `Release 3.3.0` and its hash is deliberately not written here, for the reason the
paragraph above gives. The tag that names 3.3.0 is to be placed on it after `main` is
fast-forwarded to it, and contains every commit named in this paragraph.

**Re-qualification, 2026-10-11, the 3.4.0 release commit.** `v3.3.0` was placed on
**`e3acf780bb25bcb4649b15c100445a25f961a2fa`** and published (`PUBLICATION.md` entry 25). `main`
then moved twice by fast-forward, through the 3.3.0 witness round
**`a476f74f07e33603f022d780433c32b7160915ae`** and the docs-deploy commit
**`6a620be773717842911a534d8ce0dca306f39ec8`**, which is the tip of `main` and of `origin/main` at
the time of writing. This report also describes the Link 16 gateway arc on `soif/link16-1.0`, two
commits after `6a620be` and none on `main`: **`416d22097339e5324d511d8f0b867028288b9c52`** (the
landing of `link16_gateway` and of the CDM 3.1.0 members, the roster twenty-one to twenty-two), on
which `CI` run 38094348851 read `success` and `CodeQL` run 38094348895 succeeded, and
**`49ad0ff480d647f7cc0cb358bd7bfbfe412a43d9`** (the landing of the sibling distribution
`synapse-link16-bridge`), the tip of that branch at the time of writing, on which `CI` run
38108491948 (a `push` event, 2026-10-11T03:28:29Z) read `success` on all eleven jobs — the
suite, gates and manifests on Python 3.11, 3.12, 3.13 and 3.14; lint; the wheel gate; the
conformance sweep; evidence records, provenance and badges; gitleaks; pip-audit; and `npm audit`
over `docs/` — the bridge's own workflow, `Gateway bridge package` run 38108491977,
read `success` on Python 3.11, 3.12, 3.13 and 3.14, and `CodeQL` run 38108491939 succeeded.
`git merge-base --is-ancestor 6a620be 49ad0ff` exits 0, so `main` can be fast-forwarded to it.
The release commit itself sits on `soif/release-3.4.0`, a branch created from that tip; its
subject begins `Release 3.4.0` and its hash is deliberately not written here, for the reason the
section's first paragraph gives. The tag that names 3.4.0 is to be placed on it after `main`
is fast-forwarded to it, and contains every commit named in this paragraph.

**Re-qualification, 2026-10-16, the 3.5.0 release commit.** `v3.4.0` was placed on
**`af4c21a4e11762613c8d7a90e62022caa4d4ebab`** and published (`PUBLICATION.md` entry 26). `main`
then moved twice by fast-forward, through the 3.4.0 witness round
**`75868e568832b37cbfce317208e4b6888ab14f84`** and the docs-deploy commit
**`2b37453862854e6a083b48388eb9a6c3400bddc5`**, which is the tip of `main` and of `origin/main` at
the time of writing. This report also describes the NYC observation arc, replayed onto that tip as
one commit on `soif/nyc-observations-r2` and none on `main`:
**`9a65a54052c940702c221438c36f77b28b03a9e8`** (the CDM 3.2.0 carrier with its number untyped, the
observation contracts and `synapse-decode`, and the adapter modules `readsb_trace` to
`airnow_hourly`, the roster twenty-two to twenty-seven), the tip of that branch at the time of
writing. On it `CI` run 38976967421 (a `push` event) read `success` on ten of its eleven jobs — the
suite, gates and manifests on Python 3.11, 3.12, 3.13 and 3.14; lint; the conformance sweep;
evidence records, provenance and badges; gitleaks; pip-audit; and `npm audit` over `docs/` — and
`failure` on the wheel gate, whose slice, run against the installed package without the bytecode
setting the suites use, failed the observation adapters' builder-check tests on bytecode their
own session had left beside the builders: a defect of the test helper and not of the package,
repaired in the release commit, where the helper refuses only bytecode its own `--check` run
writes. `CodeQL` run 38976967508 succeeded on both languages, and the bridge's own workflow,
`Gateway bridge package` run 38976967354, read `success` on Python 3.11, 3.12, 3.13 and 3.14.
`git merge-base --is-ancestor 2b37453 9a65a54` exits 0, so `main` can be fast-forwarded to it.
The release commit itself sits on `soif/release-3.5.0`, a branch created from that tip; its
subject begins `Release 3.5.0` and its hash is deliberately not written here, for the reason the
section's first paragraph gives. The tag that names 3.5.0 is to be placed on it after `main`
is fast-forwarded to it, and contains every commit named in this paragraph.

**Re-qualification, 2026-10-18, the 3.6.0 release commit.** `v3.5.0` was placed on
**`da2e197d9c0612322ed9763e29f3ea4e2fa70132`** and published (`PUBLICATION.md` entry 27). `main`
then moved twice by fast-forward, through the 3.5.0 witness round
**`21630a492c9a7fc7692a8a59be4ba2ea73dfbfac`** and the docs-deploy commit
**`d695f5635b8ada3bf19a875e6d6e3157b20cdd43`**, which is the tip of `main` and of `origin/main` at
the time of writing. This report also describes the raster half of the NYC observation arc, landed
on that tip as one commit on `soif/nyc-observations-3.6` and none on `main`:
**`dc247ce25be95418559066cafdbfa11a3307a5e6`** (the adapter modules `grib2`, `cog` and `iem_n0q`
with the codec `raster_codec` and their `synapse-decode` rows, the roster twenty-seven to thirty,
the number untyped), the tip of that branch at the time of writing. On it `CI` run 39133076234 (a
`push` event) read `success` on all eleven of its jobs — the suite, gates and manifests on Python
3.11, 3.12, 3.13 and 3.14; lint; the conformance sweep; evidence records, provenance and badges;
gitleaks; pip-audit; `npm audit` over `docs/`; and the wheel gate — so no job was red, the
tag-conditional set included, which reads green on a tree whose `PACKAGE_VERSION`, 3.5.0 there, a
tag already names. `CodeQL` run 39133076223 succeeded on both languages, and the bridge's own
workflow, `Gateway bridge package` run 39133076213, read `success` on Python 3.11, 3.12, 3.13 and
3.14. `git merge-base --is-ancestor d695f56 dc247ce` exits 0, so `main` can be fast-forwarded to
it. The release commit itself sits on `soif/release-3.6.0`, a branch created from that tip; its
subject begins `Release 3.6.0` and its hash is deliberately not written here, for the reason the
section's first paragraph gives. The tag that names 3.6.0 is to be placed on it after `main`
is fast-forwarded to it, and contains every commit named in this paragraph.

**Re-qualification, 2026-10-24, the 3.7.0 release commit.** `v3.6.0` was placed on
**`4aee3f67`** and published (`PUBLICATION.md` entry 28). `main` then moved twice by
fast-forward, through the 3.6.0 witness round **`a81bf5a`** and the docs-deploy commit
**`9d6310f`**, which is the tip of `main` and of `origin/main` at the time of writing. This report
also describes the HIGH NORTH landing, landed on that tip as two commits on
`soif/highnorth-adapters` and none on `main`: **`f0cdd0c`** (the adapter modules
`barentswatch_hais` and `frost_observations` with their fixture sets, the roster thirty to
thirty-two, the number untyped) and **`7ec7273`** (the docs lockfile's three high npm advisories
moved to their patched versions, nothing under `packages/` touched), the tip of that branch at the
time of writing. On it `CI` run 40103450994 (a `push` event) read `success` on all 11 of its
jobs — the suite, gates and manifests on Python 3.11, 3.12, 3.13 and 3.14; lint; the conformance
sweep; evidence records, provenance and badges; gitleaks; pip-audit; `npm audit` over `docs/`; and
the wheel gate — so no job was red, the tag-conditional set included, which reads green on a tree
whose `PACKAGE_VERSION`, 3.6.0 there, a tag already names. `CodeQL` run 40103451016 succeeded on
both languages, and the bridge's own workflow, `Gateway bridge package` run 40103451028, read
`success` on Python 3.11, 3.12, 3.13 and 3.14. `git merge-base --is-ancestor 9d6310f 7ec7273` exits
0, so `main` can be fast-forwarded to it. The release commit itself sits on `soif/release-3.7.0`, a
branch created from that tip; its subject begins `Release 3.7.0` and its hash is deliberately not
written here, for the reason the section's first paragraph gives. The tag that names 3.7.0 is to
be placed on it after `main` is fast-forwarded to it, and contains every commit named in this
paragraph.

**Re-qualification, 2026-10-25, the 3.8.0 release commit.** `v3.7.0` was placed on
**`d0b7030`** and published (`PUBLICATION.md` entry 29). `main` then moved three times by
fast-forward, through the 3.7.0 witness round **`823c409`**, the docs-deploy commit **`27a4f89`**
and **`58571db`** (the `synapse-decode` rows of `barentswatch_hais` and `frost_observations` and the
`--element-table` context file, the number untyped), which is the tip of `main` and of
`origin/main` at the time of writing. This report also describes the CESMO internal-contract
landing, landed on that tip as one commit on `soif/cesmo-internal` and none on `main`:
**`b967f5d`** (the adapter module `cesmo_internal` with its contract module and fixture set, its
`synapse-decode` row and the conformance suite's parked `residual`, the roster thirty-two to
thirty-three, the number untyped), the tip of that branch at the time of writing. On it `CI` run
40164892239 (a `push` event) read `success` on all 11 of its jobs — the suite, gates and manifests
on Python 3.11, 3.12, 3.13 and 3.14; lint; the conformance sweep; evidence records, provenance and
badges; gitleaks; pip-audit; `npm audit` over `docs/`; and the wheel gate — so no job was red, the
tag-conditional set included, which reads green on a tree whose `PACKAGE_VERSION`, 3.7.0 there, a
tag already names. `CodeQL` run 40164892156 succeeded on both languages, and the bridge's own
workflow, `Gateway bridge package` run 40164892158, read `success` on Python 3.11, 3.12, 3.13 and
3.14. `git merge-base --is-ancestor 58571db b967f5d` exits 0, so `main` can be fast-forwarded to
it. The release commit itself sits on `soif/release-3.8.0`, a branch created from that tip; its
subject begins `Release 3.8.0` and its hash is deliberately not written here, for the reason the
section's first paragraph gives. The tag that names 3.8.0 is to be placed on it after `main` is
fast-forwarded to it, and contains every commit named in this paragraph.

**Re-qualification, 2026-10-25, the 3.9.0 release commit.** `v3.8.0` was placed on
**`c567cfa`** and published (`PUBLICATION.md` entry 30). `main` then moved twice by fast-forward,
through the 3.8.0 witness round **`0d4cf0e`** and the 3.8.0 docs-deploy commit **`10af73f`**,
which is the tip of `main` and of `origin/main` at the time of writing. This report also describes
the STANAG 4559 translators' landing, landed on that tip as one commit and none on `main`:
**`e875280`** (the adapter modules `stanag4559_catalog`, `stanag4559_stream` and
`stanag4559_workflow` with their shared module `stanag4559_common`, the record module `isr_record`
and its packaged contract, and their three fixture sets, the roster thirty-three to thirty-six,
the number untyped), its full hash `e8752809951971bf0d0ddc5a0cdef7ec1b77776f`, the tip of the
remote branch `soif/release-3.9.0` at the time of writing. It is the third form of one landing.
`c8487c1`, the landing as first pushed on `soif/stanag4559-1.0`, read `success` on 10 of the 11
jobs of `CI` run 40189991185 and `failure` on gitleaks, whose nine `generic-api-key` findings were
the nine `object_key` lines of the specification bundle's fixture manifest — base64url identities
of synthetic test strings beside a field named `key`, not credentials — and `.gitleaks.toml` admits
no allowlist; so, by the run lead's ruling of this date, the manifest is no longer carried (its
SHA-256 is pinned in each fixture set's `spec/stanag4559_pin.json` and its values are the literals
of `tests/stanag4559_support.py`), and the commit was amended with nothing else changed into
`e01b9e1`, whose `CI` run 40195350013 read `success` on all 11 jobs, gitleaks included, as did its
`CodeQL` run 40195350028 and its bridge run 40195350014. `main` then took the docs-deploy commit,
so `e01b9e1` was rebased onto `10af73f` with nothing changed (`git range-diff` reads it equal) into
`e875280`, pushed as the remote branch `soif/release-3.9.0`, `soif/stanag4559-1.0` staying at
`e01b9e1`. On
`e875280` `CI` run 40198811543 (a `push` event) read `success` on all 11 of its jobs — the suite,
gates and manifests on Python 3.11, 3.12, 3.13 and 3.14; lint; the conformance sweep; evidence
records, provenance and badges; gitleaks, the same scanner, 8.30.1, which run locally with the
repository's configuration over the commit's whole history reads no leak; pip-audit; `npm audit`
over `docs/`; and the wheel gate — so no job was red, the tag-conditional set included, which reads
green on a tree whose `PACKAGE_VERSION`, 3.8.0 there, a tag already names. `CodeQL` run 40198811626
succeeded on both languages, and the bridge's own workflow, `Gateway bridge package` run 40198811537,
read `success` on Python 3.11, 3.12, 3.13 and 3.14. `git merge-base --is-ancestor 10af73f e875280`
exits 0, so `main` can be fast-forwarded to it. The release commit itself sits on
`soif/release-3.9.0`, on that tip; its subject begins `Release 3.9.0` and its hash is deliberately
not written here, for the reason the section's first paragraph gives. The tag that names 3.9.0 is
to be placed on it after `main` is fast-forwarded to it, and contains every commit named in this
paragraph but `c8487c1` and `e01b9e1`, the two earlier forms of the landing, which are named by
their short hashes only.

**Re-qualification, 2026-10-26, the 3.9.1 release commit.** `v3.9.0` was placed on **`d870288`** and
published (`PUBLICATION.md` entry 31). `main` then moved once by fast-forward, through the 3.9.0
witness round **`9c0f1d7`**, which is the tip of `main` and of `origin/main` at the time of writing.
This report also describes the HLA observer's landing, landed on that tip as two commits and none on
`main`: **`36086bb5db88e6679812c6548bdbcc503b6e854f`** (the sibling distribution `synapse-hla` 1.0.0
under `packages/hla/`, outside the adapter registry and outside the `synapse-cdm` wheel, the two
roots and two rows it adds to the root tests, a paragraph of `ARCHITECTURE.md`, a scope note in
`SECURITY.md`, one sentence of the boundary page and the migration notes' landing paragraph) and the
landing fix on top of it, **`173f5a6257bc5a30ae902b957d608c1d99961c42`**, the tip of the remote
branch `soif/hla-1.0-main` at the time of writing. On `36086bb` `CI` run 40284480830 (a `push`
event) read `success` on all 11 of its jobs — the suite, gates and manifests on Python 3.11, 3.12,
3.13 and 3.14; lint; the conformance sweep; evidence records, provenance and badges; gitleaks;
pip-audit; `npm audit` over `docs/`; and the wheel gate; `Gateway bridge package` run 40284480913
read `success` on Python 3.11, 3.12, 3.13 and 3.14; and `CodeQL` run 40284481088 read `success` on
`javascript-typescript` and `failure` on `python`, whose gate step, `gates/codeql_gate.py`, read 4
results, 4 blocking at security-severity 7.5 — `py/redos`, two at each of
`packages/hla/tests/test_hla_native_sources.py` lines 190 and 193, where two `re.findall` patterns
of that test module repeated the alternation `(?:[^()]|\n)*`, whose two branches both match a
newline. The landing fix writes the four of them `[^()]*`, which matches the same text (10
declarations and 141 bodies of the file the test reads, before and after), and regenerates the
sibling's evidence pair under `packages/hla/docs/evidence/` for that tree, because the evidence
report's source digest covers the test files; nothing outside `packages/hla/` moves in it. On
`173f5a6` `CI` run 40298966274 (a `push` event) read `success` on all 11 of its jobs, `CodeQL` run
40298966402 read `success` on both languages, its gate step reading 0 results, 0 blocking, and the
bridge run 40298966195 read `success` on Python 3.11, 3.12, 3.13 and 3.14 — so no job is red on the
landing's tip, the tag-conditional set included, which reads green on a tree whose
`PACKAGE_VERSION`, 3.9.0 there, a tag already names. On the release tree without its tag that set is
two tests, the readiness report's empty-blocked-list test
(`tests/test_cdm_readiness.py::test_an_empty_blocked_list_means_the_tree_is_release_ready_and_not_that_it_was_released`)
and the rehearsal plan's own
(`tests/test_cdm_release_ref_rehearsal.py::test_every_check_in_the_plan_is_reachable_and_named_once`),
the bump tests and the availability test being green there. `git merge-base --is-ancestor 9c0f1d7
173f5a6` exits 0, so `main` can be fast-forwarded to it. The release commit itself sits on
`soif/release-3.9.1`, on that tip; its subject begins `Release 3.9.1` and its hash is deliberately
not written here, for the reason the section's first paragraph gives. The tag that names 3.9.1 is to
be placed on it after `main` is fast-forwarded to it, and contains every commit named in this
paragraph.

**Re-qualification, 2026-12-25, the 3.10.0 release commit.** `v3.9.1` was placed on **`551afa6`** and
published (`PUBLICATION.md` entry 32). `main` then moved by fast-forward through twelve commits, the
last of them the tip of `main` and of `origin/main` at the time of writing, and this report describes
all twelve and one more that sits between them and the release commit: the 3.9.1 witness round **`6df3586`**; the docs-deploy commit **`28b1213`**; the baseline repair
of 2026-12-24 in three commits, **`f07e877`** (the GeoPackage reader's authorizer under SQLite 3.54),
**`ea866a5`** (the `braces` exception deleted because its advisory was withdrawn) and **`93628f2`**
(npm floors under `docs/`); the `cat010` landing **`3e178c6`**; the security exceptions for two
`domutils` advisories, in force until 2027-02-22, **`b6e0e0f`**; the `cat020` landing **`f7050b1`**;
the `cat019` landing **`10940c5`**; the `iwxxm` landing **`302f502`**, the roster thirty-six to forty;
the landing of `tak` 1.1.0 and of the sibling distribution `synapse-tak-bridge` 0.1.0 **`238a0c3`**;
and that landing's fifteen bump rulings **`c35c08576d13fe00481302c4a60644797a57f5ab`**. The one more is
**`60e5eb8`**, which rewords two headings of the audit register and two docstrings and moves no code. On `b6e0e0f` `CI` run
51675067725 (a `push` event) read `success` on all 11 of its jobs, `CodeQL` run 51675067717 on both
languages and `Gateway bridge package` run 51675067741 on its four. The `CI` runs of `3e178c6`,
`10940c5`, `302f502` and `238a0c3` were cancelled by the next push to `main`, so none of the four has a
suite verdict of its own. `CodeQL` read `success` on `302f502` (run 51687479001) and on `238a0c3` (run
51692123604), and so did `TAK bridge package` run 51692123470 on `238a0c3`. The `CI` and `CodeQL` runs
of `c35c085` (51694105622 and 51694105686) had not finished when this paragraph was written, and their
verdicts are not claimed here. On the release tree without its tag the tag-conditional set is nine tests:
the six bump tests of `tests/test_cdm_bump_derivation.py` that read this arc's rulings under the
pending heading the roll removed, `tests/test_cdm_evidence.py`'s availability test, which reads the
newest tag's tree, the empty-blocked-list test of `tests/test_cdm_readiness.py` and the rehearsal
plan's own test in `tests/test_cdm_release_ref_rehearsal.py`. The release commit sits on
`60e5eb8`, which sits on `c35c085`, so `main` can be fast-forwarded to it; its subject begins `Release 3.10.0` and its hash is
deliberately not written here, for the reason the section's first paragraph gives. The tag that names
3.10.0 is to be placed on it after `main` is fast-forwarded to it, and contains every commit named in
this paragraph.

**Re-qualification, 2026-12-25, the 3.11.0 release commit.** `v3.10.0` was placed on **`520a067`** and
published (`PUBLICATION.md` entry 33). `main` then moved by fast-forward through ten commits, the last
of them the tip of `main` and of `origin/main` at the time of writing, and this report describes all
ten: the 3.10.0 witness round **`772b8c7`**; the bounded Release body **`79f685d`**; two commits in
`packages/tak_bridge/`, a test's correction **`ec34333`** and a comment **`118cd29`**; the four ASTERIX
landings `cat063` **`00cfffa`**, `cat065` **`0b741f0`**, `cat001` **`99049f0`** and `cat002`
**`a0a7c71`**; the `fixm` landing **`179a8d4`**, the roster forty to forty-five; and the landing of the
sibling distribution `synapse-swim-bridge` 0.1.0 **`ab4f8ebd4ea17bfbc74f0394a858fb6ed290f138`**. On `79f685d` `CI` run 51753323057,
`CodeQL` run 51753322851, `Gateway bridge package` run 51753322857 and `TAK bridge package` run
51753322901 read `success`. The `CI` runs of `772b8c7` and `118cd29` and the `CodeQL` run of `118cd29`
were cancelled by the next push to `main`, and the commits pushed together have no run of their own but
the last one's. On `ab4f8eb` `CodeQL` run 51760799845, `SWIM bridge package` run 51760799796,
`TAK bridge package` run 51760799746 and `Gateway bridge package` run 51760799950 read `success`; its
`CI` run 51760799760 had not finished when this paragraph was written, and no verdict of it is claimed
here. The tag-conditional set is the nine tests the 3.10.0 paragraph above names. The release commit
sits on `ab4f8eb`, so `main` can be fast-forwarded to it; its subject begins `Release 3.11.0` and its
hash is deliberately not written here, for the reason the section's first paragraph gives. The tag that
names 3.11.0 is to be placed on it after `main` is fast-forwarded to it, and contains every commit named
in this paragraph.

**Re-qualification, 2026-12-25, the 3.12.0 release commit.** `v3.11.0` was placed on **`2be1c92`** and
published (`PUBLICATION.md` entry 34). `main` then moved by fast-forward through seven commits, the last
of them the tip of `main` on GitHub at the time of writing: the `aixm45` landing **`a86dba4`**, the
`adexp` landing **`3a81032`**, the `oldi` landing **`691759f`**, the `aidc` landing **`323b86f`**, the
`netrid` landing **`0165d65`**, the roster forty-five to fifty; the repair of the `adexp` and `oldi`
fixture builders for Python 3.11 **`a9bfcf4`**; and the 3.11.0 witness round
**`e69a1df9b28d21c4c64a3e919d9946b77ee21b04`**. On top of them sits one local commit, not pushed,
**`5bb4a59`**, which refreshes the `NOTICE` copies of `packages/link16_bridge`, `packages/swim_bridge`
and `packages/tak_bridge`; the copy in `packages/hla` is one paragraph behind, so that package's own
copy test is red, and no workflow runs that suite. This report describes all eight. On `e69a1df` `CodeQL` run 51809319526 and `TAK bridge package` run 51809319620 read
`success`, and `SWIM bridge package` run 51809319493 and `Gateway bridge package` run 51809319581 read
`failure`, the stale `NOTICE` copies that `5bb4a59` repairs; its `CI` run 51809319519 had not finished
when this paragraph was written, and no verdict of it is claimed here. No workflow has run on `5bb4a59`.
The tag-conditional set is the nine tests the 3.10.0 paragraph above names. The release commit sits on
`5bb4a59`, so `main` can be fast-forwarded to it; its subject begins `Release 3.12.0` and its hash is
deliberately not written here, for the reason the section's first paragraph gives. The tag that names
3.12.0 is to be placed on it after `main` is fast-forwarded to it, and contains every commit named in
this paragraph.

**Re-qualification, 2026-12-25, the 3.13.0 release commit.** `v3.12.0` was placed on **`b34276b`** and
published (`PUBLICATION.md` entry 35). `main` then moved by fast-forward through three commits, the last
of them the tip of `main` on GitHub at the time of writing: the `synapse-tak-bridge` change
**`00f9c43`**, the 3.12.0 witness round **`f77f5b4`** and the second `synapse-tak-bridge` change
**`4c88242`**. On top of them sits one local commit, not pushed, the `gmdss_dsc` landing **`016370a`**,
the roster fifty to fifty-one. This report describes all four. No workflow verdict on any of them is
claimed here. The copy of `NOTICE` in `packages/hla` is still one paragraph behind, so that package's
own copy test is red, and no workflow runs that suite. The release commit sits on `016370a`, so `main`
can be fast-forwarded to it; its subject begins `Release 3.13.0` and its hash is deliberately not
written here, for the reason the section's first paragraph gives. The tag that names 3.13.0 is to be
placed on it after `main` is fast-forwarded to it, and contains every commit named in this paragraph.

## 19. Release status

**The verdict is `ready for PR` (corrective 2.1.2)** — §57's own phrase for an empty blocker list,
and this tree earns it. The release round is the next step.

* Every §56 item is green in a fresh clone of this commit — the suite, the conformance sweep,
  packaging, clean install, schema drift, manifest validation, evidence, security analysis,
  dependency analysis, SBOM, and the documentation build.

  **Correction, 2026-09-11.** True of the commit section 18 names, and not of the commit that first
  carried this file: that commit's own copy of this report failed one tracked check, so a fresh
  clone of IT read 1 failed / 5147 passed / 76 skipped. Section 17's correction has the readings.
  The same qualification applies to the identical sentence in this document's opening summary. The
  repair is one narrowed line in section 17 plus these two dated corrections and nothing else — no
  code, no gate, no schema and no §56 figure moves with it.
* **Both steps that refused a tag are green on the runner, on this commit, in the steps that
  refused them.** `gate` step 15 (pip-audit) is success with one line removed from the closure, and
  `gate` step 16 (CodeQL) is success reading `analyses on 78b9b4a0…: 2`. Step 16's green on a
  branch ref is not by itself the proof of PQ's repair — section 13 says so plainly — and the proof
  is the rehearsal module's run against `v2.1.1` in section 17.
* The release pipeline is green end to end through every stage a branch can reach: `gate`,
  `build` and `attest`, every step, in run 34646168965 at this exact commit. No previous
  qualification could say "at this exact commit": the branch was pushed first, under M's ruling of
  2026-09-11, so that the dispatch and the certification name the same bytes.
* The derivation allows the corrective release: `gates/bump_derivation.py --json` reads
  `declared` **2.1.1**, arc `v2.1.0`→`v2.1.1`, `derived_kind` **PATCH** over one signal
  (`synapse_cdm/MIGRATIONS.md`), and `pending` **PATCH**, number **2.1.2**, `unruled` **`[]`**.
  M's amended F8.1 requires PATCH or NONE for this attempt and refuses MAJOR, MINOR or any unruled
  unit; the reading is PATCH with an empty unruled list.
* `PACKAGE_VERSION` stays **`2.1.1`**, and that is the point. It moves in the corrective release
  commit, with the corrective tag. The bump gate is the reason: it reads its rulings from
  `### Unreleased` until a tag names the declared version.
* The five other axes are unmoved: `SCHEMA_VERSION` 2.1.0, `SC_OES_VERSION` 0.1.0,
  `ADAPTER_API_VERSION` 2.0.0, `MANIFEST_SCHEMA_VERSION` 1.2.0, `EVIDENCE_SCHEMA_VERSION` 1.0.0.
* `MIGRATIONS.md` carries `### 2.1.1` (`:385`) with the published-arc record and, above it,
  `### Unreleased` (`:334`) with round PQ's record — the corrective arc, one round long so far.
  `RELEASE_NOTES.md` opens `# synapse-cdm 2.1.1`, which is the version this tree is on.

**What "ready" does not decide.** Two things this report cannot supply and does not claim:

1. **M's authorisation of the number.** The release round's own fork FR.1 is unruled by design, and
   the 2.1.0 and 2.1.1 authorisations were both spent on releases that did not complete. Readiness
   is a property of the tree; the decision to release is not.
2. **The fast-forward of `main`.** `git merge --ff-only soif/1.0` on this commit has not been run,
   and a refusal is a stop rather than a merge commit. It is the release round's first act, and no
   reading taken here can predict it — only that `git merge-base HEAD origin/main` equals
   `origin/main`'s tip today, which is the condition a fast-forward needs.

**Re-qualification, 2026-09-17: the verdict is `ready for PR` (2.2.0)**, read on the commit the
paragraph of this date in section 18 names.

* The derivation allows the release: `gates/bump_derivation.py --json` reads `declared` **2.1.2**,
  arc `v2.1.1`→`v2.1.2`, `derived_kind` **PATCH** over one signal (`synapse_cdm/MIGRATIONS.md`),
  and `pending` **MINOR**, number **2.2.0**, `unruled` **`[]`**. The MINOR is the floor the new
  public names carry — `adapter.InputTooDeep` and the depth-bound helpers, the round-trip
  tolerance members that moved `ADAPTER_API_VERSION` to 2.1.0, `canonical.py`,
  `harness.select_fixtures`, `version.SEMVER_RE`, six `*_MAX_DEPTH` constants and a `[lint]`
  extra — and the eighty-three units the table cannot decide are ruled, every one, in the
  pending section's `**Bump ruling.**` paragraphs; the gate's raw reading of the same arc names
  exactly those eighty-three.
* `PACKAGE_VERSION` stays **`2.1.2`**, and that is the point. It moves in the release commit,
  with the tag. `SCHEMA_VERSION` 2.1.0, `SC_OES_VERSION` 0.1.0, `MANIFEST_SCHEMA_VERSION` 1.2.0 and
  `EVIDENCE_SCHEMA_VERSION` 1.0.0 are unmoved; `ADAPTER_API_VERSION` is **2.1.0** since 2026-09-16,
  by `VERSIONING.md` §3's own row, for three additive members on `Adapter`.
* `MIGRATIONS.md` carries `### 2.1.2` with the published-arc record and, above it, the pending
  section with rounds PW, PR2 and PE and the audit's eight dated records, opening on
  **70 files** moved inside the distribution, derived by `tests/test_cdm_release.py` against
  `git diff --name-only v2.1.2 -- packages/cdm`. `RELEASE_NOTES.md` opens `# synapse-cdm 2.1.2`,
  which is the version this tree is on.
* Schemas `CURRENT: schemas vs models at 2.1.0`; manifests `CURRENT: manifests vs 14 shipped
  adapters at manifest schema 1.2.0`; `gates/wheel_install.py` **13 checks, 0 failed**, 14
  adapters × 2 schema modes, **1076 fixture verdicts, 0 failed**, 552 fixture files; the harness
  over the roster **538 verdicts, 0 failed**, the same fourteen adapters in the same two
  directions as 2.1.2; `security/exceptions/` holds no exception file.
* Suite, on this commit: **5288 passed, 79 skipped, 0 failed** (172.89s) in a fresh `git clone --no-local` (the citable figure),
  **5289 passed, 78 skipped, 0 failed** (172.49s) in the working tree; in-tree failure set **empty**, as section 17's
  correction of 2026-09-16 requires.
* CI on this commit: `ci.yml` run 35188342101 **success** on every leg of the 3.11–3.14 matrix, the
  `lint` and `wheel` jobs included; `codeql.yml` run 35188342035 **success**, two languages,
  0 results each. The rehearsal `gates/release_ref_rehearsal.py --tag v2.2.0 --commit
  2baf6fb0…` stops at condition 3 (`PACKAGE_VERSION is 2.1.2`), which is the expected red at
  qualification time and not a blocker: the release round runs it green, after the tag and before
  the push, as the sequence requires.

What "ready" does not decide is unchanged: the maintainer's authorisation of the number, and the
fast-forward of `main`, which is the release round's first act.

**Re-qualification, 2026-09-20: the verdict is `ready for PR` (3.0.0), and this time the report
is read on the release commit itself.** `docs/audit-remediation-report.md` is the register of the
audit remediation (findings F01–F09) that this release carries; its §3 records the operator's full
run over the staged tree (`full-20260920T062800Z`, every lane rc=0, 5866 passed, 79 skipped) and
its §4 the version decision per axis. The release commit types `PACKAGE_VERSION` **3.0.0** and
`SCHEMA_VERSION` **3.0.0** (both MAJOR, both derived: `gates/bump_derivation.py` reads MAJOR over
the arc since `v2.2.0` with nothing unruled once `MIGRATIONS.md`'s 3.0.0 section is read — a
reading that the gate can only take once the tag `v3.0.0` names the commit, because until then it
looks for its rulings under the pending heading this commit rolled away), `ADAPTER_API_VERSION`
3.0.0, `MANIFEST_SCHEMA_VERSION` 2.1.0 and `EVIDENCE_SCHEMA_VERSION` 2.0.0, and freezes the 3.0.0
schemas under `tests/frozen/cdm/3.0.0/`. The register's §5 lists what stays external: STANAG
4676 normative verification, the three external evidence categories, the GitHub ruleset and the
remote CI of the pushed branch. None of those is a §58 line, and none is a blocker of the release.

**Re-qualification, 2026-09-20, the 3.0.1 corrective: the verdict is `ready for PR` (3.0.1), and
nothing in §56 moved.** The corrective release commit types `PACKAGE_VERSION` **3.0.1** (PATCH,
derived: `gates/bump_derivation.py` reads PATCH over the arc since `v3.0.0` with nothing unruled —
the arc is the release workflow, `MIGRATIONS.md` and `version.py`) and leaves `SCHEMA_VERSION`
**3.0.0** and every other axis where the 3.0.0 release commit put them. The suite that qualified
3.0.0 qualified this tree in the documented environment before the tag and after it; what the
corrective changes is the environment the release workflow's build job judges the tree in, and
whether a red there is named. No §58 line and no blocker.

**Re-qualification, 2026-09-21, the 3.1.0 release: the verdict is `ready for PR` (3.1.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.1.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.0.1` as `{"kind": "MINOR", "number": "3.1.0", "unruled": []}` before the number was
typed, and `--mutation-check` reads `1 check, 0 failed` on the release commit) and leaves
`SCHEMA_VERSION` **3.0.0**, `ADAPTER_API_VERSION` 3.0.0, the manifest schema 2.1.0 and the evidence
schema 2.0.0 where the 3.0.0 release put them. What was verified on the arc and on the release
commit: the suite in the working tree and in a fresh clone (read by subtracting the tag-conditional
set, named test by test in `docs/adapter-expansion-implementation.md`'s Phase 8 record);
`schemas --check` and `manifests --check` CURRENT; ruff clean; the pin-paths, parks-table and
commit-message gates; `gates/wheel_install.py --mutation-check` (nineteen adapters replayed from
the installed wheel, 1160 verdicts, 0 failed, the mutation caught); the docs build; and, on the
arc's tip, the eleven-job `CI` run 35591088608. The five evidence categories per new adapter, as
measured on 2026-09-21: `internal_fixture` PRESENT on all five; `self_round_trip` PRESENT on
`geojson` and `c2sim`, NOT_APPLICABLE on the three ingest-only; `independent_expected` PRESENT
only where GDAL read the format (`geojson`, `geopackage`); `normative_schema` PRESENT on `c2sim`,
`aixm511` and `aixm52`; `independent_endpoint` ABSENT on every one. **What is NOT claimed:**
external interoperability — no partner, exercise, reference server or certification for any of
the five; `evidence.available` reads `true` on the five from this release commit — the field is
held by `tests/test_cdm_evidence.py` to the newest tag's tree, and 3.1.0 is the first release
whose pipeline attaches their records — and says nothing about the external categories; Digital NOTAM Specification 2.0 is read as the draft it is; the `validate` extra is
optional and the schema closures live outside the repository; and `publish.yml`'s changed gate
step (check J held per adapter off the `no-source-time` declaration) has run only as a local
rehearsal of its body and on no run of that workflow until this tag exercises it — `ci.yml`'s
per-adapter loop of the same rule is what run 35591088608 exercised. No §58 line and no blocker.

**Re-qualification, 2026-09-21, the 3.1.1 corrective: the verdict is `ready for PR` (3.1.1), and
nothing in §56 moved.** The corrective release commit types `PACKAGE_VERSION` **3.1.1** (PATCH,
derived: `gates/bump_derivation.py` reads PATCH over the arc since `v3.1.0` with nothing unruled —
the arc is the release workflow, `MIGRATIONS.md` and `version.py` — and `--mutation-check` reads
`1 check, 0 failed` on the release commit) and leaves `SCHEMA_VERSION` **3.0.0** and every other
axis where the 3.1.0 release commit put them. The suite that qualified 3.1.0 qualified this tree
before the tag and after it, and `publish.yml`'s gate step — the one the paragraph above said had
run only as a rehearsal — ran on the `v3.1.0` tag push and read `19 of 19 CONFORMANT` with J held;
what the corrective changes is the build job's package test, which now requires what the gate
requires and holds J the way the gate does, and a test in `tests/test_cdm_trusted_publishing.py`
holds every sweep in both workflows to it. Verified on the release commit, as for 3.1.0: the suite
in the working tree and in a fresh clone read by subtracting the tag-conditional set; the same
clone at a local `v3.1.1`; `schemas --check` and `manifests --check` CURRENT; ruff; the pin-paths,
parks-table and commit-message gates; the wheel gate with `--mutation-check`; the docs build; and
the package test reproduced both ways on the wheel the gate exported from the tagged tree, in a
clean venv away from the repository (`docs/adapter-expansion-implementation.md`, Phase 10). The
sentence beside `evidence.available` on the five new adapter modules names 3.1.0 and is read with
its own last clause: the Release that first carries their records is 3.1.1's. No §58 line and no
blocker.

**Re-qualification, 2026-10-06, the 3.2.0 release: the verdict is `ready for PR` (3.2.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.2.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.1.1` as `{"kind": "MINOR", "number": "3.2.0", "unruled": []}` before the number was
typed, and `--mutation-check` reads `1 check, 0 failed` at a local `v3.2.0` on the release tree)
and leaves `SCHEMA_VERSION` **3.0.0**, the manifest schema 2.1.0 and the evidence schema 2.0.0
where the 3.0.0 release put them; `ADAPTER_API_VERSION` reads 3.1.0, moved in the arc for
`Adapter.fixture_instance` and ruled MINOR in `MIGRATIONS.md`'s 3.2.0 section. What was verified
on the release tree, as for 3.1.0 and 3.1.1: the suite in the working tree, read by subtracting
the tag-conditional set test by test; the same tree committed in a throwaway clone at a local
annotated `v3.2.0`, where the full suite, `--mutation-check` and the commit-message gate pass;
`schemas --check`, `manifests --check`, the support-matrix and current-contracts checks CURRENT;
ruff; the wheel gate, and the build job's package test reproduced from the exported wheel in a
clean venv away from the repository, every adapter of the roster CONFORMANT with J held; the
notes rendered by the release job's own command; and the docs build. The `dis7` evidence
categories, as generated on this tree: `internal_fixture` and `self_round_trip` PRESENT,
`independent_expected`, `normative_schema` and `independent_endpoint` ABSENT. **What is judged,
each with its source.** Final review F-39 is fixed under the bump ruling the maintainer approved
on 2026-10-05: conformance check O builds the adapter in a step of its own and reports a refusal
raised while building as FAIL (`MIGRATIONS.md`'s 3.2.0 section, the paragraph that begins CHECK
O, and `tests/test_cdm_fixture_instance.py`). The OpenDIS reference tests
(`tests/test_cdm_dis7_reference.py`, case A13 and requirement R26) compare the adapter with
open-dis-python at the pinned commit through the checkout `SYNAPSE_CDM_OPENDIS_DIR` names; no
workflow sets it, so in CI they record `BLOCKED_EXTERNAL_EVIDENCE` and do not run — the
comparison is a local reading only (`docs/dis7-implementation.md`, Remaining gaps). The two SDK
defects the record names — `adapter.container_depth` does not return on a cyclic dict, and
`evidence.generate(name, fixtures=DIR)` raises `ValueError` for a directory outside the packaged
root — are recorded there and in the release notes, not fixed in this arc, and carried by no
GitHub issue; neither touches a claim of this release. The docs `npm audit` is clear of blocking
advisories on the arc: three `overrides` entries (`brace-expansion`, `http-cache-semantics`,
`joi`) and one time-bounded exception, `security/exceptions/GHSA-vfj7-8cjw-p6xm.json` for `braces`,
which has no fixed release, owned by the maintainer and expiring on 2026-12-04 — from the next
day the suite goes red on it until somebody acts (`MIGRATIONS.md`'s 3.2.0 section, the paragraph that begins THE
DOCS AUDIT). (Corrected 2026-10-06: true of the arc's tip and not of the release commit, on
which the job named five further advisories; the paragraph of that date below has the reading and
the four floors, `compression`, `proxy-addr`, `source-map-js` and `tinypool`, that clear them.) The arc's remaining gaps (`docs/dis7-implementation.md`): the live OpenDIS tests
above; case A12's evidence being the wheel gate's clean-environment run of the installed
`synapse-dis7` rather than the in-tree command test; and the two SDK defects. The row it carried for
`evidence.available` on `dis7` is closed by this release commit, which flips the field with a
sentence that names no version. **What is NOT
claimed:** external interoperability — no simulator, partner exchange or certification for
`dis7`; the IEEE 1278.1-2012 text was not consulted. No §58 line and no blocker.

**Re-qualification, 2026-10-06, the docs audit at the release: the verdict is `ready for PR`
(3.2.0), read on the commit section 18's paragraph of this date names, one after the release
commit.** That commit changes no file of the distribution: it adds four `overrides` entries to
`docs/package.json` — `compression ^1.8.2` (`GHSA-vc2v-76pw-4v95`, high), `proxy-addr ^2.0.8`
(`GHSA-jqcg-44mw-7w3h`, critical), `source-map-js ^1.2.2` (`GHSA-68fv-2mgg-jv7q`, high) and
`tinypool ^2.1.2` (`GHSA-85c8-ppgw-ccpr` and `GHSA-5gmw-xhrv-c9v3`, critical) — so the block
holds fourteen, refreshes the lock, in which exactly those four packages move, and corrects the
texts. `tinypool` is a forced major: `@docusaurus/core` declares `^1.0.2` and the lock installs
2.2.0; the site's own `npm run ci` passes, and a build forced through the worker pool that is
the one place Docusaurus loads `tinypool` produced the same files under 1.1.1 and 2.2.0. The
docs `npm audit` is clear of blocking advisories on this commit, read with the job's own steps
over the committed lock: `advisories: 4; excepted and present: ['GHSA-vfj7-8cjw-p6xm']`, `OK`,
with the one exception for `braces` as above. All of it is build-time dependency of the
documentation site and ships in nothing. The tree was rehearsed as for the release commit: the
same tree committed in a throwaway clone at a local annotated `v3.2.0`, where the full suite,
`--mutation-check` and the commit-message gate pass, and the build job's package test from the
exported wheel. No §58 line and no blocker.

**Re-qualification, 2026-10-07, the 3.3.0 release: the verdict is `ready for PR` (3.3.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.3.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.2.0` as `{"kind": "MINOR", "number": "3.3.0", "unruled": []}` on the arc's tip before
the number was typed) and leaves `SCHEMA_VERSION` **3.0.0**, `ADAPTER_API_VERSION` 3.1.0, the
manifest schema 2.1.0 and the evidence schema 2.0.0 where they were. The one unit the gate's table
cannot decide, `pyproject.toml:optional-dependencies` — the `[lint]` extra's ruff pin the
dependency unit moved — is ruled PATCH in `MIGRATIONS.md`'s 3.3.0 section by the ruling the
maintainer approved with that unit, so on the release commit without its tag the gate reads its
rulings under the pending heading the roll removed and refuses that one unit, and the six bump
tests join the tag-conditional set, nine tests in all. What was verified on the release tree
before it was committed: the suite in the working tree and in a throwaway clone with the
release state applied, each read by subtracting the tag-conditional set test by test;
`schemas --check`, `manifests --check`, the support-matrix and current-contracts checks CURRENT;
the provenance and pin-path gates; ruff 0.16.9, the pin; the contract-text checks against the
pinned interface definition files; the notes rendered by the release job's own command; the same
tree committed in a throwaway clone at a local annotated `v3.3.0`, where the full suite read
9891 passed, 211 skipped and 0 failed, `gates/bump_derivation.py --mutation-check` read `1 check,
0 failed` and the commit-message gate read clean; the wheel gate, `13 checks, 0 failed` on the
wheel and sdist it exported and the fixture-less mutant refused by five of them; and the docs
build, `npm run ci` green. Read by the release round and not here: the build job's package test
reproduced from the exported wheel in a clean venv away from the repository with
`SYNAPSE_CDM_TACTICALAPI_PROTO_DIR` unset, and CI and CodeQL on the pushed release commit. The
`tacticalapi` evidence categories, as
generated on this tree: `internal_fixture` PRESENT, `self_round_trip` NOT_APPLICABLE (the adapter
is ingest only), `independent_expected`, `normative_schema` and `independent_endpoint` ABSENT.
**What is judged, each with its source.** The maintainer's rulings of 2026-10-06 on the adapter
(`docs/tacticalapi-implementation.md`, the rulings table): the licence class `OPEN` (R7); the
Eclipse Public License 2.0 for the embedded field table (R8), stated in both copies of `NOTICE`
and asserted offline by `tests/test_cdm_packaging.py` and in the installed wheel by the wheel
gate's `licences` check, while the wheel's licence metadata stays `Apache-2.0`; the name
`tacticalapi` kept without seeking the publisher's written consent (R9); and export control ruled
unaffected (R10). The two contract tests that need the pinned files and `protoc` — the builder's
byte-for-byte reproduction of the generated fixtures and the embedded field table against the
pinned descriptor — record `BLOCKED_EXTERNAL_EVIDENCE` in CI, which sets no
`SYNAPSE_CDM_TACTICALAPI_PROTO_DIR`, so that comparison is a local reading only. The five open
items the record names — `adapter.wire_size` raising `UnicodeEncodeError` for a `str` holding a
lone surrogate before any adapter can refuse it; `adapter.wire_size` and
`adapter.container_depth` taking a value's type from `isinstance`; the adapter's
`validate_source` writing a refusal's text whole; no test on the path of `validate_source` that
handles a plain `ValueError`; and a released `memoryview` leaving Python's own `ValueError` with
no reason code — are recorded there, in `MIGRATIONS.md`'s 3.3.0 section and in the release notes,
and not fixed in this arc; none touches a claim of this release. The docs `npm audit`: the
dependency unit's floors stand, with the one time-bounded exception for `braces`, owned by the
maintainer and expiring on 2026-12-04 (`MIGRATIONS.md`'s 3.3.0 section, the paragraph that begins
THE DOCS RECORD); the job's reading on the release commit is CI's on the push, and a red there is
the maintainer's to rule on, as it was at 3.2.0. **What is NOT claimed:** external
interoperability — no TacticalAPI server, client or captured message has been exercised, and the
repository is not affiliated with the interface's publisher; the pinned interface definition files
are carried neither in the repository nor in the wheel. No §58 line and no blocker.

**Re-qualification, 2026-10-11, the 3.4.0 release: the verdict is `ready for PR` (3.4.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.4.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.3.0` as `{"kind": "MINOR", "number": "3.4.0", "unruled": []}` on the arc's tip before
the number was typed) and, for the first time since 3.0.0, moves the wire contract:
`SCHEMA_VERSION` **3.1.0**, a MINOR on its own table, because `PositionSource` gained `SENSOR` and
`UNKNOWN` and nothing was removed, renamed or narrowed; the handoff's 4.0.0 is not followed, as
`MIGRATIONS.md`'s 3.4.0 section records. The 3.1.0 contract is frozen under
`tests/frozen/cdm/3.1.0/` with `SELF` provenance under `v3.4.0`, `KNOWN_CONTRACTS` gains it, and
`tests/test_cdm_version_matrix.py` shows the 3.0.0/3.1.0 pair in both directions on the frozen
bytes. `ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0 stay
where they were. The eight units the gate's table cannot decide — six the landings ruled and
`version.py:KNOWN_CONTRACTS` (MINOR) and `version.py:assess` (PATCH, wording) — are ruled in
`MIGRATIONS.md`'s 3.4.0 section, so on the release commit without its tag the gate reads its
rulings under the pending heading the roll removed and refuses those eight units, and the bump
tests join the tag-conditional set. What was verified on the release tree before it was
committed: the full suite, read by subtracting the tag-conditional set test by test; `schemas
--check` CURRENT at 3.1.0, `manifests --check` CURRENT for the twenty-two shipped adapters, the
support-matrix and current-contracts checks CURRENT; the pin-path and parks-table gates; ruff
0.16.9, the pin, on the package, the gates, the tests and the bridge; the re-stamp read as
stamp-only, `git diff -U0` under `fixtures/` showing no other changed line in this commit; the DIS 7
modules and `gates/dis7_mutation.py`, its control green and 9 of 9 mutations detected; the bridge's
own suite, with its full-projection test running now that `SCHEMA_VERSION` reads 3.1.0; the same
tree committed in a throwaway clone at a local annotated `v3.4.0`, where the full suite read 0
failed, `gates/bump_derivation.py --mutation-check` read `1 check, 0 failed` and `--json` read
nothing pending and nothing unruled; the wheel gate, `13 checks, 0 failed` on the wheel and sdist it
exported and the fixture-less mutant refused; the build job's package test reproduced from that
wheel in a clean venv away from the repository; and the docs build, `npm run ci` green. Read by the
release round and not here: CI and CodeQL on the pushed release commit, and everything about the
upload. The `link16_gateway` evidence categories, as generated on this tree: `internal_fixture`
and `self_round_trip` PRESENT, `independent_expected`, `normative_schema` and
`independent_endpoint` ABSENT. **What is judged, each with its source.** The maintainer's rulings
of 2026-10-10 (`docs/link16-gateway-implementation.md` section 4: U-01 to U-07) and the lead's
rulings L-01 to L-18 recorded there: CDM 3.1.0 and package 3.4.0 in one release (L-02); the
registry name with an underscore and the ordinals gate widened to admit it (L-03); the one-token
`source.system` (L-04); the binding `provisional-internal-profile`, the claim `PROVISIONAL` and the
licence class `OPEN`, the handoff's schemas, examples and projections contributed under Apache-2.0
(L-05); the limits and refusal codes (L-06); the two egress modes and `ExportContext` (L-07); the
ledger's form (L-08); the HAE-feet conversion (L-09); strictness beyond the reference mapper
(L-10); the bridge as a sibling distribution not uploaded to the index in this release (L-11); the
native boundary (L-12); F01 not run here (L-13). Every requirement and acceptance row ends in the
record with evidence or an explicit disposition, and no numerical score is given. **What is NOT
claimed:** native JREAP C or Link 16 interoperability, conformance or certification — the adapter
reads an internal interface defined in this repository, and the native provider boundary refuses
with `BLOCKED_EXTERNAL_EVIDENCE` until the gates the record names are met; the bridge on the
package index — it reaches the Release as source in the tag; and the performance target F01, which
is NOT_RUN, because the rig it names is Linux x86_64 and this tree's readings were taken on other
machines. No §58 line and no blocker.

**Re-qualification, 2026-10-16, the 3.5.0 release: the verdict is `ready for PR` (3.5.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.5.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.4.0` as `{"kind": "MINOR", "number": "3.5.0", "unruled": []}` on the landing commit
before the number was typed) and moves the wire contract a MINOR again: `SCHEMA_VERSION`
**3.2.0**, because `EventType` gained `ENVIRONMENTAL_OBSERVATION`, `Event` gained `validity` and
`Track` gained `attributes`, and nothing was removed, renamed or narrowed. The 3.2.0 contract is
frozen under `tests/frozen/cdm/3.2.0/` with `SELF` provenance under `v3.5.0`, `KNOWN_CONTRACTS`
gains it, and `tests/test_cdm_version_matrix.py` shows the 3.0.0/3.2.0 and 3.1.0/3.2.0 pairs in
both directions on the frozen bytes. `ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and
the evidence schema 2.0.0 stay where they were; the bridge `synapse-link16-bridge` moves to 1.1.0
with its floor at `synapse-cdm` 3.5.0. The five units the gate's table cannot decide — the four the
landings ruled and `version.py:KNOWN_CONTRACTS` (MINOR) — are ruled in `MIGRATIONS.md`'s 3.5.0
section, so on the release commit without its tag the gate reads its rulings under the pending
heading the roll removed and refuses those five units, and the bump tests join the
tag-conditional set. What was verified on the release tree before it was committed: the full suite
on Python 3.11, 3.12 and 3.14, read by subtracting the tag-conditional set test by test; `schemas
--check` CURRENT at 3.2.0, `manifests --check` CURRENT for the twenty-seven shipped adapters, the
support-matrix, current-contracts, observation-contracts and schema-page checks CURRENT; the
pin-path and parks-table gates; ruff 0.16.9, the pin, on the package, the gates, the tests and the
bridge; the re-stamp read file by file as stamp-only against the landing's tree; the harness over
all twenty-seven adapters and the conformance sweep from a wheel built from the staged tree; the
DIS 7 modules and `gates/dis7_mutation.py`; the bridge's own suite; and the wheel gate without
`--mutation-check`, `13 checks, 0 failed`, its slice among them, whose `resources` and `harness`
readings are `27 adapters, 697 fixture files` and `27 adapters x 2 schema modes, 1340 fixture
verdicts, 0 failed`. Read by the release round and not
here: the same tree committed in a throwaway clone at a local annotated `v3.5.0`, the wheel gate's
`--mutation-check`, the build job's package test, the docs build, CI and CodeQL on the pushed
release commit, and everything about the upload. The evidence categories of each new adapter, as
generated on this tree: `internal_fixture` PRESENT, `self_round_trip` NOT_APPLICABLE (each is
ingest-only), `independent_expected`, `normative_schema` and `independent_endpoint` ABSENT.
**What is judged, each with its source.** The maintainer's rulings of 2026-10-14 (the observation
carrier, synthetic fixtures only, no new extras, the bounds, the pin route, the identifier
convention, three batched releases) and the ones of 2026-10-15 and 2026-10-16 on the release order,
the bridge's version and this release's readiness list; ADR 0012, accepted on the maintainer's
default with the contract owner's answer pending, an objection being a later MINOR. **What is NOT
claimed:** that a real file of any of the five formats translates — every fixture is synthetic and
no real collection is in the repository, so the strict readings (NEXRAD's ICD ranges, AirNow's
refusal of a line with no reading or a time off the hour, the CO-OPS unit read verbatim from the
request) have met the documents and not a real file; that the AirNow Data Exchange Guidelines'
terms bind anyone but the consumer of AirNow data; and the bridge on the package index — it
reaches the Release as source in the tag. No §58 line and no blocker.

**Re-qualification, 2026-10-18, the 3.6.0 release: the verdict is `ready for PR` (3.6.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.6.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.5.0` as `{"kind": "MINOR", "number": "3.6.0", "unruled": []}` on the landing commit
before the number was typed), and the wire contract does not move: `SCHEMA_VERSION` stays
**3.2.0**, because no model, enum or published schema changed (`schemas --check` CURRENT at 3.2.0,
`git diff v3.5.0 -- schemas/` empty). `KNOWN_CONTRACTS`, the frozen contracts and the version matrix
do not move. `ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0
stay where they were, and the bridge `synapse-link16-bridge` stays at 1.1.0, nothing under it
having moved. The four units the gate's table cannot decide — `decode_host.py`'s `Hosted`, `HOSTED`,
`decode` and `listing`, each MINOR — are ruled in `MIGRATIONS.md`'s 3.6.0 section, so on the release
commit without its tag the gate reads its rulings under the pending heading the roll removed and
refuses those four units, and the bump tests join the tag-conditional set. What was verified on the
release tree before it was committed: the full suite on Python 3.11, 3.12 and 3.14, read by
subtracting the tag-conditional set test by test; `schemas --check` CURRENT at 3.2.0, `manifests
--check` CURRENT for the thirty shipped adapters, the support-matrix, current-contracts,
observation-contracts and schema-page checks CURRENT; the pin-path and parks-table gates; ruff
0.16.9, the pin, on the package, the gates, the tests and the bridge; `harness --update-golden` over
all thirty adapters moving no golden; the harness over all thirty and the conformance sweep from a
wheel built from the staged tree; the three raster builders' `--check`; and the wheel gate without
`--mutation-check`, `13 checks, 0 failed`, its slice among them, whose `resources` and `harness` readings
are `30 adapters, 754 fixture files` and `30 adapters x 2 schema modes, 1448 fixture verdicts, 0 failed`. Read by the release round and not here: the same tree committed
in a throwaway clone at a local annotated `v3.6.0`, the wheel gate's `--mutation-check`, the build
job's package test, the docs build, CI and CodeQL on the pushed release commit, and everything
about the upload. The evidence categories of each new adapter, as generated on this tree:
`internal_fixture` PRESENT, `self_round_trip` NOT_APPLICABLE (each is ingest-only),
`independent_expected`, `normative_schema` and `independent_endpoint` ABSENT. **What is judged,
each with its source.** The maintainer's rulings of 2026-10-14 (the observation carrier, synthetic
fixtures only, no new extras, the bounds, the pin route, the identifier convention, three batched
releases) and the ones of 2026-10-16 and 2026-10-17 on this release's readiness list and on running
it; the bounds the arc's reviews asked for, each declared with its basis — `grib2`'s grid-point
bound and `iem_n0q`'s ancillary-chunk bounds, the second added by the release commit. **What is NOT
claimed:** that a real file of any of the three formats translates — every fixture is synthetic and
no real collection is in the repository, so the strict readings (the GRIB2 templates and code-table
rows read, the GeoTIFF coordinate systems and compressions read, the N0Q product constant) have met
the documents and not a real file; that the units of a GRIB2 parameter outside the rows the pin
lists are known; that Code Table 3.2's two radii were read from a pinned copy of the table — they
rest on GDAL 3.13.3's reading of it, recorded in the pin; that a values summary has one domain for
every producer — `cog`'s is its stored values and `grib2`'s and `iem_n0q`'s the decoded ones, until
the contract owner rules; and the bridge on the package index — it reaches the Release as source in
the tag. No §58 line and no blocker.

**Re-qualification, 2026-10-24, the 3.7.0 release: the verdict is `ready for PR` (3.7.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.7.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.6.0` as `{"kind": "MINOR", "number": "3.7.0", "unruled": []}` on the landing commit
before the number was typed), and the wire contract does not move: `SCHEMA_VERSION` stays
**3.2.0**, because no model, enum or published schema changed (`schemas --check` CURRENT at 3.2.0,
`git diff v3.6.0 -- schemas/` empty). `KNOWN_CONTRACTS`, the frozen contracts and the version matrix
do not move. `ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0
stay where they were, and the bridge `synapse-link16-bridge` stays at 1.1.0, nothing under it
having moved. The gate's table decides every unit of the arc on its own — 136 signals on the
release tree, 70 MINOR and 66 PATCH, no ambiguity — so `MIGRATIONS.md`'s 3.7.0 section carries no
bump ruling, the bump tests read the same MINOR with the tag and without it, and the
tag-conditional set on the untagged release commit is three tests: this report's empty-blocked-list
test, the rehearsal plan's own test and `tests/test_cdm_evidence.py`'s availability test, which
reads the newest tag's tree. What was verified on the release tree before it was committed: the
full suite on Python 3.11, 3.12 and 3.14, read by subtracting that set test by test, the figures in
the release commit's message; `schemas --check` CURRENT at 3.2.0, `manifests --check`
CURRENT for the thirty-two shipped adapters, the support-matrix and current-contracts checks
CURRENT; the pin-path and parks-table gates; ruff 0.16.9, the pin, on the package, the gates and the
tests; `harness --update-golden` over all thirty-two adapters moving no golden; the wheel gate
without `--mutation-check`, `13 checks, 0 failed`, whose `resources` and `harness` readings are
`32 adapters, 776 fixture files` and `32 adapters x 2 schema modes, 1488 fixture verdicts, 0
failed`; the two fixture builders' `--check`; the docs site's `npm --prefix docs run ci`, green;
and `pip-audit --strict` over the third-party set the suite installs, `No known vulnerabilities
found`. Read by the release round and not here: the same tree committed in a throwaway clone at a
local annotated `v3.7.0`, the wheel gate's `--mutation-check`, the build job's package test, CI and
CodeQL on the pushed release commit, and everything about the upload. The evidence categories of
each new adapter, as generated on this tree: `internal_fixture` PRESENT, `self_round_trip`
NOT_APPLICABLE (each is ingest-only), `independent_expected`, `normative_schema` and
`independent_endpoint` ABSENT. **What is judged, each with its source.** The maintainer's rulings
of 2026-10-24 on the landing (R-HN-1 to R-HN-7 in the lead's record: the ordinals #32 and #33, the
`ais`-aligned MMSI typing, the single-token `FROST` source system, `evidence.available` false until
a Release carries the records, the Baltic fixture rectangle and MID 299, the `SN0000x` station
block, synthetic fixtures only) and the maintainer's instruction of the same day to run the full
release; the bounds each adapter declares with their basis. **What is NOT claimed:** that a real
response of either feed translates — every fixture is synthetic and no real BarentsWatch or Frost
response is in the repository, so the strict readings (the Historic AIS track shape and its
sentinels, the `ObservationResponse` shape, the two Frost time classes and the quality-code table)
have met the documents and not a real response; that a Frost station's position or an unstated
reading's unit comes from anywhere but the caller's two tables; that `synapse-decode` serves
either adapter — it does not, and the rows are a follow-on; and the bridge on the package index —
it reaches the Release as source in the tag. No §58 line and no blocker.

**Re-qualification, 2026-10-25, the 3.8.0 release: the verdict is `ready for PR` (3.8.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.8.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.7.0` as `{"kind": "MINOR", "number": "3.8.0", "unruled": []}` on the landing commit
before the number was typed), and the wire contract does not move: `SCHEMA_VERSION` stays
**3.2.0**, because no model, enum or published CDM schema changed (`schemas --check` CURRENT at
3.2.0; `git diff v3.7.0 -- schemas/` adds one file and changes none, the published copy of the new
adapter's input contract, `schemas/cesmo_internal/cesmo-internal-1.0.schema.json`, which is not a
CDM schema). `KNOWN_CONTRACTS`, the frozen contracts and the version matrix do not move.
`ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0 stay where
they were, and the bridge `synapse-link16-bridge` stays at 1.1.0, nothing under it having moved.
The eight units the gate's table cannot decide — seven of `decode_host.py`'s (`HOSTED`, `Context`,
`_parser`, `_FLAGS`, `_given` and `_context` MINOR, `BOUNDS_BASIS` PATCH) and `suite.py`'s
`PARKED` (MINOR) — are ruled in `MIGRATIONS.md`'s 3.8.0 section, so on the release commit without
its tag the gate reads its rulings under the pending heading the roll removed and refuses those
eight units, and the bump tests join the tag-conditional set. What was verified on the release tree
before it was committed: the full suite on Python 3.11, 3.12 and 3.14, read by subtracting the
tag-conditional set test by test; `schemas --check` CURRENT at 3.2.0, `manifests --check` CURRENT
for the thirty-three shipped adapters, the support-matrix, current-contracts and schema-page checks
CURRENT; the pin-path and parks-table gates; ruff 0.16.9, the pin, on the package, the gates and the
tests; `harness --update-golden` over all thirty-three adapters moving no golden; the harness over
all thirty-three and the conformance sweep from a wheel built from the staged tree; the
`cesmo_internal` builder's `--check`; and the wheel gate without `--mutation-check`, `13 checks, 0
failed`, its slice among them, whose `resources` and `harness` readings are `33 adapters, 789 fixture files` and
`33 adapters x 2 schema modes, 1512 fixture verdicts, 0 failed`. Read by the release round and not here: the same tree committed in a throwaway clone
at a local annotated `v3.8.0`, the wheel gate's `--mutation-check`, the build job's package test,
the docs build, CI and CodeQL on the pushed release commit, and everything about the upload. The
evidence categories of the new adapter, as generated on this tree: `internal_fixture` PRESENT,
`self_round_trip` NOT_APPLICABLE (it is ingest-only), `independent_expected`, `normative_schema`
and `independent_endpoint` ABSENT. **What is judged, each with its source.** The maintainer's
instruction of 2026-10-24 to implement the kit's Stage A, to decide its open points without asking
and to run the release, and the rulings the run lead took under it on those points, listed by id
in section 20 for the maintainer; the bounds the adapter declares with their basis. **What is NOT
claimed:** STANAG 4658 or AEDP-13 interoperability of any kind — the kit declares that binding
BLOCKED on its unresolved register N01 to N12, and no `stanag4658` class, manifest or claim exists;
that an Exchange a gateway wrote translates — every fixture is synthetic, and the gateway, the EOB
projector, the journal, egress and the normative plugin are not in this repository, so the
contract's strict readings have met the kit's specification, schema and examples and not a
producer's output; that the kit's reference validator agrees with the adapter everywhere — where it
is looser than the kit's own specification the adapter follows the specification, as
`FORMAT_COVERAGE.md` records; and the bridge on the package index — it reaches the Release as
source in the tag. No §58 line and no blocker.

**Re-qualification, 2026-10-25, the 3.9.0 release: the verdict is `ready for PR` (3.9.0), read
on the arc section 18's paragraph of this date names.** The release commit types
`PACKAGE_VERSION` **3.9.0** (MINOR, derived: `gates/bump_derivation.py --json` reported the arc
since `v3.8.0` as `{"kind": "MINOR", "number": "3.9.0", "unruled": []}` on the landing commit
before the number was typed), and the wire contract does not move: `SCHEMA_VERSION` stays
**3.2.0**, because no model, enum or published CDM schema changed (`schemas --check` CURRENT at
3.2.0; `git diff v3.8.0 -- schemas/` is empty — the record contract the three new adapters read
ships as package data under `registry/isr/` and is not a CDM schema). `KNOWN_CONTRACTS`, the
frozen contracts and the version matrix do not move. `ADAPTER_API_VERSION` 3.1.0, the manifest
schema 2.1.0 and the evidence schema 2.0.0 stay where they were, and the bridge
`synapse-link16-bridge` stays at 1.1.0, nothing under it having moved. The one unit the gate's
table cannot decide — the packaged record contract `registry/isr/isr-record.schema.json`, a
shipped file kind it has no class for (MINOR) — is ruled in `MIGRATIONS.md`'s 3.9.0 section, so on
the release commit without its tag the gate reads its ruling under the pending heading the roll
removed and refuses that one unit, and the bump tests join the tag-conditional set. What was
verified on the release tree before it was committed: the full suite on Python 3.11, 3.12 and
3.14, read by subtracting the tag-conditional set test by test; `schemas --check` CURRENT at
3.2.0, `manifests --check` CURRENT for the thirty-six shipped adapters, the support-matrix,
current-contracts and schema-page checks CURRENT; the pin-path and parks-table gates; ruff 0.16.9,
the pin, on the package, the gates and the tests; `harness --update-golden` over all thirty-six
adapters and the Digital NOTAM set moving no golden; the harness over all thirty-six and the
conformance sweep from a wheel built from the staged tree; the three STANAG 4559 fixture builders'
`--check`; and the wheel gate without `--mutation-check`, `13 checks, 0 failed`, its slice among
them, whose `resources` and `harness` readings are `36 adapters, 801 fixture files` and `36
adapters x 2 schema modes, 1530 fixture verdicts, 0 failed`. Read by the release round and not
here: the same tree committed in a throwaway clone at a local annotated `v3.9.0`, the wheel gate's
`--mutation-check`, the build job's package test, the docs build, CI and CodeQL on the pushed
release commit, and everything about the upload. The evidence categories of the three new
adapters, as generated on this tree: `internal_fixture` PRESENT, `self_round_trip`
NOT_APPLICABLE (each is ingest-only), `independent_expected`, `normative_schema` and
`independent_endpoint` ABSENT. **What is judged, each with its source.** The maintainer's
instruction of 2026-10-24 to implement the STANAG 4559 specification bundle, to decide its open
points without asking and to publish the result on GitHub and on the package index, and the
rulings the run lead took under it on those points, listed by id in section 20 for the
maintainer; the bounds the adapters declare with their basis; and the bundle's nine expected
Events, which the three adapters' tests reproduce byte for byte once projected to the CDM 3.0.0
contract the bundle was written against. **What is NOT claimed:** STANAG 4559 wire
interoperability of any kind — no AEDP-17, AEDP-18 or AEDP-19 wire message is read or written, no
NATO binding package is held, the stateful gateway of the specification is not in this
repository, its wire profiles C17, S18 and W19 are unimplemented, no peer was exercised, and the
bundle's own `nato_wire_compatibility_verified: false` stands; that a record a gateway wrote
translates — every fixture is synthetic, the bundle's records with a catalogue or stream footprint
moved into the Baltic rectangle, so the contract's strict readings have met the specification and
its bundle and not a producer's output; the half of seven acceptance cases that is the gateway's —
CDM-005, PARSE-003, PARSE-004, PARSE-006, PARSE-007, PARSE-008 and PARSE-010, each test naming its
case; and the bridge on the package index — it reaches the Release as source in the tag. No §58
line and no blocker.

**Re-qualification, 2026-10-26, the 3.9.1 release: the verdict is `ready for PR` (3.9.1), read on
the arc section 18's paragraph of this date names.** The release commit types `PACKAGE_VERSION`
**3.9.1** (PATCH, derived: `gates/bump_derivation.py --json` reported the arc since `v3.9.0` as
`{"kind": "PATCH", "number": "3.9.1", "unruled": []}` on the landing commit before the number was
typed), and the wire contract does not move: `SCHEMA_VERSION` stays **3.2.0**, because no model,
enum or published CDM schema changed (`schemas --check` CURRENT at 3.2.0; `git diff v3.9.0 --
schemas/` is empty). `KNOWN_CONTRACTS`, the frozen contracts and the version matrix do not move.
`ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0 stay where they
were; the bridge `synapse-link16-bridge` stays at 1.1.0, nothing under it having moved, and the
sibling `synapse-hla` is 1.0.0, nothing under `packages/hla/` moving with the release. The arc
carries no Bump ruling, so on the release commit without its tag the gate reads `declared 3.9.1 — a
PATCH over v3.9.0`, derives PATCH from the one signal and reads `1 check, 0 failed`, and the bump
tests are not in the tag-conditional set. What was verified on the release tree before it was
committed: the full suite on Python 3.11, 3.12 and 3.14, read by subtracting the tag-conditional set
test by test; `schemas --check` CURRENT at 3.2.0, `manifests --check` CURRENT for the thirty-six
shipped adapters, the support-matrix, current-contracts and schema-page checks CURRENT; the pin-path
and parks-table gates; ruff 0.16.9, the pin, on the package, the gates and the tests; `harness
--update-golden` over all thirty-six adapters and the Digital NOTAM set moving no golden; the
harness over all thirty-six and the conformance sweep from a wheel built from the staged tree; the
wheel gate without `--mutation-check`, `13 checks, 0 failed`, whose `resources` and `harness`
readings are `36 adapters, 801 fixture files` and `36 adapters x 2 schema modes, 1530 fixture
verdicts, 0 failed`; and the sibling's own check on the release tree, with the editable
`synapse-cdm` reading 3.9.1 — its offline group on Python 3.11, 3.12 and 3.14, its native build,
`ctest` and its `rti` group. Read by the release round and not here: the same tree committed in a
throwaway clone at a local annotated `v3.9.1`, the wheel gate's `--mutation-check`, the build job's
package test, the docs build, CI and CodeQL on the pushed release commit, and everything about the
upload. **What is NOT claimed:** for `synapse-hla`, compatibility with any customer simulator,
second RTI implementation or named installation — OpenRTI is its tested reference, its evidence
report reads `BLOCKED` with every release gate that needs the reference platform `BLOCKED`, its
evidence is `DEV-macOS-arm64` and `DEV-linux-aarch64` only, and `external_customer_interoperability`
reads `NOT_TESTED`; and either sibling on the package index — both reach the Release as source in
the tag. No §58 line and no blocker.

**Re-qualification, 2026-12-25, the 3.10.0 release: the verdict is `ready for PR` (3.10.0), read on
the arc section 18's paragraph of this date names.** The release commit types `PACKAGE_VERSION`
**3.10.0** (MINOR, derived: on `c35c085`, before the number was typed, `gates/bump_derivation.py` read
the arc since `v3.9.1` as MINOR, the next release at least 3.10.0, with four units unruled), and the
wire contract does not move: `SCHEMA_VERSION` stays **3.2.0**, because no model, enum or published CDM
schema changed (`schemas --check` CURRENT at 3.2.0; `git diff v3.9.1 -- schemas/` is empty). The four
units are the GeoPackage reader's, left by `f07e877` for this round, and `MIGRATIONS.md`'s 3.10.0
section rules each of them PATCH beside the `iwxxm` landing's one ruling and the TAK landing's fifteen. `KNOWN_CONTRACTS`, the
frozen contracts and the version matrix do not move. `ADAPTER_API_VERSION` 3.1.0, the manifest schema
2.1.0 and the evidence schema 2.0.0 stay where they were, and so do the sibling distributions
`synapse-link16-bridge` 1.1.0 and `synapse-hla` 1.0.0, nothing under either having moved. The third
sibling, `synapse-tak-bridge` 0.1.0, takes its floor at `synapse-cdm` 3.10.0 in this commit and is in
the tag and not on the index. **One adapter changes what a consumer reads:** `tak` 1.1.0 returns a
`PlanObject` and a `PLAN_INJECT` event for a drawing, a rectangle, a route or a point marker, refuses
a malformed one, and reads UNKNOWN for a type that is not an atom; its landing rules that a MINOR in
`MIGRATIONS.md`, and the release notes state it before anything else. What was
read on the release tree: `schemas --check`, `manifests --check` for the forty shipped adapters, the
support-matrix and current-contracts checks CURRENT; ruff 0.16.9, the pin; the harness over all forty,
931 fixture verdicts and 0 failed; the conformance sweep with the release workflow's required set, all
forty CONFORMANT; the wheel gate with `--mutation-check`, `13 checks, 0 failed`, whose `resources` and
`harness` readings are `40 adapters, 971 fixture files` and `40 adapters x 2 schema modes, 1862 fixture
verdicts, 0 failed`; and the release notes rendered the pipeline's way, whose length was measured
against GitHub's 125,000-character limit on a Release body, the limit that refused the 3.9.0 Release. The suite's counts, untagged and at a local annotated
`v3.10.0` in a throwaway clone, are the release commit's and the release round's to state. Not read
here: `CI` and `CodeQL` on the pushed release commit, and everything about the upload. **What is NOT
claimed:** that any of the four new adapters has met anything but this repository's own fixtures —
every one is synthetic, and no recorded traffic, no operational report and no other implementation was
read or exercised; a position from `cat010`'s relative items without the sensor's position, or from
`cat020`'s Cartesian item at all; for `iwxxm`, any report type but METAR, SPECI and TAF, any
release but 2025-2, or a Schematron run; and, for `tak` 1.1.0 and the bridge, interoperability with a
particular ATAK or TAK Server release, the bridge's reference tests being skipped without material
this repository does not hold and the maintainer's live test having left no record in it. No §58 line and no blocker.

**Re-qualification, 2026-12-25, the 3.11.0 release: the verdict is `ready for PR` (3.11.0), read on
the arc section 18's paragraph of this date and number names.** The release commit types
`PACKAGE_VERSION` **3.11.0** (MINOR, derived: on `ab4f8eb`, before the number was typed,
`gates/bump_derivation.py` read the arc since `v3.10.0` as MINOR, the next release at least 3.11.0,
with nothing unruled), and the wire contract does not move: `SCHEMA_VERSION` stays **3.2.0**, because
no model, enum or published CDM schema changed (`schemas --check` CURRENT at 3.2.0; `git diff v3.10.0
-- schemas/` is empty). `KNOWN_CONTRACTS`, the frozen contracts and the version matrix do not move.
`ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0 stay where they
were, and so do the versions of the sibling distributions `synapse-link16-bridge`, `synapse-hla` and
`synapse-tak-bridge`. The fourth sibling, `synapse-swim-bridge` 0.1.0, is in the tag and not on the
index. No released adapter changes what a consumer reads. What was read on the release tree: `schemas
--check`, `manifests --check` for the forty-five shipped adapters, the support-matrix and
current-contracts checks CURRENT; ruff, the pin; and the harness over all forty-five, 1111 fixture
verdicts and 0 failed. The suite's counts at a local annotated `v3.11.0` in a throwaway clone and the
wheel gate's reading are taken on the release commit itself, so they are the release round's to state. Not read here:
`CI` and `CodeQL` on the pushed release commit, and everything about the upload. **What is NOT
claimed:** that any of the five new modules has met anything but this repository's own fixtures —
every one is synthetic, and no recorded traffic, no operational message and no other implementation was
read or exercised; the right time for a `cat001` record received more than 256 seconds after its stamp,
or 192 near midnight; a reading of a FIXM message without a timestamp unless the caller gives one; and,
for `synapse-swim-bridge`, conformance with the profile or interoperability with any broker or SWIM
service, its tests having used a loopback peer only. No §58 line and no blocker.

**Re-qualification, 2026-12-25, the 3.12.0 release: the verdict is `ready for PR` (3.12.0), read on
the arc section 18's paragraph of this date and number names.** The release commit types
`PACKAGE_VERSION` **3.12.0** (MINOR, derived: on `e69a1df`, before the number was typed,
`gates/bump_derivation.py` read the arc since `v3.11.0` as MINOR, the next release at least 3.12.0,
with nothing unruled), and the wire contract does not move: `SCHEMA_VERSION` stays **3.2.0**, because
no model, enum or published CDM schema changed (`schemas --check` CURRENT at 3.2.0; `git diff v3.11.0
-- schemas/` is empty). `KNOWN_CONTRACTS`, the frozen contracts and the version matrix do not move.
`ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0 stay where they
were, and no sibling distribution's version moved. No released adapter changes what a consumer reads. What was
read on the release tree: `schemas --check`, `manifests --check` for the fifty shipped adapters, the
support-matrix and current-contracts checks CURRENT; and the harness over all fifty, 1257 fixture
verdicts and 0 failed. The suite's counts at a local annotated `v3.12.0` in a throwaway clone, ruff and
the wheel gate's reading are taken on the release commit itself, so they are the release round's to
state. Not read here: `CI` and `CodeQL` on the pushed release commit, and everything about the upload.
**What is NOT claimed:** that any of the five new modules has met anything but this repository's own
fixtures and the publishers' examples — every packaged fixture is synthetic and no recorded traffic was
read; anything about ASTM F3411; and a reading of the text whose syntax is ICAO Doc 4444's, which is
carried and not checked. No §58 line and no blocker.

**Re-qualification, 2026-12-25, the 3.13.0 release: the verdict is `ready for PR` (3.13.0), read on
the arc section 18's paragraph of this date and number names.** The release commit types
`PACKAGE_VERSION` **3.13.0** (MINOR, derived: on `016370a`, before the number was typed,
`gates/bump_derivation.py` read the arc since `v3.12.0` as MINOR, the next release at least 3.13.0,
with nothing unruled), and the wire contract does not move: `SCHEMA_VERSION` stays **3.2.0**, because
no model, enum or published CDM schema changed (`schemas --check` CURRENT at 3.2.0; `git diff v3.12.0
-- schemas/` is empty). `KNOWN_CONTRACTS`, the frozen contracts and the version matrix do not move.
`ADAPTER_API_VERSION` 3.1.0, the manifest schema 2.1.0 and the evidence schema 2.0.0 stay where they
were, and no sibling distribution's version moved. No released adapter changes what a consumer reads.
What was read on the release tree: `schemas --check`, `manifests --check` for the fifty-one shipped
adapters, the support-matrix and current-contracts checks CURRENT; and the harness over all
fifty-one, 1321 fixture verdicts and 0 failed. The suite's counts at a local annotated `v3.13.0` in a
throwaway clone, ruff and the wheel gate's reading are taken on the release commit itself, so they are
the release round's to state. Not read here: `CI` and `CodeQL` on the pushed release commit, and
everything about the upload. **What is NOT claimed:** that `gmdss_dsc` has met anything but this
repository's own synthetic fixtures, or a reading of the sentence form that carries a call between
devices, whose standard is not held. No §58 line and no blocker.

## 20. Blockers

```text
(none)
```

No §56 item is red on this commit, no pipeline stage a branch can reach is red, and nothing in
section 15 rises to a blocker. Two earlier reports also had no blocker and the releases they
certified still failed — because each defect lived in a step no branch dispatch could exercise: one
whose input was the index's version list, one whose input was the ref. Both are repaired, both are
green here, and the second is additionally proved by a module that replays the ref-dependent steps
against a real tag before it is pushed. Limitations 1 and 2 record the two standing tags and the
structural limit of a branch dispatch, and both are properties of the releases that did not
complete rather than of this tree.

**Re-qualification, 2026-09-17: none.** No §56 item is red on the commit section 18's paragraph of
this date names, no CI job is red on it, the pending arc leaves nothing unruled, and nothing in
section 15 — every item of which now carries its 2026-09-16 correction where the audit closed it —
rises to a blocker. The machine-readable statement below is unchanged.

**Re-qualification, 2026-09-21, the 3.1.0 release: none.** No §56 item is red on the arc section
18's paragraph of this date names, `CI` run 35591088608 is green on its tip, the pre-step's
`pending.unruled` is the empty list, and nothing in section 15 or in the arc's own remaining-gaps
table (external evidence categories, a draft specification, an optional extra) rises to a
blocker. The machine-readable statement below is unchanged.

**Re-qualification, 2026-09-21, the 3.1.1 corrective: none.** `v3.1.0` was refused by a step of
its own release workflow and not by any §56 item: the gate job that runs §56's checks on the
tagged commit passed every one of them, and the tree it judged is the tree this commit carries
plus `MIGRATIONS.md`, `version.py` and the workflow's repair. The pre-step's `pending.unruled` is
the empty list. The machine-readable statement below is unchanged.

**Re-qualification, 2026-10-06, the 3.2.0 release: none.** No §56 item is red on the arc section
18's paragraph of this date names, `CI` run 37383304553 is green on its tip on all eleven jobs and
`CodeQL` run 37383304435 on the same commit succeeded, the pre-step's `pending.unruled` is the
empty list,
and nothing in section 15 or in the arc's own remaining gaps (the OpenDIS comparison CI does not
run, case A12's evidence route, two SDK defects outside this adapter's claims) rises to a blocker.
The machine-readable statement below is unchanged.

**Re-qualification, 2026-10-06, the docs audit at the release: none.** `CI` run 37425184014 on
the release commit was red on the job `npm audit over docs/`, five advisories reviewed into the
advisory database after the arc's green run, and on the nine tag-conditional tests, which a tag on the tree resolves. The
commit section 18's paragraph of this date names clears the first with four floors; with them the
job's decision step reads `OK`, and the tag-conditional set reads zero failed at a local annotated
`v3.2.0` in a throwaway clone. That commit has not been pushed, so no `CI` run on it is quoted
here. The machine-readable statement below is unchanged.

**Re-qualification, 2026-10-07, the 3.3.0 release: none.** On the arc section 18's paragraph of
this date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every
check read on the release tree is green outside the tag-conditional set of nine, which a tag on the
tree resolves, and nothing in section 15 or in the arc's own open items (the contract comparison
CI does not run, five items outside this adapter's claims) rises to a blocker. The machine-readable
statement below is unchanged.

**Re-qualification, 2026-10-11, the 3.4.0 release: none.** On the arc section 18's paragraph of
this date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every
check read on the release tree is green outside the tag-conditional set, which a tag on the tree
resolves, and nothing in section 15 or in the arc's own open items (the native rows blocked on
external evidence, F01 on its named rig, four recorded items outside this adapter's claims) rises to a
blocker. The machine-readable statement below is unchanged.

**Re-qualification, 2026-10-16, the 3.5.0 release: none.** On the arc section 18's paragraph of
this date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every
check read on the release tree is green outside the tag-conditional set, which a tag on the tree
resolves, the wheel-gate failure CI read on the landing is repaired in the release commit, and
nothing in section 15 or in the arc's own open items (the private readings of real files the
maintainer keeps, listed for the maintainer with the licence classes of the two documents this
release cites by reference) rises to a blocker. The machine-readable statement below is unchanged.

**Re-qualification, 2026-10-18, the 3.6.0 release: none.** On the arc section 18's paragraph of
this date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every
check read on the release tree is green outside the tag-conditional set, which a tag on the tree
resolves, and nothing in section 15 or in the arc's own open items rises to a blocker. The open
items are listed for the maintainer and not argued here: the licence classes of the documents this
release cites by reference — WMO-No. 306 and the NCEP GRIB2 pages (`grib2`), TIFF 6.0 beside OGC
GeoTIFF 1.1 and OGC COG 1.0 (`cog`), the W3C PNG specification, OPEN, and IEM's pages, cited by URL
(`iem_n0q`) — beside the two the 3.5.0 release listed, the AirNow Data Exchange Guidelines and
readsb's `README-json.md`; Code Table 3.2's two radii against the published table (`grib2`, recorded
by reference in its pin with GDAL 3.13.3's agreeing reading); the GRIB2 parameter units, stated only
for the rows the pin lists; the maintainer's own re-run of the `grib2` and `cog` builders' `--check
--require-gdal` on a named GDAL build before the release, recorded in the pins (on the release tree
with GDAL 3.13.3 on the path both read `CURRENT`, the seven messages and the eight files re-written
by GDAL); the private readings of real files —
the text of IEM's `gentime`, which ancillary chunks and filter types a real N0Q composite carries, a
real GRIB2 message and GeoTIFF; one complex-packing field with fewer present values than its order
of differencing is walked twice, linear in its points and with no memory held (`grib2`, recorded and
not changed: the fix is not one line); and the domain of a values summary, the contract owner's.
The machine-readable statement below is unchanged.

**Re-qualification, 2026-10-24, the 3.7.0 release: none.** On the arc section 18's paragraph of
this date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every
check read on the release tree is green outside the tag-conditional set, which a tag on the tree
resolves, and nothing in section 15 or in the arc's own open items rises to a blocker. The open
items are listed for the maintainer and not argued here: the licence classes of the documents this
release cites by reference — the BarentsWatch Historic AIS API page (`barentswatch_hais`) and MET
Norway's Frost concepts page and element table (`frost_observations`), each recorded as
`PUBLIC_GOVERNMENT` in its pin — beside the ones the 3.5.0 and 3.6.0 releases listed; the private
readings of real responses — a real Historic AIS track with its sentinels and duplicate instants, a
real `ObservationResponse` with its quality codes and parallel sensors; the `synapse-decode` rows
for the two adapters, a follow-on with its own landing; and, outside this release's tree, the HIGH
NORTH pipeline's own fit window, which drops a replay day's daily Frost events because their
`observed_at` is the next midnight and the window is end-exclusive — a defect of the pipeline that
offered the adapters, not of anything in this repository, recorded for its author. The
machine-readable statement below is unchanged.

**Re-qualification, 2026-10-25, the 3.8.0 release: none.** On the arc section 18's paragraph of
this date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every
check read on the release tree is green outside the tag-conditional set, which a tag on the tree
resolves, and nothing in section 15 or in the arc's own open items rises to a blocker. The open
items are listed for the maintainer and not argued here: the licence class of the contract this
release carries — SC CESMO Internal Exchange 1.0.0, the internal JSON contract of the
SynapseCommand STANAG 4658 CESMO and EOB Engineering Kit 1.0 (Decent Cybersecurity, 4 October
2026), the repository owner's own kit, recorded as `OPEN`, whose schema, five synthetic examples
and expected projection the maintainer released into this repository on 2026-10-24 — beside the
ones the 3.5.0, 3.6.0 and 3.7.0 releases listed; the rulings the run lead took on the kit's open
points under the maintainer's instruction of 2026-10-24, C-01 to C-15 in the lead's record, each
for the maintainer to confirm or reverse — C-01 the Stage A scope and the BLOCKED binding, C-02 the
parked `residual`, C-03 the two depth bounds, C-04 the provisional binding, claim and licence, C-05
the mapping values the kit leaves open, C-06 the contract's strictness over the kit's validator,
C-07 the refusals that are both a `CesmoError` and the base class's, C-08 the kit's artefacts
carried into the tree, C-09 the ordinal #34 (its roster figure corrected by the landing to
thirty-two to thirty-three), C-10 the identities, C-11 the tests and the fuzz target, C-12 the
acceptance ledger kept outside the tree, C-13 the hosting, C-14 the constructor and C-15 the
recorded deviations from the kit's validator; the kit's own unresolved register N01 to N12, which
blocks the STANAG 4658 binding and is the kit owner's to resolve, not this repository's; and an
Exchange written by a real gateway, which nothing in this repository has read. The
machine-readable statement below is unchanged.

**Re-qualification, 2026-10-25, the 3.9.0 release: none.** On the arc section 18's paragraph of
this date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every
check read on the release tree is green outside the tag-conditional set, which a tag on the tree
resolves, and nothing in section 15 or in the arc's own open items rises to a blocker. The open
items are listed for the maintainer and not argued here: the licence class of the contract this
release carries — the internal ISR gateway record `urn:synapsecommand:isr:record:1` of SC ISR 4559
001, the SynapseCommand STANAG 4559 engineering specification (revision 1.0, 4 October 2026), the
repository owner's own specification, recorded as `OPEN`, whose contract schema ships byte for
byte as package data, whose nine synthetic records and nine expected Events are carried verbatim
as test data, and whose fixture manifest is pinned by digest and not carried; no third-party
standard text ships, and the NATO AEDP-17, AEDP-18 and AEDP-19 texts and binding files are not in
the tree and not claimed — beside the ones the 3.5.0 to 3.8.0 releases listed; the rulings the run
lead took on the bundle's open points under the maintainer's instruction of 2026-10-24, L-01 to
L-18 in the lead's record, each for the maintainer to confirm or reverse — L-01 the translation
layer alone, the gateway not built and its capability report, L-02 and L-16 the numbers (the
ordinals #35 to #37 and this release's 3.9.0 after the 3.8.0 release of the same day), L-03 the
`residual: legacy` stance and the legacy census of seventeen, L-04 the provisional binding, claim
and evidence declaration, L-05 `ISR-ID-001` as the one transformation, L-06 the identity's
canonical form, L-07 the bundle's files as test data and the byte-for-byte oracle, L-08 the
packaged contract, L-09 the transport rules on octets and the §20 caps as project defaults, L-10
the acceptance-case accounting, L-11 the fixtures moved into the Baltic rectangle and the
one-octet-over case fed in memory, L-12 to L-14 the roles and the concurrent arcs, and L-15 the
Homebrew SQLite 3.54.1 behaviour of the `geopackage` authorizer that the arc's Python 3.14 reading
pinned around and did not repair, and L-17 the bundle's fixture manifest pinned by digest and not
carried, because the repository's secret scanner reads its `object_key` lines as key assignments and
`.gitleaks.toml` admits no allowlist, with the landing amended for it and the arc's unreleased
branch force-pushed once, and L-18 the amended landing rebased unchanged onto `main`'s 3.8.0
docs-deploy commit and published as `soif/release-3.9.0`, `soif/stanag4559-1.0` left at the
superseded first push for the maintainer to delete — and the accepted round decisions beside them,
among them the
2,048-position geometry cap, which a sweep of n log n would let rise; the gateway increments the
specification describes, which the arc did not build; the NATO binding package (IDL, WSDL, XSD,
metadata dictionary, amendments), which the bundle declares blocked and which no wire profile can
be designed without; an independent S18 or W19 peer, which nothing in this repository has
exercised; the wire profiles C17, S18 and W19 themselves; the `synapse-decode` rows for the three
translators, which the hosted table does not carry; and a record written by a real gateway, which
nothing in this repository has read. The machine-readable statement below is unchanged.

**Re-qualification, 2026-10-26, the 3.9.1 release: none.** On the arc section 18's paragraph of this
date names and on the release tree, the pre-step's `pending.unruled` is the empty list, every check
read on the release tree is green outside the tag-conditional set, which a tag on the tree resolves,
the one job red on the landing — `CodeQL`'s `python` analysis, on four `py/redos` findings in a test
module of the sibling — reads `success` on the landing fix section 18's paragraph of this date
names, its gate at 0 results, and nothing in section 15 or in the arc's own open items rises to a
blocker. What the release carries for `synapse-hla`, for the licence review: OpenRTI's licence texts
under `packages/hla/licences/openrti/`, byte for byte the archive's, of which the two LGPL texts are
the distribution's `license-files` beside `LICENSE` and `NOTICE`; the five RPR FOM 2.0 modules and
the OpenRTI archive are NOT tracked — each is pinned by SHA-256 in `pins.json` and read where it is;
and the handoff bundle, its specification and its acceptance-case file are NOT in the tree. The open
items are listed for the maintainer and not argued here: the reference-platform run (Linux x86_64,
Ubuntu 24.04, GCC 13, CMake 3.28 to 3.31) that every `BLOCKED` gate of the evidence report names,
R42's performance measurement among them; a customer simulator or a second RTI implementation, which
nothing in this repository has exercised; the index project for `synapse-hla`, which needs a pending
publisher registered on pypi.org by the account owner and an upload job in `publish.yml`, beside the
bridge's, which has waited for the same act since 3.4.0; and the owner points the evidence report
records. The machine-readable statement below is unchanged.

**Re-qualification, 2026-12-25, the 3.10.0 release: none.** On the arc section 18's paragraph of this
date names and on the release tree, the arc's rulings are complete, every check read on the release
tree is green outside the tag-conditional set, which a tag on the tree resolves, and nothing in section
15 or in the arc's own open items rises to a blocker. Point L-15 of the 3.9.0 paragraph above, the
Homebrew SQLite 3.54.1 behaviour of the `geopackage` authorizer, is closed by `f07e877`. The open items
are listed for the maintainer and not argued here: the length of the Release body, whose Known
limitations section grows with the roster and leaves a few thousand characters under GitHub's limit
at forty adapters, so the release job needs a bounded body before a further batch of adapters is
released; the two `domutils` exceptions, which expire on 2027-02-22; recorded traffic or a second
implementation for each of the four adapters, which nothing in this repository has exercised; the
external reference material for the bridge's skipped tests; and the
index projects for the three sibling distributions, of which two have waited for the account owner
since 3.4.0 and 3.9.1. The machine-readable statement below is unchanged.

**Re-qualification, 2026-12-25, the 3.11.0 release: none.** On the arc section 18's paragraph of this
date and number names and on the release tree, the arc's rulings are complete, and nothing in section 15
or in the arc's own open items rises to a blocker. The first open item of the 3.10.0 paragraph above,
the length of the Release body, is closed by `79f685d`, which links the known limitations and holds the
length by a test at twice the roster. The open items are listed for the maintainer and not argued here:
the two `domutils` exceptions, which expire on 2027-02-22; recorded traffic or a second implementation
for each of the five new modules; a test of `synapse-swim-bridge` against a real broker, for which its
README holds the procedure; and the index projects for the four sibling distributions. The
machine-readable statement below is unchanged.

**Re-qualification, 2026-12-25, the 3.12.0 release: none.** On the arc section 18's paragraph of this
date and number names and on the release tree, the arc's rulings are complete, and nothing in section 15
or in the arc's own open items rises to a blocker. The open items are listed for the maintainer and not
argued here: the two `domutils` exceptions, which expire on 2027-02-22; recorded traffic or a second
implementation for each of the five new modules; and the open items of the 3.11.0 paragraph above that
this arc did not touch. The machine-readable statement below is unchanged.

**Re-qualification, 2026-12-25, the 3.13.0 release: none.** On the arc section 18's paragraph of this
date and number names and on the release tree, no ruling is owed, and nothing in section 15 or in the
arc's own open items rises to a blocker. The open items are listed for the maintainer and not argued
here: the two `domutils` exceptions, which expire on 2027-02-22; a recorded call or a second
implementation for `gmdss_dsc`; the `NOTICE` copy in `packages/hla`; and the open items of the
paragraphs above that this arc did not touch. The machine-readable statement below is unchanged.

## Appendix — §58's definition of done, line by line

Each line of spec §58 with the file that satisfies it, and the ones that are satisfied only as
files because a branch cannot execute them.

| §58 line | satisfied by | verdict |
|---|---|---|
| Adapter API v2 exists | `adapter.py`, `ARCHITECTURE.md` §1 | yes |
| Version model exists | `VERSIONING.md`, `version.py` (six axes) | yes |
| Direction model exists | `ARCHITECTURE.md` §2, `adapter.py` | yes |
| residual-data rule exists | `ARCHITECTURE.md` §5, `models.Residual`, `lossless.residual_block()` | yes |
| provenance rule exists | `ARCHITECTURE.md` §4 rule 5, `models.SourceRef`, seven added fields | yes |
| manifest schema exists | `schemas/manifests/adapter-manifest.schema.json` | yes |
| every existing adapter has a manifest | `manifests/*.json`, 14 | yes |
| manifests are tested | `tests/test_cdm_manifests.py`, 42 passed; `--check` CURRENT | yes |
| Conformance Suite v2 exists | `suite.py`, checks A–O | yes |
| existing checks retained | A–F, unchanged verdicts | yes |
| new generic checks implemented | G–O | yes |
| machine-readable results exist | `--format json`, byte-identical across two sweeps | yes |
| geometry foundation exists | `geo.py`, union of six + `BoundingBox` + CRS policy | yes |
| temporal validity exists | `models.TemporalValidity`, `Period` | yes |
| route/area foundation exists | `models.Route`, `RouteLeg`, `Waypoint`, `Area` | yes |
| quality/provenance support exists | `models.Quality`, `SourceHash`, `OperationalStatus` | yes |
| residual preservation exists | `models.Residual`, `lossless.classify` | yes |
| evidence schema exists | `evidence.py`, `EVIDENCE_SCHEMA_VERSION` 1.0.0 | yes |
| fixtures carry provenance | 39 `PROVENANCE.json`, `provenance` → COMPLETE | yes |
| adapters can emit evidence | `synapse evidence generate --all`, 14 records | yes |
| badges derive from evidence | `synapse evidence badges`, which refuses without a record (exit 2) | yes |
| SECURITY.md | `SECURITY.md`, 162 lines | yes |
| secret scanning | platform + `.gitleaks.toml` + the `secrets` CI job | yes |
| push protection where available | enabled in P5 | yes |
| parser safety policy | `SECURITY.md`, `capabilities.limits` on all fourteen | yes |
| dependency review | `dependency-review.yml`, `fail-on-severity: high` | yes, and pull-request-only by the action's own trigger |
| Dependabot | `.github/dependabot.yml`, three ecosystems, and `docs-audit` enforcing its npm findings on every push | yes |
| vulnerability scanning | `pip-audit --strict` over the third-party closure ×3 sites plus `npm audit` at high, in CI and in the release gate | **yes — and green in the release gate at a release version, which is the case round PP repaired** |
| CodeQL | `codeql.yml` + `gates/codeql_gate.py`, 0 blocking, and the release gate now selects the analysis by COMMIT | **yes — and the case round PQ repaired is proved by `release_ref_rehearsal.py` against `v2.1.1`, not by this branch dispatch** |
| SBOM | `publish.yml` `build`, syft over the clean-install environment, both formats, plus a `cyclonedx-py` cross-check | yes — green on this commit |
| build attestation | `publish.yml` `attest`, Sigstore + `gh attestation verify`, 5 subjects | yes — executed and verified on this commit |
| repeatable CI release pipeline | `publish.yml`, six jobs in §50's order, green through `attest` | yes for every stage a branch can reach |
| GitHub Release | `publish.yml` `release`, notes from `synapse release-notes` | written, tag-gated, and never yet executed |
| PyPI publication | `publish.yml` `publish`, OIDC, `pypi` environment | written, tag-gated, and never yet executed |
| witness format | `build_witness.py`, `gates/witness_verify.py`, `releases/witness/README.md` | yes |
| main/release rules | `VERSIONING.md` §5.1, `MIGRATIONS.md`'s pipeline section, exercised twice by round PR | yes |
| All existing public adapters continue to work | section 14: 0 paths removed, 1 value moved | yes |

**Thirty-five of §58's thirty-seven lines are satisfied.** Two remain satisfied **as files** and
tag-gated by design — the PyPI publication and the GitHub Release — and they cannot execute on a
branch at all. They are the two neither refused tag run ever reached, and the corrective release is
where they first run. **None is red.**

Two of the thirty-five carry a qualification worth reading rather than burying: dependency review
runs on pull requests only, because that is what `actions/dependency-review-action` supports, and
the release pipeline's green covers every stage a branch can reach and not the three the tag guard
holds back.

```yaml
blocked: []
```
