# Versioning — the axes, what moves each, and where each is authored

This document is **normative**. It fixes the version axes this framework carries, the rule that
decides where a new axis belongs, and the relationships between axes — including the relationships
that MUST NOT exist.

It states figures, and every figure it states is derived from the tree by
`tests/test_cdm_architecture_docs.py` rather than trusted here. A version number written into
prose and checked nowhere is the defect this repository has repaired most often.

Its two companions carry the rest of the freeze: [`ARCHITECTURE.md`](ARCHITECTURE.md) is the
adapter contract, and [`INTEROPERABILITY.md`](INTEROPERABILITY.md) is what the framework is, is
not, and how an implementer arrives at a conforming adapter.

---

## 1. The rule that decides where an axis lives

**An axis belongs where the thing it versions is authored.** That is `version.py`'s own rule, in
its own words, and it is the reason three of the axes below are Python constants and the others are
not: a version that lives beside the artefact it describes cannot go stale relative to it, and a
version copied into a Python file so that a Python program can read it conveniently is a second
statement of the same fact.

Two consequences, both normative:

- A new axis MUST be authored where its subject is authored. A profile's version belongs in the
  profile document; the ontology's belongs in the ontology's own metadata; the distribution's
  belongs in the file the packaging reads.
- No axis is DERIVED from another. Nothing in this package computes one axis from another,
  `tests/test_cdm_packaging.py` sweeps for an assignment that would, and the SC-OES specification
  forbids deriving `SC_OES_VERSION` from either number beside it.

---

## 2. The axes

The specification this campaign implements names six axes. The tree already carries six. They
overlap in three, so the union is nine, and all nine are listed — the framework's version model is
the whole set and not the subset one document happened to enumerate.

**Dated correction, 2026-09-07 (round P1, and the sentence above is left standing as written).**
The tree now carries EIGHT: `ADAPTER_API_VERSION` and `MANIFEST_SCHEMA_VERSION` were declared in
`packages/cdm/synapse_cdm/version.py` by P1, so their rows below have stopped reading "added by
P1 / not yet declared" and carry the tree's own name, reading and line. **The union is unmoved at
nine** — both were already rows here, which is what listing an owed axis before it exists is for —
and that is why the sentence above is corrected rather than rewritten: its arithmetic is still
right and only its middle clause has been overtaken. `EVIDENCE_SCHEMA_VERSION` is still owed, by
P4.

**Dated correction, 2026-09-08 (round P4; the two paragraphs above are left standing as written).**
Nothing is owed any more. `EVIDENCE_SCHEMA_VERSION` was declared by P4 at
`packages/cdm/synapse_cdm/version.py:313`, so its row below has stopped reading "added by P4 /
not yet declared" and carries the tree's own name, reading and line — the last of the three rows
this table listed before the constant existed. **The union is unmoved at nine for the third
time**, and the tree's tally is now nine as well, which is the first moment since this table was
written that the two numbers have been equal for a reason rather than by arithmetic.

*Dated note, 2026-09-16: `version.py:313` was the constant's line when that correction was
written; `EVIDENCE_SCHEMA_VERSION` has since moved to `version.py:371`, the reading its row in the
table below carries — two lines further down than that morning's 369, because the semver
pattern the file gained the same day brought `import re` above every constant. And to
`version.py:392` at the 2.2.0 release of 2026-09-17, when `PACKAGE_VERSION` gained the dated
paragraph every release adds above it; the table is re-read at every release and this note is
not, so the table's figure is the one to trust.*

**Two readings moved in the same round and both are corrections rather than rewrites.**
`MANIFEST_SCHEMA_VERSION` reads `1.1.0`: §34 of the specification needs an "explicit documented
exception" a loss classifier can act on, so `AdapterMetadata.limitations` widened from
`list[str]` to `list[str | Limitation]` and a `Limitation` carries machine-readable
`unsupported_paths`. That is a new optional SHAPE the field accepts, which §3's row below calls a
MINOR, and no existing manifest becomes invalid: all fourteen keep plain sentences and their
`adapter` blocks are byte-identical across the bump. The line citations in the table below moved
too — every one of them, because a new constant was inserted into `version.py` — and they are
re-read here rather than carried over.

**Dated correction, 2026-09-08 (round P5; every paragraph above is left standing as written).**
`MANIFEST_SCHEMA_VERSION` reads `1.2.0`. §40 requires input bounds and M's F5.4 ruling requires a
DECLARED bound to record where its number came from, so `Limits` gained `declared_because` — the
mirror of `absent_because`, keyed by the same five field names, carrying the kind (normative
maximum or implementation cap), the source, the enforcement point and the test. MINOR on §3's row
below: the field defaults to `{}`, so a manifest written against `1.1.0` still validates and no
existing field changed shape. This time all fourteen manifests move in their `adapter` block as
well as their envelope, because all fourteen now DECLARE `max_input_bytes` and so lose an
`absent_because` entry and gain a basis. The evidence row's line citation moved with it — nine
comment lines were added above `MANIFEST_SCHEMA_VERSION` — and both are re-read here.

