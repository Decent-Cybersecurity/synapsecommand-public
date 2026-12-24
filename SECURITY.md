# Security policy

**This document covers the `synapse-cdm` distribution and this repository.** It is the
repository-level policy `spec/governance/SECURITY-REPORTING.md` records as outstanding work; that
document's own scope — reports about the SC-OES specification's text — is narrower, and it stays
where it is.

Dated 2026-09-08. Every reading in the controls table below was taken on that date and the command
that took it is named beside it.

## Supported versions

| version | supported | what that means |
|---|---|---|
| `2.x` | **yes** | the current line. Security fixes are made here and released from here. |
| `1.x` | **no** | superseded by 2.0.0. No security fix will be backported to a 1.x release. |

**This is a statement about RELEASES, not about data.** A 1.x *reader* is not abandoned by the
above: `version.compatible()` decides by direction and by frozen evidence — a current reader
accepts an older object of the same major that the frozen schemas show validating — and
`RELEASE_NOTES.md`'s 2.0.0 notes set out what a 1.x consumer must do about the two keys that made
that release a major. Support is about which distribution receives a fix; compatibility is about
which objects a reader may accept, and the two are deliberately different questions.

`PACKAGE_VERSION` and the CDM's `SCHEMA_VERSION` are separate axes and both appear in
`VERSIONING.md`'s table with the line each is declared on. The supported line above is the
PACKAGE's.

## Reporting a vulnerability

**Use GitHub's private vulnerability reporting.** Open
<https://github.com/Decent-Cybersecurity/synapsecommand-public/security/advisories/new> and file a
draft advisory. It is private to you and to the maintainers, it is the channel this repository
monitors, and it is the path to a CVE: a draft advisory becomes a published GHSA, and a GHSA is
where a CVE identifier is requested and attached.

**If you cannot use it, write to `security@decentcybersecurity.eu`.** The mailbox is monitored by
Decent Cybersecurity. It is a second channel and not the preferred one, because an email thread
has no shared state with the advisory a fix eventually needs.

> **MUST NOT: do not report a vulnerability through a public GitHub Issue, a pull request, a
> discussion, or any other public channel.** A public report is a disclosure, made before anyone
> has had the chance to fix what it discloses, and it cannot be taken back.

No personal address is published here, deliberately. A named individual's mailbox is a channel
that stops working when that individual does, and a reporter has no way to find out that it has.

### What to expect, and what these figures are

| | target | what it is |
|---|---|---|
| acknowledgement | **5 business days** | a human has read the report and says so |
| coordinated disclosure | **90 calendar days** from the initial report | the default embargo |

**These are targets and not guarantees.** They say what Decent Cybersecurity aims at; they are not
a contractual commitment and a reporter should not plan on the assumption that they are.

- Disclosure may happen **earlier** by agreement, when a fix is ready and both sides are content.
- The date may be **extended** by mutual agreement where an issue is genuinely complex.
- A vulnerability that is **actively exploited**, or exceptionally high-risk, may need an
  accelerated process — including release before a fix is complete, where warning is the better
  protection.
- Decent Cybersecurity will keep the reporter informed of material status changes where
  practicable.

### What a report should contain

Guidance, not a requirement — a report missing any of it is still worth making.

- The file and line, or the document and clause.
- What an adversary gains, and what they need in order to gain it.
- A concrete case: an input, and the wrong behaviour it produces.
- Which released version, or which commit, you observed it on.

## Scope

**In scope.**

