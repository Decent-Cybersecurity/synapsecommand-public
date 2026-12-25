# synapsecommand — public

SynapseCommand's open integration and semantic contract layer — Part 1 of the **Synapse Open
Interoperability Framework (SOIF)**: the **Canonical Data Model**, the **Operational Event
Specification** (SC-OES), the **Operational Ontology**, the published JSON Schemas, the adapters,
and the validation and conformance tooling that go with them. The framework specification itself
is a private document, and the SOIF `§N` sections cited across this repository are its numbering.
Apache 2.0 —
see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE), the latter for the attribution and for what the
licence does *not* cover:
the specification documents this repository pins are recorded by hash and remain under their own
publishers' terms. [`PUBLICATION.md`](PUBLICATION.md) records when this repository became public,
which protections are enforced on it and how each was verified, and its ledger of what publication
left open and what has since been ruled on.

This is the contract layer, and it is public because that is what a contract is for. **Fifty-one
integration adapters are shipped and harness-verified**: `pntmap` (ingest), `tak`, `ais`,
`adsb`, `legion` (ingest), `cat021`, `stanag4676`, `gmti`, `stanag4609`, `cat048`, `cat034`,
`cat062`, `cat023`, `cat002`, `cat001`, `cat065`, `cat063`, `cat019`, `cat020`, `cat010`, `stanag4586` (ingest), `geojson`, `geopackage` (ingest), `c2sim`,
`aixm511` (ingest), `aixm52` (ingest), `dis7`, `tacticalapi` (ingest), `link16_gateway`,
`readsb_trace` (ingest), `nexrad2` (ingest), `ndbc_stdmet` (ingest), `coops_csv` (ingest),
`airnow_hourly` (ingest), `grib2` (ingest), `cog` (ingest), `iem_n0q` (ingest), `barentswatch_hais`
(ingest), `frost_observations` (ingest), `cesmo_internal` (ingest), `stanag4559_catalog` (ingest),
`stanag4559_stream` (ingest), `stanag4559_workflow` (ingest), `iwxxm` (ingest),
`fixm` (ingest), `aixm45` (ingest), `adexp` (ingest), `oldi` (ingest),
`aidc` (ingest), `netrid` (ingest)
and `gmdss_dsc` (ingest) — byte-exact on the wire
wherever the format is binary and the direction is bidirectional. Without a
canonical model in the middle, N adapters means N(N−1)/2 translations and N private notions of
"a contact" — one thousand two hundred and seventy-five and fifty-one as of today; with one, an adapter is a
thin translator and nothing else. The precise support boundary of each — edition, wire binding, directions, replayed
forms, message families, exclusions and evidence scope — is the generated
[support matrix](docs/docs/cdm/support-matrix.mdx), drift-checked against the declarations.
One boundary deserves stating here: `stanag4676` reads and writes a **provisional internal XML
profile** (element names bound in this repository, `binding: provisional-internal-profile`),
not a verified normative binding; the verified binding is an explicit mode that needs the
authorised XSD through a documented local hook and fails BLOCKED without it. The three
`stanag4559_*` translators are provisional in the same field for another reason: they read this
project's own internal ISR gateway record (`urn:synapsecommand:isr:record:1`), not a NATO wire
message, and no STANAG 4559 wire interoperability is claimed
([`INTEROPERABILITY.md`](INTEROPERABILITY.md)).

```
external format ──▶ Adapter.to_cdm() ──▶ Entity | Event | Track | PlanObject ──▶ consumer
consumer        ──▶ Adapter.from_cdm() ─▶ external format          (egress, e.g. TAK)
```

## Layout

