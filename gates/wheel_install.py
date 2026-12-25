"""The installed package is the tested package.

WHY THIS GATE EXISTS
--------------------
`pytest.ini` puts `packages/cdm` on `sys.path`, deliberately: the suite's job is to judge the
code in this working tree, and a stale wheel silently passing for it is a green run that means
nothing. The cost of that choice is that **nothing in the suite ever exercises the artefact a
partner receives.** Everything it proves, it proves about a source tree with the repository
around it.

That gap is not theoretical. It hid three defects at once, and each of them was invisible from
inside a checkout:

* the built wheel was missing **72 of 692 files** — every raw ASTERIX data block for CAT048 and
  CAT034 — because `package-data` enumerated file extensions and two adapters had shipped since
  the list was last extended. The harness ran green against that wheel: the `.parsed.json` twins
  were present, so it was judging two adapters against half their evidence;
* the wheel carried `License-Expression: Apache-2.0` and **not one byte of licence text**, NOTICE
  included — and NOTICE is the file Apache-2.0 section 4(d) makes a condition of redistribution;
* `python -m synapse_cdm.harness` **could not be run at all** by anyone who had installed the
  package. `--fixtures` was required, and every document in the repository filled it in with
  `packages/cdm/synapse_cdm/fixtures/<name>` — a path that exists in a clone and nowhere else.
  `synapse_cdm/README.md` printed it one line below `pip install synapse_cdm`.

WHAT IT DOES
------------
Builds the distribution with `python -m build`, installs the WHEEL into a venv that has no part
of this repository on its path, and then runs everything from a working directory outside the
repository. Every check below is a property of the installed artefact:

    closure    every test module is decided: it judges the package, or it judges the repository
    manifest   the wheel's file set equals what git tracks under the package, both directions
    licences   LICENSE and NOTICE are in .dist-info/licenses/, byte-identical to the originals,
               and NOTICE states the EPL-2.0 derivation of the tacticalapi field table
    metadata   importlib.metadata reports the distribution and PACKAGE_VERSION
    import     synapse_cdm imports, from site-packages and not from the tree
    resources  every shipped adapter's fixtures resolve through importlib.resources
    schemas    the published schemas can be regenerated and re-checked from anywhere
    harness    every adapter the tree registers replays green with no --fixtures argument
               at all — the roster derived, never a count typed here
    scripts    the cdm-harness, cdm-schemas, cdm-conformance, synapse, synapse-dis7 and
               synapse-decode entry points work, the last two read as bytes
    prose      no shipped file hands the reader a repo-relative path
    slice      the package-only half of the suite passes against the INSTALLED package

Run it:

    python gates/wheel_install.py                      # the gate
    python gates/wheel_install.py --mutation-check     # and the proof that it can fail

THE MUTATION, WHICH IS NOT OPTIONAL
-----------------------------------
A gate nobody has seen fail is a gate nobody has seen. `--mutation-check` rebuilds the
distribution with `[tool.setuptools.package-data]` emptied — a wheel with the code and none of
the fixtures, which is precisely the defect above in its worst form — installs it, and requires
this gate to REFUSE it. If the mutated wheel passes, the gate is decoration and the run exits
non-zero saying so.

It needs a network for `pip` and it is therefore a protocol act rather than a suite member, the
same standing as the pin sweep. The half of it that IS decidable offline lives in
`tests/test_cdm_packaging.py` and runs on every `pytest`. Since 2026-09-16 `ci.yml`'s `wheel` job
runs the whole gate, with `--mutation-check`, on every push and pull request as well — it is still
not a `pytest` member, and the rosters below are still compared offline by
`tests/test_cdm_gate_rosters.py`, but a red here no longer waits for a dispatch or a tag.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import venv
import zipfile

REPO = pathlib.Path(__file__).resolve().parents[1]
DIST_SRC = REPO / "packages" / "cdm"

#: The suite modules that judge the PACKAGE rather than the repository around it. These run
#: TWICE — once against the source tree under `pytest`, once here against site-packages.
#:
#: The boundary is the point. A module that reaches for the repository root, for `/schemas`, for
#: `docs/` or for git history is asserting something about a CHECKOUT; running it against an
#: install would either fail for the wrong reason or quietly assert nothing. Those are named in
#: `REPO_BOUND_TESTS` with the same weight, because the two lists are checked for closure against
#: the directory below: a new test module belongs to one of them by a decision, not by whichever
#: list somebody remembered.
#:
#: `test_cdm_gmtif_adapter.py` earns its place here by a repair. It anchored its schemas directory
#: on the PACKAGE — `site-packages/../../schemas` once installed — and against the built wheel all
#: 32 of its fixtures failed with "unknown object_kind", a wall of failures whose cause was a
#: directory that was not there. Every other adapter module anchors on its own `__file__`; that
#: one now does too, and the harness refuses an empty `--schemas` directory outright.
PACKAGE_ONLY_TESTS = (
    "test_cdm_adapter_contract.py", "test_cdm_adsb_adapter.py", "test_cdm_ais_adapter.py",
    "test_cdm_asterix_cat010_adapter.py",
    "test_cdm_asterix_cat021_adapter.py", "test_cdm_asterix_cat023_adapter.py",
    "test_cdm_asterix_cat034_adapter.py", "test_cdm_asterix_cat048_adapter.py",
    "test_cdm_asterix_cat062_adapter.py", "test_cdm_gmtif_adapter.py", "test_cdm_gmtif_codec.py",
    "test_cdm_harness.py", "test_cdm_legion_adapter.py", "test_cdm_list_adapters.py",
    "test_cdm_lossless.py", "test_cdm_models.py", "test_cdm_preservation.py",
    # Audit remediation F05: the binding modes, the hardened parser and the local-resource hook
    # run against the package alone — the hook's directory is a tmp_path the test builds.
    "test_cdm_stanag4676_binding.py",
    # Adapter expansion phase 1 (2026-09-20): the shared XML guard and the offline normative
    # validator judge the package alone — the validator's resources are a tmp_path the test
    # builds, or the external directory `tests/normative_support.py` skips BLOCKED without —
    # and the GeoJSON adapter reads its fixtures, spec record and goldens through the package.
    "test_cdm_secure_xml.py", "test_cdm_normative_validation.py", "test_cdm_geojson_adapter.py",
    # Adapter expansion phase 2 (2026-09-20): the GeoPackage adapter reads its fixtures, twins,
    # spec record, independent readings and goldens through the package; its in-test packages
    # are built in memory.
    "test_cdm_geopackage_adapter.py",
    # Adapter expansion phase 3 (2026-09-21): the C2SIM adapter reads its fixtures, twins,
    # counterexamples, spec record and goldens through the package; the normative half skips
    # BLOCKED without the external resource.
    "test_cdm_c2sim_adapter.py",
    # Adapter expansion phase 4 (2026-09-21): the AIXM 5.1.1 adapter and its shared codec read
    # their fixtures, twins, cases, counterexamples, the Donlon extract, spec record and goldens
    # through the package; the normative half skips BLOCKED without the external resource.
    "test_cdm_aixm511_adapter.py", "test_cdm_aixm_codec.py",
    # Adapter expansion phase 5 (2026-09-21): the Digital NOTAM binding and the temporality
    # resolver read the `aixm511/dnotam/` fixtures, twins, cases, counterexamples, generator and
    # goldens through the package; the normative half skips BLOCKED without the external resource.
    "test_cdm_aixm511_dnotam.py", "test_cdm_aixm_resolve.py",
    # Adapter expansion phase 6 (2026-09-21): the AIXM 5.2 adapter reads its fixtures, twins,
    # cases, counterexamples, generator, pin and goldens through the package; the normative half
    # (both closures) skips BLOCKED without the external resource.
    "test_cdm_aixm52_adapter.py",
    # `test_cdm_oes.py` is package-only, and the classification is the same one
    # `test_cdm_models.py` earns: every path it touches is an importable name under
    # `synapse_cdm`, it reads no file at all, and the SC-OES block it exercises ships in the
    # wheel exactly as the four canonical objects do. The normative documents it cites are cited
    # in prose, not opened — a test that opened `spec/sc-oes/` would belong in the other list.
    "test_cdm_oes.py",
    "test_cdm_pntmap_adapter.py",
    # `test_cdm_input_bounds.py` and `test_cdm_no_network.py` are package-only, and both earn it
    # the same way `test_cdm_adapter_contract.py` does: everything they touch is an importable
    # name under `synapse_cdm` plus the fixtures that ship beside it. `test_cdm_input_bounds.py`
    # reads `capabilities.limits` off the installed classes and feeds each one octet more than it
    # declares; `test_cdm_no_network.py` walks the INSTALLED package's own `.py` files through
    # `synapse_cdm.__file__` and then runs the conformance sweep with `socket.socket` removed.
    # Against a wheel both check the artefacts a consumer actually got, which is where the §41
    # claim and the §40 bounds are worth checking at all.
    "test_cdm_input_bounds.py",
    "test_cdm_no_network.py",
    # `test_cdm_parser_safety.py` is package-only for the same reason and one more: its subject is
    # the RUNTIME's expat build, which it reads through `pyexpat.version_info`. That reading is
    # about the interpreter an installed distribution is running on, so it is more meaningful
    # against the wheel than against the tree, not less.
    "test_cdm_parser_safety.py",
    # `test_cdm_parser_isolation.py` (audit remediation F03) is package-only on the same reading:
    # its subject is `suite.ParserWorker` and the H/N checks, its adapters are the module-level
    # doubles in `tests/synthetic_parsers.py` (a helper, not a test module — the spawned worker
    # imports it by name), and its fixtures are written under `tmp_path`.
    "test_cdm_parser_isolation.py",
    # `test_cdm_fixture_instance.py` is package-only on the same reading: its subject is the
    # `Adapter.fixture_instance` hook and its callers (the harness, the conformance suite with its
    # spawned worker, the evidence generator and their command lines), its adapters are the
    # module-level doubles in `tests/fixture_instance_double.py` (a helper, not a test module),
    # and its fixtures are written under `tmp_path`.
    "test_cdm_fixture_instance.py",
    # `test_cdm_registry.py` is package-only, and the boundary is the same one `test_cdm_oes.py`
    # is on the other side of nothing: both registries it reads — `registry/sc_oes/*.json` — ship
    # in the wheel and are reached through `importlib.resources.files("synapse_cdm")`, so against
    # an installed distribution this module checks the artefacts a consumer actually got. The
    # Turtle authority those terms are GENERATED from is at the repository root and does not
    # ship, which is why the drift half of the same subject is `test_cdm_ontology.py` in the
    # other list.
    "test_cdm_registry.py",
    # `test_cdm_profile_registry.py` is package-only for the same reason one artefact over: the
    # profile registry it reads is `registry/sc_oes/profiles.json`, which ships and is reached
    # through `importlib.resources.files("synapse_cdm")`, so against an installed distribution
    # this module checks the profile metadata a consumer actually got — which is where §15's
    # "no repository checkout, no network, no remote profile service" is really tested. The
    # seven normative profile DOCUMENTS are at the repository root and do not ship, so the
    # document-against-registry half is `test_cdm_profiles.py` in the other list.
    "test_cdm_profile_registry.py",
    # `test_cdm_conformance.py` is package-only on `test_cdm_registry.py`'s reading exactly: the
    # conformance tool reads both packaged registries and generates the schemas from the models,
    # so against an installed distribution this module assesses objects with the artefacts a
    # consumer actually got — which is the only place §125's "no repository checkout" is really
    # tested. Every object it judges is built in the test; the only files it opens are ones it
    # writes into `tmp_path` itself. Its repository-bound half is
    # `test_cdm_conformance_spec.py`, which reads the normative documents under `spec/sc-oes/`,
    # and those do not ship.
    "test_cdm_conformance.py",
    "test_cdm_schemas.py", "test_cdm_stanag4586_adapter.py", "test_cdm_stanag4609_adapter.py",
    "test_cdm_stanag4676_adapter.py",
    "test_cdm_tak_adapter.py",
    # `test_cdm_klv_framing.py` is package-only although it reads three prose documents and a pin
    # record, and the reason is worth a line because the obvious reading sends it the other way.
    # Every path it touches —
    # `FORMAT_COVERAGE.md`, `MIGRATIONS.md`, `fixtures/klv/README.md`, `klv_pin.json`,
    # `adapters/klv_codec.py` and `fixtures/klv/{framing,spec}/` — is INSIDE the package and ships
    # in the wheel, and all six are anchored on `synapse_cdm.__file__`. It reaches for the
    # repository root nowhere. `test_cdm_format_coverage.py` sits in the other list because it
    # compares that document against the repository's fixture tree; this one compares a ruling
    # against the artefacts the ruling produced, and those travel together.
    "test_cdm_klv_framing.py",
    # `test_cdm_imapb_codec.py` is package-only on the same reading, and the reading is
    # cleaner here than for the framing module: every path it touches is
    # `adapters/imapb_codec.py` and `fixtures/klv/imapb/`, both inside the package and both
    # anchored on `synapse_cdm.__file__`. It reads no prose document and no pin record — its
    # authorities are two PDFs it never opens, transcribed into the test as literals — so it
    # is a real check against an installed wheel rather than one that would skip there.
    "test_cdm_imapb_codec.py",
    # `test_cdm_pin_header.py` is package-only for the same reason and a narrower one: the only
    # artefact it reads is `fixtures/klv/spec/klv_pin.json`, which ships in the wheel, and it
    # counts pin NODES rather than files on disk — so it is a real check against an installed
    # distribution, where none of the fifteen PDFs it counts is present.
    "test_cdm_pin_header.py",
    # `test_cdm_vmti_codec.py` is package-only on `test_cdm_imapb_codec.py`'s reading exactly: the
    # only paths it touches are `adapters/klv_vmti_codec.py` and the module's own source text,
    # both inside the package and both reached through `synapse_cdm.adapters`. Its authority is a
    # PDF it never opens — MISB ST 0903.4, transcribed into the codec as literals and re-derived
    # from the document's own printed examples on every run — so it is a real check against an
    # installed wheel rather than one that would skip there.
    "test_cdm_vmti_codec.py",
    # `test_cdm_mismms.py` is package-only on the same reading, with one difference worth naming:
    # it reads FIXTURE BYTES as well as module source — `fixtures/klv/*.klv` and
    # `fixtures/klv/golden/*.cdm.json`, both of which ship in the wheel — and it resolves them off
    # `klv_mismms.__file__` rather than off the repository root, so the paths are the installed
    # ones wherever the package sits. The PDF whose tables it re-derives, ST 0902.8, is never
    # opened: the transcription is literals in `klv_mismms.ROWS` and the document's own footer
    # figures are the constants it checks them against.
    "test_cdm_mismms.py",
    # `test_cdm_dis7_schema.py` is package-only: the vendored DIS 7 contract it pins and validates
    # — `fixtures/dis7/vectors/`, `fixtures/dis7/contract/` and `fixtures/dis7/spec/dis7_pin.json`
    # — ships in the wheel and is reached through `synapse_cdm.__file__`. The one repository file
    # it reads, the published `schemas/entity.schema.json`, is anchored on the test module's own
    # `__file__`, the way `test_cdm_gmtif_adapter.py` anchors its schemas directory. Since
    # 2026-10-10 (the Link 16 gateway arc) it reads a second one, the frozen CDM 3.0.0 entity
    # schema `tests/frozen/cdm/3.0.0/entity.schema.json`, for the entity-schema pin, anchored the
    # same way.
    "test_cdm_dis7_schema.py",
    # `test_cdm_dis7_codec.py` reads the error model only, and, through the package, the
    # vendored contract file (`fixtures/dis7/contract/acceptance-cases.json`).
    "test_cdm_dis7_codec.py",
    # `test_cdm_dis7_time_identity.py` needs only the installed package and the three packaged
    # vectors it reads through `tests/dis7_support.py`.
    "test_cdm_dis7_time_identity.py",
    # `test_cdm_dis7_geodesy.py` needs only the installed package and the three packaged vectors
    # it reads through `tests/dis7_support.py`.
    "test_cdm_dis7_geodesy.py",
    # `test_cdm_dis7_replay.py` reads the packaged vectors through the package and spawns only
    # `sys.executable`.
    "test_cdm_dis7_replay.py",
    # `test_cdm_dis7_adapter.py` reads the vendored vectors through the package.
    "test_cdm_dis7_adapter.py",
    # `test_cdm_dis7_cli.py` is package-only: it runs `python -m synapse_cdm.dis7_host` with the
    # interpreter under test, reads the packaged vectors through `synapse_cdm.__file__` and
    # writes only under `tmp_path`, so against a wheel it exercises the command a consumer got.
    "test_cdm_dis7_cli.py",
    # `test_cdm_link16_gateway_adapter.py` is package-only (2026-10-10, the Link 16 gateway arc):
    # it reads the adapter, its packaged fixtures under `fixtures/link16_gateway/` and the schemas
    # `synapse_cdm.schemas.generate()` returns in memory, all through `synapse_cdm.__file__`.
    "test_cdm_link16_gateway_adapter.py",
    # `test_cdm_link16_gateway_identity.py` is package-only (2026-10-10): the adapter and its
    # packaged fixtures are all it reads.
    "test_cdm_link16_gateway_identity.py",
    # `test_cdm_decode_host.py` is package-only (2026-10-15, the observation arc's shared layer):
    # it runs `python -m synapse_cdm.decode_host` with the interpreter under test, reads the DIS 7
    # vectors through `synapse_cdm.__file__` and writes only under `tmp_path`, so against a wheel
    # it exercises the host command a consumer got.
    "test_cdm_decode_host.py",
    # `test_cdm_readsb_trace_adapter.py` is package-only (2026-10-15, the NYC observations arc): it
    # reads the adapter, its packaged fixtures under `fixtures/readsb_trace/` and the `adsb`
    # fixtures it compares identities with, and runs the packaged builder's `--check`, all through
    # `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_readsb_trace_adapter.py",
    # `test_cdm_nexrad2_adapter.py` is package-only (2026-10-15, the NYC observations arc): it
    # reads the adapter, its packaged fixtures, twins and goldens under `fixtures/nexrad2/`, loads
    # the packaged builder in memory to build refused volumes and runs its `--check`, all through
    # `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_nexrad2_adapter.py",
    # The three station-text adapters' modules are package-only (2026-10-15, the NYC observations
    # arc): each reads its adapter, its packaged fixtures, twins and goldens under
    # `fixtures/ndbc_stdmet/`, `fixtures/coops_csv/` or `fixtures/airnow_hourly/` and runs the
    # packaged builder's `--check`, all through `synapse_cdm.__file__`, writing only under
    # `tmp_path`.
    "test_cdm_ndbc_stdmet_adapter.py",
    "test_cdm_coops_csv_adapter.py",
    "test_cdm_airnow_hourly_adapter.py",
    # `test_cdm_grib2_adapter.py` is package-only (2026-10-17, the NYC observations arc's 3.6.0
    # content): it reads the adapter, its packaged fixtures, twins and goldens under
    # `fixtures/grib2/`, loads the packaged builder in memory to build refused messages and runs
    # its `--check` (which holds the GDAL-written messages to their recorded digests where no GDAL
    # is installed), all through `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_grib2_adapter.py",
    # `test_cdm_cog_adapter.py` and `test_cdm_cog_codec.py` are package-only (2026-10-17, the
    # same arc's 3.6.0 content): the first reads the adapter, its packaged fixtures, twins and
    # goldens under `fixtures/cog/`, loads the packaged builder in memory to build refused files
    # and runs its `--check` (which holds the GDAL-written files to their recorded digests where
    # no GDAL is installed); the second imports the codec and assembles every input itself; both
    # go through `synapse_cdm.__file__` and write only under `tmp_path`.
    "test_cdm_cog_adapter.py",
    "test_cdm_cog_codec.py",
    # `test_cdm_iem_n0q_adapter.py` is package-only (2026-10-17, the arc's last 3.6.0 content): it
    # reads the adapter, its packaged fixtures, twins and goldens under `fixtures/iem_n0q/`, the
    # codec it reads PNGs with, and loads the packaged builder in memory to write refused files and
    # runs its `--check`, all through `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_iem_n0q_adapter.py",
    # `test_cdm_barentswatch_hais_adapter.py` and `test_cdm_frost_observations_adapter.py` are
    # package-only (2026-10-22, the HIGH NORTH adapters): each reads its adapter, its packaged
    # fixtures, twins and goldens under `fixtures/barentswatch_hais/` or
    # `fixtures/frost_observations/`, loads the packaged builder in memory and runs its `--check`,
    # all through `synapse_cdm.__file__`, writing only under `tmp_path`; the first also reads the
    # `ais` adapter it shares identities and typing with.
    "test_cdm_barentswatch_hais_adapter.py",
    "test_cdm_frost_observations_adapter.py",
    # `test_cdm_cesmo_internal_adapter.py`, `test_cdm_cesmo_internal_contract.py` and
    # `test_cdm_cesmo_internal_fuzz.py` are package-only (2026-10-24, the `cesmo_internal`
    # landing): they read the adapter, its codec, its packaged fixtures, goldens and the kit's
    # expected projection under `fixtures/cesmo_internal/`, and run the packaged builder's
    # `--check`, all through `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_cesmo_internal_adapter.py",
    "test_cdm_cesmo_internal_contract.py",
    "test_cdm_cesmo_internal_fuzz.py",
    # `test_cdm_asterix_cat002_adapter.py` is package-only (2026-12-25, the `cat002` landing): it
    # reads the adapter, its codec, its packaged fixtures, twins and goldens under `fixtures/cat002/`
    # and one packaged fixture of `cat001`, and loads the packaged builder in memory, all through
    # `synapse_cdm.__file__`, writing nothing.
    "test_cdm_asterix_cat002_adapter.py",
    # `test_cdm_asterix_cat001_adapter.py` is package-only (2026-12-25, the `cat001` landing): it
    # reads the adapter, its codec, its packaged fixtures, twins and goldens under `fixtures/cat001/`
    # and one packaged twin of `cat048`, and loads the packaged builder in memory, all through
    # `synapse_cdm.__file__`, writing nothing.
    "test_cdm_asterix_cat001_adapter.py",
    # `test_cdm_asterix_cat065_adapter.py` is package-only (2026-12-25, the `cat065` landing): it
    # reads the adapter, its codec, its packaged fixtures, twins and goldens under `fixtures/cat065/`
    # and one packaged fixture each of `cat062` and `cat063`, and loads the packaged builder in
    # memory, all through `synapse_cdm.__file__`, writing nothing.
    "test_cdm_asterix_cat065_adapter.py",
    # `test_cdm_asterix_cat063_adapter.py` is package-only (2026-12-25, the `cat063` landing): it
    # reads the adapter, its codec, its packaged fixtures, twins and goldens under `fixtures/cat063/`
    # and one packaged `cat062` fixture, and loads the packaged builder in memory, all through
    # `synapse_cdm.__file__`, writing nothing.
    "test_cdm_asterix_cat063_adapter.py",
    # `test_cdm_asterix_cat019_adapter.py` is package-only (2026-12-24, the `cat019` landing): it
    # reads the adapter, its codec, its packaged fixtures, twins and goldens under `fixtures/cat019/`
    # and loads the packaged builder in memory, all through `synapse_cdm.__file__`, writing nothing.
    "test_cdm_asterix_cat019_adapter.py",
    # `test_cdm_asterix_cat020_adapter.py` is package-only (2026-12-24, the `cat020` landing): it
    # reads the adapter, its codec, its packaged fixtures, twins and goldens under `fixtures/cat020/`
    # and loads the packaged builder in memory, all through `synapse_cdm.__file__`, writing nothing.
    "test_cdm_asterix_cat020_adapter.py",
    # `test_cdm_iwxxm_adapter.py` is package-only (2026-12-24, the `iwxxm` landing): it reads the
    # adapter, its packaged fixtures, twins, goldens and refused documents under `fixtures/iwxxm/`
    # and runs the packaged builder's `--check`, all through `synapse_cdm.__file__`, writing only
    # under `tmp_path`. Its `normative` tests need the pinned schema closure, which no wheel
    # carries, and report BLOCKED here.
    "test_cdm_iwxxm_adapter.py",
    # `test_cdm_fixm_adapter.py` is package-only (2026-12-25, the `fixm` landing): it reads the
    # adapter, its packaged fixtures, twins, goldens and refused documents under `fixtures/fixm/`
    # and runs the packaged builder's `--check`, all through `synapse_cdm.__file__`, writing only
    # under `tmp_path`. Its `normative` tests need the pinned schema closure, which no wheel
    # carries, and report BLOCKED here.
    "test_cdm_fixm_adapter.py",
    # `test_cdm_aixm45_adapter.py` is package-only (2026-12-25, the `aixm45` landing): it reads the
    # adapter, its packaged fixtures, twins, goldens and refused documents under `fixtures/aixm45/`
    # and runs the packaged builder's `--check`, all through `synapse_cdm.__file__`, writing only
    # under `tmp_path`. Its `normative` tests need the pinned schema closures, which no wheel
    # carries, and report BLOCKED here.
    "test_cdm_aixm45_adapter.py",
    # `test_cdm_adexp_adapter.py` is package-only (2026-12-25, the `adexp` landing): it reads the
    # adapter, its codec, its packaged fixtures, twins, goldens and refused texts under
    # `fixtures/adexp/` and the packaged coverage page, and runs the packaged builder's `--check`,
    # all through `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_adexp_adapter.py",
    # `test_cdm_oldi_adapter.py` is package-only (2026-12-25, the `oldi` landing): it reads the
    # adapter, the `adexp` reader, its packaged fixtures, twins, goldens and refused texts under
    # `fixtures/oldi/`, and runs the packaged builder's `--check`, all through
    # `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_oldi_adapter.py",
    # `test_cdm_aidc_adapter.py` is package-only (2026-12-25, the `aidc` landing): it reads the
    # adapter, its packaged fixtures, twins, goldens and refused texts under `fixtures/aidc/`, and
    # runs the packaged builder's `--check`, all through `synapse_cdm.__file__`, writing only
    # under `tmp_path`.
    "test_cdm_aidc_adapter.py",
    # `test_cdm_netrid_adapter.py` is package-only (2026-12-25, the `netrid` landing): it reads the
    # adapter, its packaged fixtures, twins, goldens, refused payloads and pin under
    # `fixtures/netrid/` and runs the packaged builder's `--check`, all through
    # `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_netrid_adapter.py",
    # `test_cdm_gmdss_dsc_adapter.py` is package-only (2026-12-25, the `gmdss_dsc` landing): it
    # reads the adapter, its packaged fixtures, twins, goldens and refused calls under
    # `fixtures/gmdss_dsc/`, and runs the packaged builder's `--check`, all through
    # `synapse_cdm.__file__`, writing only under `tmp_path`.
    "test_cdm_gmdss_dsc_adapter.py",
)

#: The other half, each with the repository fact it is about. Not "the rest" — naming the reason
#: is what stops a module drifting in here because it was easier than making it installable.
REPO_BOUND_TESTS = {
    "test_cdm_boundary.py": "AST over the package sources as files in the tree",
    "test_cdm_current_contracts.py": "audit remediation F09: the block is rendered from the installed package, but the module holds the rendered page docs/docs/current-contracts.mdx and the gate gates/current_contracts.py to it, and neither ships in the wheel",
    "test_cdm_resource_envelope.py": "audit remediation F06: the byte/depth boundary cases and the worker's resource-limit refusals run against the package, but the module also reads docs/docs/security/deployment-envelope.mdx, SECURITY.md and schemas/cdm_object.schema.json at the repository root to hold the published envelope to the code, and none of those ships in the wheel",
    "test_cdm_security_policy.py": "SECURITY.md, security/README.md, .gitleaks.toml, ci.yml and the parser-safety page against the tree — every path it reads is at the repository root or under .github/, and not one of them ships in the wheel",
    "test_cdm_security_exceptions.py": "security/exceptions/ at the repository root — the schema, the README and every exception file, plus .github/workflows/ci.yml and dependency-review.yml read as text to prove no allowlist is typed into either. None of those paths is inside the wheel, and an installed wheel has no exceptions directory for this module to be right about",
    "test_cdm_codeql_gate.py": "gates/codeql_gate.py, which the wheel does not carry — the same reason test_cdm_parks_table.py and test_cdm_pin_paths.py are here. It also reads security/exceptions/ live and .github/workflows/, both outside the distribution",
    "test_cdm_release_ref_rehearsal.py": "gates/release_ref_rehearsal.py, .github/workflows/publish.yml and this repository's own tags — the same reason test_cdm_codeql_gate.py is here. The module it tests replays the release workflow's ref-dependent steps against a tag before it is pushed; none of the three things it reads is inside the wheel, and an installed wheel has no workflow file for it to be right about",
    "test_cdm_bump_derivation.py": "gates/bump_derivation.py, release tags and git blobs",
    "test_cdm_changelog_claim.py": "docs/docs/changelog.mdx against MIGRATIONS.md",
    "test_cdm_version_matrix.py": "tests/frozen/cdm/ — the historical CDM schemas as the release "
                                  "tags shipped them, re-derived from `git show <tag>:…` and held "
                                  "to MANIFEST.json's digests; the wheel carries neither",
    "test_cdm_schema_alignment.py": "schemas/ at the repository root — the published files are "
                                    "read beside the generator's output, and the wheel does not "
                                    "carry the published directory",
    "test_cdm_semantic_corpus.py": "tests/semantic_corpus/ and docs/cdm-semantic-rules.md — the "
                                   "language-neutral corpus and the rule table live in the "
                                   "repository, not in the wheel",
    "test_cdm_conformance_spec.py": "spec/sc-oes/13-conformance.md, 00-conventions.md, the seven profile documents and docs/adr/0009 — the normative tree the conformance module implements, none of which ships in the wheel",
    "test_cdm_consumer_path.py": "README, docs and the fixture READMEs — prose outside the wheel",
    "test_cdm_deploy_workflow.py": "wrangler.toml and docs/README.md",
    "test_cdm_examples.py": "examples/ at the repository root — the fourteen committed SC-OES examples, which are documentation rather than distribution and do not ship in the wheel",
    "test_cdm_profiles.py": "spec/sc-oes/profiles/ — the seven normative profile documents against the packaged registry they describe; the documents are at the repository root and none of them ships",
    "test_cdm_deploy_record.py": "gates/deploy_record.py and the deployment ledger",
    "test_cdm_gate_rosters.py": "the rosters in gates/, which the wheel does not carry",
    "test_cdm_governance.py": "audit remediation F08: gates/governance_audit.py, the five workflow files under .github/, the proposals under docs/governance/rulesets/ and docs/adr/0011 — the gate, the workflows and the proposals are all repository files and none ships in the wheel",
    "test_cdm_lint_stage.py": ".github/workflows/ci.yml and publish.yml read as text, and packages/cdm/pyproject.toml's [lint] extra and [tool.ruff.lint] table — the lint stage's one pin and the two workflows that install it; none of the three is inside the wheel, and an installed wheel has no workflow for the module to hold to the pin",
    "test_cdm_witness.py": "gates/witness_verify.py and releases/witness/ — the verifier is not in the distribution and neither is the directory of records it reads, so an installed wheel has no witness for this module to be right about",
    "test_cdm_witness_builder.py": "the release pipeline's own .github/scripts/build_witness.py, compiled from the repository's copy, plus gates/witness_verify.py; neither path ships",
    "test_cdm_release_notes.py": "manifests/, SECURITY.md and security/exceptions/ at the repository root. The renderer it drives DOES ship, and this module is still repository-bound: every input it asserts on is a file outside the wheel, and against an installed wheel the adapter table and the controls table would both be empty",
    "test_cdm_readiness.py": "docs/soif-part1-release-readiness.md, SOIF §57's report, at the repository root's docs/ — the file does not ship, and the two facts it is checked against (PACKAGE_VERSION against the blocked: list, and MIGRATIONS.md's pending section) are judged as repository state rather than as anything an installed wheel carries",
    "test_cdm_commit_message.py": "gates/commit_message.py and this history's messages",
    "test_cdm_scripted_edits.py": "gates/scripted_edit.py and git blobs — neither ships",
    "test_cdm_suite.py": "the Synapse Conformance Suite against the repository: it reads packages/cdm/pyproject.toml for the `synapse` console script and asserts the sweep set against every shipped adapter through `roster()`, which under an installed wheel is a different set from the one the tree registers",
    "test_cdm_pdf_text.py": "gates/pdf_text.py and the pinned PDFs — neither ships",
    "test_cdm_parks_table.py": "gates/parks_table.py and FORMAT_COVERAGE.md's parks table — the gate does not ship, and the check is about rows citing each other rather than about anything the wheel installs",
    "test_cdm_pin_paths.py": "gates/pin_paths.py and BOTH fixture bases — the repository root is one of the two, so an installed wheel has no second base for the resolver to be right about",
    "test_cdm_format_coverage.py": "FORMAT_COVERAGE.md against the repository's fixtures",
    "test_cdm_generator_loading.py": "how three test modules load a generator",
    "test_cdm_getting_started.py": "README.md and CONTRIBUTING.md against pyproject.toml",
    "test_cdm_landing_next.py": "the 'landing next' claim across repository documents",
    "test_cdm_ontology.py": "ontology/*.ttl and gates/ontology_terms.py — the Turtle authority and its generator are at the repository root and neither ships, so against an installed wheel this module would have no authority to compare the packaged registry against",
    "test_cdm_ordinals.py": "adapter ordinals across repository prose",
    "test_cdm_packaging.py": "pyproject.toml's globs against git's index",
    "test_cdm_pins.py": "pinned specification documents, which the wheel does not carry",
    "test_cdm_positioning.py": "README.md, the rendered SC-OES pages and the normative spec documents, swept over `git ls-files` — the repository's prose about itself, none of which ships in the wheel",
    "test_cdm_prose_counts.py": "the adapter count in README, docs and CONTRIBUTING",
    "test_cdm_publication.py": "git history and the publication ledger",
    "test_cdm_release.py": "release tags against PACKAGE_VERSION",
    "test_cdm_trusted_publishing.py": ".github/workflows against PUBLICATION.md entry 6",
    "test_cdm_version_floor.py": "every Python file in the repository, gates included",
    "test_cdm_architecture_docs.py": "ARCHITECTURE.md, VERSIONING.md and INTEROPERABILITY.md at the repository root against version.py, the registry, the harness and, since 2026-09-16, the workflow files under .github/ — the three documents are the framework's contracts and none of them ships in the wheel, so an installed wheel has nothing for this module to read",
    "test_cdm_support_matrix.py": "audit remediation F05: the matrix is rendered from the package's declarations, but the module holds the rendered page docs/docs/cdm/support-matrix.mdx, manifests/<id>.json and the CLI listing to one another, and neither the page nor the manifests ship in the wheel",
    "test_cdm_evidence_categories.py": "audit remediation F07: the categories, the exercise runner and the snapshot run against the package, but the module reads schemas/evidence/*.schema.json and INTEROPERABILITY.md at the repository root and builds a throwaway git checkout to tell two dirty states apart, none of which a wheel carries",
    "test_cdm_evidence.py": "schemas/evidence/evidence.schema.json and manifests/<id>.json at the repository root — an evidence record embeds the PUBLISHED manifest and validates against the PUBLISHED schema, and neither publication is inside the wheel (the same reason test_cdm_manifests.py is here). The provenance half is package-bound and would run against a wheel, but a module is decided as a whole and its repository half cannot",
    "test_cdm_manifests.py": "manifests/ and schemas/manifests/ at the repository root — both are PUBLICATIONS of what the package declares and neither is inside the wheel (M's ruling F1.4: manifests are framework-level interoperability artefacts and the wheel carries the generator, not a second copy of the payload), so against an installed wheel this module would have no files to compare the declarations with",
    "test_cdm_dis7_trace.py": "AST over the tests/test_cdm_dis7_*.py modules as files in the tree: the traceability ratchet binds the contract's case ids to test functions in the repository's tests directory, which the wheel does not carry",
    "test_cdm_dis7_reference.py": "pytest.ini's marker registration at the repository root, and the pinned open-dis-python checkout that SYNAPSE_CDM_OPENDIS_DIR names, driven through git and a child interpreter by tests/dis7_reference_support.py — neither is inside the wheel, and an installed wheel has no marker file for this module to be right about",
    "test_cdm_dis7_mutation.py": "gates/dis7_mutation.py and the DIS7 test modules under tests/, run against a patched temporary copy of packages/cdm — neither the gate nor the test modules ship in the wheel",
    "test_cdm_dis7_benchmark.py": "gates/dis7_benchmark.py, which the wheel does not carry — the reduced benchmark loads that gate by path from the repository",
    # The TacticalAPI landing (2026-10-06): the adapter's five test modules each import one of its
    # build-time gates under gates/ and read its record, docs/tacticalapi-implementation.md, at
    # the repository root, or read the repository's own copies of its files; none of that ships.
    "test_cdm_tacticalapi_adapter.py": "docs/tacticalapi-implementation.md and manifests/tacticalapi.json at the repository root, and gates/protoc_text.py, which reads protoc's readings of the payloads — the adapter's record, its published manifest and the reader, none of which the wheel carries",
    "test_cdm_tacticalapi_codec.py": "gates/tacticalapi_field_table.py, which regenerates the codec's field table from the pinned contract, and docs/tacticalapi-implementation.md at the repository root — neither ships in the wheel",
    "test_cdm_tacticalapi_fixtures.py": "gates/protoc_text.py and gates/tacticalapi_field_table.py, and docs/tacticalapi-implementation.md at the repository root — the text-format reader, the field-table generator and the adapter's record, none of which the wheel carries",
    "test_cdm_tacticalapi_tools.py": "gates/protoc_text.py, gates/tacticalapi_field_table.py and gates/tacticalapi_contract_comments.py, the adapter's build-time gates, which the wheel does not carry",
    "test_cdm_tacticalapi_contract_text.py": "gates/tacticalapi_contract_comments.py, tests/tacticalapi_comment_digests.json, docs/tacticalapi-implementation.md and the repository's NOTICE, read as the repository's own files, with the module sets of three other test modules — none of them ships in the wheel",
    # Added 2026-10-10 (the Link 16 gateway arc).
    "test_cdm_link16_gateway_mapping.py": "tests/frozen/cdm/3.0.0/ and the published schemas/link16_gateway/ at the repository root, neither of which the wheel carries",
    # Added 2026-10-15 (the CDM 3.2.0 landing of the observation carrier).
    "test_cdm_observation_carrier.py": "tests/frozen/cdm/3.0.0/ and the published schemas/ at the repository root — the module holds the new member, Event.validity and Track.attributes to the published files and shows the frozen 3.0.0 contract refusing them, and the wheel carries neither directory",
    "test_cdm_projection.py": "tests/frozen/cdm/3.0.0/ and the published schemas/ at the repository root — the module derives synapse_cdm.projection's ledger from the two and holds dump_for's output to the frozen 3.0.0 contract, and the wheel carries neither directory",
    # Added 2026-10-15 (the observation arc's shared layer).
    "test_cdm_observation_contracts.py": "schemas/observation/ at the repository root — the module holds the four published contract schemas to the models and validates its literals with them, and the wheel carries the generator, not the files",
    # Added 2026-10-24 (the `cesmo_internal` landing).
    "test_cdm_cesmo_internal_schema.py": "the published schemas/cesmo_internal/cesmo-internal-1.0.schema.json at the repository root, which the wheel does not carry (the codec carries the same schema as its literal)",
    # Added 2026-10-24 (the STANAG 4559 translators). The acceptance oracle is the specification
    # bundle's examples, carried verbatim as test data under tests/stanag4559_bundle/, and the
    # packaged fixture builders these modules run read the same directory; tests/ is not packaged.
    "test_cdm_stanag4559_catalog_adapter.py": "tests/stanag4559_bundle/ (the STANAG 4559 specification bundle's records, expected Events and fixture manifest, the acceptance oracle), the published schemas/event.schema.json and tests/frozen/cdm/3.0.0/, and the packaged fixture builder, which regenerates the fixtures from tests/stanag4559_bundle/ — none of which an installed wheel carries",
    "test_cdm_stanag4559_stream_adapter.py": "tests/stanag4559_bundle/, schemas/event.schema.json, tests/frozen/cdm/3.0.0/ and the fixture builder that reads tests/stanag4559_bundle/, as test_cdm_stanag4559_catalog_adapter.py",
    "test_cdm_stanag4559_workflow_adapter.py": "tests/stanag4559_bundle/, schemas/event.schema.json, tests/frozen/cdm/3.0.0/ and the fixture builder that reads tests/stanag4559_bundle/, as test_cdm_stanag4559_catalog_adapter.py",
}

def source_roster() -> tuple[str, ...]:
    """The adapter names the REPOSITORY registers, asked of the source tree rather than typed.

    WHY THIS IS NOT A TUPLE OF NAMES ANY MORE
    -----------------------------------------
    It was one: ten strings, written down. Then `cat023` and `cat062` shipped, the tuple did not
    grow, and this gate's two roster checks failed in OPPOSITE ways on the same run.

    `check_resources` compared LENGTHS and said `12 adapters resolved, expected 10` — loud, and
    right. `check_harness` iterated the tuple, replayed ten of the twelve, and reported
    `10 adapters x 2 schema modes, 596 fixture verdicts, 0 failed`. That row is a PASS printed over
    a run that never touched either new adapter, and the count in it is the subset's own count,
    so nothing in the line admits that anything was skipped. The loud half was the harmless one.

    `tests/test_cdm_list_adapters.py` predicted this exact shape — "a tuple of ten names in
    `harness.py` that stays right until the eleventh adapter ships, and then reads as
    authoritative while being wrong". It landed HERE rather than in `harness.py`, and it landed
    because nothing read this file: the gate is a protocol act and not a suite member, so the one
    roster in the repository with no test over it was the one inside the gate.
    `tests/test_cdm_gate_rosters.py` is that test now, and it runs under `pytest` — where the
    drift would have been caught on the commit that caused it rather than on a release build.

    ASKED IN A SUBPROCESS, AND WHY
    ------------------------------
    `PYTHONPATH` set to `DIST_SRC`, because this file must not import the package it is about to
    build. An installed `synapse_cdm` on the gate runner's own path would answer for a different
    tree, which is the confusion every clean-venv arrangement below exists to prevent.
    """
    script = ("import json;from synapse_cdm.adapter import roster;"
              "print(json.dumps([n for n, c in roster().items() "
              "if c.__module__.startswith('synapse_cdm.adapters.')]))")
    env = {**os.environ, "PYTHONPATH": str(DIST_SRC)}
    names = json.loads(must(run([sys.executable, "-c", script], cwd=REPO, env=env),
                            "the source tree's roster"))
    if not names:
        raise Failed("the source tree registers no adapters at all, so every roster check below "
                     "would compare one empty set against another and pass. Something is wrong "
                     "with the tree, not with the wheel")
    return tuple(names)


class Failed(Exception):
    """A check that did not hold. Carries the reason; the runner prints and keeps going."""


class Gate:
    """Accumulates verdicts so a run reports EVERY failure rather than only the first.

    A gate that stops at the first problem makes the reader run it once per defect, and this one
    is expensive enough that they will instead fix one thing and hope. Checks that cannot even be
    attempted after a failure (the harness, if the install failed) are recorded as SKIP — never
    as a pass, which is the same rule the harness itself applies to its own unrun checks.
    """

    def __init__(self, label: str) -> None:
        self.label = label
        self.results: list[tuple[str, str, str]] = []

    def check(self, name: str, fn) -> bool:
        try:
            detail = fn() or ""
        except Failed as e:
            self.results.append((name, "FAIL", str(e)))
            return False
        except Exception as e:                                       # noqa: BLE001
            self.results.append((name, "FAIL", f"{type(e).__name__}: {e}"))
            return False
        self.results.append((name, "PASS", detail))
        return True

    def skip(self, name: str, why: str) -> None:
        self.results.append((name, "SKIP", why))

    @property
    def failed(self) -> int:
        return sum(1 for _, verdict, _ in self.results if verdict == "FAIL")

    def render(self) -> str:
        width = max(len(n) for n, _, _ in self.results)
        lines = [f"=== {self.label} ==="]
        for name, verdict, detail in self.results:
            lines.append(f"  {name.ljust(width)}  {verdict}  {detail}")
        lines.append(f"  {len(self.results)} checks, {self.failed} failed")
        return "\n".join(lines)


def run(argv: list[str], *, cwd: pathlib.Path | None = None,
        env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True)


def must(result: subprocess.CompletedProcess, what: str) -> str:
    if result.returncode != 0:
        raise Failed(f"{what} exited {result.returncode}\n"
                     f"      stdout: {result.stdout.strip()[-2000:]}\n"
                     f"      stderr: {result.stderr.strip()[-2000:]}")
    return result.stdout


def run_bytes(argv: list[str], *, cwd: pathlib.Path | None = None,
              env: dict | None = None) -> subprocess.CompletedProcess:
    """`run` without the text decoding, for a script whose stdout is octets.

    `synapse-dis7 replay` writes a PDU, and a PDU is not text: octet 9 of a 144-octet Entity
    State PDU is 0x90, which no strict UTF-8 read survives. Exit classes are read from
    `returncode` by the caller, because `must` fails every non-zero exit and three of the four
    classes checked are non-zero on purpose.
    """
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True)


def make_venv(path: pathlib.Path) -> pathlib.Path:
    """A venv with pip, and the interpreter that runs this gate as its base.

    `with_pip=True` rather than reaching for `uv`: `pip` is what CONTRIBUTING.md tells a
    contributor to use and what a partner will have. A gate that needs a tool the documented path
    does not mention is a gate only the maintainer can run — which is the class of defect the
    whole round is about.
    """
    venv.EnvBuilder(with_pip=True, clear=True).create(path)
    return path / ("Scripts" if os.name == "nt" else "bin")


def build_distribution(source: pathlib.Path, outdir: pathlib.Path,
                       builder: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    must(run([str(builder / "python"), "-m", "build", "--outdir", str(outdir), str(source)]),
         "python -m build")
    wheels = list(outdir.glob("*.whl"))
    sdists = list(outdir.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise Failed(f"expected one wheel and one sdist, got {wheels} and {sdists}")
    return wheels[0], sdists[0]


# --------------------------------------------------------------------------------- checks


def check_manifest(wheel: pathlib.Path) -> str:
    """The wheel's file set against git's, both directions — the 72, and the PDFs.

    Direction one catches a tracked file the globs miss. Direction two is the one that only bites
    on a maintainer's machine: the pinned specification PDFs are gitignored and present on disk
    here, under EUROCONTROL's, NATO's and MISB's own terms, and NOTICE says outright they are not
    part of the Work. One widened glob would put a NATO standard inside an Apache-2.0 wheel.
    """
    tracked = set(must(run(["git", "ls-files", "synapse_cdm"], cwd=DIST_SRC),
                       "git ls-files").split())
    with zipfile.ZipFile(wheel) as archive:
        shipped = {n for n in archive.namelist() if n.startswith("synapse_cdm/")}
    missing, extra = sorted(tracked - shipped), sorted(shipped - tracked)
    if missing:
        raise Failed(f"{len(missing)} tracked file(s) are NOT in the wheel, e.g. {missing[:5]}")
    if extra:
        raise Failed(f"{len(extra)} file(s) in the wheel that git does not track, e.g. "
                     f"{extra[:5]} — if any is a .pdf this is a licensing defect")
    return f"{len(shipped)} files, equal to git in both directions"


#: What the wheel's NOTICE must state about the `tacticalapi` codec's field table, phrase by phrase,
#: read with its line breaks folded (added 2026-10-06, the TacticalAPI landing). The maintainer
#: ruled that day that the Eclipse Public License 2.0 governs the interface definition files the
#: table is derived from (R8, `docs/tacticalapi-implementation.md`) and that NOTICE is the whole
#: of that ruling's consequence for the wheel's licence metadata, which stays `Apache-2.0`; so the
#: statement is part of what the `licences` check asserts, and no check is added for it.
#: `tests/test_cdm_packaging.py` holds both NOTICE copies in the tree to the same phrases.
NOTICE_DERIVATION = (
    "The field table embedded in packages/cdm/synapse_cdm/adapters/tacticalapi_codec.py is "
    "derived from the interface definition files of github.com/Rheinmetall/tacticalapi at "
    "commit 58661c9",
    "the Eclipse Public License 2.0 (EPL-2.0) governs those files",
)


def check_licences(wheel: pathlib.Path) -> str:
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        for name in ("LICENSE", "NOTICE"):
            entries = [n for n in names if n.endswith(f".dist-info/licenses/{name}")]
            if not entries:
                raise Failed(f"the wheel carries no {name}. Apache-2.0 section 4(d) makes "
                             "carrying NOTICE a condition of redistributing this Work, and a "
                             "wheel on an index is a redistribution")
            if archive.read(entries[0]) != (REPO / name).read_bytes():
                raise Failed(f"the wheel's {name} differs from the repository's")
            if name == "NOTICE":
                folded = " ".join(archive.read(entries[0]).decode("utf-8").split())
                missing = [phrase for phrase in NOTICE_DERIVATION if phrase not in folded]
                if missing:
                    raise Failed("the wheel's NOTICE does not state the EPL-2.0 derivation of the "
                                 f"tacticalapi codec's field table: missing {missing}")
    return ("LICENSE and NOTICE present and byte-identical; NOTICE states the field table's "
            "EPL-2.0 derivation")


def check_no_repo_paths(wheel: pathlib.Path) -> str:
    """Nothing the partner receives may name a path INSIDE this package by the repo's layout.

    THE RULE, AND WHY IT IS THIS ONE AND NOT "NEVER MENTION THE REPOSITORY"
    ----------------------------------------------------------------------
    The string that matters is `packages/cdm/synapse_cdm/` — a path into the package's own
    contents, written the way the development repository lays them out. It is always wrong for an
    installed reader, and wrong in the worst way: they HAVE that directory, under a different
    name, so the instruction looks correct, runs, and fails on a path they never chose. Every one
    of the fourteen sites this first caught was of that shape — `--fixtures packages/cdm/
    synapse_cdm/fixtures/<name>`, and `python packages/cdm/synapse_cdm/fixtures/*/spec/
    build_fixtures.py`.

    `pip install -e "packages/cdm[test]"` is deliberately NOT flagged. It names the distribution
    root, not the package's insides, it is the correct command, and it appears under a heading
    that says it is from a clone. A rule that banned every mention of the repository would have
    forced the contributor path out of the one document a contributor reads first, to buy nothing:
    that command cannot mislead an installed reader, because it does not resolve at all for them.
    """
    needle = "packages/cdm/synapse_cdm/"
    offenders, scanned = [], 0
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            if not name.startswith("synapse_cdm/") or not name.endswith((".py", ".md")):
                continue
            scanned += 1
            text = archive.read(name).decode("utf-8", "replace")
            for number, line in enumerate(text.splitlines(), 1):
                if needle in line:
                    offenders.append(f"{name}:{number}: {line.strip()[:90]}")
    if offenders:
        raise Failed(f"{len(offenders)} shipped line(s) name a path inside this package using "
                     "the repository's layout — a directory the reader has under another name:\n"
                     "      " + "\n      ".join(offenders[:12]))
    # A check that examined nothing must not report a pass. The mutation makes this reachable:
    # a wheel with `package-data` emptied carries no Markdown at all, and without this the prose
    # check would report green over a distribution with no prose in it. The expected number is
    # DERIVED from git rather than written down — a threshold typed as a literal here would be
    # the same stale count the package-data enumeration was.
    expected = len([f for f in must(run(["git", "ls-files", "synapse_cdm"], cwd=DIST_SRC),
                                    "git ls-files").split() if f.endswith((".py", ".md"))])
    if scanned != expected:
        raise Failed(f"{scanned} Python or Markdown files in the wheel, {expected} tracked. This "
                     "run read a fraction of the distribution's prose and its PASS would mean "
                     "nothing")
    return (f"{scanned} shipped .py/.md files, none naming the package's own contents by the "
            "repository's layout")


def check_metadata(python: pathlib.Path, outside: pathlib.Path) -> str:
    declared = json.loads(must(run([
        str(python), "-c",
        "import json,importlib.metadata as m,synapse_cdm.version as v;"
        "print(json.dumps({'dist': m.version('synapse-cdm'),"
        "'package': v.PACKAGE_VERSION, 'schema': v.SCHEMA_VERSION}))"], cwd=outside),
        "importlib.metadata"))
    if declared["dist"] != declared["package"]:
        raise Failed(f"the installed distribution reports {declared['dist']} and the package "
                     f"says PACKAGE_VERSION is {declared['package']}")
    return (f"synapse-cdm {declared['dist']} (schema_version {declared['schema']} — a different "
            "number by design)")


def check_import(python: pathlib.Path, outside: pathlib.Path, venv_dir: pathlib.Path) -> str:
    """Imported, and imported from the INSTALL — not from a tree that happened to be on the path.

    Asserted rather than assumed because it is exactly the accident that would make every check
    below meaningless: a run whose `synapse_cdm` came from `packages/cdm` would pass this gate
    while proving nothing at all about the wheel.
    """
    where = must(run([str(python), "-c", "import synapse_cdm;print(synapse_cdm.__file__)"],
                     cwd=outside), "import synapse_cdm").strip()
    resolved = pathlib.Path(where).resolve()
    if not resolved.is_relative_to(venv_dir.resolve()):
        raise Failed(f"synapse_cdm was imported from {resolved}, which is not inside the clean "
                     f"venv at {venv_dir}. Everything this gate reports would be about the "
                     "source tree rather than the wheel")
    if resolved.is_relative_to(REPO):
        raise Failed(f"synapse_cdm was imported from inside the repository ({resolved})")
    return "from site-packages, with no part of the repository on the path"


def check_resources(python: pathlib.Path, outside: pathlib.Path) -> str:
    """Every adapter's fixtures found through `importlib.resources`, from a foreign directory."""
    script = (
        "import json;from synapse_cdm.adapter import discover, packaged_fixtures\n"
        "out={}\n"
        "for n,c in discover().items():\n"
        "    if not c.__module__.startswith('synapse_cdm.adapters.'): continue\n"
        "    p=packaged_fixtures(c)\n"
        "    out[n]=[str(p), p.is_dir(), len([f for f in p.iterdir() "
        "if f.is_file() and f.name!='README.md']) if p.is_dir() else 0]\n"
        "print(json.dumps(out))"
    )
    found = json.loads(must(run([str(python), "-c", script], cwd=outside), "packaged_fixtures"))
    # Compared as SETS, in both directions, and not by length. The length comparison this
    # replaces could tell that the totals differed and nothing else — not WHICH adapter the wheel
    # was missing, and not which of the two possible faults it was looking at. Both are real: a
    # wheel short of the tree is a build that dropped a module, a wheel longer than the tree is a
    # wheel built from a tree that is not this one.
    expected = set(source_roster())
    if set(found) != expected:
        missing = sorted(expected - set(found))
        extra = sorted(set(found) - expected)
        raise Failed(
            f"the wheel's adapters are not the repository's ({len(found)} resolved, "
            f"{len(expected)} registered in the tree)"
            + (f"; in the tree but NOT in the wheel: {missing}" if missing else "")
            + (f"; in the wheel but NOT in the tree: {extra}" if extra else ""))
    empty = {n: v for n, v in found.items() if not v[1] or v[2] == 0}
    if empty:
        raise Failed(f"adapters whose packaged fixtures are missing or empty: {empty}")
    return f"{len(found)} adapters, {sum(v[2] for v in found.values())} fixture files"