- The `synapse-cdm` distribution published on PyPI, and the code in `packages/cdm/`.
  (2026-10-11: the separate distribution `synapse-link16-bridge` under `packages/link16_bridge/`
  is outside this policy's package scope, and it has no security policy of its own in this
  release.) (2026-10-25: the separate distribution `synapse-hla` under `packages/hla/` is outside
  this policy's package scope as well, and it has no security policy of its own in this release.)
- The adapters: a payload that makes one crash, hang, consume unbounded memory, or emit a CDM
  object that misrepresents its source.
- The bounds and refusals this repository publishes as active — an input larger than a declared
  `max_input_bytes` that is accepted anyway, a conformance check that passes where it should fail.
- This repository's own workflows under `.github/workflows/`, and the artefacts they produce:
  the wheel, the sdist, the generated schemas, the manifests, the evidence records.
- A published claim that overstates what this repository does. A document asserting an assurance
  the code does not provide is a security defect in the document.

**Out of scope, each with the reason.**

- **The content of the third-party standards this repository pins.** A defect in EUROCONTROL's,
  NATO's or MISB's own specification belongs to its publisher. A defect in this repository's
  *implementation* of one is in scope, and so is a transcription that says something the
  document does not.
- **The documentation site's hosting**, and anything belonging to GitHub Pages.
- **PyPI and GitHub platform issues.** Report those to PyPI and to GitHub.
- **A finding that requires the operator to load a hostile adapter.** `load_adapter` accepts
  `module:ClassName` and imports it (`packages/cdm/synapse_cdm/adapter.py:671`). Choosing which
  module to import is the operator's trust decision, and code an operator has decided to import
  runs with the operator's privileges by construction. An adapter *shipped in this repository*
  behaving badly is in scope; the mechanism that lets an operator load their own is not.
- **A `.parsed.json` twin larger than the adapter's declared `max_input_bytes`.** The bound is on
  the octets an adapter is handed. A caller holding a parsed document has already done the parse
  the bound exists to prevent — see `docs/docs/security/parser-safety.mdx`, which states this as
  a rule rather than leaving it to be inferred.

## Telemetry: none

**The package makes no network call.** No telemetry, no licence check, no remote registry lookup,
no update ping, no error reporting. An adapter that needs data from a network is handed it as a
payload by its caller, who is the party entitled to decide what to connect to.

This is not an assurance offered on trust. `tests/test_cdm_no_network.py` proves it twice: it
sweeps every module under `synapse_cdm` for an import of any networking module — the syntax tree,
so an import inside a function body is caught as well as one at the top — and then it takes
`socket.socket` away and runs the conformance suite over all thirty-six adapters underneath, which
exits 0 with no socket obtainable in the process.

What that test does **not** claim: that no dependency of this package opens a socket. `pydantic`
is a dependency and is not audited by it. The claim is about this package's own code.

## Controls

Every row is a reading taken with the command beside it, and every row is either active or says
in words what is not. Rounds P5 and P6 both took readings on 2026-09-08; where a P5 row was
overtaken by a P6 settings act the superseded reading is kept inside the row, dated, rather than
replaced — this record is append-only in tense.

| control | state | reading |
|---|---|---|
| GitHub secret scanning | **active** | `gh api repos/Decent-Cybersecurity/synapsecommand-public --jq .security_and_analysis` → `secret_scanning: enabled` |
| Secret-scanning push protection | **active** | same call → `secret_scanning_push_protection: enabled` |
| Private vulnerability reporting | **active** | `gh api .../private-vulnerability-reporting` → `{"enabled": true}` |
| Secret scanning in CI (gitleaks) | **active** | `.github/workflows/ci.yml`, job `secrets`: gitleaks 8.30.1, pinned by the release artefact's SHA-256, `--redact`, over `--all` history at `fetch-depth: 0` |
| No secret in the repository's history | **active** | **Re-taken 2026-09-08 (round P6): 247 commits scanned over full history and 8 over the arc, no leaks found either way.** The P5 figures below are kept: `gitleaks git . --redact --config .gitleaks.toml` → 246 commits scanned, no leaks found; `--log-opts "origin/main..HEAD"` over the SOIF Part 1 arc, taken at round P5's commit `e37cf20`, the SEVENTH of the arc → 7 commits scanned, no leaks found. **Neither figure is a constant and this row does not pretend otherwise**: the arc grows by one per round and full history by one per commit, so "the commit this row ships in" — P5's wording — was true of P5's commit and is re-anchored here to that commit by name. Both counts are gitleaks 8.30.1's own; see `.gitleaks.toml`'s header for why they are not `git rev-list` counts (which read 246 and 8). |
| Input bounds on every adapter | **active** | all fourteen declare `capabilities.limits.max_input_bytes` with its basis; enforced in `Adapter.__init_subclass__` before decode; conformance check O is required in CI |
| Parser-safety policy | **active** | `docs/docs/security/parser-safety.mdx`, with the audit of all fourteen |
| Resource isolation of the conformance worker | **active** | **With a stated limit (audit remediation F06, 2026-09-20).** Checks H and N run in a spawned subprocess with an enforced per-case deadline, a kill escalation, an output cap and a restart cap on every platform (`tests/test_cdm_parser_isolation.py`). The memory/CPU envelope of that worker (`suite.ResourceLimits`, `--memory-limit-bytes`, `--cpu-limit-seconds`, applied as `RLIMIT_AS`/`RLIMIT_CPU`) is **Linux-only**: macOS refuses a finite `RLIMIT_AS` with `EINVAL` and accepts but does not enforce `RLIMIT_CPU` (measured 2026-09-20 on 26.5.2 / CPython 3.14.7), and Windows has no `resource` module. An explicit request the platform cannot enforce is refused up front — `UnsupportedResourceLimit`, exit 2 — never applied as a best effort; `tests/test_cdm_resource_envelope.py` asserts the enforcement on Linux and the refusal elsewhere. The worker is not a sandbox: no seccomp, namespace, filesystem or network restriction. `docs/docs/security/deployment-envelope.mdx` is the layer-by-layer statement. |
| Streaming input | **not provided** | none exists, and none is advertised. `to_cdm` takes one complete payload inside `max_input_bytes`; chunk framing, partial messages and reassembly are not implemented and backpressure is not applicable, in those words in conformance check M (`suite.STREAMING_STATUS`), which is `SKIP` with `declared_inapplicable: true` for all fourteen and never `PASS`. `docs/docs/security/deployment-envelope.mdx` §4. |
| Verification of the `integrity` block | **not provided** | the `integrity` field on every CDM object is a data container for a signature this package does not make and does not verify; nothing outside `models.py` reads or sets it (`tests/test_cdm_resource_envelope.py` walks the syntax trees), and a record carrying a block is exactly as verified as one carrying none. The signing row below records why none exists. |
| Signed commits | **active** | every commit on the SOIF Part 1 branch is `git commit -s -S`; DCO sign-off is the repository's policy, recorded in `CONTRIBUTING.md` |
| Dependabot alerts and the dependency graph | **active** | `gh api .../vulnerability-alerts` → HTTP 204 (a 404 with "Vulnerability alerts are disabled" is the off state, and is what this call returned before round P6 enabled it at 2026-09-08T09:10:04Z); `gh api .../dependency-graph/sbom` → HTTP 200, SPDX-2.3, 1232 packages, where it was 404 before |
| Dependabot security updates | **active** | **Corrected 2026-09-08 (round P6).** The reading below this sentence was taken on 2026-09-08 in round P5 and was true then: `dependabot_security_updates: disabled`, with "Dependency scanning, `pip-audit`, CodeQL and SBOMs are the next round's subject, and none of them is claimed here." Round P6 is that round. `gh api -X PUT .../automated-security-fixes` at 2026-09-08T09:10:04Z; `gh api .../automated-security-fixes` now → `{"enabled": true, "paused": false}` and `.security_and_analysis` now → `dependabot_security_updates: enabled`. |
| Dependabot version updates | **active** | `.github/dependabot.yml`: `pip` in `/packages/cdm`, `github-actions` in `/`, `npm` in `/docs`, weekly, minor and patch grouped per ecosystem, majors ungrouped |
| Dependency review on pull requests | **active** | **With a stated limit.** `.github/workflows/dependency-review.yml`, `fail-on-severity: high`, no `allow-ghsas`. **It exercises only on pull requests**, and the SOIF campaign pushes directly — so the layer that covers the dependency set on every push is the `pip-audit` row below. **Corrected 2026-09-16: that sentence named one row where two exist.** `pip-audit` is Python-only; the layer that covers `docs/package-lock.json` on every push is the npm audit row after it, which this table lacked until this date. `docs/docs/security/supply-chain.mdx` §2 says which green means what. |
| Python dependency audit | **active** | `.github/workflows/ci.yml`, job `supply-chain`: `pip-audit --strict` twice — over the installed environment, and over the wheel's own `pip freeze` closure in a clean venv. Locally, `.venv/bin/pip-audit --strict` → *No known vulnerabilities found*, 0 findings, 2026-09-08. |
| npm dependency audit over `docs/` | **active** | `.github/workflows/ci.yml`, job `docs-audit`, on every push since round PB (2026-09-08): `npm ci --prefix docs` from the committed lock, `npm audit --prefix docs --audit-level=high` verbatim for the log, then a step that reads `npm audit --json` and fails on any high or critical ADVISORY that is not excepted — the allowlist derived from `security/exceptions/` by the same `gates/codeql_gate.py --emit-pip-audit-ignores` the `supply-chain` job uses, never typed into the workflow — and last `npm --prefix docs run ci`, so a lock that clears an advisory and breaks the site is not green. **Absent from this table until 2026-09-16**, although both `image-size` exception files named the job as their enforcing mitigation. Reading, 2026-09-16, taken with the job's own steps over the committed lock: `advisories: 1; excepted and present: []; excepted and absent: []`, `OK` — the one is `GHSA-w5hq-g745-h8pq` (`uuid`, moderate, reachable only through `webpack-dev-server`, which no build uses), below the floor; `npm audit --json` → high 0, critical 0, moderate 17, sixteen of which are dependents inheriting that one advisory. **Reading, 2026-09-17, after `uuid` took the seventh floor in the row below:** `advisories: 0; excepted and present: []; excepted and absent: []`, `OK`; `npm audit --json` → high 0, critical 0, moderate 0, total 0; `npm audit --audit-level=high` exits 0 on `found 0 vulnerabilities` — the first reading of this job over a lock with nothing to report at any severity. **Reading, 2026-10-05, on the DIS 7 arc, with the job's own steps over the committed lock.** Before the three floors of that date the enforcing step read `advisories: 8` and five BLOCKING high advisories, all published after the 2026-09-17 reading: `GHSA-6j4f-fj2g-mc7p` and `GHSA-qhr7-859c-m2p7` (`brace-expansion`), `GHSA-ch52-4w7c-c8xp` (`http-cache-semantics`), `GHSA-6h2x-m376-mqjq` (`joi`) and `GHSA-vfj7-8cjw-p6xm` (`braces`). After them, with `braces`'s exception in force: `advisories: 3; excepted and present: ['GHSA-vfj7-8cjw-p6xm']; excepted and absent: []`, `OK` — the two others are `fast-uri`'s `GHSA-hrr3-gc8f-f4qj`, moderate, and `serialize-javascript`'s `GHSA-gfhx-hw2g-v5hg`, low, both below the floor. **Reading, 2026-10-06, on the release commit `12f0a3e88277f0ef35c2ad5a0a36617251724249`, with the job's own steps over the committed lock.** Before the four floors of that date the enforcing step read `advisories: 9; excepted and present: ['GHSA-vfj7-8cjw-p6xm']` and five BLOCKING advisories, all reviewed into the GitHub advisory database between 2026-10-05T22:49Z and 2026-10-05T23:31Z, after the 2026-10-05 reading: `GHSA-85c8-ppgw-ccpr` and `GHSA-5gmw-xhrv-c9v3` (`tinypool`, critical), `GHSA-jqcg-44mw-7w3h` (`proxy-addr`, critical), `GHSA-vc2v-76pw-4v95` (`compression`, high) and `GHSA-68fv-2mgg-jv7q` (`source-map-js`, high). After them, with `braces`'s exception in force: `advisories: 4; excepted and present: ['GHSA-vfj7-8cjw-p6xm']; excepted and absent: []`, `OK` — the three others are `fast-uri`'s `GHSA-hrr3-gc8f-f4qj` and `postcss-selector-parser`'s `GHSA-rj75-hqrm-r3gf`, both moderate, and `serialize-javascript`'s `GHSA-gfhx-hw2g-v5hg`, low, all below the floor; `npm audit --json` → critical 0, high 28, every one of them `braces`'s excepted advisory or a dependent inheriting it, moderate 14, low 1. |
| Pinned floors on transitive npm dependencies of `docs/` | **active** | `docs/package.json`, `overrides`: fifteen entries — `brace-expansion ^1.1.20`, `compression ^1.8.2`, `fast-uri ^3.1.8`, `http-cache-semantics ^4.3.0`, `image-size ^2.0.4`, `joi ^17.13.7`, `js-yaml ^4.3.2`, `proxy-addr ^2.0.8`, `qs ^6.16.0`, `serialize-javascript ^7.1.2`, `shell-quote ^1.11.0`, `source-map-js ^1.2.2`, `svgo ^3.3.5`, `tinypool ^2.1.2`, `uuid ^11.1.1`. **Fifteen since 2026-10-06, in the dependency unit after the 3.2.0 witness commit; this row said fourteen entries until then.** `shell-quote` joined for the critical advisory `GHSA-pqg4-j6r4-53mv` (`shell-quote` `>= 1.8.4, < 1.11.0`, first patched version 1.11.0), which the GitHub advisory database published on 2026-10-06 after the release reading, in a package reachable only through `webpack-dev-server`'s `launch-editor` under `@docusaurus/*@3.10.2` — the floor at the first patched version, which the lock resolves to 1.12.0; the pending section's dependency records of 2026-10-06 in `packages/cdm/synapse_cdm/MIGRATIONS.md` carry its rationale. **Two floors raised on the same day, the count unchanged by them:** `fast-uri` from `^3.1.7` to `^3.1.8` and `serialize-javascript` from `^7.1.1` to `^7.1.2`, Dependabot's #13 and #12 landed by hand, for `fast-uri`'s moderate `GHSA-hrr3-gc8f-f4qj` and `serialize-javascript`'s low `GHSA-gfhx-hw2g-v5hg`, the two below-the-floor advisories the readings in the row above had reported since 2026-10-05; each new floor is the first patched version, and the lock moves those two packages and nothing else for them. **Fourteen since 2026-10-06; this row said ten entries until then.** `compression`, `proxy-addr`, `source-map-js` and `tinypool` joined that day, one commit after the 3.2.0 release commit, for the five high or critical advisories the `docs-audit` job named on that commit — `GHSA-vc2v-76pw-4v95` (`compression`), `GHSA-jqcg-44mw-7w3h` (`proxy-addr`), `GHSA-68fv-2mgg-jv7q` (`source-map-js`), `GHSA-85c8-ppgw-ccpr` and `GHSA-5gmw-xhrv-c9v3` (`tinypool`), each with a fixed version and each in a package reachable only under `@docusaurus/*@3.10.2` — each floor at the lowest version that clears its advisories; `tinypool ^2.1.2` is a major above the `^1.0.2` `@docusaurus/core` declares, and the site builds with it. **Ten since 2026-10-05; this row said seven entries until then.** `brace-expansion`, `http-cache-semantics` and `joi` joined that day for the four high advisories the `docs-audit` job named with a fixed version — `GHSA-6j4f-fj2g-mc7p` and `GHSA-qhr7-859c-m2p7` (`brace-expansion`), `GHSA-ch52-4w7c-c8xp` (`http-cache-semantics`) and `GHSA-6h2x-m376-mqjq` (`joi`), each in a package reachable only under `@docusaurus/*@3.10.2` — each floor at the lowest version that clears its advisories; the fifth high advisory of that reading, `braces`'s, has no fixed version and is the exception in the exceptions row below. Of the seven before them, `fast-uri`, `image-size`, `js-yaml`, `qs`, `serialize-javascript` and `svgo` are each the repair for a high npm advisory in a package reachable only under `@docusaurus/*@3.10.2`, the newest Docusaurus there is, so no bump of a direct dependency reaches it, and `uuid` (2026-09-17; this row said six entries until then) the same repair for the one moderate advisory the reading above left standing, `GHSA-w5hq-g745-h8pq`, whose first patched version, 11.1.1, `sockjs` 0.3.24's `^8.3.2` could never resolve — the "no fix" every earlier reading reported was npm's `fixAvailable: false` over the tree, not the registry, where 11.1.1 has existed since 2026-04-29. Overrides and never `npm audit fix`, which downgraded `qs` into its vulnerable range when it was tried; the rationale for each pin is dated in `packages/cdm/synapse_cdm/MIGRATIONS.md` (rounds PB and PD for `fast-uri`, `js-yaml`, `qs`, `serialize-javascript` and `svgo`, the audit's npm records of 2026-09-16 for `image-size` and of 2026-09-17 for `uuid`, the pending section's record of 2026-10-05 for `brace-expansion`, `http-cache-semantics` and `joi` — the 3.2.0 section since the release, corrected 2026-10-06 — and that section's record of 2026-10-06 for `compression`, `proxy-addr`, `source-map-js` and `tinypool`). The row above is what proves each pin holds: a floor that regresses is an advisory that job fails on — or, for `uuid` alone, one it reports and does not fail on, since the job's floor is npm's severity label and `uuid`'s is moderate; `tests/test_cdm_security_policy.py` holds every entry of the block to this row, so a pin this row does not name is red. |
| CodeQL, with a gate that fails the build | **active** | `.github/workflows/codeql.yml`, advanced setup, `security-extended`, matrix `python` and `javascript-typescript`, weekly schedule; `gh api .../code-scanning/default-setup` → `not-configured`, which is what advanced setup requires. `gates/codeql_gate.py` reads the SARIF the run produced and exits non-zero on any finding at `security-severity >= 7.0` — M's ruling of 2026-09-07: HIGH and CRITICAL block, and a 9.0 threshold must not mean 7.0–8.9 is ignored. **No real analysis has been read yet**: the first run is round P7's to record. **Read 2026-09-08 (round P7's Act 0), and this row is the record it promised.** The first run, 34212170555 on `c52e496`, was RED: four findings at or above the 7.0 threshold — one `py/incomplete-url-substring-sanitization` (7.8) and three in `docs/scripts/` (`js/incomplete-sanitization` x2 at 7.8, `js/file-system-race` at 7.7). None was in the shipped package. Round PC fixed all four at their sites and wrote no exception; the run on PC's commit `e540de8`, 34220573582, is GREEN. `security/exceptions/` still holds zero exception files. **Corrected 2026-09-16: it did not stay that way, and this sentence stood while it was false.** Round PB wrote two files into it later on 2026-09-08 — `image-size`'s two npm advisories, neither of them a CodeQL finding — and the audit of 2026-09-16 deleted them on their own removal trigger; the exceptions row below carries the dated history. No CodeQL finding has ever been excepted. The gate is now also a stage of the release pipeline itself (`.github/workflows/publish.yml`, job `gate`), where a commit with NO analysis is a failure and not a pass. |
| SBOM, two formats | **active** | **Corrected 2026-09-16.** The reading below this sentence was taken in round P6 and named `rc-build.yml`, whose SBOMs were then syft over the wheel file — the shape round PS (2026-09-08) read as one SPDX package and zero CycloneDX components. The ACTIVE control is `.github/workflows/publish.yml`, job `build`: syft (SPDX-JSON and CycloneDX-JSON) over the clean-install venv created from the gated wheel, `cyclonedx-py environment` over the same venv as a cross-check, and four refusals — an empty SPDX document, an empty CycloneDX document, no `synapse-cdm` entry, a version that is not `PACKAGE_VERSION`. Both SBOMs are attached to the Release and attested: the v2.1.2 assets are `synapse_cdm.spdx.json` (110 994 bytes) and `synapse_cdm.cdx.json` (69 254 bytes); re-read 2026-09-17 off the v2.2.0 Release, the two assets carry the same names at the same sizes, 110 994 and 69 254 bytes, with digests `759d2272…` and `af4de5f3…` that `releases/witness/2.2.0.json` records; re-read 2026-09-20 off the v3.0.1 Release, again the same names at the same sizes, 110 994 and 69 254 bytes, with digests `6cee32b1…` and `2cfb3088…` that `releases/witness/3.0.1.json` — the pipeline's own record — records. `rc-build.yml`'s `build` job takes the same subject since 2026-09-16. The P6 reading, kept: `.github/workflows/rc-build.yml`, job `build`: syft over the gated wheel producing SPDX-JSON and CycloneDX-JSON, plus `cyclonedx-py environment` as a cross-check. Both are workflow artefacts and both are attested. |
| Build attestation, no long-lived key | **active** | `.github/workflows/rc-build.yml`, job `attest`: `actions/attest-build-provenance` (Sigstore, OIDC) over the wheel, the sdist and both SBOMs, then `gh attestation verify` on each as the proof. `id-token: write` and `attestations: write` are on that job and nowhere else in the repository; there is no signing key anywhere. **Not yet exercised on GitHub** — `rc-build.yml` is `workflow_dispatch` and its first run is round P7's Act 0. **CORRECTED 2026-09-08 (round P7): that run cannot happen yet, and the reason is structural rather than an omission.** GitHub refuses to dispatch a workflow whose file is not on the DEFAULT branch, and `rc-build.yml` exists only on `soif/1.0` — `gh workflow run rc-build.yml` answers `HTTP 404: workflow rc-build.yml not found on the default branch`. A workflow registers by RUNNING, and a `workflow_dispatch`-only workflow off the default branch can never get a first run. So its first dispatch is a POST-RELEASE reading, after the release round fast-forwards `main`. What IS exercised, on M's ruling of 2026-09-08: the attestation stage moved into `publish.yml` as the `attest` job, which a branch dispatch DOES reach because `publish.yml` is already on `main` — baseline dispatch 34220688516, green. `id-token: write` and `attestations: write` are on that job alone. **Corrected 2026-09-16: two sentences in this row overstate the grant by one job.** "On that job and nowhere else in the repository" (of `rc-build.yml`'s `attest`) and "on that job alone" (of `publish.yml`'s `attest`) are both false for `id-token: write`. `attestations: write` is on the two `attest` jobs (`rc-build.yml`, `publish.yml`) and nowhere else; `id-token: write` is on those two and on `publish.yml`'s `publish` job, which mints the PyPI Trusted Publishing token with it. `tests/test_cdm_security_policy.py` derives the holders from the workflows and requires this row to name each one. |
| Documented, time-bounded security exceptions | **active** | `security/exceptions/` with `schema.json`, a README and **zero exception files today**. **Corrected 2026-12-24: from 2026-10-05 until that date this row read "one exception file today"**, `GHSA-vfj7-8cjw-p6xm.json`: `braces`'s high npm advisory, a stack-exhaustion denial of service in a build-time dependency of the documentation site, with no fixed version, `created` 2026-10-05, `expiry` 2026-12-04, granted on the maintainer's ruling of 2026-10-05. The file is DELETED, on neither of the two events its `upstream_status` foresaw (a `braces` release carrying a fix, or a lock in which nothing depends on `braces`): **GitHub withdrew the advisory.** `gh api /advisories/GHSA-vfj7-8cjw-p6xm`, read on 2026-12-24, gives `withdrawn_at` 2026-10-23T12:53:02Z and the reason that it is not a practically exploitable vulnerability, and `npm audit` over the committed lock, which still holds `braces` 3.0.3, no longer reports it, so the finding the file excepted does not exist. Nothing in the tree watches the advisory database, so the file outlived the withdrawal by two months; what surfaced it was the suite, red on the `expiry` from 2026-12-05, which is the backstop doing its work. **Corrected 2026-10-05: until that date this row read "zero exception files today", true from 2026-09-16; what follows is the row's record up to that date, kept as it stood.** **Corrected 2026-09-16: that "today" was the morning of 2026-09-08, and the sentence was false by the evening.** Round PB wrote two files the same day — `GHSA-w3rx-r6r6-pgpr` and `GHSA-5p2g-fcmc-qvqq`, `image-size`'s ICNS and JXL/HEIF denial-of-service advisories, high, reachable only at documentation build time, `expiry` 2026-11-07 — and they stood, uncorrected here, until 2026-09-16, when `image-size` 2.0.3 (published 2026-09-14 from the project's new home on Codeberg) turned out to carry the fix for exactly those three parsers and both files were DELETED as their `upstream_status` required, with `docs/package-lock.json` moved to 2.0.4 by an `overrides` entry. The directory holds zero exception files again, and this time the sentence is a second reading rather than the first one surviving. `gates/codeql_gate.py`, the `pip-audit` step and the `docs-audit` job (its own row above; this row said two consumers until 2026-09-16) all derive their allowlist from that directory at run time — no list is typed into any workflow, and `tests/test_cdm_security_exceptions.py` asserts that none ever is. An `expiry` in the past fails the whole suite, unconditionally, on the day it passes. |
| Secret-scanning non-provider patterns | **not enabled in this round** | same call → `secret_scanning_non_provider_patterns: disabled`. Not requested for this round; the gitleaks job in CI is the broader-pattern layer. |
| Secret-scanning validity checks | **not enabled in this round** | same call → `secret_scanning_validity_checks: disabled`. |
| Cryptographic signing of CDM objects | **not provided** | none exists, deliberately. `tests/test_cdm_boundary.py` forbids `cryptography`, `hmac`, `secrets`, `ssl` and `nacl` in the translation layer entirely, and `hashlib` everywhere but the evidence module. `docs/adr/0006-canonicalization-and-integrity.md` records why. |
| Defence against a producer asserting false semantics | **not provided** | the CDM carries a producer's claims and does not verify them. Producer authentication and trust are the deployment's. |

## Handling a report

- The report is assessed against the trust boundaries in
  `spec/sc-oes/14-security-considerations.md`, and the assessment says which boundary the defect
  sits on.
- A defect that is a document overclaiming is corrected **at the sentence that overclaims**, never
  by weakening the surrounding text until the claim becomes defensible.
- A fix to normative text is classified under `spec/governance/SC-OES-GOVERNANCE.md`. A security
  motive does not make a substantive change editorial.
- A dated record that has become false gains a dated correction beside it, and is not rewritten.
- Where a fix affects a published artefact, the advisory names the artefact and the version.
