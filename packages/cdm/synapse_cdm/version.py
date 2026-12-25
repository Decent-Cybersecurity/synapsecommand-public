"""Three version numbers, what each one governs, and why they are not one number.

THE DISTINCTION, STATED ONCE
----------------------------
This package carries three semver strings and they answer different questions.

**THIS FILE OPENED "Two version numbers" UNTIL 2026-09-06, and the sentence moved rather than
being footnoted**, because a third axis arrived and a docstring that still said two would have
been wrong in its first line. What did NOT move is the argument: nothing below is weakened by
there being three, and the reason each is separate is the reason it was already.

``SCHEMA_VERSION`` is the **wire contract's** version. It is carried in EVERY serialised
object as ``schema_version``, because a consumer that reads an object off a queue has no
other way to know which shape it is holding. It is governed by ``MIGRATIONS.md`` — that
document's table decides what a bump means, its History section records every one, and its
procedure is what a schema change has to walk through.

``PACKAGE_VERSION`` is the **distribution's** version — what ``pip install synapse-cdm==…``
resolves and what ``importlib.metadata.version("synapse-cdm")`` returns. It is ordinary
semver over the Python surface: the importable names, the ``Adapter`` contract, the harness
CLI and its exit codes, the fixture set. It follows the general rule and not MIGRATIONS.md.

``SC_OES_VERSION`` is the **SynapseCommand Operational Event Specification's** version — the
wire-semantic contract in ``spec/sc-oes/``, carried by a producer in ``Event.oes.spec_version``
to say which semantics it is claiming. It is a THIRD axis and not a restatement of either
number above: it moves when what ``event_class``, ``confidence``, a relationship predicate or the
effective interval MEAN changes, and it does not move when a field is added to a CDM object or
when an adapter ships. ADR 0003 decision 7 places it here and §46 forbids deriving it from
either of the other two. Three further axes exist and are deliberately NOT Python constants: the
Operational Ontology's version lives in the ontology's own metadata, each profile declares its
own version in its own document, and an event type's semantic major is a segment of the
``type_id`` itself. An axis belongs where the thing it versions is authored, which is the same
rule that keeps the two numbers below apart.

THE NINE AXES, AND WHAT EACH ONE MOVES FOR
------------------------------------------
Six of them are constants in this file; three are authored where the thing they version is
authored, which is the same rule stated one level up. The full set, as of 2026-09-08::

    (This heading read SIX and the split read "three and three" until 2026-09-07, when round P1
    declared ``ADAPTER_API_VERSION`` and ``MANIFEST_SCHEMA_VERSION``. ``VERSIONING.md``'s table
    listed both as rows before either existed — "added by P1", "not yet declared" — so the UNION
    the table states is unmoved at nine and it is this file's own tally that moved.)

    (It read EIGHT until 2026-09-08, when round P4 declared ``EVIDENCE_SCHEMA_VERSION`` — the
    last row ``VERSIONING.md`` carried as owed. This file's tally has now caught the table up:
    the union was nine before this constant existed and is nine after it, because listing an
    owed axis before it exists is exactly what that table is for.)

    Python package        3.13.0  this file, ``PACKAGE_VERSION``. Semver over the importable
                                  surface, the ``Adapter`` contract, the harness CLI, the
                                  fixture set. What ``pip install synapse-cdm==…`` resolves.
    CDM schema            3.2.0   this file, ``SCHEMA_VERSION``. The WIRE CONTRACT, carried in
                                  every serialised object, governed by ``MIGRATIONS.md``.
                                  (2.0.0 -> 2.1.0 on 2026-09-08, round P3: optional primitives
                                  only. The package did not follow it for two days and then did,
                                  on 2026-09-09, at the same number by coincidence — a schema
                                  bump obliges a release and does not perform one. They parted
                                  again on 2026-09-10, at 2.1.1 against 2.1.0, and the schema did
                                  nothing to deserve it: the package took a corrective PATCH for a
                                  release gate that refused its own tag, which is precisely the
                                  kind of event this table exists to keep off the other axes. And
                                  a third time on 2026-09-12, at 2.1.2 against 2.1.0, for the same
                                  class of reason: the tag 2.1.1 named was refused by the release
                                  pipeline's CodeQL gate, so the package took one more corrective
                                  PATCH and the wire contract still had no part in it. And on
                                  2026-09-17, at 2.2.0 against 2.1.0, for the ordinary reason at
                                  last: the audit arc added public names and moved the Adapter
                                  API to 2.1.0, and no wire field, schema or golden moved. And
                                  on 2026-09-20, the 3.0.0 release, LEVEL again at 3.0.0 by
                                  two separately argued MAJORs: the schema for F04's narrowing
                                  of the published contract, the package for the audit
                                  remediation arc's removed name and ruled meaning changes —
                                  neither number derived from the other, as every equality in
                                  this file's life has been. And apart again the same day, at
                                  3.0.1 against 3.0.0: ``v3.0.0`` was tagged and its release
                                  run's build job refused it — the environment that job built
                                  around its second run of the suite, not the tree — so the
                                  package took a corrective PATCH and the wire contract, for
                                  the third time, had no part in the move. And on 2026-09-21,
                                  at 3.1.0 against 3.0.0, for the ordinary reason again: the
                                  adapter expansion added five ``Adapter`` subclasses, three
                                  shared modules and an optional extra, and moved no model,
                                  enum or published schema, so the package took a MINOR the
                                  wire contract had no part in. And the same day, 3.1.1
                                  against 3.0.0: ``v3.1.0`` was tagged and its release run's
                                  build job refused it at the package test — the sweep from
                                  the installed wheel still required check J, which two of
                                  the new adapters declare inapplicable — so the package took
                                  a fourth corrective PATCH the wire contract had no part in.
                                  And on 2026-10-06, at 3.2.0 against 3.0.0, for the ordinary
                                  reason again: the DIS 7 arc added the ``dis7`` adapter, its
                                  host command and ``Adapter.fixture_instance``, and moved no
                                  model, enum or published schema, so the package took a MINOR
                                  the wire contract had no part in. And on 2026-10-07, at 3.3.0
                                  against 3.0.0, for the ordinary reason once more: the
                                  TacticalAPI arc added the ``tacticalapi`` adapter on its wire
                                  reader with its fixture set, and moved no model, enum or
                                  published schema, so the package took a MINOR the wire
                                  contract had no part in. And on 2026-10-11, the 3.4.0
                                  release, the wire contract moved for the first time since
                                  3.0.0, a MINOR on its own table: ``PositionSource`` gained
                                  ``SENSOR`` and ``UNKNOWN`` for the ``link16_gateway`` adapter
                                  and nothing was removed, so the schema read 3.1.0, and the
                                  package took 3.4.0 for that adapter and that schema MINOR
                                  together — a schema MINOR obliges at least a package MINOR,
                                  and here the package's floor was a MINOR on its own account
                                  as well. And on 2026-10-16, the 3.5.0 release, the wire
                                  contract moved a MINOR again: ``EventType`` gained
                                  ``ENVIRONMENTAL_OBSERVATION``, ``Event`` gained ``validity``
                                  and ``Track`` gained ``attributes``, each an addition, for the
                                  observation adapters, so the schema read 3.2.0, and the
                                  package took 3.5.0 for those adapter modules and that schema
                                  MINOR together, on the same two grounds as 3.4.0. And on
                                  2026-10-18, at 3.6.0 against 3.2.0, for the ordinary reason
                                  again: the raster half of the observation arc added the
                                  ``grib2``, ``cog`` and ``iem_n0q`` adapters and the shared
                                  codec ``raster_codec``, and moved no model, enum or published
                                  schema, so the package took a MINOR the wire contract had no
                                  part in. And on 2026-10-24, at 3.7.0 against 3.2.0, for the
                                  ordinary reason once more: the HIGH NORTH landing added the
                                  ``barentswatch_hais`` and ``frost_observations`` adapters with
                                  their fixture sets and moved no model, enum or published
                                  schema, so the package took a MINOR the wire contract had no
                                  part in. And on 2026-10-25, at 3.8.0 against 3.2.0, for the
                                  ordinary reason again: the arc since 3.7.0 added the
                                  ``cesmo_internal`` adapter with its fixture set, gave
                                  ``synapse-decode`` the HIGH NORTH and ``cesmo_internal`` rows
                                  and parked ``residual`` from the conformance suite's checks J
                                  and K, and moved no model, enum or published CDM schema, so
                                  the package took a MINOR the wire contract had no part in.
                                  And on 2026-10-25 again, at 3.9.0 against 3.2.0, for the
                                  ordinary reason once more: the STANAG 4559 landing added the
                                  ``stanag4559_catalog``, ``stanag4559_stream`` and
                                  ``stanag4559_workflow`` adapters with their fixture sets, the
                                  record module ``isr_record`` and its packaged contract, and
                                  moved no model, enum or published CDM schema, so the package
                                  took a MINOR the wire contract had no part in.
                                  And on 2026-10-26, at 3.9.1 against 3.2.0, a PATCH: the
                                  arc since 3.9.0 landed the sibling distribution
                                  ``synapse-hla`` outside this one and moved one shipped
                                  document here, ``MIGRATIONS.md``, and no model, enum or
                                  published CDM schema, so the package took a PATCH the wire
                                  contract had no part in.
                                  And on 2026-12-25, at 3.10.0 against 3.2.0, for the
                                  ordinary reason again: the arc since 3.9.1 added the
                                  ``cat010``, ``cat020``, ``cat019`` and ``iwxxm`` adapters
                                  with their fixture sets, let the GeoPackage reader read a
                                  conforming package under SQLite 3.54, moved the ``tak``
                                  adapter to 1.1.0, which reads drawings and routes as
                                  plans, and moved no model, enum or published CDM schema,
                                  so the package took a MINOR the wire contract had no part
                                  in.
                                  And later the same day, at 3.11.0 against 3.2.0, for the
                                  ordinary reason again: the arc since 3.10.0 added the
                                  ``cat063``, ``cat065``, ``cat001``, ``cat002`` and
                                  ``fixm`` adapters with their fixture sets, made the
                                  release notes link the known limitations they repeated,
                                  and moved no model, enum or published CDM schema, so the
                                  package took a MINOR the wire contract had no part in.
                                  And later the same day, at 3.12.0 against 3.2.0, for the
                                  ordinary reason once more: the arc since 3.11.0 added the
                                  ``aixm45``, ``adexp``, ``oldi``, ``aidc`` and ``netrid``
                                  adapters with their fixture sets, and moved no model, enum
                                  or published CDM schema, so the package took a MINOR the
                                  wire contract had no part in.
                                  And later the same day, at 3.13.0 against 3.2.0, for the
                                  ordinary reason once more: the arc since 3.12.0 added the
                                  ``gmdss_dsc`` adapter with its fixture set, and moved no
                                  model, enum or published CDM schema, so the package took a
                                  MINOR the wire contract had no part in.)
    SC-OES                0.1.0   this file, ``SC_OES_VERSION``. The wire-SEMANTIC contract in
                                  ``spec/sc-oes/``, claimed by a producer in
                                  ``Event.oes.spec_version``. Still a Draft specification.
    Operational Ontology  0.1.0   the ontology's own metadata in ``ontology/*.ttl``, projected
                                  into ``registry/sc_oes/ontology_terms.json``.
    Profile versions      0.1.0   each profile declares its own, in its own document and in
                                  ``registry/sc_oes/profiles.json``. Seven independent numbers
                                  that happen to be equal.
    Event semantic major  v1      a SEGMENT OF THE IDENTIFIER — ``sc.pnt.gnss_interference.v1``
                                  — so a consumer matching on the string cannot fail to notice
                                  a breaking change to one type's semantics.
    Adapter API           3.1.0   this file, ``ADAPTER_API_VERSION``. The CONTRACT an adapter
                                  class is written against — what ``Adapter`` requires of a
                                  subclass and what it offers it. Frozen by ``ARCHITECTURE.md``
                                  §1 and additive over v1; 2.1.0 added the round-trip tolerance
                                  declarations (2026-09-16) and, like v2, renamed nothing.
                                  (2.1.0 -> 3.0.0 on 2026-09-20, audit remediation S10: the
                                  required, undefaulted ``binding`` — this line read 2.1.0
                                  until the 3.0.0 release commit re-read it.)
                                  (3.0.0 -> 3.1.0 on 2026-10-04: ``Adapter.fixture_instance``
                                  added, its default the construction the SDK performed
                                  before; additive, so a MINOR on this axis.)
    Manifest schema       2.1.0   this file, ``MANIFEST_SCHEMA_VERSION``. The shape of the
                                  published manifest, generated into
                                  ``schemas/manifests/adapter-manifest.schema.json`` and carried
                                  in every file under ``manifests/``. (1.0.0 -> 1.1.0 on
                                  2026-09-08, round P4: ``limitations`` widened to accept a
                                  structured ``Limitation`` beside the sentence it already
                                  accepted. Additive, so a MINOR by this table's own rule.
                                  1.2.0 -> 2.0.0 on 2026-09-20, S10: ``binding`` required;
                                  2.0.0 -> 2.1.0 the same day, the 3.0.0 release commit:
                                  ``ClaimStatus.PROVISIONAL`` added. This line read 1.2.0
                                  until that commit re-read it.)
    Evidence schema       2.0.0   this file, ``EVIDENCE_SCHEMA_VERSION``. The shape of the
                                  generated evidence record, published into
                                  ``schemas/evidence/evidence.schema.json``. NOT derived from
                                  ``SCHEMA_VERSION``: a record carries the CDM version it
                                  measured in its own ``cdm_version`` field, so binding the
                                  record's shape to the contract it reports on would move this
                                  number every time the measured thing moved.

**Independence is the whole arrangement, and the equalities are coincidences.** Package 2.0.0 and
schema 2.0.0 are two separately argued major changes that landed on one number (see below); a
package 2.0.0 does NOT mean SC-OES 2.0, and SC-OES is at 0.1.0 and Draft. A profile at 0.1.0 says
nothing about the specification's version, and an event type's ``v1`` says nothing about any of
the five above it. Nothing in this package computes one axis from another, ``tests/
test_cdm_packaging.py`` sweeps for an assignment that would, and §46 forbids deriving
``SC_OES_VERSION`` from either number beside it.

WHY THEY MUST BE ALLOWED TO DIVERGE — AND, SINCE 1.1.0, WHY THAT IS NO LONGER AN ARGUMENT
-----------------------------------------------------------------------------------------
**They have diverged, and 1.2.0 widened the gap without anybody arguing about it.**
``PACKAGE_VERSION`` is ``3.13.0`` and ``SCHEMA_VERSION`` is ``3.2.0``, and this paragraph is the
twenty-fifth version of itself that does not have to reason about a hypothetical. (Corrected
2026-09-08, round P3. It read "``SCHEMA_VERSION`` is ``2.0.0``" and "third version" for one day:
the schema took a MINOR for the CDM foundation primitives and the package took nothing, so the
paragraph below — written the day the two became equal — is already describing a state that has
passed. It is kept as written; this is the sentence that overtakes it. **Corrected again
2026-09-09, the 2.1.0 release**: the two are LEVEL once more, for the fourth time in this file's
life and for the reason the last paragraph of the packaging sweep's docstring predicted — a
schema MINOR obliges at least a package MINOR, so the day the package pays that debt is a day
the two numbers can land on one value. They are level and neither is computed from the other,
which is the only thing this section has ever claimed. **Corrected a third time 2026-09-10, the
2.1.1 corrective release, and the level lasted one day**: ``v2.1.0`` was tagged and its own
``pip-audit --strict`` release gate refused to publish it, so the package took a PATCH the schema
had no part in and the two numbers parted for the fifth time. Nothing about the wire contract
moved on either day. That is the argument this section makes, arriving from a direction nobody
anticipated: the axis that moved was moved by a workflow's defect. **Corrected a fourth time
2026-09-12, the 2.1.2 corrective release, and the parting is now two PATCHes wide**: ``v2.1.1``
was tagged on ``4409115`` in turn and refused by the release pipeline's CodeQL gate, which asked
for the code-scanning analyses of a tag ref no workflow in this repository can produce, so the
package took a second corrective PATCH the wire contract again had no part in. Two of the five
partings in this file's life are now workflow defects rather than contract decisions, which is
worth stating plainly: this axis records what was RELEASED, and a release is a thing a pipeline
can refuse. **Corrected a fifth time 2026-09-17, the 2.2.0 release, and the parting is now a
MINOR wide for the reason this section was written to describe**: the audit arc since ``v2.1.2``
added importable names — ``adapter.InputTooDeep`` and the depth-bound helpers, the round-trip
tolerance members that moved ``ADAPTER_API_VERSION`` to 2.1.0, ``canonical.py``,
``harness.select_fixtures``, ``SEMVER_RE`` and ``is_semver`` in this file — and removed nothing,
so ``gates/bump_derivation.py`` derived MINOR with nothing unruled; the schema moved by nothing,
because no field, no published schema and no golden changed. The surface grew and the contract
did not, which is what two numbers are FOR. **Corrected a sixth time 2026-09-20, the 3.0.0
release, and the two are LEVEL for the fifth time in this file's life — by two majors argued
apart**: the schema took a MAJOR because audit finding F04 narrowed the PUBLISHED contract
(``pattern`` on every version field and on ``Entity.symbol``, ``uniqueItems`` on
``Entity.ontology_types``), which is MIGRATIONS.md's "a type narrowed" row whatever the reference
models already enforced; the package took a MAJOR because ``lossless.unrepresented`` is gone
without an alias and fourteen ruled units changed meaning. Each number was derived on its own
table and each would have moved without the other; that they met at 3.0.0 is the coincidence
this section was written to be able to describe, and the release commit that typed both is
`docs/audit-remediation-report.md` §4's. **Corrected a seventh time 2026-09-20, the 3.0.1
corrective release, and the level lasted the hours between a tag and its release run**:
``v3.0.0`` was tagged on ``ca445c6`` and pushed, and the release run's build job refused it at
condition 4 — not the gate, which had run the same suite green on the same commit minutes earlier,
but a second run of the suite in an interpreter the job had first loaded with release tooling,
whose dependency closure made every spawned parser worker import a Lark grammar and seven format
libraries before its first byte of input, until one wall-clock-budgeted test crossed its bound.
The package took a third corrective PATCH the wire contract had no part in, and the two numbers
read 3.0.1 and 3.0.0. Three of the six partings in this file's life are now release-pipeline
defects, and this one is the first that no rehearsal of ref-dependent steps could have reached:
nothing about it depended on the ref, and everything about it depended on the environment a step
judged the tree in. MIGRATIONS.md's 3.0.1 section is the record. **Corrected an eighth time
2026-09-21, the 3.1.0 release, and the parting is a MINOR wide for the ordinary reason**: the
adapter expansion since ``v3.0.1`` added five ``Adapter`` subclasses (``geojson``, ``geopackage``,
``c2sim``, ``aixm511``, ``aixm52``), three shared modules (``secure_xml``,
``normative_validation``, ``aixm_resolve``), the ``validate`` optional extra and five fixture
sets, and removed nothing; ``gates/bump_derivation.py`` derived MINOR over it with nothing unruled
once MIGRATIONS.md's nine rulings in the 3.1.0 section are read. The schema moved by nothing: no
model, no enum, no published schema and no golden of the fourteen changed, and the two numbers
read 3.1.0 and 3.0.0. MIGRATIONS.md's 3.1.0 section is the record. **Corrected a ninth time
2026-09-21, the 3.1.1 corrective, and the parting is a MINOR and a PATCH wide, the PATCH for a
release pipeline's refusal again**: ``v3.1.0`` was tagged on ``328737d`` and pushed, and
``Release`` run 35640088433 passed every step of the gate job — condition 1's suite, the
conformance sweep with J held per adapter — and refused it in the build job at the package test,
whose sweep from the installed wheel still carried J in ``--require``; ``geojson`` and
``geopackage`` declare J inapplicable, a required SKIP exits non-zero whatever its declaration,
and the step was the twin the adapter expansion's phase 7 did not move. The package took a fourth
corrective PATCH the wire contract had no part in, and the two numbers read 3.1.1 and 3.0.0. Four
of the eight partings in this file's life are now release-pipeline defects, and this one, like
3.0.1's, depended on nothing about the ref. MIGRATIONS.md's 3.1.1 section is the record.
**Corrected a tenth time 2026-10-06, the 3.2.0 release, and the parting is two MINORs wide, the
second for the ordinary reason**: the DIS 7 arc since ``v3.1.1`` added the ``Dis7Adapter``
subclass with its codec, the host module ``dis7_host`` and its console script ``synapse-dis7``,
the ``dis7`` fixture set, ``evidence.digest_bytes`` and ``Adapter.fixture_instance``, and removed
nothing; ``gates/bump_derivation.py`` derived MINOR over it with nothing unruled once
MIGRATIONS.md's eleven rulings in the 3.2.0 section are read. The schema moved by nothing: no
model, no enum, no published schema and no golden of the nineteen changed, and the two numbers
read 3.2.0 and 3.0.0. MIGRATIONS.md's 3.2.0 section is the record.
**Corrected an eleventh time 2026-10-07, the 3.3.0 release, and the parting is three MINORs
wide, the third for the ordinary reason too**: the TacticalAPI arc since ``v3.2.0`` added the
``TacticalapiAdapter`` subclass, registered as ``tacticalapi``, on its wire reader
``tacticalapi_codec``, with the ``tacticalapi`` fixture set, and removed nothing; the dependency
unit before it moved the ``[lint]`` extra's pin. ``gates/bump_derivation.py`` derived MINOR over
the arc with nothing unruled once MIGRATIONS.md's one ruling in the 3.3.0 section, for that pin,
is read. The schema moved by nothing: no model, no enum, no published schema and no golden of the
twenty changed, and the two numbers read 3.3.0 and 3.0.0. MIGRATIONS.md's 3.3.0 section is the
record. **Corrected a twelfth time 2026-10-11, the 3.4.0 release, and the parting stays three
MINORs wide because both numbers moved a MINOR, the schema for the first time since 3.0.0**: the
Link 16 gateway arc since ``v3.3.0`` added the ``Link16GatewayAdapter`` subclass, registered as
``link16_gateway``, with its fixture set, and removed nothing, and it moved the wire contract
3.0.0 -> 3.1.0 — ``PositionSource`` gained ``SENSOR`` and ``UNKNOWN``, MIGRATIONS.md's "an enum
member added" row. ``gates/bump_derivation.py`` derived MINOR over the arc with nothing unruled
once MIGRATIONS.md's rulings in the 3.4.0 section are read, and the two numbers read 3.4.0 and
3.1.0. MIGRATIONS.md's 3.4.0 section is the record. **Corrected a thirteenth time 2026-10-16, the
3.5.0 release, and the parting stays three MINORs wide because both numbers moved a MINOR once
more**: the NYC observation arc since ``v3.4.0`` added five ``Adapter`` subclasses, registered as
``readsb_trace``, ``nexrad2``, ``ndbc_stdmet``, ``coops_csv`` and ``airnow_hourly``, with their
fixture sets, the shared modules ``observation_contracts``, ``decode_host`` and ``projection`` and
the ``synapse-decode`` host command, and removed nothing, and it moved the wire contract 3.1.0 ->
3.2.0 — ``EventType`` gained ``ENVIRONMENTAL_OBSERVATION``, ``Event`` gained ``validity`` and
``Track`` gained ``attributes``, MIGRATIONS.md's MINOR row ("an optional field added; an enum
member added"). ``gates/bump_derivation.py`` derived MINOR over the arc with nothing unruled once
MIGRATIONS.md's rulings in the 3.5.0 section are read, and the two numbers read 3.5.0 and 3.2.0.
MIGRATIONS.md's 3.5.0 section is the record. **Corrected a fourteenth time 2026-10-18, the 3.6.0
release, and the parting is four MINORs wide, the fourth for the ordinary reason again**: the
raster half of the NYC observation arc since ``v3.5.0`` added three ``Adapter`` subclasses,
registered as ``grib2``, ``cog`` and ``iem_n0q``, with their fixture sets and the shared codec
``raster_codec``, and the ``synapse-decode`` command gained their rows and a GRIB2 message framer,
and removed nothing; ``gates/bump_derivation.py`` derived MINOR over the arc with nothing unruled
once MIGRATIONS.md's four rulings in the 3.6.0 section are read. The schema moved by nothing: no
model, no enum, no published schema and no golden of the twenty-seven that predate the arc
changed, and the two numbers read 3.6.0 and 3.2.0. MIGRATIONS.md's 3.6.0 section is the record.
**Corrected a fifteenth time 2026-10-24, the 3.7.0 release, and the parting is five MINORs wide,
the fifth for the ordinary reason again**: the HIGH NORTH landing since ``v3.6.0`` added two
``Adapter`` subclasses, registered as ``barentswatch_hais`` and ``frost_observations``, with their
fixture sets, and removed nothing; ``gates/bump_derivation.py`` derived MINOR over the arc with
nothing unruled and no ruling to read. The schema moved by nothing: no model, no enum, no published
schema and no golden of the thirty that predate the arc changed, and the two numbers read 3.7.0 and
3.2.0. MIGRATIONS.md's 3.7.0 section is the record.
**Corrected a sixteenth time 2026-10-25, the 3.8.0 release, and the parting is six MINORs wide,
the sixth for the ordinary reason again**: the arc since ``v3.7.0`` added one ``Adapter``
subclass, registered as ``cesmo_internal``, with its fixture set, gave the ``synapse-decode``
command the ``barentswatch_hais``, ``frost_observations`` and ``cesmo_internal`` rows and the
``--element-table`` flag, and parked ``residual`` from the conformance suite's checks J and K,
and removed nothing; ``gates/bump_derivation.py`` derived MINOR over the arc with nothing
unruled once MIGRATIONS.md's rulings in the 3.8.0 section are read. The schema moved by nothing:
no model, no enum, no published CDM schema and no golden of the thirty-two that predate the arc
changed, and the two numbers read 3.8.0 and 3.2.0. MIGRATIONS.md's 3.8.0 section is the record.
**Corrected a seventeenth time 2026-10-25, the 3.9.0 release, and the parting is seven MINORs
wide, the seventh for the ordinary reason again**: the STANAG 4559 landing since ``v3.8.0`` added
three ``Adapter`` subclasses, registered as ``stanag4559_catalog``, ``stanag4559_stream`` and
``stanag4559_workflow``, with their fixture sets, the record module ``isr_record`` and its
packaged contract ``registry/isr/isr-record.schema.json``, and removed nothing;
``gates/bump_derivation.py`` derived MINOR over the arc with nothing unruled once MIGRATIONS.md's
ruling in the 3.9.0 section is read. The schema moved by nothing: no model, no enum, no published
CDM schema and no golden of the thirty-three that predate the arc changed, and the two numbers
read 3.9.0 and 3.2.0. MIGRATIONS.md's 3.9.0 section is the record.
**Corrected an eighteenth time 2026-10-26, the 3.9.1 release, and the parting is seven MINORs
and a PATCH wide, the PATCH for a sibling distribution and not for this one**: the arc since
``v3.9.0`` landed ``synapse-hla`` 1.0.0, the HLA observer, under ``packages/hla/`` as a
distribution of its own, outside this one and outside the adapter registry, and moved inside this
distribution one shipped document, MIGRATIONS.md, and no importable name;
``gates/bump_derivation.py`` derived PATCH over the arc with nothing unruled and no ruling to
read. The schema moved by nothing: no model, no enum, no published CDM schema and no golden of the
thirty-six changed, and the two numbers read 3.9.1 and 3.2.0. MIGRATIONS.md's 3.9.1 section is
the record.
**Corrected a nineteenth time 2026-12-25, the 3.10.0 release, and the parting is eight MINORs
wide, the eighth for the ordinary reason again**: the arc since ``v3.9.1`` added four ``Adapter``
subclasses, registered as ``cat010``, ``cat020``, ``cat019`` and ``iwxxm``, with their codec
modules and fixture sets, corrected the GeoPackage reader's authorizer for SQLite 3.54, moved the
``tak`` adapter to 1.1.0 (drawings, routes and point markers are plans, and a type that is not an
atom reads UNKNOWN), and removed no exported name; ``gates/bump_derivation.py`` derived MINOR over
the arc with nothing unruled once MIGRATIONS.md's rulings in the 3.10.0 section are read. The
schema moved by nothing: no model, no enum and no published CDM schema changed. Of the thirty-six
that predate the arc only ``tak`` moved a golden: twelve, each in the adapter version and
the format version it states. The two numbers read 3.10.0 and 3.2.0. MIGRATIONS.md's 3.10.0 section
is the record.
**Corrected a twentieth time 2026-12-25, the 3.11.0 release, and the parting is nine MINORs wide,
the ninth for the ordinary reason again**: the arc since ``v3.10.0`` added five ``Adapter``
subclasses, registered as ``cat063``, ``cat065``, ``cat001``, ``cat002`` and ``fixm``, with their
codec modules and fixture sets, made the release notes count and link the known limitations they
repeated, and removed no exported name; ``gates/bump_derivation.py`` derived MINOR over the arc
with nothing unruled once MIGRATIONS.md's rulings in the 3.11.0 section are read. The schema moved
by nothing: no model, no enum, no published CDM schema and no golden of the forty that predate the
arc changed. The two numbers read 3.11.0 and 3.2.0. MIGRATIONS.md's 3.11.0 section is the record.
**Corrected a twenty-first time 2026-12-25, the 3.12.0 release, and the parting is ten MINORs wide,
the tenth for the ordinary reason again**: the arc since ``v3.11.0`` added five ``Adapter``
subclasses, registered as ``aixm45``, ``adexp``, ``oldi``, ``aidc`` and ``netrid``, with their codec
module and fixture sets, and removed no exported name; ``gates/bump_derivation.py`` derived MINOR
over the arc with nothing unruled once MIGRATIONS.md's ruling in the 3.12.0 section is read. The
schema moved by nothing: no model, no enum, no published CDM schema and no golden of the forty-five
that predate the arc changed. The two numbers read 3.12.0 and 3.2.0. MIGRATIONS.md's 3.12.0 section
is the record.)
**Corrected a twenty-second time 2026-12-25, the 3.13.0 release, and the parting is eleven MINORs
wide, for the ordinary reason again**: the arc since ``v3.12.0`` added one ``Adapter`` subclass,
registered as ``gmdss_dsc``, with its fixture set, and removed no exported name;
``gates/bump_derivation.py`` derived MINOR over the arc with nothing unruled. The schema moved by
nothing: no model, no enum, no published CDM schema and no golden of the fifty that predate the arc
changed. The two numbers read 3.13.0 and 3.2.0. MIGRATIONS.md's 3.13.0 section is the record.)

**AND ON 2026-09-07 THEY BECAME EQUAL AGAIN, WHICH IS A COINCIDENCE AND NOT A DERIVATION.**
``PACKAGE_VERSION`` moved 1.8.0 -> 2.0.0 by ADR 0005's decision, over its own table: a third
party's adapter or consumer written against 1.8.0 does not work against a distribution whose
canonical objects carry two new keys. The schema moved to 2.0.0 the day before, over
``MIGRATIONS.md``'s table, for a different reason on a different axis. **Two independently
justified major changes that happen to land on the same number**, and the arithmetic that
produced each is written down where that axis is governed. They were also equal at ``1.0.0``,
at first release, for exactly the same kind of reason — and that equality did not survive the
eleventh adapter. Neither will this one: the next adapter is a package MINOR that moves no
contract. Nothing below derives either number from the other, and
``tests/test_cdm_packaging.py`` sweeps the package to keep it that way, with the sweep's own
docstring recording that its teeth return whenever the two are level. **Corrected
2026-09-06:** it read "``SCHEMA_VERSION`` is ``1.0.0``" for eight package releases, and the
SC-OES model round moved the wire contract for the first time. The gap did not close and it did
not merely widen — it reversed direction on one axis, which is worth stating plainly because it
is the first evidence in this file that runs the other way. The schema is now a MAJOR AHEAD of
where a mechanical derivation from the package number would put it, and the package number has
not moved at all: a schema bump obliges a package release, it does not perform one. Every entry in
``MIGRATIONS.md``'s 1.1.0 and 1.2.0 sections says the same two things — an added surface, no
schema touched — so each release moved one number and not the other, which is exactly what two
numbers are FOR.

**1.2.1 moved this number for no surface at all, and that is the PATCH row read literally.**
It ships comments and shipped documents and nothing importable — no adapter, no harness flag,
no fixture set, no dependency — so the MINOR list below does not reach it and the PATCH row
does. The round behind it was large and almost none of that is in the distribution, which is
the distinction this number exists to make: it states what a consumer receives, not how much
work a round did.

**1.2.0 is the release where that arrangement was TESTED rather than merely relied on.** It
ships a new kind of output — a structured defect annotation, which the ``stanag4609`` adapter
writes when a KLV item's octet count contradicts its own standard's Required Length — and
"new output surface"
is exactly the shape that ought to move a schema version. It did not, and the ruling is recorded
in ``MIGRATIONS.md``'s 1.2.0 section with the file and line of the evidence rather than as a
judgement: the annotation lives inside ``Entity.attributes`` and ``Event.payload``, both of which
the published schemas declare ``additionalProperties: true`` while the objects that carry them
are ``additionalProperties: false``. A question that gets asked once and answered from bytes does
not have to be asked again.

Until 1.1.0 they were both ``1.0.0``, and a reader who saw two equal numbers reasonably
concluded one of them was redundant. That was the weakest moment for this file's whole case: the
claim rested on a counterfactual, and any code that derived one number from the other would have
produced the right answer on every run. ``tests/test_cdm_packaging.py`` says so in as many words
and records that 1.1.0 closed the window — a derivation would now be wrong at runtime rather
than right by luck.

The supporting measurement stands and is worth keeping, because it says how far apart they
WOULD already be: ``MIGRATIONS.md`` has a section titled "Adapters that landed with no schema
change" and it holds **thirteen** entries — thirteen adapters, each of which added thousands of
lines of shipped behaviour to this distribution at ``schema_version`` 1.0.0, with no field
added, removed or retyped. That count is derived from the section's own bullets by
``tests/test_cdm_prose_counts.py`` rather than stated here on trust.

Had this package been released before any of them, each would have been a package MINOR and
none of them a schema bump. The two numbers would already be thirteen minors apart. Deriving one
from the other — which is what this file used to do, with the packaging metadata reading
``SCHEMA_VERSION`` directly — would have produced a distribution that could not express "the
same contract, more adapters", and the only ways out are both wrong: bump the contract for a
change no consumer's parser cares about, or ship fourteen different distributions all labelled
1.0.0 — that first release and one per adapter in the section — and let the index refuse the
second one.

The failure the old arrangement was defending against is real and is still defended against,
just not by conflation: the risk was a wheel labelled 1.0.0 shipping objects that say 1.1.0.
That is a DRIFT problem, and drift is what gates are for — ``tests/test_cdm_release.py``
requires every release tag to name the ``PACKAGE_VERSION`` of the tree it points at, and
``tests/test_cdm_schemas.py`` requires the published schemas to carry the ``SCHEMA_VERSION``
the models generate. Neither needs the two strings to be the same string.

WHERE 1.0.0 CAME FROM, FOR THE PACKAGE
---------------------------------------
Ruled at ``1.0.0`` rather than ``0.1.0``. ``0.x`` says "the API may change under you without
notice", and that is not what this is: fifty-one adapters are shipped and harness-verified, the
``Adapter`` contract has been stable across all fifty-one of them, and the whole point of a
contract layer is that consumers may depend on it. A ``0.x`` first release would be
advertising an instability the tree does not have. The coincidence with ``SCHEMA_VERSION``
1.0.0 is a coincidence of two first releases, and it did not survive the eleventh: `cat062`
and `cat023` both landed at ``schema_version`` 1.0.0 with no field added, removed or
retyped, so the package number is now two adapters ahead of the contract number in the
only sense that matters — what a release of it would have to be.

WHAT EACH BUMP MEANS
--------------------
For ``SCHEMA_VERSION`` — the full policy and the changelog are in ``MIGRATIONS.md``; short form:

    MAJOR  a field is removed or renamed, a type narrows, an enum member is removed, or an
           optional field becomes required. Consumers break. Requires a migration note.
    MINOR  a field is added optional, an enum member is added, a payload model is registered.
           Old readers keep working; old data keeps validating.
    PATCH  documentation, description text, validation message wording. No shape change.

For ``PACKAGE_VERSION`` — semver over the Python surface:

    MAJOR  an importable name is removed or its meaning changes, the ``Adapter`` contract
           changes in a way that breaks a third-party adapter, a harness exit code or flag
           is removed, the Python floor is raised.
    MINOR  an adapter is added, a harness flag or check is added, a fixture set is added,
           a new optional dependency. Existing code keeps working.
    PATCH  a translation fix, a message, a docstring. No surface change.

    A ``SCHEMA_VERSION`` bump is ALWAYS at least a package MINOR, because the objects this
    package emits change shape. The reverse does not hold, and that is the whole point.

    **AT LEAST is the operative phrase and 2.0.0 is where it stops being cheap.** A schema
    MAJOR is not a package MINOR by this rule; the rule states a FLOOR and says so. What the
    package number owes a schema MAJOR is derived from the package table above, on the package
    table's own words — ADR 0005 records that derivation, and the release that types the number
    is the one that writes the ruling. This paragraph fixes no number.

For ``SC_OES_VERSION`` — semver over the wire-semantic contract in ``spec/sc-oes/``:

    MAJOR  a semantic rule changes so that a conformant producer's existing events mean
           something different, or a conformant consumer's existing handling becomes wrong.
    MINOR  an optional concept a consumer may ignore is added.
    PATCH  wording, rationale, a corrected example. No rule changes.

    A breaking change to ONE governed event type's semantics is none of these: it takes a new
    semantic major inside that type's own identifier and leaves this number alone. That is what
    versioning inside the identifier buys — a consumer that knows ``v1`` and meets ``v2`` cannot
    fail to notice, because the string it matches on has changed.

``SCHEMA_VERSION`` is compared with ``compatible()`` rather than by equality, because an
object written by 1.2.0 is readable by a 1.0.0 consumer and refusing it would be a
self-inflicted outage. ``PACKAGE_VERSION`` needs no such helper: ``pip`` resolves it.
"""
import enum
import re
from typing import NamedTuple