def check_schemas(python: pathlib.Path, outside: pathlib.Path,
                  schema_dir: pathlib.Path) -> str:
    """Regenerate the publication from anywhere, then require it to match the repository's.

    The wheel deliberately carries no copy of `/schemas`: a third copy of a generated artefact is
    a third thing that can go stale, and `schemas.py` argues that case for the second one already.
    What it carries is the GENERATOR, so a consumer with no clone can produce the files. This
    check is that claim: written from outside the repository, then compared byte for byte with
    the publication in the tree.
    """
    must(run([str(python), "-m", "synapse_cdm.schemas", "--out", str(schema_dir)], cwd=outside),
         "python -m synapse_cdm.schemas")
    verdict = must(run([str(python), "-m", "synapse_cdm.schemas", "--check",
                        "--out", str(schema_dir)], cwd=outside), "schemas --check")
    if "CURRENT" not in verdict:
        raise Failed(f"schemas --check did not report CURRENT: {verdict.strip()}")
    published = sorted((REPO / "schemas").glob("*.schema.json"))
    written = sorted(schema_dir.glob("*.schema.json"))
    if [p.name for p in published] != [p.name for p in written]:
        raise Failed(f"the installed package generated {[p.name for p in written]}, the "
                     f"repository publishes {[p.name for p in published]}")
    differing = [a.name for a, b in zip(published, written) if a.read_bytes() != b.read_bytes()]
    if differing:
        raise Failed(f"the schemas generated from the installed package differ from the "
                     f"published ones: {differing}")
    # The observation contracts' schemas (2026-10-15) are the same claim for a second generator:
    # written from outside the repository, then compared with `schemas/observation/`.
    observation = outside / "observation-schemas"
    must(run([str(python), "-m", "synapse_cdm.observation_contracts", "--out", str(observation)],
             cwd=outside), "python -m synapse_cdm.observation_contracts")
    verdict = must(run([str(python), "-m", "synapse_cdm.observation_contracts", "--check",
                        "--out", str(observation)], cwd=outside), "observation_contracts --check")
    if "CURRENT" not in verdict:
        raise Failed(f"observation_contracts --check did not report CURRENT: {verdict.strip()}")
    contracts = sorted((REPO / "schemas" / "observation").glob("*.schema.json"))
    regenerated = sorted(observation.glob("*.schema.json"))
    if [p.name for p in contracts] != [p.name for p in regenerated] or any(
            a.read_bytes() != b.read_bytes() for a, b in zip(contracts, regenerated)):
        raise Failed("the observation contract schemas generated from the installed package are "
                     "not the published ones in schemas/observation/")
    return (f"{len(written)} schemas and {len(regenerated)} observation contract schemas "
            "regenerated from outside the repo, byte-identical")


