# `security/exceptions/`

A documented, time-bounded decision **not to fix a security finding immediately**. SOIF Part 1
§45: "no permanent undocumented exemptions".

**There are two today: `GHSA-42h4-gpjh-8xhf.json` and `GHSA-67qx-9g9r-35qr.json`, written on 2026-12-24.** Both
cover `domutils`, a package the `docs/` toolchain pulls in at build time and outside the Python
distribution: a quadratic `removeSubsets()` and a `getFeed()` that multiplies media objects, both
high, both denial of service, both published on 2026-12-22. A fixed release exists, 4.1.0, and
the packages that depend on `domutils` here do not work with it (`cheerio` and `pretty-error`
both throw under a 4.1.0 floor, which was run and not assumed), so they were granted on the
maintainer's ruling of 2026-12-24 with the maintainer as owner, bounded at sixty days (`expiry`
2027-02-22), and each names in its `upstream_status` the four events that end it sooner.
*(Corrected 2026-12-24, twice. Earlier that day, for the hours between the deletion recorded next
and these two files, this paragraph opened "There are none today"; and from 2026-10-05 until that
date it opened "There is one today: `GHSA-vfj7-8cjw-p6xm.json`, written on 2026-10-05".)* That file covered
`braces`'s high npm advisory, a stack-exhaustion denial of service in a package the `docs/`
toolchain pulls in under `@docusaurus/core`, at build time and outside the Python distribution; no
fixed release existed, so it was granted on the maintainer's ruling of 2026-10-05 with the
maintainer as owner, bounded at sixty days (`expiry` 2026-12-04). Its `upstream_status` named two
events that would end it sooner, a `braces` release carrying a fix and a lock in which nothing
depends on `braces`, and what ended it was neither: **GitHub withdrew the advisory**, on
2026-10-23, as not a practically exploitable vulnerability. The withdrawal was read on 2026-12-24
(`gh api /advisories/GHSA-vfj7-8cjw-p6xm`, `withdrawn_at` 2026-10-23T12:53:02Z), on the day the
passed `expiry` was found holding the suite red; `npm audit` over the committed lock, which still
holds `braces` 3.0.3, no longer reports it. So the file is DELETED and no new one replaces it: an
exception to a finding that does not exist would record a risk that does not exist. A file
written here from now on does well to name the advisory's withdrawal among the events in its
`upstream_status`. The four other high advisories the `docs-audit` job named that day had fixed versions
and were cleared by three `overrides` entries instead. *(Corrected 2026-10-05: until that date
this paragraph opened "There are none today, and this is the second time this paragraph has said
so", and what follows is its record of the first exceptions, kept as it stood.)* From
2026-09-08 to 2026-09-16 it read "there are two today, and both are about `docs/`":
`GHSA-w3rx-r6r6-pgpr.json` and `GHSA-5p2g-fcmc-qvqq.json`, written by round PB, covered
`image-size`'s two high npm advisories — a denial of service in its ICNS, JXL and HEIF parsers,
reachable only when Docusaurus measures an image, at documentation build time, in a toolchain the
Python distribution does not carry. They were granted because no fixed release existed, bounded at
sixty days (`expiry` 2026-11-07) on M's ruling of 2026-09-08, and each named in its
`upstream_status` the event that would end it before that date: an `image-size` release carrying a
fix. That event happened on 2026-09-14. `image-size` 2.0.3 and 2.0.4 were published from the
project's new home at `codeberg.org/image-size/image-size` (the GitHub repository both files cited
is archived and has no tag past v2.0.2), and the commit before 2.0.3 — `e6e83a55`, "fix infinite
loops" — changes exactly `lib/types/icns.ts`, `lib/types/heif.ts` and `lib/types/jxl.ts` with an
invalid-input fixture for each. So on 2026-09-16 both files were DELETED, as their own text
required, and `docs/package.json` pins `image-size` at `^2.0.4` in `overrides`. `npm audit` over
the committed `docs/package-lock.json` then read zero high or critical advisories, and the
`docs-audit` job's own derivation printed `excepted and present: []` until 2026-10-05, when it
printed `['GHSA-vfj7-8cjw-p6xm']`; on 2026-12-24 it printed `[]` again, and with the two
`domutils` files of that date it prints `['GHSA-42h4-gpjh-8xhf', 'GHSA-67qx-9g9r-35qr']`.

Deleted rather than closed, because the schema has no field for a closed exception and the
directory is read as the set of exceptions IN FORCE: a file that is present is honoured by every
consumer below, whatever its prose says. The record of the two having existed is the dated log
(`packages/cdm/synapse_cdm/MIGRATIONS.md`: rounds PB and PD, and the audit's npm record of
2026-09-16) and the git history, which is where a record belongs; this directory is the live set.