#: The wire contract. Governed by MIGRATIONS.md. Carried in every serialised object.
#: Moved 1.0.0 -> 2.0.0 on 2026-09-06, a MAJOR: `Event` gained `oes` and `Entity` gained
#: `ontology_types`, and the canonical objects are `additionalProperties: false`, so a 1.x
#: strict reader REFUSES an object carrying either key rather than ignoring it. That is
#: MIGRATIONS.md's MAJOR row read by its consequence column — "breaks readers" — and it is why
#: this is not a forward-compatible 1.1. ADR 0005 is the decision.
#: MOVED 2.0.0 -> 2.1.0 on 2026-09-08, a MINOR, by round P3 (SOIF Part 1, R03): the CDM gained
#: the geometry, vertical, temporal-validity, route, area, quality, provenance, status and
#: residual primitives, and EVERY ONE of them is an optional field or a new model reached only
#: through one. Nothing was removed, nothing was renamed, no type was narrowed and no optional
#: field became required, so MIGRATIONS.md's MINOR row is the whole of it: old readers keep
#: working and old data keeps validating. `compatible()` below is what makes that true in
#: practice — a 2.0.0 reader accepts a 2.1.0 object, and the round proves it on a golden file
#: written before the bump.
#: MOVED 2.1.0 -> 3.0.0 on 2026-09-20, a MAJOR, by the audit remediation's release commit (the
#: ruling of 2026-09-20 in `docs/audit-remediation-report.md` §4 and MIGRATIONS.md's S10 record,
#: superseding S10's earlier MINOR): finding F04 NARROWED the published schema — `pattern` on
#: every `adapter_version` and `schema_version`, `pattern` on `Entity.symbol`, `uniqueItems` on
#: `Entity.ontology_types` — and MIGRATIONS.md's table puts "a type narrowed" on the MAJOR row.
#: A document that validated under the published 2.1.0 schema (`"adapter_version": "banana"`,
#: F04's own counterexample) is refused by this one, so for a consumer validating with the
#: published schema alone, accepted documents DO become invalid. No path was removed, no
#: `required` list grew and no enum member went; `assess("2.1.0", "3.0.0")` reads REFUSED both
#: ways by the different-major rule, and the 2.1.0 contract stays frozen under
#: `tests/frozen/cdm/2.1.0/` beside this one under `tests/frozen/cdm/3.0.0/`.
#: MOVED 3.0.0 -> 3.1.0 on 2026-10-11, a MINOR, by the 3.4.0 release commit: `PositionSource`
#: gained `SENSOR` and `UNKNOWN` (the Link 16 gateway handoff's REQ011; the members landed in the
#: models on 2026-10-10 with this line still at 3.0.0, the 3.0.0 landing's form) and nothing was
#: removed, renamed or narrowed — MIGRATIONS.md's "an enum member added" row. The handoff's
#: REQ012 asked for 4.0.0 and is not followed: a frozen 3.0.0 reader refuses a 3.1.0 document
#: that carries one of the two members, by its closed `enum`, and accepts one that does not —
#: the WRITER_NEWER refusal `assess()` states for every minor, not a MAJOR. The 3.1.0 contract is
#: frozen under `tests/frozen/cdm/3.1.0/` beside 3.0.0, with `SELF` provenance under `v3.4.0`.
#: MOVED 3.1.0 -> 3.2.0 on 2026-10-16, a MINOR, by the 3.5.0 release commit: `EventType` gained
#: `ENVIRONMENTAL_OBSERVATION`, `Event` gained the optional `validity` and `Track` the optional
#: `attributes` (the NYC observation carrier; they landed in the models on 2026-10-15 with this
#: line still at 3.1.0, the 3.1.0 landing's form), and nothing was removed, renamed or narrowed —
#: MIGRATIONS.md's MINOR row, "an optional field added; an enum member added". A frozen 3.0.0 or
#: 3.1.0 reader refuses a 3.2.0 Event or Track, because each carries the new key, populated or
#: null, and every published schema is `additionalProperties: false`; it accepts the 3.2.0
#: objects of the other two kinds — the WRITER_NEWER refusal `assess()` states for every minor,
#: not a MAJOR. The 3.2.0 contract is frozen under `tests/frozen/cdm/3.2.0/` beside 3.0.0 and
#: 3.1.0, with `SELF` provenance under `v3.5.0`.
SCHEMA_VERSION = "3.2.0"