def check_harness(python: pathlib.Path, outside: pathlib.Path,
                  schema_dir: pathlib.Path) -> str:
    """Every adapter the tree registers, with NO `--fixtures` argument — the invocation that used
    to be impossible.

    Run twice over: once letting the harness generate the schemas in-process, and once against
    the files it just wrote, because those are two different claims. The second is the one
    `--schemas` exists for and the one a partner validating against the published contract makes.

    The roster comes from `source_roster()` and not from a literal, because this loop is where a
    written-down one did its damage: it replayed ten adapters out of twelve and printed the ten as
    its verdict. The count in the returned line is now the length of what was actually iterated,
    which is the only count that cannot describe a run that did not happen.
    """
    adapters = source_roster()
    total = 0
    for name in adapters:
        for extra in ([], ["--schemas", str(schema_dir)]):
            result = run([str(python), "-m", "synapse_cdm.harness",
                          "--adapter", name, "--json", *extra], cwd=outside)
            if result.returncode != 0:
                raise Failed(f"--adapter {name} {' '.join(extra)} exited {result.returncode}: "
                             f"{(result.stderr or result.stdout).strip()[-800:]}")
            report = json.loads(result.stdout)
            if report["failed"] or not report["passed"]:
                raise Failed(f"--adapter {name}: {report['passed']} passed, "
                             f"{report['failed']} failed")
            # Resolved on both sides: on macOS the venv lives under `/var/...` and the path the
            # report carries comes back as `/private/var/...`, and an unresolved comparison would
            # fail every adapter for a symlink rather than for a defect.
            replayed = pathlib.Path(report["fixtures"]).resolve()
            if not replayed.is_relative_to(python.parents[1].resolve()):
                raise Failed(f"--adapter {name} replayed {replayed}, which is not inside the "
                             "clean venv — the fixtures came from somewhere other than the wheel")
            total += report["passed"]
    return (f"{len(adapters)} adapters x 2 schema modes, {total} fixture verdicts, 0 failed")