| axis | spec name | tree name | version today | authored in |
|---|---|---|---|---|
| Python package | `PACKAGE_VERSION` | `PACKAGE_VERSION` | `PACKAGE_VERSION` is `3.13.0` | `packages/cdm/synapse_cdm/version.py`, the top-level assignment of `PACKAGE_VERSION` |
| CDM schema | `CDM_SCHEMA_VERSION` | `SCHEMA_VERSION` | `SCHEMA_VERSION` is `3.2.0` | `packages/cdm/synapse_cdm/version.py`, the top-level assignment of `SCHEMA_VERSION` |
| SC-OES specification | `SC_OES_VERSION` | `SC_OES_VERSION` | `SC_OES_VERSION` is `0.1.0` | `packages/cdm/synapse_cdm/version.py`, the top-level assignment of `SC_OES_VERSION` |
| Adapter API | `ADAPTER_API_VERSION` | `ADAPTER_API_VERSION` | `ADAPTER_API_VERSION` is `3.1.0` | `packages/cdm/synapse_cdm/version.py`, the top-level assignment of `ADAPTER_API_VERSION` |
| Manifest schema | `MANIFEST_SCHEMA_VERSION` | `MANIFEST_SCHEMA_VERSION` | `MANIFEST_SCHEMA_VERSION` is `2.1.0` | `packages/cdm/synapse_cdm/version.py`, the top-level assignment of `MANIFEST_SCHEMA_VERSION` |
| Evidence schema | `EVIDENCE_SCHEMA_VERSION` | `EVIDENCE_SCHEMA_VERSION` | `EVIDENCE_SCHEMA_VERSION` is `2.0.0` | `packages/cdm/synapse_cdm/version.py`, the top-level assignment of `EVIDENCE_SCHEMA_VERSION` |
| Operational Ontology | — | — | declared in its own metadata | `ontology/*.ttl`, projected into `registry/sc_oes/ontology_terms.json` |
| Profile versions | — | — | one per profile, declared per document | each profile document, and `registry/sc_oes/profiles.json` |
| Event semantic major | — | — | a segment of the identifier | the `type_id` itself, e.g. `sc.pnt.gnss_interference.v1` |

**The spec's example figures are illustrative and this table's are readings.** The specification's
version model section carries an example in which the CDM sits at `1.1.0`; the tree governs, and
the tree's readings are the six cells above, each in the form `CONSTANT` is `x.y.z` that
`tests/test_cdm_architecture_docs.py` compares with `version.py`'s own constant.

**Dated correction, 2026-09-20 (audit remediation F09; every paragraph above is left standing as
written).** The `authored in` column no longer carries a `version.py` line number. Every one of
those numbers moved at every insertion above it — the dated note above records four readings for
one constant in four days — and the gate that held them caught the drift only after a release had
to re-point them. The column now names the constant's top-level assignment, which is what a reader
searches for and what a rename would break, and the same test holds each row to a top-level
assignment that exists; the reading itself is held by the `is` form. The rendered readings, by
constant name, are also on the documentation site's *Current contracts* page
(`docs/docs/current-contracts.mdx`, generated by `gates/current_contracts.py`).

### 2.1 The one name that differs, and why it is not renamed

The specification calls the CDM schema's axis `CDM_SCHEMA_VERSION`. The tree calls it
`SCHEMA_VERSION`, and has since first release. **The name is not changed and this table is the
mapping.**

Renaming it would be renaming a public name in the distribution's surface, which under this
repository's bump rules is not a MINOR to be typed but a two-release procedure; and adding
`CDM_SCHEMA_VERSION` as an alias constant would put two names on one fact, which is the arrangement
`version.py` argues against for the whole length of its docstring. A reader arriving from the
specification needs one sentence of mapping, and this is that sentence.

### 2.2 The three axes that do not become Python constants

The Operational Ontology's version, each profile's version and an event type's semantic major are
axes of this framework and are listed above as such. They are NOT Python constants, on §1's rule:

- the **ontology** is authored in Turtle, and Turtle is the authority — the registry projection is
  derived from it;
- each **profile** is authored in its own document, and seven independent numbers that happen to be
  equal today are still seven numbers;
- an event type's **semantic major** is a SEGMENT OF THE IDENTIFIER rather than a field beside it,
  so a consumer matching on the string cannot fail to notice a breaking change to that type's
  semantics.

Listing them here as framework axes rather than as internal details of one specification is
deliberate: an implementer negotiating compatibility needs to know that nine things can move
independently, and finding out about three of them later is finding out from an incident.

---

## 3. What moves each axis