#: The distribution. Governed by ordinary semver over the Python surface; read by
#: `pyproject.toml` as the packaging version, and by `tests/test_cdm_release.py` as the
#: number every release tag has to name. NOT the same fact as SCHEMA_VERSION — see above.
#: Moved 1.8.0 -> 2.0.0 on 2026-09-07, a MAJOR, and the decision is ADR 0005's rather than a
#: derivation from the line above it: `Event.oes` and `Entity.ontology_types` change what this
#: package emits, so a third party's consumer written against 1.8.0 does not work against this
#: distribution. `gates/bump_derivation.py` derives a FLOOR and the floor for this arc is MINOR;
#: the floor is not the answer, and ADR 0005 is where the answer is argued.
#: Moved 2.0.0 -> 2.1.0 on 2026-09-09, a MINOR, and this one IS the derived floor: the SOIF Part 1
#: arc adds an Adapter API v2 surface, a conformance suite, evidence records and the CDM 2.1.0
#: optional primitives, and removes nothing — so the gate's floor and the release's number are the
#: same number, which is the ordinary case and was not the case one release ago.
#: Moved 2.1.0 -> 2.1.1 on 2026-09-10, a PATCH, and it is a CORRECTIVE release rather than new
#: content: `v2.1.0` was tagged on `b69a267` and its own `pip-audit --strict` release gate refused
#: it, because the audited environment holds the version the run had not published yet. The tag
#: stays where it is and 2.1.0 never reached the index. What moved between the two numbers is the
#: gate, not the distribution — `gates/bump_derivation.py`'s floor for the arc v2.1.0 -> v2.1.1 is
#: PATCH with nothing unruled, and this number is that floor. A reader installing 2.1.1 gets
#: everything 2.1.0 was going to carry.
#: Moved 2.1.1 -> 2.1.2 on 2026-09-12, a PATCH, and it is the SECOND corrective in three days: the
#: tag `v2.1.1` on `4409115` was refused by the release pipeline's CodeQL gate at step 16 of 17,
#: which asked for the code-scanning analyses of `${GITHUB_REF}` — `refs/tags/v2.1.1` on a tag
#: push, and no workflow in this repository can produce an analysis on a tag ref. Round PQ made
#: that gate read the analyses of the COMMIT and wrote `gates/release_ref_rehearsal.py`, which
#: replays every ref-dependent step against a tag while it is still local; round PV made that
#: module's own test derive the tag from this constant rather than write it down. Neither 2.1.0
#: nor 2.1.1 reached the index; both tags stay where they are. The floor for the arc
#: v2.1.1 -> v2.1.2 is PATCH with nothing unruled, and this number is that floor.
#: Moved 2.1.2 -> 2.2.0 on 2026-09-17, a MINOR, and this one IS the derived floor again — the first
#: number since 2.1.0 that moved for what the distribution carries rather than for what a workflow
#: refused. The audit arc since `v2.1.2` adds public names and removes nothing: `adapter.InputTooDeep`,
#: `json_nesting_depth`, `container_depth`, `enforce_depth_bound`, `is_shipped` and `shipped`; the
#: `ROUNDTRIP_TOLERANCE`, `ROUNDTRIP_TRANSFORMS` and `roundtrip_reference()` members of `Adapter`,
#: which moved `ADAPTER_API_VERSION` 2.0.0 -> 2.1.0 on its own row; `canonical.py`;
#: `harness.select_fixtures` and `fixtures_required_message`; `SEMVER_RE` and `is_semver` below;
#: six `*_MAX_DEPTH` module constants; and a `[lint]` extra in `pyproject.toml`.
#: `gates/bump_derivation.py` derives MINOR over that arc with nothing unruled once MIGRATIONS.md's
#: eighty-three rulings in the 2.2.0 section are read, so the gate's floor and this number are one
#: number. `SCHEMA_VERSION` stays at 2.1.0: no wire field, no published schema and no golden moved.
#: Moved 2.2.0 -> 3.0.0 on 2026-09-20, a MAJOR, and this one IS the derived floor: the audit
#: remediation arc since `v2.2.0` (findings F01–F09, `docs/audit-remediation-report.md`) removes
#: `lossless.unrepresented` with no alias — the shape signal — and MIGRATIONS.md's rulings in the
#: 3.0.0 section carry the units whose MEANING moved: `version.compatible` and `parse` (F01),
#: `harness.run` and `evidence.badges` (F02), `suite.check_malformed` and
#: `check_parser_robustness` (F03), `conformance.assess_a`, `_validator` and `models.Timestamp`
#: (F04), `manifest.AdapterMetadata`, `Stanag4676Adapter` and `parse_document` (F05),
#: `harness.load_raw` (F06) and `evidence.EvidenceRecord` (F07). `gates/bump_derivation.py`
#: derives MAJOR over that arc with nothing unruled once the rulings are read, so the gate's
#: floor and this number are one number and no Version ruling is needed. `SCHEMA_VERSION` moves
#: to 3.0.0 in the same commit on ITS OWN table (above): two separately argued majors landing on
#: one number, which is the coincidence this file's docstring has always said it would be.
#: Moved 3.0.0 -> 3.0.1 on 2026-09-20, a PATCH, and this one IS the derived floor: `v3.0.0` was
#: tagged on `ca445c6` and pushed, and `Release` run 35506445471 refused it in the build job at
#: condition 4 — a second run of the suite, in an interpreter that job had first loaded with
#: `twine` and `cyclonedx-bom` — while the gate job's run of the same suite on the same commit was
#: green. The arc from `v3.0.0` moves MIGRATIONS.md (the corrective's section and the third
#: burned-tag note) and this file's readings and nothing importable, so the gate derives PATCH
#: with nothing unruled; the wire contract did not move and `SCHEMA_VERSION` stays at 3.0.0. The
#: repair is `publish.yml`'s: the tooling now lives in a venv of its own, and condition 4 names
#: the tests it fails on. Neither 2.1.0, 2.1.1 nor 3.0.0 reached the index; all three tags stay.
#: Moved 3.0.1 -> 3.1.0 on 2026-09-21, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 2.2.0 was: the adapter expansion arc since `v3.0.1` (phases 0 to 7 of
#: `docs/adapter-expansion-implementation.md`) adds five `Adapter` subclasses — `geojson`,
#: `geopackage`, `c2sim`, `aixm511` and `aixm52`, the roster fourteen -> nineteen — with their
#: codecs, three shared modules (`secure_xml`, `normative_validation`, `aixm_resolve`), five
#: fixture sets and the `validate` optional extra, and removes nothing. `gates/bump_derivation.py`
#: derives MINOR over that arc with nothing unruled once MIGRATIONS.md's nine rulings in the 3.1.0
#: section (the `lossless.py` grammar additions and `suite.check_temporal`'s declared skip) are
#: read, so the gate's floor and this number are one number and no Version ruling is needed.
#: `SCHEMA_VERSION` stays at 3.0.0: no model, enum, published schema or golden of the fourteen
#: moved, and `ADAPTER_API_VERSION`, `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay
#: where the 3.0.0 release put them.
#: Moved 3.1.0 -> 3.1.1 on 2026-09-21, a PATCH, and this one IS the derived floor: `v3.1.0` was
#: tagged on `328737d` and pushed, and `Release` run 35640088433 refused it in the build job at
#: the package test — the conformance sweep run from the installed wheel with J still in its
#: `--require`, where `geojson` and `geopackage` declare J a `no-source-time` SKIP and a required
#: SKIP exits non-zero — while the gate job's sweep on the same commit, which holds J per adapter
#: off that declaration, had read 19 of 19 CONFORMANT. The arc from `v3.1.0` moves MIGRATIONS.md
#: (the corrective's section and the fourth burned-tag note) and this file's readings and nothing
#: importable, so the gate derives PATCH with nothing unruled; the wire contract did not move and
#: `SCHEMA_VERSION` stays at 3.0.0. The repair is `publish.yml`'s: the package test requires what
#: the gate requires and holds J by the gate's own block, and `tests/test_cdm_trusted_publishing.py`
#: holds every sweep in both workflows to it. Neither 2.1.0, 2.1.1, 3.0.0 nor 3.1.0 reached the
#: index; all four tags stay.
#: Moved 3.1.1 -> 3.2.0 on 2026-10-06, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.1.0 was: the DIS 7 arc since `v3.1.1` (`docs/dis7-implementation.md`) adds the
#: `Dis7Adapter` subclass, registered as `dis7`, with its codec module, the host module
#: `dis7_host.py` and its console script `synapse-dis7`, the `dis7` fixture set,
#: `evidence.digest_bytes` and `Adapter.fixture_instance`, and removes nothing; the roster moves
#: nineteen -> twenty. `gates/bump_derivation.py` derives MINOR over that arc with nothing unruled
#: once MIGRATIONS.md's eleven rulings in the 3.2.0 section are read, so the gate's floor and this
#: number are one number and no Version ruling is needed. `SCHEMA_VERSION` stays at 3.0.0: no
#: model, enum, published schema or golden of the nineteen moved. `ADAPTER_API_VERSION` stays at
#: the 3.1.0 the arc gave it, and `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay
#: where the 3.0.0 release put them.
#: Moved 3.2.0 -> 3.3.0 on 2026-10-07, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.2.0 was: the arc since `v3.2.0` carries the dependency unit, which moves the
#: `[lint]` extra's ruff pin, and the TacticalAPI arc (`docs/tacticalapi-implementation.md`),
#: which adds the `TacticalapiAdapter` subclass, registered as `tacticalapi`, with its wire reader
#: `tacticalapi_codec` and the `tacticalapi` fixture set, and removes nothing; the roster moves
#: twenty -> twenty-one. `gates/bump_derivation.py` derives MINOR over that arc with nothing
#: unruled once MIGRATIONS.md's one ruling in the 3.3.0 section (the pin, PATCH) is read, so the
#: gate's floor and this number are one number and no Version ruling is needed. `SCHEMA_VERSION`
#: stays at 3.0.0: no model, enum, published schema or golden of the twenty moved.
#: `ADAPTER_API_VERSION` stays at 3.1.0, and `MANIFEST_SCHEMA_VERSION` and
#: `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release put them.
#: Moved 3.3.0 -> 3.4.0 on 2026-10-11, a MINOR, and this one IS the derived floor — for two
#: reasons at once: the Link 16 gateway arc since `v3.3.0` (`docs/link16-gateway-implementation.md`)
#: adds the `Link16GatewayAdapter` subclass, registered as `link16_gateway`, with its fixture set,
#: and removes nothing — the roster moves twenty-one -> twenty-two — and it moves `SCHEMA_VERSION`
#: 3.0.0 -> 3.1.0 (above), and a schema MINOR is at least a package MINOR. `gates/bump_derivation.py`
#: derives MINOR over that arc with nothing unruled once MIGRATIONS.md's rulings in the 3.4.0
#: section are read, so the gate's floor and this number are one number and no Version ruling is
#: needed. The sibling distribution `synapse-link16-bridge` under `packages/link16_bridge/` has a
#: version of its own and is outside this one. `ADAPTER_API_VERSION` stays at 3.1.0, and
#: `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release put them.
#: Moved 3.4.0 -> 3.5.0 on 2026-10-16, a MINOR, and this one IS the derived floor — for the same
#: two reasons as 3.4.0: the NYC observation arc since `v3.4.0` adds five `Adapter` subclasses,
#: registered as `readsb_trace`, `nexrad2`, `ndbc_stdmet`, `coops_csv` and `airnow_hourly`, with
#: their fixture sets, the modules `observation_contracts`, `decode_host` and `projection` and the
#: `synapse-decode` host command, and removes nothing — the roster moves twenty-two ->
#: twenty-seven — and it moves `SCHEMA_VERSION` 3.1.0 -> 3.2.0 (above), and a schema MINOR is at
#: least a package MINOR. `gates/bump_derivation.py` read the arc as MINOR with nothing unruled
#: and the next release at least 3.5.0 before this number was typed, and derives MINOR over it
#: with nothing unruled once MIGRATIONS.md's rulings in the 3.5.0 section are read, so the gate's
#: floor and this number are one number and no Version ruling is needed. The sibling distribution
#: `synapse-link16-bridge` moves 1.0.0 -> 1.1.0 on its own version and stays outside this one.
#: `ADAPTER_API_VERSION` stays at 3.1.0, and `MANIFEST_SCHEMA_VERSION` and
#: `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release put them.
#: Moved 3.5.0 -> 3.6.0 on 2026-10-18, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.3.0 was: the raster half of the NYC observation arc since `v3.5.0` adds three
#: `Adapter` subclasses, registered as `grib2`, `cog` and `iem_n0q`, with their fixture sets and
#: the shared codec module `raster_codec`, gives `synapse-decode` their rows and a GRIB2 message
#: framer, and removes nothing — the roster moves twenty-seven -> thirty.
#: `gates/bump_derivation.py` read the arc as MINOR with nothing unruled and the next release at
#: least 3.6.0 before this number was typed, and derives MINOR over it with nothing unruled once
#: MIGRATIONS.md's rulings in the 3.6.0 section are read, so the gate's floor and this number are
#: one number and no Version ruling is needed. `SCHEMA_VERSION` stays at 3.2.0: no model, enum,
#: published schema or golden of the twenty-seven moved. The sibling distribution
#: `synapse-link16-bridge` stays at 1.1.0 and outside this one. `ADAPTER_API_VERSION` stays at
#: 3.1.0, and `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0
#: release put them.
#: Moved 3.6.0 -> 3.7.0 on 2026-10-24, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.6.0 was: the HIGH NORTH landing since `v3.6.0` adds two `Adapter` subclasses,
#: registered as `barentswatch_hais` and `frost_observations`, with their fixture sets, and
#: removes nothing — the roster moves thirty -> thirty-two. `gates/bump_derivation.py` read the
#: arc as MINOR with nothing unruled and the next release at least 3.7.0 before this number was
#: typed, and derives MINOR over it with nothing unruled and no ruling to read, so the gate's
#: floor and this number are one number and no Version ruling is needed. `SCHEMA_VERSION` stays
#: at 3.2.0: no model, enum, published schema or golden of the thirty moved. The sibling
#: distribution `synapse-link16-bridge` stays at 1.1.0 and outside this one. `ADAPTER_API_VERSION`
#: stays at 3.1.0, and `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the
#: 3.0.0 release put them.
#: Moved 3.7.0 -> 3.8.0 on 2026-10-25, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.7.0 was: the arc since `v3.7.0` adds one `Adapter` subclass, registered as
#: `cesmo_internal`, with its fixture set, gives `synapse-decode` the `barentswatch_hais`,
#: `frost_observations` and `cesmo_internal` rows and the `--element-table` flag, parks
#: `residual` from the conformance suite's checks J and K, and removes nothing — the roster
#: moves thirty-two -> thirty-three. `gates/bump_derivation.py` read the arc as MINOR with
#: nothing unruled and the next release at least 3.8.0 before this number was typed, and derives
#: MINOR over it with nothing unruled once MIGRATIONS.md's rulings in the 3.8.0 section are
#: read, so the gate's floor and this number are one number and no Version ruling is needed.
#: `SCHEMA_VERSION` stays at 3.2.0: no model, enum, published CDM schema or golden of the
#: thirty-two moved. The sibling distribution `synapse-link16-bridge` stays at 1.1.0 and outside
#: this one. `ADAPTER_API_VERSION` stays at 3.1.0, and `MANIFEST_SCHEMA_VERSION` and
#: `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release put them.
#: Moved 3.8.0 -> 3.9.0 on 2026-10-25, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.8.0 was: the STANAG 4559 landing since `v3.8.0` adds three `Adapter` subclasses,
#: registered as `stanag4559_catalog`, `stanag4559_stream` and `stanag4559_workflow`, with their
#: fixture sets, the record module `isr_record` and its packaged contract
#: `registry/isr/isr-record.schema.json`, and removes nothing — the roster moves thirty-three ->
#: thirty-six. `gates/bump_derivation.py` read the arc as MINOR with nothing unruled and the next
#: release at least 3.9.0 before this number was typed, and derives MINOR over it with nothing
#: unruled once MIGRATIONS.md's ruling in the 3.9.0 section is read, so the gate's floor and this
#: number are one number and no Version ruling is needed. `SCHEMA_VERSION` stays at 3.2.0: no
#: model, enum, published CDM schema or golden of the thirty-three moved. The sibling
#: distribution `synapse-link16-bridge` stays at 1.1.0 and outside this one. `ADAPTER_API_VERSION`
#: stays at 3.1.0, and `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the
#: 3.0.0 release put them.
#: Moved 3.9.0 -> 3.9.1 on 2026-10-26, a PATCH, and this one IS the derived floor: the arc since
#: `v3.9.0` lands the sibling distribution `synapse-hla` 1.0.0 under `packages/hla/`, outside
#: this one and outside the adapter registry, and moves inside this distribution MIGRATIONS.md
#: (the 3.9.0 witness round's record, the landing paragraph and this release's section) and this
#: file's readings and nothing importable. `gates/bump_derivation.py` read the arc as PATCH with nothing unruled and the next
#: release at least 3.9.1 before this number was typed, and derives PATCH over it with nothing
#: unruled and no ruling to read, so the gate's floor and this number are one number and no
#: Version ruling is needed. `SCHEMA_VERSION` stays at 3.2.0: no model, enum, published CDM schema
#: or golden of the thirty-six moved. The sibling distributions `synapse-link16-bridge` (1.1.0)
#: and `synapse-hla` (1.0.0) stay outside this one. `ADAPTER_API_VERSION` stays at 3.1.0, and
#: `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release put them.
#: Moved 3.9.1 -> 3.10.0 on 2026-12-25, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.9.0 was: the arc since `v3.9.1` adds four `Adapter` subclasses, registered as
#: `cat010`, `cat020`, `cat019` and `iwxxm`, with their codec modules, the shared module
#: `asterix_frame`, the validator binding name `iwxxm` and four fixture sets, moves the `tak`
#: adapter to 1.1.0, whose drawings, routes and point markers are plans, and removes no exported
#: name — the roster moves thirty-six -> forty. `gates/bump_derivation.py` read the arc as MINOR,
#: the next release at least 3.10.0, with four units of the GeoPackage correction unruled, before this
#: number was typed, and derives MINOR over it with nothing unruled once MIGRATIONS.md's rulings in
#: the 3.10.0 section are read, so the gate's floor and this number are one number and no Version
#: ruling is needed. `SCHEMA_VERSION` stays at 3.2.0: no model, enum or published CDM schema moved,
#: and the goldens that did are the twelve of `tak`, in the versions they state. The sibling
#: distributions `synapse-link16-bridge` (1.1.0), `synapse-hla` (1.0.0) and `synapse-tak-bridge`
#: (0.1.0, new in this arc) stay outside this one. `ADAPTER_API_VERSION` stays at 3.1.0, and
#: `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release put them.
#: Moved 3.10.0 -> 3.11.0 on 2026-12-25, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.10.0 was: the arc since `v3.10.0` adds five `Adapter` subclasses, registered as
#: `cat063`, `cat065`, `cat001`, `cat002` and `fixm`, with their codec modules, the shared module
#: `asterix_monoradar`, the validator binding name `fixm` and five fixture sets, makes
#: `release_notes.render` count and link the known limitations and refuse a body over GitHub's
#: limit, and removes no exported name — the roster moves forty -> forty-five.
#: `gates/bump_derivation.py` read the arc as MINOR with nothing unruled and the next release at
#: least 3.11.0 before this number was typed, and derives MINOR over it with nothing unruled once
#: MIGRATIONS.md's rulings in the 3.11.0 section are read, so the gate's floor and this number are
#: one number and no Version ruling is needed. `SCHEMA_VERSION` stays at 3.2.0: no model, enum,
#: published CDM schema or golden of the forty moved. The sibling distributions
#: `synapse-link16-bridge` (1.1.0), `synapse-hla` (1.0.0), `synapse-tak-bridge` (0.1.0) and
#: `synapse-swim-bridge` (0.1.0, new in this arc) stay outside this one. `ADAPTER_API_VERSION` stays
#: at 3.1.0, and `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0
#: release put them.
#: Moved 3.11.0 -> 3.12.0 on 2026-12-25, a MINOR, and this one IS the derived floor — the ordinary
#: reason, as 3.11.0 was: the arc since `v3.11.0` adds five `Adapter` subclasses, registered as
#: `aixm45`, `adexp`, `oldi`, `aidc` and `netrid`, with the codec module `adexp_codec`, the validator
#: binding names `aixm45` and `aixm45-update` and five fixture sets, and removes no exported name —
#: the roster moves forty-five -> fifty. `gates/bump_derivation.py` read the arc as MINOR with
#: nothing unruled and the next release at least 3.12.0 before this number was typed, and derives
#: MINOR over it with nothing unruled once MIGRATIONS.md's ruling in the 3.12.0 section is read, so
#: the gate's floor and this number are one number and no Version ruling is needed. `SCHEMA_VERSION`
#: stays at 3.2.0: no model, enum, published CDM schema or golden of the forty-five moved. No sibling
#: distribution's version moved. `ADAPTER_API_VERSION` stays at 3.1.0, and `MANIFEST_SCHEMA_VERSION` and
#: `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release put them.
#: Moved 3.12.0 -> 3.13.0 on 2026-12-25, a MINOR, and this one IS the derived floor: the arc since
#: `v3.12.0` adds one `Adapter` subclass, registered as `gmdss_dsc`, with its fixture set, and removes
#: no exported name — the roster moves fifty -> fifty-one. `gates/bump_derivation.py` read the arc as
#: MINOR with nothing unruled and the next release at least 3.13.0 before this number was typed, so no
#: Version ruling is needed. `SCHEMA_VERSION` stays at 3.2.0: no model, enum, published CDM schema or
#: golden of the fifty moved. No sibling distribution's version moved. `ADAPTER_API_VERSION` stays at
#: 3.1.0, and `MANIFEST_SCHEMA_VERSION` and `EVIDENCE_SCHEMA_VERSION` stay where the 3.0.0 release
#: put them.
PACKAGE_VERSION = "3.13.0"