def check_dis7_script(scripts: pathlib.Path, outside: pathlib.Path) -> str:
    """`synapse-dis7` from the clean venv, on a vector the WHEEL carries [CR-33, case A12].

    Every call goes through `run_bytes`: the decode writes JSON, the replay writes the PDU, and
    the comparison is byte for byte against the packaged octets. A failure names the step, the
    exit code and the tail of stderr, never stdout, so no PDU octet reaches the report.
    """
    tool = str(scripts / "synapse-dis7")

    def fail(step: str, result: subprocess.CompletedProcess, why: str) -> Failed:
        stderr = result.stderr.decode("utf-8", errors="replace").strip()[-800:]
        return Failed(f"synapse-dis7 {step}: {why} (exit {result.returncode})\n"
                      f"      stderr: {stderr}")

    vectors = pathlib.Path(must(run([str(scripts / "python"), "-c",
                                     "import pathlib, synapse_cdm; print(pathlib.Path("
                                     "synapse_cdm.__file__).parent / 'fixtures' / 'dis7' / "
                                     "'vectors')"], cwd=outside),
                                "locating the packaged DIS 7 vectors").strip())
    source = vectors / "equator_eastbound.dis"
    pdu = source.read_bytes()
    context = json.loads((vectors / "equator_eastbound.context.json").read_text())
    package_version = must(run([str(scripts / "python"), "-c",
                                "from synapse_cdm.version import PACKAGE_VERSION; "
                                "print(PACKAGE_VERSION)"], cwd=outside),
                           "reading the installed PACKAGE_VERSION").strip()

    result = run_bytes([tool, "--version"], cwd=outside)
    if result.returncode != 0:
        raise fail("--version", result, "did not exit 0")
    for wanted in (b"1.0.0", b"SC DIS7 SPEC 001", package_version.encode()):
        if wanted not in result.stdout:
            raise fail("--version", result, f"does not report {wanted.decode()}")

    result = run_bytes([tool, "self-test"], cwd=outside)
    if result.returncode != 0:
        raise fail("self-test", result, "did not exit 0")

    decode = [tool, "decode", "--at", context["time_context"]["instant"],
              "--basis=" + context["time_context"]["basis"], "--session", context["session"]]
    result = run_bytes(decode + ["--synthetic", "--input", str(source)], cwd=outside)
    if result.returncode != 0 or not result.stdout:
        raise fail("decode", result, "did not exit 0 with an Entity array on stdout")
    entity = outside / "dis7-entity.json"
    entity.write_bytes(result.stdout)

    result = run_bytes([tool, "replay", "--input", str(entity)], cwd=outside)
    if result.returncode != 0:
        raise fail("replay", result, "did not exit 0")
    if result.stdout != pdu:
        raise fail("replay", result, f"wrote {len(result.stdout)} octets that are not the "
                                     f"{len(pdu)} packaged ones")

    truncated = outside / "dis7-truncated.dis"
    truncated.write_bytes(pdu[:143])
    result = run_bytes(decode + ["--synthetic", "--input", str(truncated)], cwd=outside)
    if result.returncode != 3 or result.stdout != b"":
        raise fail("decode of a truncated PDU", result, "is not exit 3 with nothing on stdout")

    result = run_bytes(decode + ["--synthetic", "--live", "--input", str(source)], cwd=outside)
    if result.returncode != 2 or result.stdout != b"":
        raise fail("decode with --synthetic and --live", result,
                   "is not exit 2 with nothing on stdout")

    result = run_bytes(decode + ["--synthetic", "--input", str(outside / "dis7-absent.dis")],
                       cwd=outside)
    if result.returncode != 4 or result.stdout != b"":
        raise fail("decode of an absent file", result, "is not exit 4 with nothing on stdout")

    return (f"synapse-dis7 --version, self-test, decode and replay ({len(pdu)} octets, "
            "byte-exact), exit classes 0, 2, 3 and 4")