| axis | moves when |
|---|---|
| Python package | the importable surface, the `Adapter` contract, the harness CLI and its exit codes, or the fixture set changes. Ordinary semver; governed by the bump rules, not by the schema's table |
| CDM schema | the WIRE CONTRACT changes. Governed by `packages/cdm/synapse_cdm/MIGRATIONS.md`'s table, whose rows decide what a bump means |
| SC-OES specification | what `event_class`, `confidence`, a relationship predicate or the effective interval MEAN changes |
| Adapter API | the v2 contract of `ARCHITECTURE.md` §1 changes. An ADDITION is a MINOR; a removal or rename is the two-release procedure |
| Manifest schema | the manifest format changes. A new optional field is a MINOR; a newly required field is a MAJOR, because every existing manifest becomes invalid |
| Evidence schema | the evidence record's shape changes. Same rule as the manifest |
| Operational Ontology | a governed term is added, deprecated or re-defined |
| Profile version | that profile's own document changes what it requires |
| Event semantic major | one governed type's semantics break. It moves for that type and for nothing else |

### 3.1 Independence, and the equalities that are coincidences

`PACKAGE_VERSION` and `SCHEMA_VERSION` read the same number today. They are two separately argued
changes that landed on one number, and the equality is a coincidence rather than a rule: a package
at 2.0.0 does NOT mean SC-OES is at 2.0, SC-OES is at 0.1.0 and Draft, a profile's number says
nothing about the specification's, and an event type's `v1` says nothing about any axis above it.

**CORRECTED 2026-09-08, round P3 (SOIF Part 1, R03), and the correction is the section's own point
arriving.** The two numbers no longer read the same: `SCHEMA_VERSION` moved 2.0.0 -> 2.1.0 with the
CDM foundation primitives and `PACKAGE_VERSION` did not move at all, because a package release is
P8's and PR's business and not this round's. The paragraph above is kept exactly as written — it
argued that the equality was a coincidence and not a rule, and an axis diverging is what that
sentence was for. The table above carries the two numbers as they now stand.

**Dated correction, 2026-09-20, the 3.0.0 release (every paragraph above is left standing).** The
two numbers read the same again — `3.0.0` and `3.0.0` — and the equality is once more two
separately argued changes landing on one number: the CDM schema took a MAJOR because audit
finding F04 narrowed the PUBLISHED contract (`pattern` and `uniqueItems`: a narrowed type is the
MAJOR row of the bump table in MIGRATIONS.md, ruled 2026-09-20 over an earlier MINOR reading that had measured the reference
models' acceptance rather than the wire contract's), and the package took a MAJOR because
`lossless.unrepresented` is removed without an alias and fourteen ruled units changed meaning.
`MANIFEST_SCHEMA_VERSION` moved 2.0.0 → 2.1.0 in the same commit for one added enum member
(`ClaimStatus.PROVISIONAL`), on §3's "new optional" row. Neither package nor schema number was
derived from the other, and §3.2 is unaffected: no adapter was added.

**Dated correction, 2026-09-20, the 3.0.1 corrective (every paragraph above is left standing).**
The two numbers part again the same day — `3.0.1` and `3.0.0` — for the third time by a release
pipeline's refusal rather than a contract decision: `v3.0.0` was tagged and its release run's
build job refused it at condition 4, a second run of the suite in an interpreter that job had
first loaded with release tooling, while the gate job's run of the same suite on the same commit
was green. The package takes a PATCH; the wire contract has no part in it; the record is
`MIGRATIONS.md`'s 3.0.1 section.

**Dated correction, 2026-09-21, the 3.1.1 corrective (every paragraph above is left standing).**
The two numbers part a PATCH further the same day as the 3.1.0 release — `3.1.1` and `3.0.0` —
for the fourth time by a release pipeline's refusal rather than a contract decision: `v3.1.0` was
tagged and its release run's build job refused it at the package test, the conformance sweep run
from the installed wheel with check J still required, which two of the new adapters declare
inapplicable, while the gate job's sweep on the same commit had held J per adapter and passed.
The package takes a PATCH; the wire contract has no part in it; the record is `MIGRATIONS.md`'s
3.1.1 section.

**They MUST NOT automatically share a number.** Anything that made one axis follow another would
turn every one of the coincidences above into a false statement the moment the axes diverged, and
the axes exist in order to be able to diverge.

### 3.2 Adding an adapter MUST NOT force a CDM major

This is a rule the tree already holds, and this section states it where an implementer will look
for it. The wire contract's own document opens on the distinction, at
`packages/cdm/synapse_cdm/MIGRATIONS.md:7`:

> **`schema_version` is not the package's version.**

Its bump table, at `packages/cdm/synapse_cdm/MIGRATIONS.md:16–24`, is what makes the rule derivable
rather than a promise. The MAJOR row is a field removed or renamed, a type narrowed, an enum member
removed, an optional field made required, or the identifier namespace changed — and shipping an
adapter is none of those things. That document's own section recording the adapters that landed
with no schema change at all is the evidence, entry by entry.