#: The SC-OES wire-semantic contract's version, and a THIRD axis. Carried by a producer in
#: `Event.oes.spec_version`; read by nothing in this package as a gate, because an event written
#: against a later specification version must stay transportable. NOT derived from either number
#: above, and not equal to them by anything but coincidence — see the docstring.
SC_OES_VERSION = "0.1.0"

#: The Adapter CONTRACT's version, and a FOURTH axis. Major 2 because `ARCHITECTURE.md` §1.2
#: freezes v2 as an ADDITIVE layer over v1 — `metadata`, `detect()`, `validate_source()` and
#: `capabilities()` added, `decode`/`encode` as aliases, no v1 name removed — while requiring a
#: subclass to DECLARE its metadata, a new demand on the subclass and so a major. 2.0.0 -> 2.1.0
#: on 2026-09-16: `ROUNDTRIP_TOLERANCE`, `ROUNDTRIP_TRANSFORMS` and `roundtrip_reference()`
#: added to the base class so the harness can compare egress octets under a declared tolerance;
#: every default is the old behaviour, so a MINOR by VERSIONING.md §3's own row. NOT derived from
#: PACKAGE_VERSION: `pip install synapse-cdm==2.0.0` resolves a distribution whose Adapter API is
#: v1, because this constant did not exist at that tag, and 2.1.x ships this 2.1.0 contract.
#: 2.1.0 -> 3.0.0 on 2026-09-20, the audit remediation's S10 ruling: `AdapterMetadata.binding`
#: (F05) is REQUIRED and has no default — a default would be the framework making a wire-level
#: claim the author did not, which is the reason F05 refused one — so every subclass written
#: against 2.1.0 fails to construct its metadata until it declares one of the three
#: `manifest.WireBinding` values. A new demand on the subclass is what made v2 a major and it is
#: what makes this one; `Adapter.MAPPINGS` (F02) is additive beside it and would have been a
#: MINOR on its own. The migration is one line per adapter class — `binding="standard-encoding"`
#: where the wire form is the cited document's own encoding, or
#: `binding="provisional-internal-profile"` with a limitation that contains the word
#: "provisional" — and MIGRATIONS.md's S10 record under Unreleased carries the full note.
#: 3.0.0 -> 3.1.0 on 2026-10-04: `Adapter.fixture_instance(clock=None, *, synthetic=True)` added to
#: the base class, the one place the harness, the conformance suite and the evidence generator
#: build the instance that replays an adapter's packaged fixtures. Its default returns
#: `cls(clock=clock, synthetic=synthetic)`, which is the old behaviour, and no existing member
#: moved, so a MINOR by VERSIONING.md §3's own row ("An ADDITION is a MINOR"), as 2.0.0 -> 2.1.0
#: was.
ADAPTER_API_VERSION = "3.1.0"