```
packages/tak_bridge/  standalone TAK Server and mesh client, CoT XML and TAK Protocol v1
packages/swim_bridge/ standalone receiver of SWIM messages over AMQP 1.0, for aixm511 and iwxxm
packages/cdm/       the synapse-cdm distribution — models, adapter SDK, harness, fixtures
schemas/            published JSON Schema, GENERATED from the models — never hand-edited
spec/               SC-OES and its governance — normative prose, human-readable, DRAFT
ontology/           the Operational Ontology — Turtle is the authority, everything else derived
examples/           synthetic SC-OES events, validated by the suite
tests/              the suite; bare `pytest` from this directory runs all of it
gates/              checks too slow or too networked for the suite; each is a protocol act
docs/               the documentation site (Docusaurus, deployed to Cloudflare Pages)
security/           the security working files, and exceptions/ — the one way past a blocking
                    supply-chain finding; the policy itself is SECURITY.md at the root
ARCHITECTURE.md     the adapter contract — API v2, directions, metadata, the six core rules
VERSIONING.md       the version axes, what moves each of them, and where each is authored
INTEROPERABILITY.md what this is and is not, and how an adapter is built against it
SECURITY.md         how to report a vulnerability, what is in scope, and the table of controls
```

`spec/`, `ontology/` and `examples/` are human-readable and repository-bound; the machine-readable
artefacts the runtime actually reads — the governed event registry and the generated ontology-term
registry — live under `packages/cdm/synapse_cdm/registry/sc_oes/` and ship in the wheel. The three
are kept visibly distinct on purpose, and a fourth thing that looks like all of them is
`fixtures/*/spec/`, which holds the pin records for third-party standards this repository does not
redistribute.

`schemas/` is at the root deliberately: it is the artefact for consumers that are not Python,
and a Go or TypeScript reader should not have to understand a Python package layout to find it.
It is generated, and a test fails the build if it drifts from the models.

## The layers, and the boundary this repository is drawn around

**SC-OES v0.1.0 — Draft.** **SynapseCommand Operational Ontology v0.1.0 — Draft.** Both are
published from this repository as drafts. Neither has been submitted to, reviewed by, or approved
by any external standards body, and nothing here should be read as implying that it has.

Five things are kept apart, because each answers a different question and conflating any two of
them is the failure mode the separation exists to prevent:

| Layer | Answers | Where |
|---|---|---|
| **Canonical Data Model** | what shape is this record | [`packages/cdm/`](packages/cdm), [`schemas/`](schemas) |
| **Operational Ontology** | what does this term mean | [`ontology/`](ontology) |
| **SC-OES** | what kind of operational assertion is this | [`spec/sc-oes/`](spec/sc-oes) |
| **Adapters** | how does a source format become a canonical record | [`packages/cdm/synapse_cdm/adapters/`](packages/cdm/synapse_cdm/adapters) |
| **SynapseCommand private runtime** | what should be done about it | not here, and not published |

The last row is the boundary. Reasoning, inference rules, correlation and fusion, scoring, and
course-of-action generation are the product and are not in this repository; the language that
product reads is. That is a property enforced over the package sources by
`tests/test_cdm_boundary.py` rather than a promise made by this paragraph — no import of private
code, no reasoner, no graph database, no message broker, no model SDK, and no crypto.

**SC-OES is a lightweight operational-event semantics layer applied after source-format
translation into the SynapseCommand Canonical Data Model.** It replaces nothing: ASTERIX, STANAG
4676, STANAG 4607, TAK, AIS, AIXM, MIP / JC3IEDM and every sensor-native and C2-native message
format remain the source of record for their own wire semantics, and this repository translates
them rather than competing with them. What SC-OES adds sits on the CDM's existing `Event` as one
optional block: what kind of assertion this is, which governed type it claims, how confident and
how verified the producer is, over what interval it applies, what it was derived from, and what
evidence stands behind it.

Seven domain profiles are published — air, C2, decision, ISR, logistics, mission and PNT — and one
of them, PNT, has a reference producer behind it in this repository. Ten further domains are
**future work and are not implemented here**: maritime, land, space, cyber, medical, fires, IAMD,
exercise, weather and infrastructure.