An adapter that appears to need a CDM MAJOR has almost certainly found a modelling gap rather than
a versioning one, and the gap is what gets fixed.

---

## 4. What this campaign expects to land, and why it is a floor and not a promise

The distribution's next number is expected to be `2.1.0`, representing the framework's foundation
and assurance work. It does NOT claim a new adapter portfolio exists, because Part 1 adds no source
format.

That number is a **derivation to be taken at the release, not a figure to be typed now**:

- `gates/bump_derivation.py` derives a FLOOR from the arc's own diff, per unit and per shape. The
  floor is what the diff proves; it is not the answer, and a number stronger than the floor needs a
  ruling recorded in `MIGRATIONS.md` in the form that gate reads.
- The release round types the number the gate accepts at that commit. If the gate's floor comes out
  stronger than MINOR, the number moves and this paragraph is what gets corrected — the derivation
  is never adjusted to match the sentence.
- The CDM schema moves to a MINOR **if and only if** the CDM round adds optional fields, which is
  what the schema's own table says an optional addition is. If that round lands nothing additive,
  the schema does not move, and a package MINOR with an unmoved schema is the ordinary case rather
  than an anomaly.

**CORRECTED 2026-09-10, and the second bullet above is what corrected it.** The campaign's number
came out as `2.1.1` and not `2.1.0`. `v2.1.0` was tagged on `b69a267` on 2026-09-09 and its own
`pip-audit --strict` release gate refused to publish it — the audit resolves every installed
distribution against the index, and the one distribution it could not resolve was the release
candidate itself. The tag stays where it is, permanently, and names a commit that never reached
PyPI; the corrective release carries the same content one PATCH higher. The paragraph above is
kept as written because it said this would happen: the number is taken at the release, and the
sentence is what gets corrected. What it did not anticipate is the direction — the floor was never
in question, and the number moved because a workflow refused a tag rather than because a diff
proved anything.

**CORRECTED AGAIN 2026-09-12, and the correction above is what it corrects.** The campaign's
number came out as `2.1.2`. `v2.1.1` was tagged on `4409115` on 2026-09-10 and pushed, and the
release pipeline refused it too — the CodeQL gate at step 16 of 17 asked for the code-scanning
analyses of `${GITHUB_REF}`, which on a tag push is `refs/tags/v2.1.1`, and no workflow in this
repository produces an analysis on a tag ref. Round PQ made the gate read the analyses of the
COMMIT and added `gates/release_ref_rehearsal.py`, a mandatory act between tagging and pushing
that replays every ref-dependent step while the tag is still local; round PV then made that
module's own test take its tag from `PACKAGE_VERSION` instead of a literal, so the rehearsal does
not itself become the next version-shaped surprise. Both earlier tags stay where they are,
permanently, naming commits that never reached PyPI; 2.1.2 carries the same content two PATCHes
higher. The paragraph above is left standing: it said the number is taken at the release and the
sentence is what gets corrected, and it has now been corrected twice for the same class of reason
— a ref-dependent release step whose first execution on a tag was also its only chance.

**Dated note, 2026-09-17: the campaign's number is settled at `2.1.2`, and the release after it is
`2.2.0` by the first bullet above doing what it said.** The arc since `v2.1.2` — the audit of
2026-09-16 and 17 — added importable names and moved `ADAPTER_API_VERSION` 2.0.0 → 2.1.0 on §3's
row, and `gates/bump_derivation.py` derived MINOR over it with nothing unruled once
`MIGRATIONS.md`'s rulings were read; the release round typed that floor and nothing above it. The
schema did not move. Nothing above is edited: this paragraph is the one that says the campaign's
sentence stopped being corrected because the number it was about had shipped.

**Dated note, 2026-09-20: the release after 2.2.0 is `3.0.0`, and for the first time both of the
first two axes moved a MAJOR in one commit.** The audit remediation arc since `v2.2.0` (findings
F01–F09, `docs/audit-remediation-report.md`) removed `lossless.unrepresented` with no alias and
changed the meaning of fourteen ruled units, so `gates/bump_derivation.py` derives MAJOR over it
with nothing unruled once `MIGRATIONS.md`'s 3.0.0 section is read, and the release commit typed
that floor and nothing above it. The CDM schema moved 2.1.0 → 3.0.0 on its own table for F04's
narrowing of the published contract; the Adapter API 2.1.0 → 3.0.0 (required `binding`), the
manifest schema 1.2.0 → 2.0.0 → 2.1.0 and the evidence schema 1.0.0 → 2.0.0 moved on §3's rows
as the S10 record and the 3.0.0 section state. SC-OES, the ontology and the profiles did not move.