#: The published manifest's shape, and a FIFTH axis. It moves when the MANIFEST's shape moves — a
#: required field added, a field's meaning changed — and not when an adapter's metadata VALUES
#: move, which is the distinction that keeps a consumer's schema check from failing on somebody
#: else's maturity. `schemas/manifests/adapter-manifest.schema.json` is generated from
#: `manifest.AdapterManifest` and every file under `manifests/` declares this number in its own
#: `manifest_schema_version`.
#:
#: `1.0.0` was the first manifest schema there had ever been. **`1.1.0` on 2026-09-08, round P4,
#: on M's ruling of that date**: `AdapterMetadata.limitations` widened from `list[str]` to
#: `list[str | Limitation]` so that §34's "explicit documented exception" can carry
#: MACHINE-READABLE `unsupported_paths` instead of prose a loss classifier would have to guess at.
#: A new optional shape a field ACCEPTS is additive — `VERSIONING.md`'s own row says "A new
#: optional field is a MINOR; a newly required field is a MAJOR, because every existing manifest
#: becomes invalid" — and no existing manifest becomes invalid: every one of the fourteen keeps
#: plain sentences and `manifest.py`'s validators read either form.
#:
#: THE FOURTEEN FILES UNDER `manifests/` MOVE BY EXACTLY ONE LINE EACH, and that is arithmetic
#: rather than a decision: `manifests.py:50` writes this constant into every manifest's envelope
#: as `manifest_schema_version`, so bumping it here makes all fourteen stale by
#: `python -m synapse_cdm.manifests --check`. Their `adapter` blocks — the declarations
#: themselves — are byte-identical, which is what M's ruling means by not regenerating them to
#: convert strings into objects. MIGRATIONS.md's P2 note that this constant "does NOT move:
#: `1.0.0` has never been published" is what made 1.0.0 free to be the first published number
#: rather than a deprecated one; it is still unpublished at 1.1.0, and this round's record says so.
#:
#: **1.1.0 -> 1.2.0, round P5, 2026-09-08.** `Limits` gains `declared_because` — the mirror of
#: `absent_because` — because M's F5.4 ruling requires a bound that IS declared to record where
#: its number came from, whether it is the format's normative maximum or an implementation cap,
#: where it is enforced and which test proves the refusal. MINOR on `VERSIONING.md`'s own row: the
#: field carries a default of `{}`, so a manifest written against 1.1.0 still validates, and no
#: existing field changed shape or meaning. All fourteen manifests move, and this time they move
#: in their `adapter` block as well as their envelope: every one of the fourteen now declares
#: `max_input_bytes`, so every one loses an `absent_because` entry and gains a basis.
#:
#: **1.2.0 -> 2.0.0, audit remediation S10, 2026-09-20.** `AdapterMetadata.binding` (F05) is a
#: newly REQUIRED field with no default, and `VERSIONING.md`'s row is the whole ruling: "a newly
#: required field is a MAJOR, because every existing manifest becomes invalid". Both directions
#: refuse: a 1.2.0 manifest lacks `binding` under the 2.0.0 schema, and a 2.0.0 manifest carries
#: a key the 1.2.0 schema's `additionalProperties: false` does not know. No default was ruled —
#: F05's reason stands, a default is a wire-level claim the author did not make. All fourteen
#: manifests move in their envelope (this constant) and moved already in their `adapter` block
#: (the declaration each adapter now carries).
#:
#: **2.0.0 -> 2.1.0, the 3.0.0 release commit, 2026-09-20.** `ClaimStatus` gained a seventh
#: member, `PROVISIONAL` — the mapping passes this repository's public gates against a
#: provisional internal profile (`binding: provisional-internal-profile`), which is not what
#: `VERIFIED` asserts about an adapter bound to the standard's own encoding. An enum member
#: added is MIGRATIONS.md's MINOR row and `VERSIONING.md` §3's "new optional" case: a manifest
#: written against 2.0.0 still validates, and only `manifests/stanag4676.json` moves its value.
#: The maintainer's ruling (B) of 2026-09-20 in `docs/audit-remediation-report.md` §4 is the
#: reason, and `manifest.AdapterMetadata` holds the two fields to each other in both directions.
MANIFEST_SCHEMA_VERSION = "2.1.0"

