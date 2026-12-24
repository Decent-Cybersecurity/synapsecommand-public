# `security/`

The repository's security working files. **The policy itself is `SECURITY.md` at the root**, where
GitHub looks for it and where a reporter will find it; this directory holds what the policy points
at rather than a second copy of it.

## What lives here

- `README.md` — this file.
- `exceptions/` — **present since round P6 (2026-09-08).** A documented, dated, owner-named
  exception for a dependency or static-analysis finding that will not be fixed immediately, one
  file per exception. It holds `schema.json`, its own `README.md` and — today — **two exception
  files**, `GHSA-42h4-gpjh-8xhf.json` and `GHSA-67qx-9g9r-35qr.json`: `domutils`'s two high npm
  advisories in the `docs/` toolchain, whose fixed version the packages depending on it do not
  work with, written on 2026-12-24 on the maintainer's ruling of that date, with an `expiry` of
  2027-02-22. *(Corrected 2026-12-24, later the same day: for the hours before those two were
  written this bullet read "no exception file".)* *(Corrected 2026-12-24: from 2026-10-05 until that date this bullet read "one exception
  file", `GHSA-vfj7-8cjw-p6xm.json`: `braces`'s high npm advisory in the `docs/` toolchain, which
  had no fixed version, written on 2026-10-05 on the maintainer's ruling of that date, with an
  `expiry` of 2026-12-04. GitHub withdrew the advisory on 2026-10-23, read on 2026-12-24 with
  `gh api /advisories/GHSA-vfj7-8cjw-p6xm`, and the file was deleted because the finding it
  excepted no longer exists.)* *(Corrected 2026-10-05: until that date this bullet read "no
  exception file", a reading rather than an omission, and the second such reading.)* The directory
  was empty when P6 created it, held two files from later on 2026-09-08 (round PB: `image-size`'s
  two high npm advisories in the `docs/` toolchain, `GHSA-w3rx-r6r6-pgpr` and
  `GHSA-5p2g-fcmc-qvqq`, with no upstream fix then) until 2026-09-16, and was empty again from that date to
  2026-10-05 because `image-size` 2.0.3 (2026-09-14) carried the fix, so both files were deleted
  on their own removal trigger and `docs/package-lock.json` moved to 2.0.4. `pip-audit --strict`
  reported no known vulnerabilities on 2026-09-08, and no CodeQL finding has ever been excepted: the first analysis
  of this repository was read on 2026-09-08 (run 34212170555, RED on four findings, none in the
  shipped package), round PC fixed all four at their sites, and the next run was GREEN —
  `SECURITY.md`'s CodeQL row is the record. `exceptions/README.md` is where the mechanism is
  written down; the short version is that an `expiry` in the past fails the whole suite on the day
  it passes, and that every consumer derives its allowlist from the directory rather than from a
  list in a workflow.

  *(Until 2026-09-16 this bullet said "no CodeQL analysis of this repository has been read yet",
  which had been false since round P7 read the first one, and "no exception file at all", which
  had been false since round PB. The sentence before those said "not present yet. Round P6
  introduces it", and gave as its reason that "an empty directory is not something git records
  and a reader would find nothing". That reason held while the directory would have been empty;
  it carries the schema and the rules, so git records it and a reader finds them.)*

## What does not live here, and will not

> **Secrets never.** No key, no token, no credential, no certificate with a private half, in any
> form, including an example, a redacted one, or one that has been rotated.

The reasons, stated rather than assumed:

- A rotated credential is still evidence — of a naming scheme, of an issuer, of where else the
  same pattern is used.
- An "example" secret is indistinguishable from a real one to every scanner, so it trains the
  people reading the alerts to dismiss them.
- This repository's history is public and permanent. A secret committed here is a secret disclosed
  at the moment of the push, and deleting the file does not undo it — the object stays in the
  pack.

Two layers enforce it and neither is advisory: GitHub secret-scanning **push protection** is
enabled on this repository, so a push carrying a recognised credential is refused before it lands;
and the `secrets` job in `.github/workflows/ci.yml` runs gitleaks over the full history reachable
from every push, failing the build on any finding. `.gitleaks.toml` holds the allowlist, which is
empty — see that file's header for the reading that made it empty.

## The supply chain is a separate subject with a separate page

Round P6 added Dependabot, dependency review, `pip-audit`, CodeQL with a gate, SBOMs and build
attestation; round PB added the `docs-audit` job, `npm audit` over `docs/` on every push with
its allowlist derived from `exceptions/`. None of that is about secrets and none of it is
described here:
`docs/docs/security/supply-chain.mdx` is the page, `SECURITY.md`'s controls table carries the
readings, and `exceptions/` above is the one documented way past a blocking finding.

If a secret does reach this repository, the response is to **rotate it first** and clean up
second. Rewriting history is not a remedy: the object has already been fetched by anybody watching,
and treating the rewrite as the fix is how a live credential stays live.