**Dated note, 2026-09-20: the release after 3.0.0 is `3.0.1`, the corrective of a tag that
released nothing.** `v3.0.0` was tagged and pushed and its own release workflow refused it below
the gate — the build job's second run of the suite, in an interpreter loaded with release tooling
— so `gates/bump_derivation.py` derives PATCH over the arc from `v3.0.0` (the release workflow,
`MIGRATIONS.md`, `version.py`; nothing importable) with nothing unruled, and the corrective
release commit types that floor. No other axis moves.

**Dated note, 2026-09-21: the release after 3.0.1 is `3.1.0`, a MINOR for the ordinary reason.**
The adapter expansion since `v3.0.1` (`docs/adapter-expansion-implementation.md`, phases 0 to 7)
added five `Adapter` subclasses — `geojson`, `geopackage`, `c2sim`, `aixm511`, `aixm52`, the
roster fourteen → nineteen — with their codecs, three shared modules, five fixture sets and the
`validate` optional extra, and removed nothing; `gates/bump_derivation.py` derives MINOR over the
arc with nothing unruled once `MIGRATIONS.md`'s nine rulings in the 3.1.0 section are read, and
the release commit types that floor. The CDM schema stays 3.0.0 (no model, enum or published
schema moved; `schemas --check` CURRENT), the Adapter API stays 3.0.0 (no member of the contract
moved; the new adapters implement it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0.
SC-OES, the ontology and the profiles did not move.

**Dated note, 2026-09-21: the release after 3.1.0 is `3.1.1`, the corrective of a tag that
released nothing.** `v3.1.0` was tagged and pushed and its own release workflow refused it below
the gate — the build job's package test, a conformance sweep from the installed wheel that still
required check J where the gate's sweep holds it per adapter — so `gates/bump_derivation.py`
derives PATCH over the arc from `v3.1.0` (the release workflow, `MIGRATIONS.md`, `version.py`;
nothing importable) with nothing unruled, and the corrective release commit types that floor. No
other axis moves.

**Dated note, 2026-10-06: the release after 3.1.1 is `3.2.0`, a MINOR for the ordinary reason.**
The DIS 7 arc since `v3.1.1` (`docs/dis7-implementation.md`) added the `Dis7Adapter` subclass,
registered as `dis7` — the roster nineteen → twenty — with its codec module, the host module
`dis7_host.py` and its console script `synapse-dis7`, the `dis7` fixture set,
`evidence.digest_bytes` and `Adapter.fixture_instance`, and removed nothing;
`gates/bump_derivation.py` derives MINOR over the arc with nothing unruled once `MIGRATIONS.md`'s
eleven rulings in the 3.2.0 section are read, and the release commit types that floor. The CDM
schema stays 3.0.0 (no model, enum or published schema moved; `schemas --check` CURRENT), the
Adapter API stays at the 3.1.0 the arc gave it for `fixture_instance`, and the manifest and
evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the ontology and the profiles did not move.

**Dated note, 2026-10-07: the release after 3.2.0 is `3.3.0`, a MINOR for the ordinary reason.**
The TacticalAPI arc since `v3.2.0` (`docs/tacticalapi-implementation.md`) added the
`TacticalapiAdapter` subclass, registered as `tacticalapi` — the roster twenty → twenty-one — with
its wire reader `tacticalapi_codec.py` and the `tacticalapi` fixture set, and removed nothing; the
dependency unit before it moved the `[lint]` extra's ruff pin in place.
`gates/bump_derivation.py` derives MINOR over the arc with nothing unruled once `MIGRATIONS.md`'s
one ruling in the 3.3.0 section, for that pin, is read, and the release commit types that floor.
The CDM schema stays 3.0.0 (no model, enum or published schema moved; `schemas --check`
CURRENT), the Adapter API stays 3.1.0 (no member of the contract moved; the new adapter implements
it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the ontology and the
profiles did not move.

**Dated note, 2026-10-11: the release after 3.3.0 is `3.4.0`, a MINOR, and the CDM schema moves a
MINOR with it, 3.0.0 → 3.1.0.** The Link 16 gateway arc since `v3.3.0`
(`docs/link16-gateway-implementation.md`) added the `Link16GatewayAdapter` subclass, registered as
`link16_gateway` — the roster twenty-one → twenty-two — with its fixture set, and removed nothing;
and it added two members, `SENSOR` and `UNKNOWN`, to `PositionSource`, which §3.2's rule and
`MIGRATIONS.md`'s table class as a MINOR of the CDM schema: an adapter does not force a CDM major,
and this one needed two enum members, so the schema moved 3.0.0 → 3.1.0 and the 3.1.0 contract is
frozen under `tests/frozen/cdm/3.1.0/` beside 3.0.0. `gates/bump_derivation.py` derives MINOR over
the arc with nothing unruled once `MIGRATIONS.md`'s rulings in the 3.4.0 section are read, and the
release commit types that floor; a schema MINOR is at least a package MINOR, so the two reasons
agree. The Adapter API stays 3.1.0 (no member of the contract moved; the new adapter implements
it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the ontology and the
profiles did not move. The runtime bridge `synapse-link16-bridge` is a sibling distribution under
`packages/link16_bridge/` with a version of its own, 1.0.0; none of the axes above is its.

**Dated note, 2026-10-16: the release after 3.4.0 is `3.5.0`, a MINOR, and the CDM schema moves a
MINOR with it again, 3.1.0 → 3.2.0.** The NYC observation arc since `v3.4.0` added five `Adapter`
subclasses, registered as `readsb_trace`, `nexrad2`, `ndbc_stdmet`, `coops_csv` and
`airnow_hourly` — the roster twenty-two → twenty-seven — with their fixture sets, the modules
`observation_contracts`, `decode_host` and `projection` and the `synapse-decode` command, and
removed nothing; and it added one member to `EventType`, `ENVIRONMENTAL_OBSERVATION`, and two
optional fields, `Event.validity` and `Track.attributes`, which §3.2's rule and `MIGRATIONS.md`'s
table class as a MINOR of the CDM schema, so the schema moved 3.1.0 → 3.2.0 and the 3.2.0 contract
is frozen under `tests/frozen/cdm/3.2.0/` beside 3.0.0 and 3.1.0. `gates/bump_derivation.py` read
the arc as MINOR with nothing unruled before the number was typed, and derives MINOR over it once
`MIGRATIONS.md`'s rulings in the 3.5.0 section are read; the release commit types that floor, and a
schema MINOR is at least a package MINOR, so the two reasons agree. The Adapter API stays 3.1.0 (no
member of the contract moved; the new adapters implement it), and the manifest and evidence schemas
stay 2.1.0 and 2.0.0. SC-OES, the ontology and the profiles did not move. The bridge moves 1.0.0 →
1.1.0 on its own version, and its floor moves to `synapse-cdm` 3.5.0.

**Dated note, 2026-10-18: the release after 3.5.0 is `3.6.0`, a MINOR for the ordinary reason.**
The raster half of the NYC observation arc since `v3.5.0` added three `Adapter` subclasses,
registered as `grib2`, `cog` and `iem_n0q` — the roster twenty-seven → thirty — with their fixture
sets and the shared codec `raster_codec.py`, gave the `synapse-decode` command their rows and a
GRIB2 message framer, and removed nothing. `gates/bump_derivation.py` read the arc as MINOR with
nothing unruled before the number was typed, and derives MINOR over it once `MIGRATIONS.md`'s
rulings in the 3.6.0 section are read; the release commit types that floor. The CDM schema stays
3.2.0 (no model, enum or published schema moved; `schemas --check` CURRENT), the Adapter API stays
3.1.0 (no member of the contract moved; the new adapters implement it), and the manifest and
evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the ontology and the profiles did not move, and the
bridge stays at 1.1.0 with its floor at `synapse-cdm` 3.5.0.

**Dated note, 2026-10-24: the release after 3.6.0 is `3.7.0`, a MINOR for the ordinary reason.**
The HIGH NORTH landing since `v3.6.0` added two `Adapter` subclasses, registered as
`barentswatch_hais` and `frost_observations` — the roster thirty → thirty-two — with their fixture
sets, and removed nothing. `gates/bump_derivation.py` read the arc as MINOR with nothing unruled
before the number was typed, and derives MINOR over it with no ruling to read; the release commit
types that floor. The CDM schema stays 3.2.0 (no model, enum or published schema moved; `schemas
--check` CURRENT), the Adapter API stays 3.1.0 (no member of the contract moved; the new adapters
implement it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the ontology and
the profiles did not move, and the bridge stays at 1.1.0 with its floor at `synapse-cdm` 3.5.0.

**Dated note, 2026-10-25: the release after 3.7.0 is `3.8.0`, a MINOR for the ordinary reason.**
The arc since `v3.7.0` added one `Adapter` subclass, registered as `cesmo_internal` — the roster
thirty-two → thirty-three — with its fixture set, gave the `synapse-decode` command the
`barentswatch_hais`, `frost_observations` and `cesmo_internal` rows and an `--element-table` flag,
parked `residual` from the conformance suite's checks J and K, and removed nothing.
`gates/bump_derivation.py` read the arc as MINOR with nothing unruled before the number was typed,
and derives MINOR over it once `MIGRATIONS.md`'s rulings in the 3.8.0 section are read; the
release commit types that floor. The CDM schema stays 3.2.0 (no model, enum or published CDM
schema moved; `schemas --check` CURRENT), the Adapter API stays 3.1.0 (no member of the contract
moved; the new adapter implements it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0.
SC-OES, the ontology and the profiles did not move, and the bridge stays at 1.1.0 with its floor at
`synapse-cdm` 3.5.0.

**Dated note, 2026-10-25: the release after 3.8.0 is `3.9.0`, a MINOR for the ordinary reason.**
The STANAG 4559 landing since `v3.8.0` added three `Adapter` subclasses, registered as
`stanag4559_catalog`, `stanag4559_stream` and `stanag4559_workflow` — the roster thirty-three →
thirty-six — with their fixture sets, the record module `isr_record` they share and its packaged
contract `registry/isr/isr-record.schema.json`, and removed nothing. `gates/bump_derivation.py`
read the arc as MINOR with nothing unruled before the number was typed, and derives MINOR over it
once `MIGRATIONS.md`'s ruling in the 3.9.0 section is read; the release commit types that floor.
The CDM schema stays 3.2.0 (no model, enum or published CDM schema moved; `schemas --check`
CURRENT), the Adapter API stays 3.1.0 (no member of the contract moved; the new adapters implement
it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the ontology and the
profiles did not move, and the bridge stays at 1.1.0 with its floor at `synapse-cdm` 3.5.0.

**Dated note, 2026-10-26: the release after 3.9.0 is `3.9.1`, a PATCH for one shipped document.**
The arc since `v3.9.0` landed the HLA observer as a sibling distribution, `synapse-hla` 1.0.0
under `packages/hla/`, outside this package and outside the adapter registry — the roster stays
thirty-six — and moved one shipped document inside the package, `MIGRATIONS.md`, and nothing
importable. `gates/bump_derivation.py` read the arc as PATCH with nothing unruled before the number
was typed, and derives PATCH over it with no ruling to read; the release commit types that floor.
The CDM schema stays 3.2.0 (no model, enum or published CDM schema moved; `schemas --check`
CURRENT), the Adapter API stays 3.1.0 (no member of the contract moved), and the manifest and
evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the ontology and the profiles did not move. The
bridge stays at 1.1.0 with its floor at `synapse-cdm` 3.5.0, and `synapse-hla` is 1.0.0 with its
floor at `synapse-cdm` 3.8.0; both are in the tag and the Release's source archives and neither is
uploaded to the package index.

**Dated note, 2026-12-25: the release after 3.9.1 is `3.10.0`, a MINOR for the ordinary reason.**
The arc since `v3.9.1` added four `Adapter` subclasses, registered as `cat010`, `cat020`, `cat019`
and `iwxxm` — the roster thirty-six → forty — with their codec modules and fixture sets, corrected
the GeoPackage reader's authorizer for SQLite 3.54, moved the `tak` adapter to 1.1.0, and removed no
exported name. `gates/bump_derivation.py`
read the arc as MINOR before the number was typed, with the four units of the correction unruled,
and derives MINOR over it with nothing unruled once `MIGRATIONS.md`'s rulings in the 3.10.0 section
are read; the release commit types that floor. The number after 3.9 is 3.10: each part of the
version is a number and not a decimal fraction. The CDM schema stays 3.2.0 (no model, enum or
published CDM schema moved; `schemas --check` CURRENT), the Adapter API stays 3.1.0 (no member of
the contract moved; the new adapters implement it), and the manifest and evidence schemas stay 2.1.0
and 2.0.0. SC-OES, the ontology and the profiles did not move, and neither did the sibling
distributions `synapse-link16-bridge` 1.1.0 and `synapse-hla` 1.0.0. A third sibling landed,
`synapse-tak-bridge` 0.1.0 under `packages/tak_bridge/`, with a version of its own that none of the
axes above is, and with its floor at `synapse-cdm` 3.10.0; it is in the tag and not on the index.
**An adapter's version is a separate number again.** `tak` moves 1.0.0 → 1.1.0 although its reading
of drawings, routes, point markers and types that are not atoms changed; `MIGRATIONS.md`'s 3.10.0
section rules that change a MINOR of the package and says what a consumer has to do.

**Dated note, 2026-12-25: the release after 3.10.0 is `3.11.0`, a MINOR for the ordinary reason.**
The arc since `v3.10.0` added five `Adapter` subclasses, registered as `cat063`, `cat065`, `cat001`,
`cat002` and `fixm` — the roster forty → forty-five — with their codec modules and fixture sets,
made the release notes link the known limitations they repeated, and removed no exported name.
`gates/bump_derivation.py` read the arc as MINOR with nothing unruled before the number was typed,
and derives MINOR over it once `MIGRATIONS.md`'s rulings in the 3.11.0 section are read; the release
commit types that floor. The CDM schema stays 3.2.0 (no model, enum or published CDM schema moved;
`schemas --check` CURRENT), the Adapter API stays 3.1.0 (no member of the contract moved; the new
adapters implement it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the
ontology and the profiles did not move, and neither did the versions of the sibling distributions
`synapse-link16-bridge` 1.1.0, `synapse-hla` 1.0.0 and `synapse-tak-bridge` 0.1.0. A fourth sibling
landed, `synapse-swim-bridge` 0.1.0 under `packages/swim_bridge/`, with a version of its own and with
its floor at `synapse-cdm` 3.10.0; it is in the tag and not on the index.

**Dated note, 2026-12-25: the release after 3.11.0 is `3.12.0`, a MINOR for the ordinary reason.**
The arc since `v3.11.0` added five `Adapter` subclasses, registered as `aixm45`, `adexp`, `oldi`,
`aidc` and `netrid` — the roster forty-five → fifty — with their codec module and fixture sets and
the validator binding names `aixm45` and `aixm45-update`, and removed no exported name.
`gates/bump_derivation.py` read the arc as MINOR with nothing unruled before the number was typed,
and derives MINOR over it once `MIGRATIONS.md`'s ruling in the 3.12.0 section is read; the release
commit types that floor. The CDM schema stays 3.2.0 (no model, enum or published CDM schema moved;
`schemas --check` CURRENT), the Adapter API stays 3.1.0 (no member of the contract moved; the new
adapters implement it), and the manifest and evidence schemas stay 2.1.0 and 2.0.0. SC-OES, the
ontology and the profiles did not move, and neither did the version of any sibling distribution; three of
their copies of `NOTICE` were refreshed, and `packages/hla`'s was not.

**Dated note, 2026-12-25: the release after 3.12.0 is `3.13.0`, a MINOR for the ordinary reason.**
The arc since `v3.12.0` added one `Adapter` subclass, registered as `gmdss_dsc` — the roster fifty →
fifty-one — with its fixture set, and removed no exported name. `gates/bump_derivation.py` read the
arc as MINOR with nothing unruled before the number was typed, and the release commit types that
floor. The CDM schema stays 3.2.0 (no model, enum or published CDM schema moved; `schemas --check`
CURRENT), the Adapter API stays 3.1.0, and the manifest and evidence schemas stay 2.1.0 and 2.0.0.
SC-OES, the ontology and the profiles did not move. The sibling `synapse-tak-bridge` changed and its
version stayed 0.1.0.

---

## 5. Main advancement

`origin/main` is unchanged by ordinary campaign rounds. Work happens on the campaign branch, is
reviewed, and is pushed to the campaign branch's remote only after the review says so.

A release round is the only round that advances `main`, and it advances it by **fast-forward**:

```text
verified campaign branch → release review → fast-forward main → tag → push → publish
```

**If a fast-forward is impossible, the release round MUST STOP.** It MUST NOT merge and MUST NOT
rewrite history to make the fast-forward possible. A non-fast-forward means `main` moved
independently of the reviewed branch, and the reviewed thing is then not the thing that would be
released — which is precisely the condition a release must not paper over. A previously accepted
and pushed commit is never amended, rebased away, squashed or force-pushed.

Tags are created by release rounds alone, and the tag names the version the tree it points at
declares. That correspondence is gated, not conventional.

### 5.1 The commands, added 2026-09-08 (SOIF Part 1 round P7)

The rule above was written by round P0 and says what MUST happen. This says how, because a rule
whose execution is left to memory is executed differently each time — and the one step where that
matters is the one that cannot be undone.

```bash
git fetch origin
git switch main
git merge --ff-only soif/1.0        # STOP here if it refuses. Do not merge. Do not rebase.
git tag -a v3.13.0 -m "…"           # annotated; the workflow refuses a lightweight tag
git push origin main --follow-tags
```

**`--ff-only` is the whole of it.** Without the flag `git merge` produces a merge commit and
succeeds, which is not a refusal to fast-forward — it is a fast-forward being silently replaced by
something else. The tree that then gets tagged is a tree no review ever saw: a merge commit's
content is `soif/1.0`'s, but the commit is new, and every reading a review took is about a commit
that is now the second parent of something else.

**What a refusal means, and what it does not.** `git merge --ff-only` refuses when `main` holds a
commit the reviewed branch does not. That is not a merge conflict and is not fixed by resolving
one: it means `main` moved independently of the reviewed branch, so the reviewed thing is not the
thing that would be released. The release round STOPS, and what follows is a new round that
reviews the combined history — never a rebase of the branch, and never a force-push. A previously
accepted and pushed commit is never amended, rebased away or squashed (§54; the runner protocol,
a private document, says the same thing for the loop).

**The order is not interchangeable.** The tag is created on `main`'s new tip AFTER the
fast-forward, because `.github/workflows/publish.yml`'s condition 3 compares the tag's ref against
the tree's `PACKAGE_VERSION` and the release pipeline runs on the tag push. A tag created on the
branch before the fast-forward names the same commit today and stops naming a commit on `main` the
moment anything else lands.

`packages/cdm/synapse_cdm/MIGRATIONS.md`, "Releasing the package", carries the same sequence beside
the five conditions it has to satisfy; that file is the authority on the conditions and this one is
the authority on the axes.