#: The generated EVIDENCE RECORD's shape, and a SIXTH axis — the last one `VERSIONING.md` carried
#: as owed. `1.0.0` because `schemas/evidence/evidence.schema.json` is the first evidence schema
#: there has ever been and no release has carried one.
#:
#: NOT DERIVED FROM `SCHEMA_VERSION`, AND THE INDEPENDENCE IS THE POINT. An evidence record is a
#: measurement OF a tree: it carries `cdm_version`, `package_version`, `adapter_api_version`,
#: `manifest_version` and `sc_oes_version` as DATA, because the whole value of the record is that
#: a third party can read which versions were in force when the run happened. If the record's own
#: shape were pinned to `SCHEMA_VERSION`, then every CDM minor would move the evidence schema
#: without one field of the record changing, and a consumer's schema check would break on a
#: number that describes somebody else's contract. It moves when the RECORD's fields move, on
#: `VERSIONING.md`'s "Same rule as the manifest".
#:
#: **1.0.0 -> 2.0.0, audit remediation S10, 2026-09-20.** The record gained three REQUIRED fields
#: under F07 — `snapshot`, `evidence_categories`, `maturity_support` — and a second schema file,
#: `schemas/evidence/exercise.schema.json`, joined the axis. A 1.0.0 record no longer validates
#: against the regenerated schema and a 2.0.0 record carries keys a 1.0.0 validator refuses, so
#: the manifest's own rule applies unchanged: a newly required field is a MAJOR. Records are
#: regenerated, never migrated by hand: `python -m synapse_cdm.evidence generate --all --out
#: evidence` writes every one under this number.
EVIDENCE_SCHEMA_VERSION = "2.0.0"