The empty state is still the one the tooling is written for: every consumer below derives an EMPTY
allowlist from an empty directory, which is not the same thing as having no allowlist mechanism.
Two tests in other modules had encoded that emptiness as a constant and went red the moment the
first two files landed on 2026-09-08 — `tests/test_cdm_codeql_gate.py` and
`tests/test_cdm_release_notes.py`, both now deriving from the directory instead. If you are
reading this because you are about to add the next file, that is the failure mode to look for: a
test that passes because the directory is empty rather than because the derivation is right.

`pip-audit --strict` over the installed Python environment reports *No known vulnerabilities
found*, and nothing in this directory excepts a Python finding.

## The shape

One file per exception, `<identifier>.json`, validated against `schema.json` by
`tests/test_cdm_security_exceptions.py`:

```json
{
  "identifier": "GHSA-xxxx-xxxx-xxxx",
  "affected_package": "some-dependency",
  "version_range": ">=1.0,<1.4",
  "risk": "what an attacker gets if this is exploited in THIS repository's use of the package",
  "reason": "why the exception is being granted",
  "mitigation": "the compensating controls in force NOW, present tense and checkable",
  "upstream_status": "whether a fix exists, the advisory's state, and the event that ends this",
  "owner": "a person or team that answers for it",
  "expiry": "2026-12-31",
  "created": "2026-09-08",
  "references": ["https://github.com/advisories/GHSA-xxxx-xxxx-xxxx"]
}
```

The filename's stem MUST be the `identifier`. Two files could otherwise carry one identifier and
disagree, and which of them a consumer honoured would depend on directory order.

**The four prose fields are four for a reason** (M's ruling, 2026-09-08T16:45:00Z, which added the
last two and made them required): `risk` is the security IMPACT and nothing else; `reason` is why
the exception is being GRANTED; `mitigation` is the concrete compensating controls IN FORCE NOW;
`upstream_status` is whether a fix exists, what state the upstream issue or advisory is in, and
**the event that will trigger removal**. With only the first two, a file can state a risk and a
reason and say nothing about what holds the risk down or what would end the exception — and the
first draft of the two `image-size` files this directory carried from 2026-09-08 to 2026-09-16
did exactly that, with both buried inside `reason`.
An incomplete file now fails validation, field by field:
`tests/test_cdm_security_exceptions.py::test_an_incomplete_exception_file_fails_validation_field_by_field`
omits each required key in turn and requires the refusal to name it.

## What makes it an exception rather than a note

**One directory, three consumers, no second list.** The allowlists are DERIVED from these files
at run time and are never typed into a workflow:

- `gates/codeql_gate.py` reads this directory and treats a result as excepted only when a valid,
  unexpired file names its rule id. Run it against a downloaded SARIF and it behaves identically
  to the CI step, because it is the same code.
- the `supply-chain` job in `.github/workflows/ci.yml` runs
  `python gates/codeql_gate.py --emit-pip-audit-ignores` and passes the result to `pip-audit`.
- the `docs-audit` job in the same file runs the same command and fails on any high or critical
  npm advisory in `docs/package-lock.json` whose identifier the output does not carry. (Two
  consumers until 2026-09-16, when this list gained the job round PB had added on 2026-09-08.)

A list written into a workflow file is a list that stops matching this directory the first time
somebody edits one and not the other, and the divergence is silent in the direction that matters:
a finding suppressed by a workflow line whose exception has expired.

## Expiry is enforced, not documented

`tests/test_cdm_security_exceptions.py` fails **the whole suite** on the day an `expiry` passes.
There is no grace period, no environment flag and no skip. That is deliberate and it is the point
of the mechanism: the failure mode §45 names is an exemption that outlives the reason for it, and
the only enforcement that catches it is one that fires without anybody choosing to look.

An expired exception is repaired by fixing the finding or by writing a NEW exception with a new
`expiry` and a `reason` that says what changed. It is not repaired by moving the date.

## What is not an exception

- A finding below the blocking threshold. Those are reported and not blocked (see
  `gates/codeql_gate.py`'s header for the threshold and M's ruling that set it); nothing needs to
  be written here for them.
- A false positive in a CodeQL query. That is a query problem: suppress it at the source with
  CodeQL's own mechanism, or narrow the query, and say so in the pull request. An exception here
  would record a risk that does not exist and would expire pointlessly.
- An advisory its database has WITHDRAWN. The finding no longer exists, so the file that excepted
  it is deleted, as `braces`'s was on 2026-12-24.
- A secret in the history. `.gitleaks.toml` has its own allowlist, deliberately empty, and its
  own reasoning in its header. Nothing in this directory affects the secret scanner.