def check_decode_script(scripts: pathlib.Path, outside: pathlib.Path) -> str:
    """`synapse-decode` from the clean venv (2026-10-15), on the DIS 7 vector the WHEEL carries.

    The decode is held byte for byte to `synapse-dis7 decode` of the same file with the same
    context — the generic host and the adapter's own host inject the same values, so they must
    write the same octets — and the exit classes 2, 3 and 4 are each produced once. Like the DIS 7
    check, every call goes through `run_bytes` and a failure reports stderr, never stdout.
    """
    tool = str(scripts / "synapse-decode")

    def fail(step: str, result: subprocess.CompletedProcess, why: str) -> Failed:
        stderr = result.stderr.decode("utf-8", errors="replace").strip()[-800:]
        return Failed(f"synapse-decode {step}: {why} (exit {result.returncode})\n"
                      f"      stderr: {stderr}")

    vectors = pathlib.Path(must(run([str(scripts / "python"), "-c",
                                     "import pathlib, synapse_cdm; print(pathlib.Path("
                                     "synapse_cdm.__file__).parent / 'fixtures' / 'dis7' / "
                                     "'vectors')"], cwd=outside),
                                "locating the packaged DIS 7 vectors").strip())
    source = vectors / "equator_eastbound.dis"
    context = json.loads((vectors / "equator_eastbound.context.json").read_text())
    flags = ["--at", context["time_context"]["instant"],
             "--basis=" + context["time_context"]["basis"], "--session", context["session"],
             "--synthetic"]
    package_version = must(run([str(scripts / "python"), "-c",
                                "from synapse_cdm.version import PACKAGE_VERSION; "
                                "print(PACKAGE_VERSION)"], cwd=outside),
                           "reading the installed PACKAGE_VERSION").strip()

    result = run_bytes([tool, "--version"], cwd=outside)
    if result.returncode != 0 or package_version.encode() not in result.stdout:
        raise fail("--version", result, f"did not exit 0 reporting {package_version}")
    result = run_bytes([tool, "list"], cwd=outside)
    if result.returncode != 0 or not result.stdout.startswith(b"dis7 "):
        raise fail("list", result, "did not exit 0 listing dis7 first")

    decode = [tool, "decode", "--adapter", "dis7", *flags]
    result = run_bytes(decode + ["--input", str(source)], cwd=outside)
    reference = run_bytes([str(scripts / "synapse-dis7"), "decode", *flags,
                           "--input", str(source)], cwd=outside)
    if result.returncode != 0 or not result.stdout or result.stdout != reference.stdout:
        raise fail("decode", result, "did not exit 0 with the octets synapse-dis7 writes")
    decoded = len(result.stdout)

    result = run_bytes(decode + ["--input", str(source), "--sha256", "0" * 64], cwd=outside)
    if result.returncode != 3 or result.stdout != b"":
        raise fail("decode with another digest", result, "is not exit 3 with nothing on stdout")
    result = run_bytes(decode + ["--input", "https://example.invalid/a.dis"], cwd=outside)
    if result.returncode != 2 or result.stdout != b"":
        raise fail("decode of a URL", result, "is not exit 2 with nothing on stdout")
    result = run_bytes(decode + ["--input", str(outside / "decode-absent.dis")], cwd=outside)
    if result.returncode != 4 or result.stdout != b"":
        raise fail("decode of an absent file", result, "is not exit 4 with nothing on stdout")
    return (f"synapse-decode --version, list and decode ({decoded} octets equal to "
            "synapse-dis7's), exit classes 0, 2, 3 and 4")