def parse(version: str) -> tuple[int, int, int]:
    """`MAJOR.MINOR.PATCH` as three integers, or `ValueError`.

    Held to `SEMVER_RE` under `fullmatch` BEFORE the split, since 2026-09-19 (audit F01). The
    split-and-`int()` this replaced took "2.1.0\n", " 2.1.0", "01.0.0" and "-1.0.0" as versions
    — `int()` strips whitespace, tolerates a leading zero and reads a sign — so a string the
    wire field refuses was a version the compatibility question answered.
    """
    if not isinstance(version, str) or SEMVER_RE.fullmatch(version) is None:
        raise ValueError(f"not a CDM version: {version!r} is not MAJOR.MINOR.PATCH with no "
                         f"prefix, suffix, sign, leading zero, whitespace or trailing newline")
    major, minor, patch = (int(part) for part in version.split("."))
    return major, minor, patch


class Verdict(enum.Enum):
    """What the evidence says about one writer-by-reader relationship."""
    SUPPORTED = "SUPPORTED"   #: documents of the writer's shape were accepted by the reader's contract
    REFUSED = "REFUSED"       #: the reader's contract rejects documents of the writer's shape
    UNKNOWN = "UNKNOWN"       #: no frozen contract on one side — nothing has been demonstrated


class Direction(enum.Enum):
    """Which side is older. The question is asymmetric and the answer has to say which way."""
    SAME = "SAME"                    #: same MAJOR.MINOR; a PATCH moves descriptions only
    READER_NEWER = "READER_NEWER"    #: new reader, old writer — the additive direction
    WRITER_NEWER = "WRITER_NEWER"    #: old reader, new writer — where strict readers refuse