**Trademark.** SC-OES is an open interoperability specification maintained within the
SynapseCommand project by Decent Cybersecurity. The open-source licence governing these materials
does not grant rights to use Decent Cybersecurity or SynapseCommand trademarks except as necessary
for accurate descriptive reference. There is no certification programme and this work does not
create one: `SC-OES Conformant` and `SC-OES PNT Profile Conformant` are the permitted claims, each
meaning exactly what `spec/sc-oes/13-conformance.md` says it means, and
[`spec/sc-oes/00-conventions.md`](spec/sc-oes/00-conventions.md) carries the list of claims that
may not be made.

## Using it

You do not need this repository to use the CDM. The distribution is `synapse-cdm`, it depends on
`pydantic` and `jsonschema` and nothing else, and it carries the models, the adapter SDK, the
harness and **every fixture the fifty-one shipped adapters are verified against** — which is what
makes conformance something you can prove rather than take on trust.

**Install.** From PyPI, and nothing else is needed:

```bash
pip install synapse-cdm
```

The `dis7` adapter and the `synapse-dis7` command are part of the distribution built from this tree; no release before 3.2.0 carries them.

The `tacticalapi` adapter is part of the distribution built from this tree; no release before 3.3.0 carries it.

The `link16_gateway` adapter is part of the distribution built from this tree; no release before 3.4.0 carries it.

The `readsb_trace` adapter is part of the distribution built from this tree; no release before 3.5.0 carries it.

The `nexrad2` adapter is part of the distribution built from this tree; no release before 3.5.0 carries it.

The `ndbc_stdmet` adapter is part of the distribution built from this tree; no release before 3.5.0 carries it.

The `coops_csv` adapter is part of the distribution built from this tree; no release before 3.5.0 carries it.

The `airnow_hourly` adapter is part of the distribution built from this tree; no release before 3.5.0 carries it.

The `grib2` adapter is part of the distribution built from this tree; no release before 3.6.0 carries it.

The `cog` adapter is part of the distribution built from this tree; no release before 3.6.0 carries it.

The `iem_n0q` adapter is part of the distribution built from this tree; no release before 3.6.0 carries it.

The `barentswatch_hais` adapter is part of the distribution built from this tree; no release before 3.7.0 carries it.

The `frost_observations` adapter is part of the distribution built from this tree; no release before 3.7.0 carries it.

The `cesmo_internal` adapter is part of the distribution built from this tree; no release before 3.8.0 carries it.

The `stanag4559_catalog` adapter is part of the distribution built from this tree; no release before 3.9.0 carries it.

The `stanag4559_stream` adapter is part of the distribution built from this tree; no release before 3.9.0 carries it.

The `stanag4559_workflow` adapter is part of the distribution built from this tree; no release before 3.9.0 carries it.

The `cat010` adapter is part of the distribution built from this tree; no release before 3.10.0 carries it.

The `cat020` adapter is part of the distribution built from this tree; no release before 3.10.0 carries it.

The `cat019` adapter is part of the distribution built from this tree; no release before 3.10.0 carries it.

The `iwxxm` adapter is part of the distribution built from this tree; no release before 3.10.0 carries it.

The `cat063` adapter is part of the distribution built from this tree; no release before 3.11.0 carries it.

The `cat065` adapter is part of the distribution built from this tree; no release before 3.11.0 carries it.

The `cat001` adapter is part of the distribution built from this tree; no release before 3.11.0 carries it.

The `cat002` adapter is part of the distribution built from this tree; no release before 3.11.0 carries it.

The `fixm` adapter is part of the distribution built from this tree; no release before 3.11.0 carries it.

The `aixm45` adapter is part of the distribution built from this tree; no release before 3.12.0 carries it.

The `adexp` adapter is part of the distribution built from this tree; no release before 3.12.0 carries it.

The `oldi` adapter is part of the distribution built from this tree; no release before 3.12.0 carries it.

The `aidc` adapter is part of the distribution built from this tree; no release before 3.12.0 carries it.