def check_console_scripts(scripts: pathlib.Path, outside: pathlib.Path,
                          schema_dir: pathlib.Path) -> str:
    must(run([str(scripts / "cdm-harness"), "--adapter", "pntmap", "--json"], cwd=outside),
         "cdm-harness")
    must(run([str(scripts / "cdm-schemas"), "--check", "--out", str(schema_dir)], cwd=outside),
         "cdm-schemas --check")
    # `cdm-conformance` is exercised against a golden the WHEEL carries rather than against a
    # document written here: the point of the check is that the installed distribution can assess
    # an object with no repository on its path (§125), and a literal typed into this gate would
    # prove only that argparse works. The path is asked of the installed package rather than
    # assembled from `scripts`, so it is right wherever the venv put it.
    golden = must(run([str(scripts / "python"), "-c",
                       "import pathlib, synapse_cdm; print(pathlib.Path(synapse_cdm.__file__)"
                       ".parent / 'fixtures' / 'pntmap' / 'golden' / "
                       "'jamming_gulf_of_riga.cdm.json')"], cwd=outside),
                  "locating a packaged golden for cdm-conformance").strip()
    must(run([str(scripts / "cdm-conformance"), "--input", golden, "--json"], cwd=outside),
         "cdm-conformance")
    # `synapse` joined 2026-09-07 and is exercised the same way, for the same reason: the
    # conformance suite reads the fixtures AND the `malformed/` subdirectory through
    # `importlib.resources`, so a wheel that dropped either would produce a report that ran
    # nothing and still said CONFORMANT. `--require H` is the letter that fails if the malformed
    # payloads are not in the wheel, which is the packaging question this gate is here to ask.
    must(run([str(scripts / "synapse"), "conformance", "run", "--adapter", "pntmap",
              "--format", "json", "--require", "A,B,C,D,F,G,H,J,K,L"], cwd=outside),
         "synapse conformance run")
    must(run([str(scripts / "synapse"), "conformance", "list"], cwd=outside),
         "synapse conformance list")
    check_dis7_script(scripts, outside)
    check_decode_script(scripts, outside)
    return ("cdm-harness, cdm-schemas, cdm-conformance, synapse, synapse-dis7 and synapse-decode "
            "all run")