class Compatibility(NamedTuple):
    """The answer `assess()` gives, with the direction and the evidence it rests on."""
    written_with: str
    read_by: str
    verdict: Verdict
    direction: Direction
    basis: str    #: where the evidence for this verdict lives, or why there is none
    reason: str   #: one sentence for a CLI or a conformance finding

    def __bool__(self) -> bool:
        return self.verdict is Verdict.SUPPORTED

    def __str__(self) -> str:
        return (f"{self.verdict.value}: written with {self.written_with}, read by "
                f"{self.read_by} ({self.direction.value}) — {self.reason}")


#: The CDM contracts that have been PUBLISHED and FROZEN — every minor of every major a reader
#: can hold evidence about. `tests/frozen/cdm/MANIFEST.json` carries each one's schemas as the
#: release tag shipped them (tag, commit, sha256), and `tests/test_cdm_version_matrix.py` holds
#: this tuple equal to that manifest's keys: a contract may not be claimed here before it is
#: frozen there, and a frozen one may not be forgotten here. A minor of the reader's major that
#: is not in this tuple is UNKNOWN to `assess()` — never presumed safe by arithmetic. Contracts
#: of DIFFERENT majors are listed side by side and are still REFUSED for each other: the tuple
#: is evidence within a major, and the major rule is decided before it is consulted. 3.0.0 joined
#: on 2026-09-20, frozen in the release commit `v3.0.0` names (the manifest's `SELF` provenance).
#: 3.1.0 joined on 2026-10-11, frozen in the release commit `v3.4.0` names (the manifest's `SELF`
#: provenance), and is the first minor of major 3: the 3.0.0/3.1.0 pair is the first within-major
#: pair of this major the matrix holds evidence for.
#: 3.2.0 joined on 2026-10-16, frozen in the release commit `v3.5.0` names (the manifest's `SELF`
#: provenance): the matrix holds evidence for 3.0.0/3.2.0 and 3.1.0/3.2.0 as well, every
#: within-major pair `assess()` answers.
KNOWN_CONTRACTS: tuple[str, ...] = ("2.0.0", "2.1.0", "3.0.0", "3.1.0", "3.2.0")

_MATRIX = "tests/test_cdm_version_matrix.py"
_FROZEN = "tests/frozen/cdm/MANIFEST.json"


def assess(written_with: str, read_by: str = SCHEMA_VERSION) -> Compatibility:
    """May a reader at `read_by` accept an object written at `written_with`? Answered by
    direction and by evidence, never by major-number arithmetic alone.

    The rules, in the order they apply:

    * either string outside `SEMVER_RE` under `fullmatch` — `ValueError`, from `parse()`;
    * different MAJOR — REFUSED both ways. MIGRATIONS.md's table: a MAJOR removes, renames or
      narrows, and no reader of one major has been shown to accept the other;
    * same MAJOR.MINOR — SUPPORTED, in either direction. A PATCH moves descriptions and error
      wording only, so the two contracts have one shape;
    * READER_NEWER, both contracts in `KNOWN_CONTRACTS` — SUPPORTED. The frozen older
      documents validate under the newer models and schema; the matrix test is the evidence,
      re-run on every suite;
    * WRITER_NEWER, both contracts known — REFUSED. Every published CDM schema carries
      `additionalProperties: false`, so a document carrying a property the older contract does
      not know — populated OR explicitly null — is rejected by it, and every enum it publishes is
      closed, so a document carrying an enum value the older contract does not list is rejected
      too (the second ground since 3.1.0, 2026-10-11, whose `PositionSource` gained two members
      and no property). The old helper promised the opposite ("a 1.0.0 reader accepts a 1.2.0
      object") and the frozen 2.0.0 schemas refute it;
    * a MINOR of this major that is not in `KNOWN_CONTRACTS`, on either side — UNKNOWN. Nothing
      has been frozen, nothing has been demonstrated, and `compatible()` reads it as False.

    A SUPPORTED verdict is version ELIGIBILITY: documents of that contract's shape have been
    shown to pass. It says nothing about the document in hand, which is validated on its own —
    `conformance.py` does both and reports both. No verdict rewrites `schema_version`, discards
    a field or invents a downgrade; a REFUSED document stays exactly what it is.

    This is about SCHEMA_VERSION only. Asking it about PACKAGE_VERSION is a category error:
    two distributions are not "compatible", one of them is installed.
    """
    w_major, w_minor, _ = parse(written_with)
    r_major, r_minor, _ = parse(read_by)

    if w_major != r_major:
        return Compatibility(
            written_with, read_by, Verdict.REFUSED,
            Direction.WRITER_NEWER if (w_major, w_minor) > (r_major, r_minor)
            else Direction.READER_NEWER,
            basis="different major: MIGRATIONS.md's table makes a MAJOR a removal, rename or "
                  "narrowing, and no reader has been shown to accept the other major",
            reason=f"{written_with} and {read_by} are a major apart; MIGRATIONS.md states what "
                   f"a reader must do about it")
    if w_minor == r_minor:
        return Compatibility(
            written_with, read_by, Verdict.SUPPORTED, Direction.SAME,
            basis="same MAJOR.MINOR: a PATCH moves descriptions and error wording only "
                  "(MIGRATIONS.md, 'What each bump means')",
            reason=f"{written_with} and {read_by} share one contract shape")

    direction = Direction.WRITER_NEWER if w_minor > r_minor else Direction.READER_NEWER
    w_contract, r_contract = f"{w_major}.{w_minor}.0", f"{r_major}.{r_minor}.0"
    unknown = [c for c in (w_contract, r_contract) if c not in KNOWN_CONTRACTS]
    if unknown:
        return Compatibility(
            written_with, read_by, Verdict.UNKNOWN, direction,
            basis=f"no frozen contract for {', '.join(unknown)} in {_FROZEN}; nothing has "
                  f"been demonstrated for this relationship",
            reason=f"{written_with} read by {read_by} is an unpublished minor of this major: "
                   f"not presumed safe")
    if direction is Direction.READER_NEWER:
        return Compatibility(
            written_with, read_by, Verdict.SUPPORTED, direction,
            basis=f"{_MATRIX}: frozen {w_contract} documents of every kind validate under the "
                  f"{r_contract} models and schema",
            reason=f"a {read_by} reader accepts {written_with} documents: what was added since "
                   f"{w_contract} is optional properties or new enum values, which an older "
                   f"document does not carry, and the frozen matrix shows it")
    return Compatibility(
        written_with, read_by, Verdict.REFUSED, direction,
        basis=f"{_MATRIX}: the frozen {r_contract} schemas carry additionalProperties: false "
              f"and closed enums, and reject what {w_contract} introduced — a property, "
              f"populated or null, or an enum value",
        reason=f"a {read_by} reader refuses {written_with} documents that carry any property "
               f"or enum value introduced since {r_contract}; the document is not rewritten or "
               f"downgraded")


def compatible(written_with: str, read_by: str = SCHEMA_VERSION) -> bool:
    """`assess(written_with, read_by).verdict is Verdict.SUPPORTED`, as a plain bool.

    The name and signature are the ones every caller and document has used since 1.0.0; what
    changed on 2026-09-19 (audit F01) is the answer. It was `major == major`, which said True
    for a 2.0.0 reader handed a 2.1.0 object (the frozen 2.0.0 schema refuses it), for a minor
    nobody has published, and for "2.1.0\n". It is now False for all three: an UNKNOWN verdict
    is not a safe one, and a malformed string is a `ValueError` rather than an answer. A caller
    that needs the direction or the evidence reads `assess()`; this is the yes/no view of it.
    """
    return assess(written_with, read_by).verdict is Verdict.SUPPORTED


#: Semver as it is spelled on the wire — `MAJOR.MINOR.PATCH`, no leading zeroes, no prefix, no
#: suffix — applied with `re.fullmatch` and never `$`, which admits a trailing newline. One
#: pattern since 2026-09-16, where there were three: `manifest.py` had `^\d+\.\d+\.\d+$` under
#: `.match` and `models.CDMBase._semver` split on dots and called `int()`, so "01.0.0" and
#: "1.0.0\n" were a version to an adapter manifest and to `schema_version` while `spec_version`
#: refused them, and `SourceRef.adapter_version` had no shape check at all. This file is the
#: home because it is the leaf of the package's import graph: every module that validates a
#: version already imports it, and it imports nothing of theirs. `oes.py`, which had this
#: pattern, re-exports it under the same name for `oes_registry`.
SEMVER_RE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")

#: The same grammar as a JSON Schema `pattern`, since 2026-09-19 (audit F04). One string feeds
#: both sides of the contract: `models.py` passes it to `Field(pattern=...)` on
#: `SourceRef.adapter_version` and `CDMBase.schema_version`, so the published schema carries it,
#: and pydantic holds the same fields to it before the `_semver` validators run. Anchored with
#: `^`/`$` here and matched with `fullmatch` above, because `$` means different things in
#: different engines: ECMA-262 (what JSON Schema specifies) and pydantic-core's Rust engine end
#: the input there; Python's `re` also matches before a trailing newline, and the Python
#: `jsonschema` package uses `re.search` — so `"1.2.3\n"` is a version to a vanilla Python
#: schema validator and to nothing else. `schemas.validator_for()` is this package's answer
#: (it reads `$` as ECMA does), and `tests/test_cdm_schema_alignment.py` runs every engine on
#: the same bytes.
SEMVER_PATTERN = f"^{SEMVER_RE.pattern}$"


def is_semver(value: str) -> bool:
    """Does `value` spell a version the way every version field of this package requires?"""
    return SEMVER_RE.fullmatch(value) is not None