The `netrid` adapter is part of the distribution built from this tree; no release before 3.12.0 carries it.

The `gmdss_dsc` adapter is part of the distribution built from this tree; no release before 3.13.0 carries it.

The observation contract models (`synapse_cdm.observation_contracts`) and the `synapse-decode` host command are part of the distribution built from this tree; no release before 3.5.0 carries them.

`synapse-cdm` **1.0.0** was published on 2026-08-25 and the upload is recorded, measured and
closed as ledger entry 5 of [`PUBLICATION.md`](PUBLICATION.md) — including the check that the two
files on the index are byte-for-byte the two files this repository's wheel gate verified. The
import name is `synapse_cdm`, with an underscore, because a Python identifier cannot carry a
hyphen. Installing from a clone is the *contributor* path and is further down, under
[Working on this repository](#working-on-this-repository); a consumer never needs it.

**Validate a payload against the schema.** The published JSON Schema is generated from the
models, so the package writes it on demand rather than carrying a copy that could go stale:

```bash
python -m synapse_cdm.schemas --out ./schemas         # six schemas, from anywhere
```

```python
import json, jsonschema
from synapse_cdm import schemas

published = schemas.generate()          # or json.load(open("schemas/entity.schema.json"))
jsonschema.Draft202012Validator(published["entity"]).validate(json.loads(payload))
```

Six schemas: one per canonical object, one per registered payload model, and a `cdm_object`
union carrying the discriminator — so a consumer reading a mixed stream validates without first
deciding which kind it is holding.

`schemas.generate()` and the files under [`schemas/`](schemas) are the same bytes — a gate in the
suite fails the build if they ever differ. Use the files for a non-Python consumer; use the
function when you have the package.

**Run an adapter through the harness.** This is the gate every adapter here has to pass, and it
is the same code for yours as for ours:

```bash
python -m synapse_cdm.harness --adapter pntmap
```

No `--fixtures`: for an adapter this package ships, the harness asks the import system where its
own fixtures are and replays those, wherever it is installed. Six checks per fixture — translate,
schema, provenance, lossless, roundtrip, golden — and an unrun check reports `SKIP`, never `PASS`.

`python -m synapse_cdm.harness --list-adapters` prints the names `--adapter` takes, with each
one's version, direction and fixture directory. Until it existed the roster was reachable only
through a failure — a `LookupError` from a wrong name, or argparse's usage line, which names the
flag and not one value it takes. **It shipped in 1.1.0**, so `pip install synapse-cdm` is enough
and no clone is needed; see
[`MIGRATIONS.md`](packages/cdm/synapse_cdm/MIGRATIONS.md), "1.1.0".

## Writing your first adapter

The shortest honest path from an empty file to a green harness run. Nothing below is duplicated
from the protocol documents; each step names the one that decides it.

1. **Read the reference adapter.** `packages/cdm/synapse_cdm/adapters/pntmap.py`. Every rule
   appears in it at least once, and it is the shortest of the shipped adapters once each is
   counted with the reader it runs on (`aixm52.py` is a shorter file only because its reader is
   `aixm511.py`'s `AixmAdapterBase`).
2. **Learn the four objects and the seven rules** —
   [the package README](packages/cdm/synapse_cdm/README.md) has both, with the site of
   enforcement named for each rule. There are only four objects and one of them is probably
   yours.
3. **Declare the class.** `name`, `version`, `direction`, `system`. The contract is checked at
   class-definition time, so a mistake fails at import rather than on the first outbound push.
   Then **derive the id, never draw one** — `ids.derive(system, external_id)`. `entity_id` is
   required and has no default on purpose: a `uuid4()` per payload creates a tenth contact for
   the tenth report about one emitter, and makes golden output impossible to diff.
4. **Write the field mapping down first**, as a row set in
   [`FORMAT_COVERAGE.md`](packages/cdm/synapse_cdm/FORMAT_COVERAGE.md) — that file's conventions
   are the specification your `to_cdm()` implements, and a test resolves every CDM path in it
   against the real models, so it cannot go stale quietly.
5. **Park what has no home.** `attributes` / `payload`, via `lossless.residual()`. Never
   enumerate leftovers by hand: the block a source adds in its next firmware release is exactly
   the one nobody remembers.
6. **Ship at least three synthetic fixtures**, one of them awkward. No real data, ever — see
   [`CONTRIBUTING.md`](CONTRIBUTING.md).
7. **Run the harness and read what it says.** From outside this repository your adapter is a
   `module:ClassName`, and `--fixtures` is then required rather than guessed at:

   ```bash
   python -m synapse_cdm.harness --adapter my_package.adapters:MyAdapter --fixtures ./fixtures
   python -m synapse_cdm.harness --adapter my_package.adapters:MyAdapter --fixtures ./fixtures \
       --update-golden          # then READ the diff before committing it
   ```

Contributing the adapter back — sign-off, the fixture rules, what a pull request has to pass — is
[`CONTRIBUTING.md`](CONTRIBUTING.md), and the tutorial with a real fixture beside its real output
is <https://docs.synapsecommand.com/writing-an-adapter>.

## Working on this repository

```bash
pip install -e "packages/cdm[test]"   # the package, its two dependencies, and pytest
pytest -q                             # the whole suite
```

The `[test]` extra is what makes the second line work: `pytest.ini` puts `packages/cdm` on
`sys.path`, so the suite runs against the source tree and never against an installed copy — but
`pytest` itself, and `pydantic` and `jsonschema`, still have to be there. **Keep the quotes**;
`zsh` reads a bare `packages/cdm[test]` as a glob and fails before `pip` sees it.

That choice has a cost, and it is paid by a separate gate rather than ignored: nothing in the
suite exercises the artefact a partner receives. `gates/wheel_install.py` builds the
distribution, installs the wheel into a clean environment with no part of this repository on its
path, and runs the harness and half the suite against **that**:

```bash
python gates/wheel_install.py --mutation-check
```

It needs a network, which is why it is a protocol act rather than a suite member. The
`--mutation-check` half rebuilds the wheel with its fixtures stripped out and requires the gate
to refuse it — a gate nobody has seen fail is a gate nobody has seen.

## Releasing

**A release is a pushed tag.** `.github/workflows/publish.yml` does the rest:

```bash
git tag -a v3.13.0 -m "..."           # annotated; a lightweight tag is refused by the workflow
git push origin main --follow-tags
```

The workflow builds the sdist and wheel, runs the suite, runs `gates/wheel_install.py
--mutation-check` against what it built, runs `twine check --strict`, checks that the tag names
the tree's `PACKAGE_VERSION`, and then waits. The upload happens in the `pypi` environment, which
carries a required reviewer, and it uses **Trusted Publishing** — a short-lived OIDC token minted
for that one run. There is no API token in the workflow, in this repository's secrets, or anywhere
else it could be copied from.

`packages/cdm/synapse_cdm/MIGRATIONS.md`, "Releasing the package", is the authority: it states the
four conditions a release has to meet, which of them the workflow checks, and the one it cannot.

**The manual `twine` path is a documented fallback and is not the procedure.** It is written down
in MIGRATIONS.md under "The manual fallback" for the case where the workflow itself is broken, and
using it means an upload with no gate run against the artefact and no record in the Actions log.
`PUBLICATION.md` ledger entry 5 is what that looks like afterwards: it is the record of the 1.0.0
upload, done by hand, and of the step in its own sequence that nobody noticed had been skipped
until a stranger looked for the package on TestPyPI and found a 404.

## Where the documentation lives

The rendered site is built from `docs/` — see [`docs/README.md`](docs/README.md) for the
build and the Cloudflare Pages settings. Its JSON Schema reference is generated from
`schemas/` and gated against drift, so it cannot document a shape the schemas do not have.

| Document | What it answers |
|---|---|
| [`packages/cdm/synapse_cdm/README.md`](packages/cdm/synapse_cdm/README.md) | the four objects, the seven rules and where each is enforced, and how to write the next adapter |
| [`packages/cdm/synapse_cdm/FORMAT_COVERAGE.md`](packages/cdm/synapse_cdm/FORMAT_COVERAGE.md) | field-by-field CoT / STANAG 4676 / GeoJSON mappings and the named gaps |
| [`docs/docs/cdm/support-matrix.mdx`](docs/docs/cdm/support-matrix.mdx) | the GENERATED support matrix: per adapter the edition, wire binding, directions, replayed forms, message families, exclusions and evidence scope, plus STANAG 4676's provisional profile beside its normative mode and that mode's acceptance procedure |
| [`packages/cdm/synapse_cdm/MIGRATIONS.md`](packages/cdm/synapse_cdm/MIGRATIONS.md) | what MAJOR/MINOR/PATCH mean for `schema_version`, the procedure for changing the schema, and what a release requires |
| [`PUBLICATION.md`](PUBLICATION.md) | what became true when this repository went public, and the open ledger — including what still has to be configured on PyPI before the publish workflow can upload anything |
| [`spec/sc-oes/README.md`](spec/sc-oes/README.md) | SC-OES: the sixteen normative documents, what the specification is and is not, and the profiles |
| [`ontology/README.md`](ontology/README.md) | the Operational Ontology: the eight Turtle modules, the two derived artefacts, and the drift gate |
| [`examples/README.md`](examples/README.md) | the synthetic examples, one per governed event type, and the linked decision chain |
| [`spec/governance/`](spec/governance) | how a governed type or term is proposed, reviewed, versioned and deprecated |
| [`SECURITY.md`](SECURITY.md) | **Security:** how to report a vulnerability privately, which versions are supported, what is in and out of scope, and every control with the reading behind it — and, from round P6, the supply chain: Dependabot, `pip-audit` over both the environment and the wheel's frozen closure, CodeQL with a gate that blocks HIGH and CRITICAL, SBOMs in SPDX and CycloneDX, OIDC build attestation, `security/exceptions/` as the one documented, time-bounded way past a blocking finding, and — on every push since round PB, in the table since 2026-09-16 — `npm audit` over `docs/` (the `docs-audit` job) with the floors `docs/package.json`'s `overrides` pin |

## ATAK and TAK Server

The [TAK bridge](packages/tak_bridge/README.md) runs as a separate Python process.
It supports TCP, mutual TLS, UDP, TAK Protocol v1, GeoChat, deletion, expiry and mission packages.
Optional features include certificate enrollment, renewal and a persistent outbound queue.
The [offline adapter](packages/cdm/synapse_cdm/adapters/tak.py) translates contact reports,
drawings and routes. Install the two packages together from this checkout.

## SWIM over AMQP 1.0

The [SWIM bridge](packages/swim_bridge/README.md) runs as a separate Python process. It receives
AIXM 5.1.1, Digital NOTAM and IWXXM messages from an AMQP 1.0 broker over mutual TLS and hands each
one, unchanged, to the adapter that reads it. It publishes nothing, and no real broker or SWIM service
has been used with it. It ships in the release tag and is not on the package index.

## Dependencies, and what is deliberately absent

`pydantic` and `jsonschema`. Nothing else — in particular nothing from the SynapseCommand
product repository, which is what made lifting this out into its own repository possible and
what keeps it possible. There is also no crypto here: the `integrity` field is designed and
deliberately unpopulated, because a signature computed inside a translator is held by nothing
that audits it. Both properties are enforced by AST over the package sources in
`tests/test_cdm_boundary.py` rather than by this paragraph.

A third absence belongs beside them: **the package makes no network call.** No telemetry, no
licence check, no remote registry, no update ping. `tests/test_cdm_no_network.py` proves it the
same way — over the syntax tree of every module — and then again by removing `socket.socket` and
running the whole conformance sweep with no socket obtainable.