def check_slice_closure() -> str:
    """Every test module belongs to exactly one of the two lists, and both name real files.

    The lists are what decides what runs against the installed package, so a module missing from
    both is a module nobody decided about — and the default for an undecided module is that it is
    never run this way, which is the silent narrowing this repository refuses everywhere else.
    """
    on_disk = {p.name for p in (REPO / "tests").glob("test_*.py")}
    listed = set(PACKAGE_ONLY_TESTS) | set(REPO_BOUND_TESTS)
    both = set(PACKAGE_ONLY_TESTS) & set(REPO_BOUND_TESTS)
    if both:
        raise Failed(f"in both lists: {sorted(both)}")
    undecided = sorted(on_disk - listed)
    if undecided:
        raise Failed(f"test modules in neither list: {undecided}. Decide: does it judge the "
                     "package (it runs against the wheel) or the repository (it does not)?")
    gone = sorted(listed - on_disk)
    if gone:
        raise Failed(f"listed but not on disk: {gone}")
    return (f"{len(on_disk)} modules: {len(PACKAGE_ONLY_TESTS)} judge the package, "
            f"{len(REPO_BOUND_TESTS)} judge the repository")


def check_test_slice(python: pathlib.Path, outside: pathlib.Path) -> str:
    """The package-only half of the suite, against the installed package.

    `-o pythonpath=` empties the setting `pytest.ini` uses to put `packages/cdm` on the path. That
    override is the whole point of the check and it is also its most fragile part, so a planted
    module asserts the import actually came from the venv — without it a green slice here could be
    the source tree passing under a different name.
    """
    planted = outside / "test_zzz_the_package_under_test_is_the_installed_one.py"
    planted.write_text(
        "import pathlib, sys, synapse_cdm\n"
        "def test_the_import_came_from_the_installed_wheel():\n"
        "    where = pathlib.Path(synapse_cdm.__file__).resolve()\n"
        "    assert 'site-packages' in where.parts, (\n"
        "        f'synapse_cdm was imported from {where}; the slice would be judging a source '\n"
        "        'tree while claiming to judge the wheel')\n"
    )
    targets = [str(REPO / "tests" / name) for name in PACKAGE_ONLY_TESTS] + [str(planted)]
    result = run([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider",
                  "-o", "pythonpath=", "-o", "addopts=", *targets], cwd=outside)
    tail = (result.stdout or result.stderr).strip().splitlines()[-1:] or [""]
    if result.returncode != 0:
        raise Failed(f"the slice failed: {tail[0]}\n{result.stdout[-3000:]}")
    return f"{len(PACKAGE_ONLY_TESTS)} modules + the plant: {tail[0]}"


# ------------------------------------------------------------------------------ the runner


def gate(source: pathlib.Path, workdir: pathlib.Path, *, label: str,
         slice_tests: bool = True, built: dict | None = None) -> Gate:
    """`built` is filled in with the artefacts this run judged, for `--export-dist`.

    Handed in rather than returned, because the caller needs the paths even when a later check
    fails: an export must be able to say "these are the bytes that were refused".
    """
    result = Gate(label)
    builder_scripts = make_venv(workdir / "builder")
    must(run([str(builder_scripts / "python"), "-m", "pip", "install", "-q",
              "--disable-pip-version-check", "build"]), "pip install build")

    dist = workdir / "dist"
    built = built if built is not None else {}
    if not result.check("build", lambda: _build_into(built, source, dist, builder_scripts)):
        for name in ("closure", "manifest", "licences", "prose", "install", "metadata",
                     "import", "resources", "schemas", "harness", "scripts", "slice"):
            result.skip(name, "the distribution did not build")
        return result

    wheel = built["wheel"]
    result.check("closure", check_slice_closure)
    result.check("manifest", lambda: check_manifest(wheel))
    result.check("licences", lambda: check_licences(wheel))
    result.check("prose", lambda: check_no_repo_paths(wheel))

    clean = workdir / "clean"
    scripts = make_venv(clean)
    python = scripts / "python"
    outside = workdir / "outside"
    outside.mkdir(exist_ok=True)
    schema_dir = workdir / "schemas"

    installed = result.check("install", lambda: _install(python, wheel))
    if not installed:
        for name in ("metadata", "import", "resources", "schemas", "harness", "scripts", "slice"):
            result.skip(name, "the wheel did not install")
        return result

    result.check("metadata", lambda: check_metadata(python, outside))
    if not result.check("import", lambda: check_import(python, outside, clean)):
        for name in ("resources", "schemas", "harness", "scripts", "slice"):
            result.skip(name, "the package did not import from the install")
        return result

    result.check("resources", lambda: check_resources(python, outside))
    schemas_ok = result.check("schemas", lambda: check_schemas(python, outside, schema_dir))
    result.check("harness", lambda: check_harness(python, outside, schema_dir))
    if schemas_ok:
        result.check("scripts", lambda: check_console_scripts(scripts, outside, schema_dir))
    else:
        result.skip("scripts", "the schemas were not written, so cdm-schemas --check has no input")

    if slice_tests:
        must(run([str(python), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                  "pytest"]), "pip install pytest")
        result.check("slice", lambda: check_test_slice(python, outside))
    else:
        result.skip("slice", "not run in this mode")
    return result


def _build_into(store: dict, source: pathlib.Path, dist: pathlib.Path,
                builder: pathlib.Path) -> str:
    wheel, sdist = build_distribution(source, dist, builder)
    store["wheel"], store["sdist"] = wheel, sdist
    return f"{wheel.name} ({wheel.stat().st_size // 1024} KiB) and {sdist.name}"


def _install(python: pathlib.Path, wheel: pathlib.Path) -> str:
    must(run([str(python), "-m", "pip", "install", "-q", "--disable-pip-version-check",
              str(wheel)]), "pip install the wheel")
    return "into a venv with nothing of this repository on its path"


def mutated_source(workdir: pathlib.Path) -> pathlib.Path:
    """A copy of the distribution with `package-data` emptied: the code, none of the fixtures.

    This is the 72-file defect in its worst form and it is the one shape a partner could never
    diagnose — the package imports, the models work, and the harness reports that it found no
    fixtures for an adapter it can name. The `tests/` half of this repository would not notice:
    `pytest.ini` points it at the source tree.
    """
    target = workdir / "mutant"
    shutil.copytree(DIST_SRC, target, ignore=shutil.ignore_patterns(
        "__pycache__", "*.egg-info", "build", "dist"))
    pyproject = target / "pyproject.toml"
    text = pyproject.read_text()
    # RE-ANCHORED 2026-09-06, and the re-anchor is what this refusal asks for rather than a
    # repair of it. The block gained `registry/**/*` when ADR 0004 put the machine-readable
    # runtime registries under `synapse_cdm/registry/`, so the three-glob form below is the
    # current block and the two-glob form this read until then would silently stop mutating.
    # The mutation itself is unchanged: package-data emptied, the code with none of its data.
    marker = ("[tool.setuptools.package-data]\nsynapse_cdm = [\n    \"fixtures/**/*\",\n"
              "    \"registry/**/*\",\n    \"*.md\",\n]")
    if marker not in text:
        raise SystemExit("gates/wheel_install.py: the package-data block this mutation edits has "
                         "been reworded. Re-anchor the mutation deliberately — a mutation that "
                         "silently stops mutating is a gate that stops being checked")
    pyproject.write_text(text.replace(marker, "[tool.setuptools.package-data]\nsynapse_cdm = []"))
    return target


def export_dist(built: dict, destination: pathlib.Path) -> str:
    """Copy the artefacts this gate JUDGED to `destination`, and print their digests.

    WHY THIS EXISTS, AND WHY THE WORKFLOW DOES NOT BUILD ITS OWN
    -----------------------------------------------------------
    `.github/workflows/publish.yml` has to publish the bytes these 13 checks passed, and the
    obvious arrangement — the workflow runs `python -m build`, then runs this gate — does not
    achieve that. This gate builds its own distribution, so that arrangement produces TWO builds,
    and two builds of one tree are not the same file:

        build 1  synapse_cdm-1.0.0-py3-none-any.whl  7fced22ebf9de490...
        build 2  synapse_cdm-1.0.0-py3-none-any.whl  5e0a8ecf02adf550...

    The payloads are byte-identical — unzipped, the two trees `diff -r` clean. What differs is the
    embedded timestamps on the entries the build itself generates (`.dist-info/METADATA`, `WHEEL`,
    `RECORD`, and the gzip header of the sdist), and a zip stores those to a two-second resolution,
    so two builds seconds apart differ. Nothing is wrong; wheels are simply not reproducible here.

    That is enough to break the claim. A gate that passes build 1 while build 2 is uploaded has
    checked a file that nobody will ever install, and the difference between the two is exactly the
    metadata a consumer verifies. So there is ONE build: this one, and the workflow publishes what
    it hands over.

    THE GUARD
    ---------
    `--mutation-check` deliberately builds a second, broken distribution with `package-data`
    emptied — a 559 KiB wheel with no fixtures in it. Exporting THAT would hand the publish job a
    distribution this gate exists to refuse. Structurally it cannot happen: the export reads the
    dict the non-mutant run filled. Structure is not a check, so the fixture assertion below is,
    because "the export is wired to the right dict" is precisely the kind of thing that stays true
    until someone refactors the runner.
    """
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(built["wheel"]) as archive:
        fixtures = [n for n in archive.namelist() if "/fixtures/" in n and not n.endswith("/")]
    if not fixtures:
        raise Failed(
            f"refusing to export {built['wheel'].name}: it carries no fixture files at all. That "
            "is the shape of the wheel --mutation-check builds ON PURPOSE, so either the export is "
            "reading the mutant's artefacts or the real build has developed the defect this gate "
            "was written for. Either way it must not reach an index")
    lines = []
    for path in (built["sdist"], built["wheel"]):
        shutil.copy2(path, destination / path.name)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"  {digest}  {path.name}")
    return (f"exported to {destination} — {len(fixtures)} fixture files in the wheel\n"
            + "\n".join(lines))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mutation-check", action="store_true",
                        help="also build a wheel with no fixtures in it and require this gate "
                             "to refuse it")
    parser.add_argument("--keep", action="store_true",
                        help="do not delete the working directory (for inspection)")
    parser.add_argument("--export-dist", metavar="DIR", default=None,
                        help="copy the sdist and wheel THIS RUN judged into DIR, and print their "
                             "SHA-256 digests. Only on a run with no failures — see export_dist()")
    args = parser.parse_args(argv)

    workdir = pathlib.Path(tempfile.mkdtemp(prefix="cdm-wheel-gate-"))
    status = 0
    try:
        built: dict[str, pathlib.Path] = {}
        real = gate(DIST_SRC, workdir / "real", label="the wheel built from packages/cdm",
                    built=built)
        print(real.render())
        status = 1 if real.failed else 0

        if args.export_dist:
            # Refused on a failing run, and refused LOUDLY. An export that quietly produced
            # nothing would leave the publish job with an empty artefact directory and a message
            # about that instead of about the checks that failed here.
            if real.failed:
                print(f"\nnot exporting: {real.failed} of this run's checks failed, and the "
                      "artefact a gate refused must not be the artefact a workflow uploads")
                status = 1
            else:
                try:
                    print("\n" + export_dist(built, pathlib.Path(args.export_dist)))
                except Failed as refusal:
                    print(f"\nexport refused: {refusal}")
                    status = 1

        if args.mutation_check:
            print()
            mutant = gate(mutated_source(workdir), workdir / "mutant",
                          label="MUTATION: the same wheel with package-data emptied",
                          slice_tests=False)
            print(mutant.render())
            expected = {"manifest", "resources", "harness"}
            actually_failed = {n for n, verdict, _ in mutant.results if verdict == "FAIL"}
            print()
            if not expected <= actually_failed:
                print("MUTATION NOT CAUGHT: a wheel carrying no fixtures at all was accepted by "
                      f"{sorted(expected - actually_failed)}. Those checks are decoration until "
                      "they can refuse this.")
                status = 1
            else:
                print(f"mutation caught: {sorted(actually_failed)} refused the fixture-less "
                      "wheel, so this gate can fail")
    finally:
        if args.keep:
            print(f"\nworking directory kept at {workdir}")
        else:
            shutil.rmtree(workdir, ignore_errors=True)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
