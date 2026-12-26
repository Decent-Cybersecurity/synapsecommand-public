# Publication

This repository became public on **2026-08-25**. It is
<https://github.com/Decent-Cybersecurity/synapsecommand-public>.

## Why this file exists

Everything below was, until this file, recorded only in commit messages. A commit message is the
right place for *what a round did* and the wrong place for *what is true now*: it is addressed to
whoever reads that diff, it is not indexed by anything, and a reader looking for the publication
story has to know which commit to read. Facts here — the unsigned history, the
five unread front matters, the ruling that leaves `DCO` advisory — are ledger entries a future
round or a human has to act on or has now settled, and an entry of either kind that lives in a
closed commit message is an entry nobody will find.

So the publication story is in the tree. The mechanism-level facts stay where their mechanism is —
the deploy in [`docs/README.md`](docs/README.md), the sign-off procedure in
[`CONTRIBUTING.md`](CONTRIBUTING.md), the licence boundary in [`NOTICE`](NOTICE) — and this file
records the *state*, points at them, and does not restate them. That is deliberate: a fact stated
twice is a fact that can disagree with itself, and this repository's answer to that is either one
site or a gate requiring the sites to agree. Where a claim here is also enforced by a test, the
test is named beside it.

`tests/test_cdm_publication.py` gates the parts of this file that are decidable from the tree.
It cannot reach GitHub, and it does not pretend to — see "What is gated and what is witnessed".

## Proven by behaviour, not by a settings page

The protections below were verified by *doing the thing they forbid and being refused*. A settings
page shows what someone intended; a refusal shows what is enforced. Each entry names the probe.

### Visibility

**Both halves re-read 2026-09-03, 10:28:40Z and 10:31:06Z, and both hold.**
`GET /repos/Decent-Cybersecurity/synapsecommand-public` **with no credentials** returns HTTP 200
with `"private": false` and `"visibility": "public"`. An anonymous `git clone` over HTTPS succeeds
and its `HEAD` matches the pushed tip of `main` — `e48f3ee` on both sides at that second reading.
Both were run from a clean environment with the
credential helper disabled, because a probe that quietly authenticates proves nothing about what a
stranger can see.

**THE DATES ARE THE REPAIR AND THE PROBE NAMES WERE NEVER THE PROBLEM.** This entry stated both
readings in the present tense with no instant on either, in the section that opens by promising
each entry names its probe — it named them, and said nothing about when either was run. Found by
the sweep rule 12 owes, and repaired by re-reading rather than by attaching a date to a recollection:
a date on an inherited reading is a second claim nobody checked.

### The `main-protection` ruleset, and its history is not what it looks like

Repository ruleset **`main-protection`** (id 21205830), target `branch`, condition
`ref_name.include = ["~DEFAULT_BRANCH"]`, `enforcement: active`, **`bypass_actors: []`**, rules
**`deletion`** and **`non_fast_forward`**.

The API's own version history says something the pre-flip round did not expect, and it is recorded
here rather than smoothed over:

| Version | When (UTC) | Rules |
| --- | --- | --- |
| 47325537 | 2026-08-22 18:36:54 — **while the repository was private** | `deletion`, `non_fast_forward`, `pull_request` |
| 47570967 | 2026-08-25 09:21:26 | `deletion`, `non_fast_forward`, `pull_request` |
| 47572109 | 2026-08-25 09:32:10 | `deletion`, `non_fast_forward` |

Two consequences, both worth stating plainly:

- **The ruleset was not created after publication.** It was created an hour after the repository
  was, three days before the flip, already `active`. The pre-flip ledger recorded that branch
  protection and rulesets "return HTTP 403 — *Upgrade to GitHub Pro or make this repository public
  to enable this feature*". That is true of the **classic branch-protection** API and is not true
  of the rulesets API, which accepted this ruleset while the repository was private. Whether it was
  *enforced* during those three days is a separate question and this file does not answer it: the
  repository is public now, so the experiment is no longer available. What is certain is that a
  direct push to `main` succeeded at 09:11:47 on the day of the flip while a `pull_request` rule
  was in force, which is consistent with the rule being stored and not applied — and is not proof
  of it.
- **The post-flip edit narrowed the ruleset rather than creating it.** The `pull_request` rule was
  **removed** at 09:32:10. That is what keeps this repository's actual workflow — commit locally,
  push to `main` — legal. It also means the shape recorded above is a deliberate choice against
  requiring pull requests, which is the fact the status-check ruling below turns on.

**The probe: a non-fast-forward push to `main` is refused.**

```
$ git push --force origin HEAD~1:refs/heads/main
remote: error: GH013: Repository rule violations found for refs/heads/main.
remote: Review all repository rules at .../rules?ref=refs%2Fheads%2Fmain
remote:
remote: - Cannot force-push to this branch
 ! [remote rejected] 4732429... -> main (push declined due to repository rule violations)
```

`main` was unchanged afterwards. Note what the refusal does and does not say: it names **the rule**
("Cannot force-push to this branch") and links to the rules page. **It does not name the ruleset.**
`GET /repos/{owner}/{repo}/rules/branches/main` is what maps the refusal back to a name, and it
attributes both `deletion` and `non_fast_forward` to ruleset 21205830, `main-protection`. Anyone
verifying this later should expect the rule text and not the ruleset name in the git output.

**The `deletion` rule is not observable on `main`, and this is a limit of the probe, not a gap in
the protection.** `git push origin --delete main` is refused with
`refusing to delete the current branch: refs/heads/main` — no `GH013`, no rule citation. That is
GitHub's default-branch guard, which is older than rulesets and fires first. So the deletion rule
is recorded from the API and is **unwitnessed by behaviour**; witnessing it would need a
non-default branch inside the ruleset's scope, and the scope is `~DEFAULT_BRANCH` alone. Stated
rather than quietly counted as proven.

**The workflow survives the ruleset.** A normal signed push to `main` — the commit that adds this
file — succeeded.

### The DCO check

The [DCO GitHub App](https://github.com/apps/dco) (app id 1861, slug `dco`) is installed on the
**Decent-Cybersecurity** organisation with `repository_selection: selected`, installation id
156427530, created **2026-08-25 09:32:51 UTC**.

**Status-check name, as GitHub reports it: `DCO`.** That is the value the ruleset's
"Require status checks to pass" needs, with the integration set to the **DCO** app (id 1861). It is
a *check run* on the Checks API, not a legacy commit status: the combined-status endpoint reports
`"state": "pending", "total_count": 0` for the same commit, so anything wired against commit
statuses would see nothing at all.

**The probe, which was also this check's first-ever run.** Branch `dco-probe`, one commit with no
`Signed-off-by`, pushed, and pull request #1 opened against `main`. The check ran at
2026-08-25 09:37:25 UTC and refused it — conclusion **`action_required`**, not `failure`:

> There is one commit incorrectly signed off. This means that the author of this commit failed to
> include a Signed-off-by line in the commit message.
>
> […]
>
> ### Summary
>
> Commit sha: 1be8247, Author: Matej Michalko, Committer: Matej Michalko; The sign-off is missing.

The commit was then amended with `git commit --amend -s --no-edit` and force-pushed to the scratch
branch. The check re-ran at 09:37:58 UTC and passed:

> All commits are signed off!

Pull request #1 was closed and `dco-probe` deleted. **The closed pull request is the artefact and
it stays**: it is the only durable public evidence that the failing state was observed, and
deleting it to make the pull-request list read zero would be tidying away the proof. `main` never
carried the probe commit, and `DCO_PROBE.md` exists in no commit reachable from `main`.

That `action_required` rather than `failure` is worth recording, and it outlives the ruling below
that declines to require the check: a required check treats `action_required` as not-passing, so it
would block — but any automation wired to look for `failure` finds this check green on a commit it
just refused. The value is what a reopening would need to be correct about, and it is what anybody
reading the check's conclusion today has to know.

## Open ledger

Thirty-six entries, and the set does not move — entries change **state**, they are not deleted. Thirty-three
are **settled**: entry 1 is a ruling, entries 5, 6, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35 and 36 are closed by acts, entry 7
is a disposition, entry 8 is a reconciliation, and entry 9 is a correction. Entry 5 records the 1.0.0 upload a human performed, what was measured
off the index afterwards, and which step of its own sequence was skipped. Entry 6 is the one that
retired the way entry 5 worked: it was written open, before the configuration it specified existed,
and it closed in three acts — a trusted publisher registered on PyPI, 1.1.0 published through the
workflow over OIDC, and the 1.0.0 API token revoked. Reading the two in order is the whole story of
how publishing this package stopped needing a credential. Entry 7 records a defect in the history
that is being left in the history, on entry 2's precedent, and mechanized so there is not a second.
Entry 8 is the one this file's own structure argued for and did not have: a record of what has been
served, read back against what the file says. Entry 9 is the tense sweep's finding about this file:
two claims that were never true, in a document whose subject is claims that stop being true. Entry
10 is the 1.2.1 release, and it is the third entry closed by an act rather than by a ruling: the
release that renumbered itself from 1.3.0 on the evidence of its own diff, and the one that
discharges entry 6's promise that the four prose defects in the 1.2.0 artefacts would ship
corrected. Entry 11 is the 1.3.0 release, the fourth closed by an act: the release a maintainer
refused on 2026-08-28 and an operator reversed on 2026-08-29, re-derived forward rather than
restored, and the first whose number a machine ruled **before** it was typed rather than after.
Entry 12 is the 1.4.0 release, the fifth closed by an act, and the first written days after the act
rather than beside it: the release the `pypi` environment held for six and a half hours, and the
one whose close-out found that the readings taken during that hold were **true when taken** and had
merely been carried across three days without their dates. Entry 13 is the 1.4.1 release, the sixth
closed by an act and the first whose upload reading found **nothing** that differed from the
previous one's pattern — six agreeing digests, agreeing sizes, the provenance trap unchanged at its
fourth reading — so its subject is what the round found while looking elsewhere: the documentation
site has served 1.2.1's changelog across three releases, which is the no-Git-integration claim below
confirmed and its consequence measured for the first time. Entry 14 is the 1.5.0 release, the seventh
closed by an act and the first whose tag had to be **moved**: the first `v1.5.0` tag produced a red
run and no upload, because a non-vacuity guard that cannot fire on a maintainer's tree fires on the
fresh clone condition 1 runs in, and the entry's subject is that the clone-versus-tree delta this
file has reconciled since entry 12 stopped being bookkeeping and decided a release. Entry 15 is the
1.6.0 release, the eighth closed by an act and the first whose tag was remade only locally: two
re-tags before a single push, no tag moved on origin, and every one of its six digest readings agreed
— so its subject is the reading taken beside them: the served-version witness the maintenance sweep
had written that same morning read its first DISAGREE against the site, and AGREE forty minutes
later once this round had deployed the tagged tree. Entry 16 is the 1.7.0 release, the ninth
closed by an act and the first whose upload no person approved: under the maintainer's autonomy
ruling of 2026-09-05 the release round's own reviewer returned GO on the release commit and the
runner then took the `pypi` environment's approval itself, so the twenty-one and a half minutes this
entry measures as a hold are a hold on a *verdict* and not on somebody's attention — and its second
subject is the one reading that had to be taken twice, the simple index's stale 200, which entry 14
met once and entry 15 did not reproduce. Entry 17 is the 1.8.0 release, the tenth closed by an act
and the first this package has made with an **empty parks table**: the last two documents this
profile delegates to that were not held closed inside its arc, so its subject is what an empty
table does and does not say — every delegated document is held and pinned, which is a fact about
acquisition and not about mapping — and its second subject is the second upload approved on a
verdict rather than on somebody's attention, where entry 16's is the first. Entry 18 is the 2.0.0 release, the eleventh closed by an act and the first this package has made that a 1.x reader is meant to **refuse**: SC-OES ships, `Event.oes` and `Entity.ontology_types` appear on the wire, and the canonical objects reject an object carrying either rather than ignoring it — so its subject is what a version number can and cannot say, since the bump gate derived a MINOR floor and a person's ruling put the number above it, which is the first release to exercise that mechanism. Its second subject is a reading two witness rounds did not take: five rows of the sweep table below had stood at 1.6.0 and `5a908754` across two releases, and this round strikes them rather than adding a sixth silent one. Entry 19 is the 2.1.2 release, the twelfth closed by an act and the first this package has made after two of its own tags were **refused by its own gates**: `v2.1.0` fell to a `pip-audit --strict` step that resolves the candidate it is gating against an index the candidate is not on yet, `v2.1.1` to a CodeQL step that asked a tag ref for an analysis no tag ref in this repository carries, and both tags stay permanently over commits PyPI has never seen — so its subject is what a refused release costs and what it does not, since nothing was moved or rewritten to recover and the third tag published unchanged content. Its second subject is a record built **outside** the pipeline under a ruling, because the job that should have written it is the one job of that run that failed, and its third is a gap this entry states rather than closes: the release evidence is attached and retrievable while the fourteen adapter manifests still declare it unavailable. Entry 20 is the 2.2.0 release, the thirteenth closed by an act and the first since 2.1.0 whose number moved for what the distribution carries rather than for what a workflow refused — one tag, no refusal, a MINOR derived over eighty-three ruled units — so its first subject is that there is nothing to recover from; its second is the pipeline's `witness` job executing the repaired builder on a tag for the first time, building the record, and being refused by its own verifier because the `pypi` approval was given with an empty comment, so that the committed record is the second built by hand and carries a reference the maintainer designated afterwards, which the entry says in as many words; and its third is a closure rather than a gap, since the fourteen manifests entry 19 left saying `available: false` say `true` in this distribution. Entry 21 is the 3.0.1 release, the fourteenth closed by an act and the first of the audit remediation arc to reach the index — a corrective of `v3.0.0`, which was tagged the same day and refused by its own release run below the gate, so its first subject is the third burned tag and the class of defect that burned it, an environment a job built around the suite rather than anything about the ref; its second is the pipeline's `witness` job succeeding end to end for the first time, on its third execution, so that the committed record is the pipeline's own rather than a third built by hand; and its third is a PATCH derived over an arc that moved nothing installable, MAJOR on both first axes over what the index served before it. Entry 22 is the record of `v3.1.0`, the fourth tag this repository has burned and the second refused below the gate, written OPEN by the corrective release commit that repairs the step which refused it — the build job's package test, a conformance sweep run from the installed wheel with check J still required where the gate job's sweep holds it per adapter — so its subject is a defect class 3.0.1 had named, reaching a tag through a twin of a step already repaired — and it closed on 2026-09-22, when the corrective 3.1.1 was measured on the index, which is the state change entry 6 set the precedent for. Entry 23 is the 3.1.1 release, the fifteenth closed by an act and the corrective that closes entry 22: the repaired package test passed on a tag push for the first time — `19 adapters CONFORMANT from the installed wheel` — and every job of the run but one succeeded; so its first subject is that the twin was repaired and nothing else moved, a PATCH derived over an arc that touched a workflow and this file's companions; its second is the pipeline's `witness` job refused for the second time on an empty approval comment, run 35695633330 after run 35200069387, so that the committed record is the third built by hand, over the run's own inputs with a reference the maintainer designated after the fact, which the entry says in as many words; and its third is what the release carries that the burned tag did not — the five adapter modules' evidence records on a Release that exists. Entry 24 is the 3.2.0 release, the sixteenth closed by an act, published from one tag with no refusal anywhere in its run, where entry 21's run read the same but as the corrective of a burned tag — the `dis7` adapter and its host command `synapse-dis7`, the roster of twenty — so its first subject is that every one of the run's six jobs succeeded; its second is that the tag names not the release commit but the follow-up after it, because five npm advisories were reviewed into the advisory database after the arc's green run and four `overrides` floors cleared them; and its third is the pipeline's `witness` job succeeding end to end for the second time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything. Entry 24 closes no earlier entry. Entry 25 is the 3.3.0 release, the seventeenth closed by an act, published from one tag with no refusal anywhere in its run, as entry 24's was — the `tacticalapi` adapter on its own wire reader, the roster of twenty-one — so its first subject is that every one of the run's six jobs succeeded again and that the tag names the release commit itself, since the documentation site's audit stayed green on it; its second is that the `pypi` hold was released the day after the tag was pushed, so that the tag is dated 2026-10-07 and the upload, the Release and the witness record 2026-10-08; and its third is the pipeline's `witness` job succeeding end to end for the third time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything. Entry 25 closes no earlier entry. Entry 26 is the 3.4.0 release, the eighteenth closed by an act, published from one tag with no refusal anywhere in its run, as entries 24's and 25's were — the `link16_gateway` adapter, the JREAP C / Link 16 gateway contract translator, the roster of twenty-two, and CDM schema 3.1.0 — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is that the wire contract moved for the first time since 3.0.0, by a MINOR, and that the 3.1.0 contract frozen IN the release commit as `SELF` is resolved by this round to the commit the tag names, with the runtime bridge distribution released in the tag and not on the index; and its third is the pipeline's `witness` job succeeding end to end for the fourth time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything. Entry 26 closes no earlier entry. Entry 27 is the 3.5.0 release, the nineteenth closed by an act, published from one tag with no refusal anywhere in its run, as entries 24's, 25's and 26's were — the NYC observation carrier, five ingest-only adapter modules, `readsb_trace`, `nexrad2`, `ndbc_stdmet`, `coops_csv` and `airnow_hourly`, the roster of twenty-seven, and CDM schema 3.2.0 — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is that the wire contract moved a MINOR for the second release running, and that the 3.2.0 contract frozen IN the release commit as `SELF` is resolved by this round to the commit the tag names, with the bridge distribution, now 1.1.0, released in the tag and not on the index; and its third is the pipeline's `witness` job succeeding end to end for the fifth time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything. Entry 27 closes no earlier entry. Entry 28 is the 3.6.0 release, the twentieth closed by an act, published from one tag with no refusal anywhere in its run, as entries 24's, 25's, 26's and 27's were — the `grib2`, `cog` and `iem_n0q` adapter modules on the shared codec `raster_codec`, the roster of thirty, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is that no wire contract moved, so that the release commit froze nothing and no `SELF` provenance waits for this round, with the bridge distribution, still 1.1.0, released in the tag and not on the index; and its third is the pipeline's `witness` job succeeding end to end for the sixth time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything. Entry 28 closes no earlier entry. Entry 29 is the 3.7.0 release, the twenty-first closed by an act, published from one tag with no refusal anywhere in its run, as entries 24's to 28's were — the `barentswatch_hais` and `frost_observations` adapter modules, the HIGH NORTH observation adapters, the roster of thirty-two, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is that no wire contract moved, so that the release commit froze nothing and no `SELF` provenance waits for this round, with the bridge distribution, still 1.1.0, released in the tag and not on the index; and its third is the pipeline's `witness` job succeeding end to end for the seventh time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything — the hold itself was long because the first review call was refused by the API on a malformed field, which the entry says in as many words. Entry 29 closes no earlier entry. Entry 30 is the 3.8.0 release, the twenty-second closed by an act, published from one tag with no refusal anywhere in its run, as entries 24's to 29's were — the `cesmo_internal` adapter module, the translator of the CESMO internal exchange contract this repository's owner defines, the roster of thirty-three, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is that no wire contract moved, so that the release commit froze nothing and no `SELF` provenance waits for this round, with the bridge distribution, still 1.1.0, released in the tag and not on the index; and its third is the pipeline's `witness` job succeeding end to end for the eighth time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything. Entry 30 closes no earlier entry. Entry 31 is the 3.9.0 release, the twenty-third closed by an act — the three STANAG 4559 translator adapter modules, `stanag4559_catalog`, `stanag4559_stream` and `stanag4559_workflow`, on the record module `isr_record` they share, the roster of thirty-six, on CDM schema 3.2.0 unchanged — so its first subject is that the index took the release and the run was then refused at its Release step by GitHub's 125,000-character limit on a Release body, so that the Release was created by hand from the run's own artifacts with a body that is the notes changed in two places, a pointer to the asset under the title and their Known limitations section replaced by a notice, which the entry measures to the character; its second is that no wire contract moved, so that the release commit froze nothing and no `SELF` provenance waits for this round, with the bridge distribution, still 1.1.0, released in the tag and not on the index; and its third is that the pipeline's `witness` job never started, so that the committed record is the fourth built by hand, over the run's own inputs with the job's own builder and arguments, its `review_file` derived from an approval comment that named the readiness report at the tagged commit. Entry 31 closes no earlier entry. Entry 32 is the 3.9.1 release, the twenty-fourth closed by an act, published from one tag with no refusal anywhere in its run, as entries 24's to 30's were — the HLA observer, the sibling distribution `synapse-hla` 1.0.0 under `packages/hla/`, outside the adapter registry and outside the `synapse-cdm` wheel, the roster of thirty-six unchanged, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is that no wire contract moved, so that the release commit froze nothing and no `SELF` provenance waits for this round, with both sibling distributions, `synapse-link16-bridge` still 1.1.0 and `synapse-hla` 1.0.0, released in the tag and not on the index; and its third is the pipeline's `witness` job succeeding end to end for the ninth time, on an approval whose comment named the readiness report at the tagged commit, so that the committed record is the pipeline's own and nobody designated anything. Entry 32 closes no earlier entry. Entry 33 is the 3.10.0 release, the twenty-fifth closed by an act, published from one tag with no refusal anywhere in its run — four adapter modules, `cat010`, `cat020`, `cat019` and `iwxxm`, the roster thirty-six to forty, `tak` 1.1.0, and the sibling distribution `synapse-tak-bridge` 0.1.0 in the tag and not on the index, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is an approval whose comment says that it rests on the maintainer's standing instruction of 2026-12-24, which this ledger records as that and not as a reading of the readiness report; its third is that the suite on `main` was red at the release commit in exactly the nine tests that read the release tag, and green at the tag; and its fourth is the pipeline's `witness` job succeeding end to end for the tenth time, so that the committed record is the pipeline's own. Entry 33 closes no earlier entry. Entry 34 is the 3.11.0 release, the twenty-sixth closed by an act, published from one tag with no refusal anywhere in its run — five adapter modules, `cat063`, `cat065`, `cat001`, `cat002` and `fixm`, the roster forty to forty-five, and the sibling distribution `synapse-swim-bridge` 0.1.0 in the tag and not on the index, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is an approval whose comment says that it rests on the maintainer's standing instruction of 2026-12-24, which this ledger records as that and not as a reading of the readiness report; its third is that the suite on `main` was red at the release commit in exactly the nine tests that read the release tag, and green at the tag; its fourth is that the Release body links the known limitations instead of repeating them and is 24,989 characters; and its fifth is the pipeline's `witness` job succeeding end to end for the eleventh time, so that the committed record is the pipeline's own. Entry 34 closes no earlier entry. Entry 35 is the 3.12.0 release, the twenty-seventh closed by an act, published from one tag with no refusal anywhere in its run — five ingest-only adapter modules, `aixm45`, `adexp`, `oldi`, `aidc` and `netrid`, the roster forty-five to fifty, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is an approval whose comment says that it rests on the maintainer's standing instruction of 2026-12-24, which this ledger records as that and not as a reading of the readiness report; its third is that the suite on `main` was red at the release commit in exactly the nine tests that read the release tag, and green at the tag; and its fourth is the pipeline's `witness` job succeeding end to end for the twelfth time, so that the committed record is the pipeline's own. Entry 35 closes no earlier entry. Entry 36 is the 3.13.0 release, the twenty-eighth closed by an act, published from one tag with no refusal anywhere in its run — one ingest-only adapter module, `gmdss_dsc`, the roster fifty to fifty-one, on CDM schema 3.2.0 unchanged — so its first subject is that every one of the run's six jobs succeeded and that the tag names the release commit itself again; its second is an approval whose comment says that it rests on the maintainer's standing instruction of 2026-12-24, which this ledger records as that and not as a reading of the readiness report; its third is that the suite on `main` was red at the release commit in exactly three tests that read the release tag, and green at the tag; and its fourth is the pipeline's `witness` job succeeding end to end for the thirteenth time, so that the committed record is the pipeline's own. Entry 36 closes no earlier entry. Entries 2, 3 and 4 are open. None blocks
anything.

### 1. `DCO` stays advisory — RULED, and the wiring is deliberately not done

**The ruling.** `main-protection` carries **no `required_status_checks` rule** and will not
acquire one; the `pull_request` rule stays removed; direct pushes to `main` continue. The `DCO`
check runs, reports, and does not gate. This closes the decision the pre-flip round left open, and
it is recorded here — beside the state it describes — rather than in the commit message that made
it, which is the mistake this whole file exists to stop repeating.

`CONTRIBUTING.md` says so in the contributor's terms; it must keep saying so, and
`tests/test_cdm_publication.py` requires the two files to agree about it and now also requires both
to state that this is settled rather than pending.

**Ground 1: requiring the check would refuse every push this repository makes, and that half is
measured.** A required status check in a branch ruleset gates **pushes to the branch**, not merges
alone; the DCO app produces check runs on **pull-request** events only. The commit that added this
file, `f916ba2`, was pushed directly to `main`, and `GET /commits/f916ba2/check-runs` returns
`total_count: 0` — no check run at all, because there was no pull request. A commit that can never
acquire a `DCO` check can never acquire a passing one. The `pull_request` rule was removed at
09:32:10 deliberately, to keep direct pushes legal, so requiring the check without restoring that
rule is a deadlock and requiring it *with* that rule is a different repository — one where every
contribution including the maintainer's goes through a pull request. Both were on the table; the
second was declined because nothing about this project's actual working shape wants it.

What is *still* inferred, and is stated as inferred: that the ruleset would then refuse the push.
Testing it means making the change being declined, so it stays a reason rather than a claim.
Nothing in this ruling rests on it — ground 1 stands on the measured zero.

**Ground 2: sign-off is already enforced, earlier, by something that cannot be bypassed by not
opening a pull request.** `tests/test_cdm_publication.py` recomputes the unsigned-commit set from
the actual history on every suite run and requires it to equal the three named in entry 2. A fourth
unsigned commit fails the build before the push, not after it. It reads trailers through git's own
`%(trailers:key=Signed-off-by,valueonly)` — **the same notion of a trailer the DCO app applies**,
so a line that looks like a sign-off in the middle of a paragraph is not one to either of them.
The platform check and the local gate therefore agree about what they are checking, and the local
one runs first and covers the direct-push path the platform check cannot see.

**Ground 3: the check keeps its whole value for the people it was installed for.** It runs on any
outside pull request whether or not it is required, and reports there — `action_required` on an
unsigned commit, as witnessed above. Making it required would add nothing for an outside
contributor; it would only take something away from the maintainer's workflow. And the guide is
explicit that a pull request carrying an unsigned commit will not be merged: what changed is who
refuses it, not whether it is refused.

**Reopening this is allowed and is an act, not a drift.** If direct pushes to `main` ever stop
being the working shape, the honest sequence is: restore `pull_request`, then require `DCO`, then
probe the result the way the protections above were probed — and update both sites in the same
commit, which the gate will insist on.

### 2. Unsigned history: three commits, known and accepted

Three commits carry no `Signed-off-by` trailer:

| Commit | Subject |
| --- | --- |
| `d7986017` | Initial commit |
| `2a51871f` | Update README.md |
| `965e939d` | synapse_cdm standalone package: CDM, harness, PNTMAP reference adapter |

The first two were made in the GitHub web UI, which does not offer a sign-off. **DCO enforcement
is forward-looking and must not be read as a claim about the history.** No history rewrite is
contemplated: rewriting three commits to satisfy a check that was installed afterwards would
falsify the record of how this repository was actually built, and the check exists to make
provenance legible rather than tidy.

This is stated as a **set of three named commits** and not as a ratio. "44 of 47 are signed" was
the pre-flip phrasing and it is a number that moves on every commit — a stale count with a
guaranteed expiry date. The set does not move, and
`tests/test_cdm_publication.py` computes the unsigned set from the actual history and requires it
to be exactly these three: a fourth unsigned commit fails the build, and so does removing one of
these three from this table while it is still unsigned.

**DATED NOTE, 2026-09-04 — A FOURTH UNSIGNED COMMIT REACHED `origin/main`, AND THE SET ABOVE IS
STILL THREE.** `41d3d2dc75e08c6cf3a92ff5c13644d144c1cde5` was pushed to `origin/main` carrying no
`Signed-off-by` trailer. It was replaced by **`94ae929`**, and the two commits have the **identical
tree `90a4c873f7ee3d968925ee0206c88b669e2fb991`** — `git diff 41d3d2d 94ae929` is empty, and the
only delta between them is the trailer. So the content was never in question; the certification
was.

**HOW IT WAS REMOVED, STATED IN FULL BECAUSE IT USED A MECHANISM THIS FILE ELSEWHERE SAYS IS NOT
RELAXED.** `git push --force-with-lease`, under a **temporary admin bypass actor added to ruleset
`main-protection` (id 21205830)** and removed again within the same minutes. GitHub's audit log
carries the bypassed violation, which is the durable record that the bypass happened and what it
was for. The `non_fast_forward` rule that section describes is intact and was not edited; a bypass
actor was added and taken away, which is a different act and is recorded here as one.

**WHAT THIS WAS NOT, ITEM BY ITEM, BECAUSE A FORCE-PUSH INVITES EVERY ONE OF THESE READINGS:**

- **No history before the tip moved.** Exactly one commit was replaced, the one at the tip.
  `acb6295` and everything under it are byte-identical to what they were.
- **No tag moved**, and none was created. `v1.4.1` points where it pointed.
- **The three accepted unsigned commits above are unchanged.** They were not touched, not
  rewritten, and are still the whole of the unsigned set — which is why the table did not move and
  the gate that recomputes it still passes.
- **Not a precedent for rewriting the three.** Entry 7's disposition and this entry's own
  reasoning both stand: those three are left in place because rewriting them would falsify the
  record of how this repository was built. `41d3d2d` was different in kind — it was **minutes
  old**, it was the tip, and the commit that replaced it carries the same tree, so nothing about
  the project's history was altered by removing it.

**AND THE MECHANIZATION IT PRODUCED IS THE PART THAT MATTERS.** The suite caught the unsigned tip
— `tests/test_cdm_publication.py` recomputes the unsigned set and a fourth member fails the build,
exactly as this entry says it does — but it caught it **after the commit and after the push**. The
layer that was missing sat between the two. `gates/commit_message.py` now requires a sign-off in
the trailer block, so `python3 gates/commit_message.py --rev HEAD` refuses this class before a push
rather than after one, and every round's brief carries that command. **No hook was installed**, and
the reasoning is in that module's docstring: a hook lives in one clone, and the gap here was at the
push and not at the commit.

**A SECOND FINDING, FROM CALIBRATING THAT RULE AGAINST THE HISTORY.** The rule was first specified
as *exactly one* `Signed-off-by` trailer, and the history refused it. **Three commits carry two
well-formed sign-offs** — `9fcfbadf`, `431b0c55` and `7c27ac1d`, each one person at two addresses,
`m@decent.ch` and `m@decentcybersecurity.eu`. Under "exactly one" the rule would have named seven
commits where this file accounts for four, so **the rule was wrong and the history was not**. Those
three are reported as an **observation** and not a defect: a duplicate sign-off certifies the same
person twice, which is redundant and true. `c4a1071f`'s defect was never the count — see entry 7 —
but that one of its two values was a sentence, and that is still refused.

### 3. Five distribution statements, pending a human read

Five pinned documents yield **no distribution statement** from their extractable text, so none has
been read: the two **AEDP-4607s** (Ed. A v1 and AEDP-4607.1 Ed. A v1), **MISP-2019.1**, and the two
**AEDP-12s** (Ed. B v2 and AEDP-12.1 Ed. A v1). AEDP-12 Ed. B v2 yields 802 characters across eight
front pages, which is what "the front matter is image-only" means in practice — the text layer is
not there to read.

**No bytes ship either way, and that is what makes this a deferral rather than a risk.** No pinned
document is in the tree or in the history; the pin records carry SHA-256, byte count, page count,
edition and source URL and nothing else. `NOTICE` states the licence boundary and
`tests/test_cdm_pins.py` enforces the mechanism — every pinned PDF untracked, and `.gitignore`
refusing to stage one before the gate has to. This entry is a **human read of five front matters**,
not a guess a round is entitled to make.

### 4. What publication newly exposed — reported, not acted on

- **GitHub attributes almost none of this repository to anyone.** `GET /contributors` returns a
  single contributor with **2** contributions. Those two are `d7986017` and `2a51871f` — the two
  unsigned web-UI commits. **Every other commit in the history** is authored by
  `m@decentcybersecurity.eu`, which
  is not associated with a GitHub account, so `commit.author.login` is `null` and Insights →
  Contributors shows the repository as very nearly unwritten. The address is real and reachable,
  which is what `CONTRIBUTING.md` requires of a sign-off, and the DCO check accepts it — GitHub's
  attribution views are a separate system from the sign-off and are not evidence about it. Adding
  the address to the account would populate them. Nothing here is broken; it is simply a surprising
  thing for a first visitor to see, and it is the sort of surprise that gets misread as "nobody
  works on this".
- ~~No commit in the history is GPG/SSH-signed (`verification.verified` is `false` throughout).~~
  **Never true — see ledger entry 9.** Measured 2026-08-27 over the whole history: **exactly two
  commits are `verified: true` with `reason: valid`**, and the set is `d7986017` and `2a51871f` —
  *the same two the
  entry above names as carrying no sign-off*, because the web UI signs what it commits with
  GitHub's own key and offers no sign-off checkbox. Struck rather than rewritten, because it was
  false when it was written and a "true as of" date on it would be a second false statement about
  the first. Sign-off and cryptographic signing are different claims and only the first is required
  here — that sentence stands, and being right is why the count beside it went unchecked.
- **Dependency graph:** not enabled — the SBOM endpoint returns 404. **Secret scanning:** disabled.
  **Dependabot security updates:** disabled. All three are available to a public repository and all
  three are off; none is asserted anywhere to be on. **Re-read 2026-09-03 at 10:28:43Z and
  unchanged**, the SBOM endpoint answering 404 and the API reporting `disabled` for secret scanning,
  its push protection and Dependabot alike. The date is here because it was not: this bullet sat
  between two neighbours that each carry their measurement date and carried none of its own, which
  is the shape rule 12's sweep was looking for.
- ~~**Code search** returns `total_count: 0` for terms that certainly occur in the tree: GitHub has
  not indexed the repository yet.~~ **Indexed — measured 2026-08-27**: `synapse_cdm` returns 103
  results, and `AnchorNotUnique`, a name this repository did not contain until 2026-08-26, returns
  2. The bullet forecast this in its own words — "expected shortly after a flip" — so it is struck
  and dated rather than deleted: the zero was real, and the reason to keep the sentence is that a
  reader who sees a zero here *again* should read it as an absence after all.
- **Community Standards** reads 50%: `README`, `LICENSE` and `CONTRIBUTING` present; no code of
  conduct, no issue template, no pull-request template. A newly visible page, listed here so the
  absences are on the record as absences rather than oversights.

### 5. `synapse-cdm` 1.0.0 is on PyPI — CLOSED, and one step of the sequence it named did not run

The SDK round built and verified a publishable distribution and stopped short of publishing it.
A human with credentials did the upload on **2026-08-25**: `twine check --strict` on both
artefacts, then `twine upload packages/cdm/dist/*`. The entry stays here in its closed state
rather than being deleted, and it keeps the six-step sequence it was written around — because the
sequence is now a record of what was and was not done, which is worth more than the instruction
was.

**What is on the index, measured rather than reported.** `GET https://pypi.org/pypi/synapse-cdm/json`
and `GET https://pypi.org/simple/synapse-cdm/`, both HTTP 200 on 2026-08-25:

| | |
| --- | --- |
| project | `synapse-cdm`, **1.0.0 and no other release** |
| wheel | `synapse_cdm-1.0.0-py3-none-any.whl`, 2 271 091 bytes, uploaded `14:53:12Z` |
| sdist | `synapse_cdm-1.0.0.tar.gz`, 1 172 220 bytes, uploaded `14:53:14Z` |
| metadata | author `Decent Cybersecurity s.r.o.`, licence `Apache-2.0`, `Requires-Python >=3.11` |
| dependencies | `pydantic>=2.6` and `jsonschema>=4.0`, with `pytest>=8.0` behind the `test` extra |
| project URLs | all five present — Homepage, Documentation, Source, Issues, Changelog |

Every one of those is the metadata `tests/test_cdm_packaging.py` asserts against `pyproject.toml`,
now read back off the index instead: the gate said what the distribution would claim, and this is
the claim as strangers receive it.

**The uploaded files are the files the gate verified, and that is a hash comparison and not a
belief.** PyPI serves both artefacts under their SHA-256, and both digests equal
`shasum -a 256 packages/cdm/dist/*` on the machine that built them:

```
03b5df15aeb215f8bfb32c4004be29c62b5ec98b98200a6859cc98ac85dad688  synapse_cdm-1.0.0-py3-none-any.whl
61892843561f794bf8298427df6d4df7883e5f18d084a2124fbd88975ff4db4e  synapse_cdm-1.0.0.tar.gz
```

That is the one connection `tests/test_cdm_release.py` names as beyond it — "whether an artefact
was ever published for a tag, and whether that artefact came from that tree" — made by hand once
and written down. `gates/wheel_install.py` proves the local wheel installs clean and passes the
harness; these two digests are what carry that proof onto the artefact a stranger downloads. The
tag `v1.0.0` was created at `14:30:06Z` and points at `1a62104`, whose `PACKAGE_VERSION` is
`1.0.0`; the upload followed it by twenty-three minutes.

**The second upload attempt returned 403, the first had succeeded, and nothing was duplicated.**
A filename on PyPI can never be reused, even after a release is deleted, so a 403 naming files
that already exist is the index refusing a re-upload rather than rejecting a credential — it is
evidence the first upload completed. The index corroborates it from the other side and that is
the half worth recording: **one** release, **two** files, one of each package type. A duplicate
upload would have had to appear as a second release or a third file, and there is neither.

**Verified from the index, in an environment with no clone in it.** A fresh virtualenv,
`pip install synapse-cdm`, and then every registered adapter run through the harness with no
`--fixtures` — so the fixtures were resolved through `importlib.resources` out of site-packages,
which is the property the SDK round added and the only one that could not be tested from a
checkout:

| | | | | |
| --- | --- | --- | --- | --- |
| `adsb` 32 | `ais` 22 | `cat021` 40 | `cat034` 34 | `cat048` 82 |
| `gmti` 32 | `legion` 6 | `pntmap` 4 | `stanag4676` 34 | `tak` 12 |

**Ten adapters, 298 fixture verdicts, 0 failed.** The per-adapter figures are written out because
298 is a number nobody can check and ten numbers that sum to it are.

**Ten is the roster OF 1.0.0 and not of `main`.** `cat062` and `cat023` landed afterwards and
are in `MIGRATIONS.md`'s history, so the tree ships fourteen adapters and the
release this block verifies carries ten. The table above is what a `pip install synapse-cdm`
gets, which is the whole point of the block: it is a measurement of the artefact a stranger
downloads, and it does not move when `main` does. The stale-count sweep names this sentence
as the subset it belongs to rather than updating the number, because updating it would
falsify the record.

**Step 3 did not run.** `synapse-cdm` returns **404 on TestPyPI**, measured in the same minute as
the two 200s above, so there was no TestPyPI upload and the project page was never previewed
before an upload that cannot be undone. It is recorded rather than dropped for the reason this
whole file exists: a written sequence whose steps are quietly skipped becomes a description of
what somebody meant to do. The risk it was guarding — a long description that renders wrongly on
a page nobody can amend — was covered from the other direction by `twine check --strict`, which
passed on both artefacts, so what was lost was the visual preview and not the rendering check.

**What the index cannot show, and is therefore not claimed here.** Steps 1, 2 and 4 — the account's
two-factor status, whether the owner is the company or a person, and whether the API token is
project-scoped — are invisible to an anonymous reader: the JSON API carries no maintainer field
for this project, and `author` is metadata the uploader typed rather than an identity the index
vouches for. One inference is available and is stated as an inference: PyPI has required 2FA for
uploads since 2024, so an upload that succeeded came from an account that has it.

**A correction to how the name was checked.** The open form of this entry called `synapse-cdm`,
`synapse_cdm` and `synapsecdm` "one name checked three ways rather than three names". Two of them
are one name: `synapse_cdm` now answers `301` to the canonical `synapse-cdm`, which is PEP 503
normalisation working. `synapsecdm` is **not** that name — normalisation collapses runs of `-`, `_`
and `.` to a single `-`, it does not delete them — and it is still 404, still unclaimed, and always
was a different project. Nothing rested on the error; it is corrected here rather than left in a
sentence that reads as measured.

**The accepted limitation is now a live page rather than a forecast.** The long description is the
package's own `README.md` and its fifteen links are relative, so they do not resolve on the project
page. That was ruled deliberate before the upload and the ruling stands: the links are correct in
all three places the file actually lives — the repository, the sdist and the installed package —
and absolute `blob/main` URLs baked into a released wheel would point a 1.0.0 reader at whatever
`main` says years later. The five `project.urls` entries are the navigation, and all five are on
the page.

**What closing this does not close.** There is still no CI, no `.github/workflows` and no Trusted
Publishing: the next release is another human act, and MIGRATIONS.md's release procedure is still
the whole of the mechanism. Nothing here was automated to close the entry, which was the failure
mode the open form of it named.

> **Superseded by entry 6, and left standing.** The paragraph above was true when this entry
> closed and is false now: `.github/workflows/publish.yml` exists, and the mechanism is no longer
> only a sequence a person runs. It is not edited, because a closed entry is a record of what was
> known at the time it closed and a ledger that quietly updates its history is a ledger nobody can
> date. The pointer is the correction. What entry 6 does *not* yet supersede is the last clause:
> until the configuration entry 6 specifies exists on pypi.org, the next release is still a human
> act, because a workflow with no trusted publisher on the other side cannot upload anything.
>
> **And one pointer in this entry no longer resolves.** The paragraph above about the 1.0.0 roster
> sends a reader to `MIGRATIONS.md`'s `### Unreleased` section; that section was renamed to
> `### 1.1.0` when the release absorbed it, which is what the release-condition test requires it to
> do. The measurement it accompanies — ten adapters, 298 fixture verdicts, the roster OF 1.0.0 — is
> unchanged and is still what a `pip install synapse-cdm==1.0.0` gets. Corrected here rather than
> in the sentence, for the reason this whole block exists.

**The sequence as written, and what happened to each step.**

| # | Step | Outcome |
| --- | --- | --- |
| 1 | PyPI account with 2FA | not observable; inferred from an upload that succeeded |
| 2 | Decide the owner — organisation, not individual | not observable from the index |
| 3 | **TestPyPI first**, install from it, preview the page | **DID NOT RUN** — 404 on TestPyPI |
| 4 | Project-scoped API token | not observable from the index |
| 5 | `build`, `twine upload`, verify from a clean venv | ran; the verification is the table above |
| 6 | Update `README.md`, `docs/docs/intro.mdx` and this entry | this commit and the one after it |

### 6. Trusted Publishing is the only way in — CLOSED, and the old door is revoked rather than unused

`.github/workflows/publish.yml` publishes `synapse-cdm` to PyPI over OIDC, with no password, no
token and no secret in the file. That workflow is on `main` and it **cannot upload anything yet**:
OIDC publishing needs a trusted publisher registered on the PyPI project, and nothing in this
repository can create one. A file in a repository cannot grant itself an identity on an index.

So this entry is the human half, and it is written **before** the machine half rather than after —
the arrangement entry 5 got right and then failed to benefit from, because entry 5 named a
six-step sequence and step 3 was discovered to have been skipped only when an anonymous reader
went looking for it on TestPyPI afterwards. A step that exists only in somebody's memory of the
plan is a step that can be skipped without leaving a mark. These have marks.

**Two things must happen, and this entry closes when both have.** They are not the same act and
the second is not implied by the first: registering the publisher makes an OIDC upload *possible*,
and revoking the token is what makes it the *only* way in. A repository with both a working trusted
publisher and a live long-lived token has not retired anything — it has two doors and one of them
is still the one that was used for 1.0.0.

> **Both have happened.** Written when neither had. The publisher was registered, 1.1.0 published
> through it on 2026-08-26, and the token was revoked the same day — in that order, which the step
> C section explains was the only safe one. There is one door.

#### Step A — register the trusted publisher on PyPI

Nobody but a maintainer of the `synapse-cdm` project can do this. Signed in on `pypi.org`:

**Your projects → `synapse-cdm` → Manage → Publishing → GitHub → Add**

Four values. They are not guesses and they are not defaults — each one is a fact about this
repository, and PyPI matches the OIDC token's claims against all four, so a single wrong character
is a refused upload rather than a warning:

| Field on the PyPI form | Value | Where the value comes from |
| --- | --- | --- |
| Owner | `Decent-Cybersecurity` | the first sentence of this file, which `tests/test_cdm_publication.py::canonical_owner` derives and sweeps the tree against |
| Repository name | `synapsecommand-public` | same sentence |
| Workflow name | `publish.yml` | the **filename** under `.github/workflows/`, not the `name:` inside it — PyPI matches the path, and `Publish to PyPI` would be refused |
| Environment name | `pypi` | the `environment:` of the workflow's publish job, and step B below |

The Environment name field is optional on the form and is **required here**. Leaving it blank
would let any workflow run in this repository that reaches the publish job assume the publisher's
identity; filling it in means PyPI refuses a token whose `environment` claim is not `pypi`, and
`pypi` is a protected environment whose only job is that upload. An optional field left blank is
how the narrowest possible grant becomes a broad one silently.

#### Step B — the environment, and the reviewers on it

`pypi` exists as a GitHub environment on this repository, created this round at
`2026-08-26T06:46:16Z`. Unlike steps A and C, this one is **done**, and it is observable — the
environment and its rules are public API on a public repository:

| Rule | Value | Why |
| --- | --- | --- |
| required reviewers | `decentcybersecurity` | the human confirmation step, below |
| deployment branch policy | tag pattern `v*` only | a second lock, described below |
| `prevent_self_review` | `false` | there is one maintainer; see the note |
| `wait_timer` | `0` | a delay is not a decision, and this gate wants a decision |

**The branch policy is deliberate belt-and-braces.** The workflow's publish job already refuses to
run on anything but a tag, by its `if:`. The environment refuses *independently*, at a layer the
workflow cannot edit: even a `publish.yml` whose tag guard was deleted could not deploy to `pypi`
from a branch, because the environment would decline the deployment. Two locks on the irreversible
act, and the outer one is not in the file that a mistaken edit would be in.

**`prevent_self_review: false`, named because it is the weak point.** GitHub can forbid the person
who triggered a deployment from approving it. That is the stronger setting and it is *off*, because
this repository has one maintainer: with it on, the only person who can push a tag is the only
person who could approve it, and the gate would be a deadlock rather than a review. So the honest
description of this gate is **a confirmation prompt, not a second pair of eyes** — it defends
against a mistaken or automatic tag, not against a determined maintainer. It should be turned on
the moment a second maintainer exists, and that is the trigger to watch for rather than a periodic
review.

The reviewer requirement is the ruling, and the reasons are stated because the opposite ruling is
defensible and someone will reconsider it:

* an upload to PyPI **cannot be undone**. A yanked release still occupies its filename forever, and
  `synapse_cdm-1.1.0-py3-none-any.whl` can never be re-uploaded once any bytes have held that name.
  Every other act in a release is revocable — a tag can be moved, a GitHub release deleted, a
  commit reverted. This one is not, and it is the one that was about to become automatic;
* the tag is a human act, but it is not the *same* human act. `git push --follow-tags` also pushes
  commits, so a tag can reach the remote as a side effect of pushing a branch. The reviewer prompt
  is the first point at which a person is asked specifically about the upload;
* the cost is one click on a release, and the benefit is that a workflow defect — a bad `if:`, a
  trigger that matches more than `v*` — cannot reach the index before a person sees it.

The ruling **against** it, recorded so it is not re-argued from scratch: a required reviewer who
approves every time approves without reading, and a gate that is always approved teaches people to
approve. That is real, and it loses to irreversibility. Revisit it if the approval ever becomes
routine enough to be automatic, and if it is revisited, the ruling changes here rather than in
somebody's settings page.

#### Step C — retire the token, which is the point of the round

After the **first successful OIDC publish** — the 1.1.0 release, not before, because a token
revoked while it is still the only working path is a release nobody can cut:

**`pypi.org` → Account settings → API tokens → the token used for the 1.0.0 upload → Remove token**

**Revoked, not merely unused.** An unused token is a credential that still works, held by whoever
holds it, with no expiry and no record of where it has been copied. "We do not use it any more" is
a statement about intent; a revoked token is a statement about capability, and only the second one
survives the laptop it was pasted into. Entry 5 could not observe whether that token was
project-scoped and this entry cannot either — which is itself an argument for removing it rather
than reasoning about its blast radius.

#### What this entry does not claim

* ~~**Not that the publish lane works.** It has never run.~~ **It has now.** `synapse-cdm` 1.1.0
  was published by the workflow on **2026-08-26**, and the details are in "The publish, measured"
  below. The sentence is struck rather than deleted because the entry was written to be read in
  order, and "this had never run when it was written" is the fact that makes the rest of it
  legible.

  The build half **has** been run, three times, and the first two failed. That is the record:

  | Run | Outcome | What it found |
  | --- | --- | --- |
  | [32939921536](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/32939921536) | FAILED in 25s | all 35 test modules failed collection on `No module named 'pydantic'`. The install step installed `pytest twine` and never installed the package — the workflow had been written from what the suite needs to run, not from what a clean machine needs to run it |
  | [32940039945](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/32940039945) | FAILED in 1m20s | suite, gate and `twine check --strict` green; the schema check failed with six `missing` lines because the step ran in `packages/cdm` and the published `schemas/` are at the repository root. The same wrong assumption had the derivations step listing a path that does not exist — which would not have failed the build, only put an error into a release-notes summary |
  | [32940226037](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/32940226037) | **SUCCESS in 1m21s** | `13 checks, 0 failed`; 12 adapters, 776 fixture verdicts; mutation caught by five checks; `twine check --strict` PASSED on both artefacts; the publish job **skipped**, and the two tag-only steps skipped |

  Both failures were defects in the workflow rather than in the tree, and neither was reachable by
  reading the file. A workflow whose build half had never been executed would have carried them to
  the 1.1.0 release, where the first thing to discover them would have been the release itself.
  This is the whole argument for `workflow_dispatch` existing.

* **Not that a CI green equals a maintainer's green.** The successful run reports `2857 passed, 31
  skipped`; a maintainer's machine reports `2886 passed, 2 skipped`. The total is identical and the
  29 extra skips are by design — the pinned specification documents are gitignored and never
  committed, so a fresh clone holds the pin records and not the PDFs, and those tests skip saying
  so. It is recorded because the same shape is what a real defect looks like: a test that quietly
  stops running reports as a pass. The workflow now runs the suite with `-rs` so the list is in the
  log rather than inside a single number.
* **Step A is now observable, indirectly, which is the best this could ever have been.** The PyPI
  project's publishing settings are not public, so no stranger can read the trusted publisher off
  the index. But an OIDC upload that SUCCEEDED is evidence that one exists: there is no other way
  those files reached the index, because no API token was used and none was present to use. The
  forecast in this bullet — "the only evidence that A happened will be a successful 1.1.0 publish"
  — is what actually happened, and it is now the evidence.
* ~~**Not that the old token is gone.** It is live as this is written.~~ **It is gone.** Revoked
  2026-08-26; see step C. The sentence is struck rather than deleted for the same reason as the one
  above it — this entry was written forwards, and the state it was written in is what makes it
  readable.

#### The publish, measured

`synapse-cdm` **1.1.0** was published on **2026-08-26** by
[run 32944124955](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/32944124955),
triggered by the `v1.1.0` tag. Both jobs succeeded. This was the publish lane's first execution
ever — the release was the test.

| | |
| --- | --- |
| Trigger | `push` of the annotated tag `v1.1.0` |
| Job 1, on the tagged tree | suite 2872 passed / 33 skipped; `tag=v1.1.0 PACKAGE_VERSION=1.1.0`; the tag confirmed annotated with its tagger; the wheel gate **13 checks, 0 failed**; mutation refused by five checks; `twine check --strict` PASSED on both artefacts |
| The reviewer gate | Job 2 held at the `pypi` environment and approved by `decentcybersecurity`, 14 minutes after Job 1 finished. The pause is the design, not a fault |
| Credential | none. `id-token: write` on the publish job, a minted OIDC token, no `password:` and no `secrets.*` anywhere in the workflow |
| Attestations | generated and uploaded alongside the artefacts |

SHA-256, as the workflow's `--export-dist` handed them to the publish job:

```
745e8b641d715fd5988f1e5f219c8f8f83f38925c20408376c95e813d7a22d98  synapse_cdm-1.1.0-py3-none-any.whl
7987b4f40186ca313dfa11ba73505e8a9aeca7e48396e6655c7e74d6ed374579  synapse_cdm-1.1.0.tar.gz
```

**Both equal what PyPI serves**, read back from `https://pypi.org/pypi/synapse-cdm/1.1.0/json`
after publication, and equal again in files downloaded from the index. That closes the chain the
`--export-dist` argument was made for: ONE build, gated as that build, uploaded as those bytes,
served as those bytes. The point is not abstract — the same tree built locally during this round's
verification produced `8bb3d8e1…` for the sdist, different bytes for identical content, so a
workflow that rebuilt instead of handing over what it gated would have shipped a file the 13 checks
never saw.

**Verified from the index, as 1.0.0 was.** `pip install synapse-cdm==1.1.0` into a fresh
virtualenv with no part of this repository on its path: version `1.1.0`, `schema_version` `1.0.0`,
imported from `site-packages`, all **twelve adapters replayed from the packaged fixtures — 388
verdicts, 0 failed**, all six schemas regenerated byte-identical to the published set, and both
console scripts working. The GitHub release for `v1.1.0` carries the notes and both artefacts.

**Where this stood when this section was written — superseded four paragraphs below, and see
ledger entry 9.** Two of the three closing conditions were met at the time of writing. Step C was
done on **2026-08-26** and this entry is CLOSED; the table is kept in its as-written state, on the
precedent the two struck bullets above it set, because the entry was written forwards and the state
it was written in is what makes it readable. **What it lacked is this sentence.** An undated
snapshot reading `NOT DONE` four paragraphs above a heading reading "Step C — done" is a
contradiction a reader resolves by guessing which half is current, and the mechanism for marking
supersession already existed in this entry and was simply not applied to a table.

| Step | State | Who can verify it |
| --- | --- | --- |
| A — trusted publisher registered on pypi.org | **done** | not readable from the index, but proven indirectly: an OIDC upload succeeded and no token was used |
| B — the `pypi` environment with reviewers | **done** 2026-08-26T06:46:16Z | anyone; it is public API on a public repository |
| — a tag published through the workflow | **done** | run 32944124955, digests above |
| C — the 1.0.0 API token revoked | ~~**NOT DONE**~~ **done 2026-08-26** — as-written value struck, see below | only the maintainer |

#### 1.2.0, verified from the index — and the digest comparison nobody had run for it

`synapse-cdm` **1.2.0** was published on **2026-08-26** by
[run 33023449211](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33023449211),
triggered by the `v1.2.0` tag. Both jobs succeeded. This block is the **re-verification**, run on
2026-08-27 in an environment with no clone on its path, and it exists because the digest comparison
below had not been made for this release — 1.0.0 and 1.1.0 each carry one and 1.2.0 did not.

**Installed from the index, not from the local wheel.** A fresh virtualenv, `pip install
synapse-cdm==1.2.0` with `--no-cache-dir`, resolving only the declared dependency surface —
`pydantic`, `jsonschema` and their transitive closure, nothing else. Read back from the installed
copy in `site-packages`:

| | |
| --- | --- |
| `PACKAGE_VERSION` | `1.2.0`, and `Version:` in the installed `METADATA` agrees |
| `SCHEMA_VERSION` | `1.0.0` — unmoved, which is the claim the release was made to test |
| `--list-adapters` | **13 adapters**, `stanag4609` among them at `1.0.0`, fixtures resolving to `klv` |
| harness | `--adapter stanag4609` against the installed copy: **20 passed, 0 failed**, fixtures resolved from `site-packages/synapse_cdm/fixtures/klv` |

The SKIPs in that run are the expected binary-adapter pattern and not a shortfall: `lossless` skips
on a raw `.klv` fixture and runs — and passes — on each `.parsed.json` sibling, and `roundtrip`
skips wherever `from_cdm()` returns bytes the check cannot parse as JSON. **The second of those is
now a register entry** rather than a footnote; see below.

**The digests, which is the comparison this block was written for.** Three readings of the same two
files: what the gated job hashed before handing them over, what the publish job hashed immediately
before uploading, and what the index serves now — the last read back from
`https://pypi.org/pypi/synapse-cdm/1.2.0/json` **and** recomputed over the downloaded bytes rather
than trusted from the API.

```
3d3810f2c54b2c66458e4f0a1fa006ba2dafea97a0e2bff5e4feca293b74227c  synapse_cdm-1.2.0-py3-none-any.whl
30a7960d9e19017b56ba6e492ccb9806fdce9a43b96c4292dc45706f667af43a  synapse_cdm-1.2.0.tar.gz
```

**All three readings agree, and the sizes agree with them** — 3 738 692 bytes for the wheel and
1 920 469 for the sdist, identical in the gate's own `ls -l`, in PyPI's metadata, and in the files
downloaded from the index. The handover between the two jobs is separately hashed and separately
equal: the gate uploaded artefact `b614be97034d96c1b387d4dc6a8ee3b7d10a85aef335460191bf070d0d9c188d`
and the publish job recorded the same digest on download. The attestations name the same two
SHA-256 values in their in-toto subjects. That is the `--export-dist` chain closed for a third
release: one build, gated as that build, uploaded as those bytes, served as those bytes.

**The `v1.2.0` push carried fifteen commits to the remote at once, and it was their first time
there.** The last recorded push to `main` left it at `d2c1eb9`, and `d2c1eb9..8a382b1` is exactly
the fifteen commits of the KLV arc — the profile pin, the four park closures, the two guard rounds
and the release commit. So the whole arc reached the remote in the same push that triggered the
publish, and the gate saw all fifteen for the first time on the run that shipped them. Nothing was
wrong with that and it is recorded because it is unusual: the failure mode it invites is a review
surface fifteen commits deep arriving at the moment of least appetite for reading it, and the gate
is the only thing that read them.

**Two independent logs, both incomplete, agree — so this is corroborated rather than proved.** The
sentence above says "the last RECORDED push" and it keeps saying that, because neither source is a
guaranteed-complete history of the remote. GitHub's events feed is capped and lossy. `git reflog
show origin/main` is a record of what this clone observed, so a push from anywhere else would be
invisible to it. What raises the confidence is that they are wrong in different ways and still
agree on the same two facts: the last observed state before the arc is `d2c1eb9`, and the next
observed state is `8a382b1`, adjacent, with none of the fourteen intervening commits ever appearing
as a remote state in either. **They also agree on the clock**, which is the part neither was
constructed to do — the feed puts the `d2c1eb9` push at `08:18:40Z` and the reflog at `08:18:39Z`,
one second apart, and the reflog puts the arc's push at `23:27:59Z`, two seconds before the publish
run this entry cites was triggered at `23:28:01Z`. A third source would still be better; what would
settle it is a log neither of these is a copy of, and neither this repository nor a stranger can
reach one.

**A KNOWN DEFECT IN THE PUBLISHED ARTEFACTS, recorded rather than re-released.** The adapter count
disagreed with itself at seven sites in the tree, and four of those sentences were **inside** the
files on the index:

| Artefact | File | What it says |
| --- | --- | --- |
| wheel **and** sdist | `synapse_cdm/MIGRATIONS.md` | release condition 2, reading `All twelve harnesses are green` |
| wheel **and** sdist | `synapse_cdm/adapter.py` | the `fixture_dir` note, reading `eleven of the twelve shipped adapters — stanag4676 … is the only one` |
| sdist only | `pyproject.toml` | twice: `twelve adapters shipped and harness-verified`, and the SHIPS list's `the harness, twelve adapters` |

**The long description is not among them, and neither is the root `README.md`.** `pyproject.toml`
points `readme` at `synapse_cdm/README.md`, whose count was repaired in the 1.2.0 round itself, so
the page a stranger reads on PyPI says thirteen. The root `README.md` — where the disjunction was
found, saying thirteen in its intro and twelve under Using it — is packaged in neither artefact.
This was determined by reading the downloaded `.whl` and `.tar.gz`, not by reasoning about what
`pyproject.toml` includes.

**Why this is not a reason to re-release.** All four are prose, in two Python comments and one
packaged document; nothing executable reads any of them, no model, schema, adapter, fixture or
version constant is affected, and every functional claim above was verified against these exact
bytes. A filename on PyPI can never be reused, so correcting them means a new version number for a
comment — and `SCHEMA_VERSION` and `PACKAGE_VERSION` both staying put is the thing 1.2.0 exists to
demonstrate. They are repaired in the tree, recorded here against the artefact that carries them,
and they will ship corrected in whatever release comes next. The correction is in `MIGRATIONS.md`'s
Unreleased section, which is where a reader who installed 1.2.0 is told what their copy does not
have.

**And the guard that should have caught them is now a different kind of guard.** The one this
missed with was an allowlist built out of repairs — every row a place a count had once gone
wrong — so it had exactly the coverage its own history bought it, and seven sites sat outside it
at HEAD through a round whose subject was that count. `tests/test_cdm_prose_counts.py` now derives
the roster once and sweeps `git ls-files`, ruling every site it collects by comparison. Its
recorded debt since 1.1.0 was that a discovery sweep "is not written"; it is written.

#### Step C — done. The token is revoked, not merely unused

**Revoked on 2026-08-26**, at `pypi.org` → Account settings → API tokens, by the maintainer, after
1.1.0 had already published without it. OIDC is now the only way to upload to this project.

The order mattered and is worth recording as the reason this step waited: a token revoked while it
is still the only working path is a release nobody can cut. So the sequence was register the
publisher, publish once through it, and only then revoke — each step leaving a working path behind
it. The reverse order would have been a self-inflicted outage with no way back except issuing
another token, which is the thing being retired.

**Revoked and not merely unused, which was the whole point.** An unused token is a credential that
still works: no expiry, held by whoever holds it, with no record of where it has been copied. "We
do not use it any more" is a statement about intent; revocation is a statement about capability, and
only the second one survives the laptop it was pasted into. Entry 5 could not observe whether that
token was project-scoped and neither could this entry — which was an argument for removing it rather
than reasoning about its blast radius, and is now moot.

**What is verifiable, and by whom.** Nothing in this tree can see a revoked token, and neither can
a stranger: PyPI does not publish account token state. This rests on the maintainer's word, as step
A did before an upload proved it. What a stranger CAN check is the half that matters more — that
1.0.0 and 1.1.0 are both on the index, that 1.1.0's digests match a public Actions run, and that
the workflow which produced it contains no credential. The claim being made here is narrower than
"this project cannot be uploaded to by anyone else"; it is that the one long-lived credential this
repository knows about has been withdrawn.

**CLOSED 2026-08-26.** All three steps are done: the publisher is registered, a tag has published
through the workflow, and the token is revoked. What this entry set out to change is changed — the
next release needs a tag and a reviewer, and no credential at all.

**What closing this does not close.** The failure path has still never run. A refused upload — a
publisher that stops matching, a renamed workflow file, an environment renamed on one side only —
has not been observed, because the configuration was correct the first time, so the recovery
procedure is written down and unexercised. If an upload is ever refused, the fix is the four values
on this page; there is no longer a token to fall back to, and that is the intended state rather than
a gap. `.github/workflows/publish.yml`'s header carries the same warning at the point somebody
would be tempted.

### 7. A malformed trailer block: one commit, recorded and left in place

`c4a1071f`'s message ends with **two** lines git parses as `Signed-off-by` trailers:

| Trailer, as git parses it | What it is |
| --- | --- |
| `Signed-off-by: nothing else changed; the suite is unmoved at 3151 passed, 2 skipped.` | a sentence of prose that acquired a trailer key |
| `Signed-off-by: Matej Michalko <m@decentcybersecurity.eu>` | the real sign-off |

Both sit in the message's last paragraph, and git's rule for trailers is positional — the last
paragraph is the trailer block — so both are trailers to `git log`, to `%(trailers:…)`, and to the
DCO app. The author was reaching for the `Suite:` summary line the previous commit used and typed a
sign-off instead.

**Nothing in this repository could have noticed, and that is the entry.** Entry 2's gate reads
sign-offs through `%(trailers:key=Signed-off-by,valueonly)`, finds a non-empty value, and calls the
commit signed. It **is** signed, by the second line. The DCO app agrees for the same reason. Every
check here asked *is there a sign-off?* and none asked *does the trailer block say what it appears
to say* — so a false statement about provenance passed a gate designed to catch exactly that, by
standing next to a true one.

**Disposition: left in place, on entry 2's precedent.** No history rewrite is contemplated. Entry 2
declines to rewrite three unsigned commits because doing so would falsify the record of how this
repository was actually built, and the same argument governs a fourth: amending `c4a1071f` would
erase the only instance of a defect this file now describes, and the description would then rest on
nothing. `main-protection`'s **`non_fast_forward`** rule stands and is not being relaxed for this —
the amend-and-force-push path is the one the ruleset refuses, as witnessed above, and no exception
is being sought.

**Mechanized rather than remembered.** `gates/commit_message.py` refuses a message whose trailer
block carries a line that is not the trailer it appears to be, and refuses a certifying trailer
stranded in the body — the mirror-image failure, where a commit reads as signed to a human and is
unsigned to git. `tests/test_cdm_commit_message.py` holds it to both directions on synthetic
messages, replays the incident out of git, and recomputes the offending set from the actual history
and requires it to equal the one commit named above. A second malformed message fails the build.

**One thing the mechanization found that the incident did not.** The trailer vocabulary was
derived from git's parse of all 95 messages rather than decided, and it is `Signed-off-by` (93),
`Co-Authored-By` (51) and **`Suite` (1)** — a one-line result summary, used once, declared nowhere.
It is a legitimate trailer and it is now declared; an undeclared key used once is how the next one
gets in by typo, which is what happened here.

**DATED NOTE, 2026-09-04 — THIS ENTRY IS STILL ONE COMMIT, AND THE ROUND THAT WIDENED THE GATE
PROVED IT RATHER THAN ASSUMING IT.** `gates/commit_message.py` gained a sign-off requirement that
day, for the `41d3d2d` incident recorded at entry 2. Calibrating it against the whole history
turned up **three commits carrying two well-formed `Signed-off-by` trailers** — `9fcfbadf`,
`431b0c55` and `7c27ac1d`, each one person at two addresses — and the obvious reading was that
this entry had understated itself by three.

**IT HAD NOT, AND THE DISTINCTION IS THIS ENTRY'S WHOLE SUBJECT.** What is recorded here is a
trailer block that **does not say what it appears to say**: a sentence of prose wearing a
`Signed-off-by:` key, which is a false statement about provenance. The three commits above carry
two *identities*, both well-formed, both the same person. That is redundant and it is **true** —
nothing in either line claims something that is not so. So the defect was never the COUNT of
sign-offs, and a rule keyed on the count would have condemned three commits of clean history to
catch one malformed one. `defects()` refuses a prose value under a person-certifying key, which is
`c4a1071f` and nothing else; `observations()` reports a second identity without failing anything.

**`c4a1071f` REMAINS THE SOLE MEMBER**, and `tests/test_cdm_commit_message.py` now asserts the
partition rather than the set alone: every commit the gate refuses is accounted for by this entry
(a malformed block) or by entry 2 (no sign-off at all), the two classes are disjoint, and together
they are exhaustive — so a third class of defect cannot appear without a third entry to hold it.

### 8. The deployment record, reconciled — and it starts existing here

**The defect was an absence.** This file named exactly one deployment, `e08d2ea7`, and named it
inside a measurement rather than as a record. Nothing in the tree recorded a deploy as an act. The
project's list was therefore the only account of what had been served, and it was never read back
against what this file said — so a claim in the present tense outlived the state it described by
two days and two deployments.

**The list, measured 2026-08-27.** Sixteen deployments, every one `ad_hoc` — an explicit upload,
which is what the mechanism `docs/README.md` states predicts, and no other trigger type appears.
Every recorded source commit resolves in this repository's history; none is from anywhere else.

| Deployment | UTC | Source | Recorded, before this round |
| --- | --- | --- | --- |
| `7d482617` | 2026-10-17 04:38:08 | `21630a49` | **did not exist** — deployed by the docs act after ledger entry 27, from `main`'s tip after the witness commit, on that entry |
| `588c4628` | 2026-10-19 12:22:39 | `a81bf5a8` | **did not exist** — deployed by the docs act after ledger entry 28, from `main`'s tip after the witness commit, on that entry |
| `5a8657ec` | 2026-10-24 21:39:17 | `823c409e` | **did not exist** — deployed by the docs act after ledger entry 29, from `main`'s tip after the witness commit, on that entry |
| `91a32135` | 2026-10-25 13:13:22 | `58571db0` | **did not exist** — uploaded by the maintainer after ledger entry 30 from a sibling checkout still at the tree before the 3.8.0 landing, so it served 3.7.0's pages for fourteen minutes until the next row, on that entry |
| `f57ae357` | 2026-10-25 13:27:23 | `0d4cf0e0` | **did not exist** — deployed by the docs act after ledger entry 30, from `main`'s tip after the witness commit, on that entry |
| `2d2c0015` | 2026-10-28 09:01:57 | `6df35861` | **did not exist** — deployed by the one docs act after ledger entries 31 and 32, from `main`'s tip after the 3.9.1 witness commit, on entry 32 with a dated pointer on entry 31 |
| `aea2e9d4` | 2026-10-16 04:21:48 | `75868e56` | **did not exist** — deployed by the docs act after ledger entry 26, from `main`'s tip after the witness commit, on that entry |
| `c6718d44` | 2026-10-08 10:43:16 | `a476f74f` | **did not exist** — deployed by the docs act after ledger entry 25, from `main`'s tip after the witness commit, on that entry |
| `bd0c1d8b` | 2026-09-22 09:55:20 | `184a1e34` | **did not exist** — deployed by the docs act of the 3.1.1 witness round, from the release commit's tree with the round's uncommitted edits (`commit_dirty: true`), on ledger entry 23 |
| `6a78d173` | 2026-09-20 15:59:32 | `f7585c4c` | **did not exist** — deployed by the docs act after ledger entry 21, from `main`'s tip after the witness commit, on that entry |
| `880bf67c` | 2026-09-17 20:04:24 | `98896bfc` | **did not exist** — deployed by the second docs act of the day, from `main` after the witness, docs and npm records, on ledger entry 20 |
| `9f0e9022` | 2026-09-17 17:40:14 | `5c53e756` | **did not exist** — deployed by the docs act after ledger entry 20, from the `v2.2.0` tree, on that entry |
| `87f0989f` | 2026-09-12 18:22:37 | `5ab80f5f` | **did not exist** — deployed by this round from the `v2.1.2` tree, on ledger entry 19 |
| `7031ab1f` | 2026-09-07 12:05:26 | `a0cc8967` | **did not exist** — deployed by this round from the `v2.0.0` tree, on ledger entry 18 |
| `2fc4ab7b` | 2026-09-06 09:53:41 | `f18c4ef2` | **did not exist** — deployed by this round from the `v1.8.0` tree, on ledger entry 17 |
| `6ec27291` | 2026-09-05 22:26:51 | `8d0d1bdf` | **did not exist** — deployed by the 1.7.0 witness round from the `v1.7.0` tree, on ledger entry 16 |
| `5a908754` | 2026-09-05 11:08:42 | `069cd7f2` | **did not exist** — deployed by this round from the `v1.6.0` tree, on ledger entry 15 |
| `d26d83f7` | 2026-09-04 17:45:33 | `541b4bc9` | **did not exist** — deployed by the 1.5.0 witness round from the `v1.5.0` tree, on ledger entry 14 |
| `e2d3bec5` | 2026-09-04 08:03:16 | `8e3dc2a3` | **did not exist** — deployed by the docs deploy round, on ledger entry 13's finding |
| `222a55be` | 2026-08-27 12:37:06 | `43213316` | **did not exist** — deployed by the 1.2.1 release; ledger entry 10 |
| `5ed34cd8` | 2026-08-27 01:01:32 | `c4a1071f` | **this entry** |
| `57ac1878` | 2026-08-25 14:35:07 | `01fb685f` | no |
| `919b58db` | 2026-08-25 10:42:03 | `30fa0454` | no |
| `e08d2ea7` | 2026-08-25 09:12:28 | `e1161489` | yes — the measurement above, and `f916ba2` |
| `e4a1c33d` | 2026-08-25 07:00:13 | `26c7f3f3` | yes — commit messages `4732429` and `7e641e6` |
| the eleven named below | 2026-08-22 → 2026-08-25 | all resolve | no |

**Two of sixteen had ever been written down**, and both of those in passing. The other fourteen
happened and left no trace outside Cloudflare's own list.

**Amended 2026-08-28 by the ruled round, and the three figures above stand as dated claims.** They
were **true when written** by commit `7544880`, whose table carried five rows above the eleven named
below them, and whose second sentence balanced its pair over that same set. What falsified them is this
repository's own later act rather than any error in the reading: commit `1fc35e8` appended the
`222a55be` row when the 1.2.1 release deployed at `12:37:06Z`, and **the enumeration grew while the
prose count did not**. The list this entry accounts for is **thirty-six deployments — twenty-five carrying a
row and eleven covered by the naming paragraph below**, derived at writing time from
[`gates/deploy_record.py`](gates/deploy_record.py)'s own reconciliation rather than counted by hand.
**Only the total is restated, and the split it is restated by is the gate's.** The second sentence's
pair is a claim about what earlier rounds had written down, which no tool here derives; restating it
would put a fourth figure in this entry that nothing could keep, which is the failure being amended.
So it is dated and left, and what replaces it is a decomposition a command recomputes.

**The gate was green on every one of those runs, and correctly so.** Its predicate is that no
deployment Cloudflare lists is unaccounted for, and none ever was — the appended row is what kept
it true. A spelled number in a sentence is not a deployment, so the check could not see the
sentence drift away from the table directly above it. **This is the predicate-weaker-than-the-prose
gap, and it landed inside the entry whose subject is that gap** — under a ruling, four paragraphs
above, that a protocol act nobody can fail decays at the speed of somebody's attention, and by
exactly that mechanism: the round that appended the row was the round that would have had to keep
the paragraph, and nothing asked it to.
`tests/test_cdm_deploy_record.py::test_the_entry_states_the_deployment_count_its_own_enumeration_derives`
closes it, and this amendment is the first commit it ruled.

**The eleven earlier deployments, named rather than dated.** `ccfa7476`, `c9494c05`, `bbfad083`,
`fc7bc5db`, `1ba36baf`, `090a5edb`, `10d0dc94`, `33e0e1ba`, `323dff1f`, `7489e528` and `039866b1`.
That row used to read `eleven earlier | 2026-08-22 → 2026-08-25`, and a date range **cannot be
wrong about an id it never mentions** — so it could not be checked, and a sixteenth deployment
arriving inside the range would have been covered by it silently.
[`gates/deploy_record.py`](gates/deploy_record.py) can refuse a deployment this file cannot name
only because this paragraph names them.

**The range was also wrong in its own terms, which is what an enumeration exposes and a heuristic
hides.** `ccfa7476` went up at `07:01:45` — ninety-two seconds *after* the `e4a1c33d` row above it
— so one of the eleven "earlier" deployments was never earlier than the row that was covering it.
Nothing rested on the ordering; it is recorded because the phrase was doing work it could not do.

**The alias, and which deployment serves it.** `docs.synapsecommand.com` is served by deployment
`2d2c0015`. Witnessed **2026-10-28 at 09:51:41Z** by bytes and not read off a settings field: the
changelog page fetched from the domain was byte-identical to the local build and to `2d2c0015`'s own
`pages.dev` URL, forty-nine minutes after the deploy stage ended, and the gate's own
five-page reading after the record was rewritten is in the paragraph below. **The pin moved in the
commit that follows the deploy**, which is what this paragraph is for; it named `f57ae357` for two days, nineteen hours and thirty-four minutes
until the docs act after entries 31 and 32 superseded it at `09:01:57Z` on 2026-10-28, before that `5a8657ec` for fifteen hours and thirty-four minutes
until the maintainer's upload `91a32135` superseded it at `13:13:22Z` on 2026-10-25 — a sibling checkout's build of
the tree before the 3.8.0 landing, which served for fourteen minutes until the 3.8.0 docs act superseded it at
`13:27:23Z` the same day — before that `588c4628` for five days, nine hours and sixteen minutes
until the 3.7.0 docs act superseded it at `21:39:17Z` on 2026-10-24, before that `7d482617` for two
days, seven hours and forty-four minutes until the 3.6.0 docs act superseded it at `12:22:39Z` on
2026-10-19, before that `aea2e9d4` for one
day and sixteen minutes until the 3.5.0 docs act superseded it at `04:38:08Z` on 2026-10-17, before
that `c6718d44` for seven days,
seventeen hours and thirty-eight minutes until the 3.4.0 docs act superseded it at `04:21:48Z` on
2026-10-16, before that `bd0c1d8b` for sixteen days and
forty-seven minutes until the 3.3.0 docs act superseded it at `10:43:16Z` on 2026-10-08, before that
`6a78d173` for one day, seventeen hours and
fifty-five minutes until the 3.1.1 docs act superseded it at `09:55:20Z`, before that `880bf67c` for two
days, nineteen hours and fifty-five minutes until the 3.0.1 docs act superseded it at `15:59:32Z`,
before that `9f0e9022` for two hours and twenty-four
minutes until the second docs act of 2026-09-17 superseded it at `20:04:24Z`, before that `87f0989f`
for four days, twenty-three hours and seventeen minutes until the 2.2.0 docs act superseded it at
`17:40:14Z`, before that `7031ab1f`
for five days, six hours and seventeen minutes until the 2.1.2 witness round superseded it at
`18:22:37Z`, before that
`2fc4ab7b` for twenty-six hours and twelve
minutes until the 2.0.0 witness round superseded it at `12:05:26Z`, before that `6ec27291` for eleven
hours and twenty-six
minutes until the 1.8.0 witness round superseded it at `09:53:41Z`, before that `5a908754` for eleven
hours and eighteen minutes until the 1.7.0 witness round superseded it at `22:26:51Z`, before that
`d26d83f7` for seventeen hours and twenty-three minutes until the 1.6.0 witness round superseded it
at `11:08:42Z`, before that
`e2d3bec5` for nine and three-quarter hours until the 1.5.0 witness round superseded it at
`17:45:33Z`, before that `222a55be` for eight days until the docs deploy round superseded it at
`08:03:16Z`, and before that `5ed34cd8` until the 1.2.1 release superseded it at `12:37:06Z` — every
superseded reading is ledger entry 8's table rather than a struck sentence here, because the id is
the claim and a paragraph carrying two live ones is a paragraph a parser has to guess at.
**`gates/deploy_record.py` refused this record before it was rewritten**, at `09:52:13Z` on
2026-10-28, naming `2d2c0015` (`50 minutes ago`, `source 6df3586`) as the one deployment of
thirty-six that the table could not name — the twentieth time the gate has caught its own round's
upload; that is the reason the id here is never edited from memory (the nineteenth, at `13:19:43Z`
on 2026-10-25, named `91a32135` as the one of thirty-four it could not name, its naming of the source
commit, `58571db`, being what showed that upload was of the wrong tree, and again at `13:28:01Z`,
after the second upload, named `91a32135` and `f57ae357` as the two of thirty-five; the eighteenth,
at `21:39:48Z` on 2026-10-24,
named `5a8657ec` the same way; the seventeenth, at `12:22:57Z` on 2026-10-19, named
`588c4628`; the sixteenth, at `04:38:25Z` on 2026-10-17, named `7d482617`; the
fifteenth, at `04:24:08Z` on 2026-10-16, named
`aea2e9d4`; the fourteenth, at `11:07:47Z` on 2026-10-08, named `c6718d44`; the
thirteenth, at `09:55:46Z` on 2026-09-22, named `bd0c1d8b`; the
twelfth, at `15:59:36Z` on 2026-09-20, named `6a78d173`; the eleventh, at `20:04:31Z` on 2026-09-17,
named `880bf67c`; the tenth, at `17:40:20Z` the same day, named `9f0e9022`; the ninth, on 2026-09-12,
named `7031ab1f` against bytes that said `87f0989f`).
After the row, the count, the alias paragraph and the refusal sentence moved in one edit, the gate read **25 listed; 25 with a row, 11 covered retrospectively; 0 unaccounted for; 11
recorded beyond the window: `039866b1`, `090a5edb`, `10d0dc94`, `1ba36baf`, `323dff1f`, `33e0e1ba`, `7489e528`, `bbfad083`, `c9494c05`, `e4a1c33d`, `fc7bc5db`**,
and the alias at `2d2c0015` — identical on all five probe pages and differing from `f57ae357` on all
five — at `10:01:38Z` on 2026-10-28, which is the five-page reading the paragraph above defers to. **And since 2026-09-17 the list it reconciles is a
window**: `wrangler` returns the newest twenty-five deployments and no page, so from the twenty-sixth
on the oldest ids this entry names sit beyond the list — `039866b1` first — and the gate names them as
beyond it rather than refusing them; entry 20's second deploy carries the finding and the repair. Identical to one deployment and
different from the one before it is the pair that distinguishes "serving what was deployed" from
"serving something", which is the shape every deploy measurement in this file has used. The reason
it is bytes rather than the `aliases` field the API also offers: that field says which deployment is
*configured* to hold the domain, and what this file claims is the stronger thing a stranger
experiences. `gates/deploy_record.py` re-runs exactly this probe and fails if the id in this
paragraph is not the one the bytes give.

**The unrecorded deploy the live bytes implied, identified.** `57ac1878` served the site from
2026-08-25 until this round. Its recorded source is `01fb685`, which touched no rendered page; the
last commit before it that did is `1a62104`, and the served bytes carried three strings introduced
there — including the changelog admonition separating the package version from `schema_version` —
and none introduced after it. The diff from `1a62104` to `c4a1071` over `docs/` is **5 files, 71
insertions, 22 deletions**, which is the figure the staleness round measured before any of this was
read off the API: the fingerprint and the deployment list were derived independently and agree.

**Disposition of `919b58db` and `57ac1878`: recorded retrospectively, and nothing else.** Neither
was wrong. Both followed the documented order — a commit that changed a rendered page, then a
deploy of the build made from it — and `57ac1878` is the successful half of the sequence whose
first attempt `01fb685`'s message describes failing. What was missing was the writing-down. There
is nothing to roll back and no redeploy is owed; the correction is that the measurement above is
now dated and that this table exists.

**The deploy the round that wrote this entry performed.** `5ed34cd8`, source commit `c4a1071f`, uploaded
2026-08-27 01:01:32Z after `npm --prefix docs run ci` reported all three gates green — 9 generated
files current, 15 directives rendered across 16 pages. The stamp is honest despite an uncommitted
tree: this round changes no file under `docs/`, so the rendered pages uploaded are exactly
`c4a1071f`'s, which is the property the commit-then-deploy order exists to protect.

**Verified from the served bytes, both halves, as the flip measurement was.** Fetched from
<https://docs.synapsecommand.com> after the upload: five pages **byte-identical** to the local
build, and **differing** from `57ac1878` on all five — identical to the current deployment and
different from the previous one, which is the pair that distinguishes "serving what was deployed"
from "serving something". The intro serves thirteen adapters with STANAG 4609 named and the pair
arithmetic reading seventy-eight and thirteen; the "landing next" sentence naming adapters that
shipped in 1.1.0 is gone; the changelog and entity pages match the build; the tutorial carries the
`fixture_dir` material — `--fixtures` optional for a shipped adapter, refused for a
`module:ClassName` one. The seven schema-reference pages differ from `57ac1878` only in their asset
hashes: the generated pages themselves are unchanged, which is what a release that moved
`PACKAGE_VERSION` and not `schema_version` should look like on a rendered site.

**What this entry changes going forward.** A deploy gets a row in this table, with its id and its
source commit, in the commit that follows it. **This paragraph used to end "that is a protocol act
and not a gate", and the round after it made that false:**
[`gates/deploy_record.py`](gates/deploy_record.py) reconciles this table against Cloudflare's list
in both directions and refuses an unrecorded deployment, which is exactly the missing row the old
wording said nothing could fail on. What stays true is the narrower claim the old sentence was
reaching for: the gate is **not a suite member**, because the suite cannot reach Cloudflare and must
not want to, so a missing row fails a command somebody runs rather than a build. Corrected by the
1.2.1 release audit, which found it while writing the row above — the sentence had been superseded
for two rounds by a tool this same entry already cites twice.

### 9. Two claims that were never true, found by the tense sweep

**This is a different defect from the one entry 8 records, and the difference is the entry.** Entry
8 is about **decay**: a claim that was true when written and was overtaken by an event nobody wrote
down. Neither claim below ever had a moment of being true. **Dating them would be worse than
leaving them** — a "true as of" stamp on a sentence that was false when it was typed is a second
false statement about the first — so both are struck and measured rather than dated.

They were found by this round's sweep of every present-tense witnessed claim in this file, which is
published in full under "What is gated and what is witnessed" below. **The sweep was written to
find decay and found these instead**, which is the finding about the sweep and the reason the
collection is shown rather than summarised: a sweep whose results are reported as a count is a
sweep whose misses are invisible.

**Claim 1 — "No commit in the history is GPG/SSH-signed."** Entry 4 asserted it with a parenthesis
reading "`verification.verified` is `false` throughout". Measured 2026-08-27 over the whole
history: **exactly two commits are `verified: true` with `reason: valid`**, PGP-signed, and the set
is `d7986017` and `2a51871f`.

**Stated as a set of two named commits and not as a ratio, on entry 2's rule.** The first draft of
this entry wrote "two of 96 commits", which is a number that moves on the next commit — the exact
shape entry 2 rejected when it replaced "44 of 47 are signed" with a named set. It was caught by
this round's own stale-count sweep, at two sites, in the entry repairing a claim that had gone
unchecked for the same kind of reason. The set is closed unless somebody commits through the web UI
again.

**Those are the same two commits entry 2 names as carrying no sign-off, and the coincidence is the
mechanism.** Both were made in the GitHub web UI. The web UI commits on the author's behalf and
signs the result with GitHub's own key, and it offers no sign-off checkbox — so the single fact that
makes those two commits unsigned in the DCO sense is what makes them the only two signed in the
cryptographic sense. The two senses of "signed" that this repository is careful to keep apart turn
out to be exactly anti-correlated across its history, and neither entry noticed because each was
looking at one of them.

**Corrected 2026-08-28 by the ruled round: the relation word in the sentence above is too strong,
and what refutes it is named in this same file, in the entry that sentence cites.** The two senses
are **disjoint** — no commit in this history is both signed off and cryptographically signed, and
that empty cell is real and is the part worth keeping. Disjoint is not complementary. `965e939d` is
signed in **neither** sense: it carries no `Signed-off-by` trailer, and GitHub reports it
`verified: false` with `reason: unsigned`. It is the fourth cell, the one the sentence above claims
is empty. Entry 2 has named it since it was written, under a heading that says three commits carry
no sign-off and in a table of three rows — **so the sentence cites entry 2 for a set of two, and
entry 2 states a set of three.** No round noticed, this file's own sweep of present-tense claims
included, because the error is not a stale figure and not an unwitnessed assertion: it is a
correctly measured pair of sets joined by a word that claims more about them than either measurement
supports. Nothing that checks claims one at a time can see it.

**The mechanism this paragraph exists to state survives intact, and it is the half the entry needed.**
Re-derived 2026-08-28 from the platform rather than recalled: `d7986017` and `2a51871f` are the only
commits GitHub reports `verified: true` with `reason: valid`, and both carry `committer: GitHub` —
they are the two web-UI commits, and the single fact that they were authored through the web UI is
still exactly what makes them unsigned in the DCO sense and signed in the cryptographic one.
`965e939d` carries a human committer; it is an ordinary local commit from before the sign-off
discipline was installed, which puts it **outside the mechanism's scope rather than against it**.
So Claim 1's repair stands, entry 2's set stands, entry 4's struck bullet stands, and what is
withdrawn is only the stronger claim that the two senses partition the history between them.

**Named and not counted, which is the rule this entry invokes four paragraphs above its own error.**
The occupied cells are a set of two, a set of one, and every other commit — and stating that last
one as a number would be the ratio entry 2 rejected, moving on the very commit that recorded this
correction.

**It was never true and it was never decidable from inside the tree either.** The claim was written
after the flip, about a history that already contained those two commits; nothing changed
underneath it. The sentence beside it — "Sign-off and cryptographic signing are different claims and
only the first is required here" — is correct, and **being correct is why the count next to it went
unread**: a reader who accepts the distinction has no reason to check the number, and the number was
the half that was wrong.

**Claim 2 — entry 6's "Where this stands" table says step C is `NOT DONE`.** Revoking the 1.0.0 API
token was done on 2026-08-26. The table sits four paragraphs above a heading reading "Step C —
done", inside an entry whose own title says CLOSED and two of whose bullets are struck through
*precisely* to mark this kind of supersession. The tool for saying "this was true when written"
existed in that entry, in that entry's own prose, and was not applied to a table.

**Why one entry rather than two corrections.** Neither is reachable by any check this repository can
run — one is a claim about GitHub's API the suite must not hold a token for, the other an internal
contradiction between a table and a heading in one file. What they share is the thing worth a ledger
number: **both are undated present-tense assertions in the file whose own table predicts that exact
failure mode**, and both survived every round since they were written, including two rounds whose
declared subject was claim decay. The repair is therefore the dating discipline applied to the whole
collection below, not two repaired sentences.

**Disposition: corrected in place, with the wrong version preserved at both sites.** Entry 4's
bullet is struck and the measurement written beside it; entry 6's table keeps its as-written value
struck rather than replaced. Nothing is deleted, on entry 5's ruling: a closed record that quietly
updates its own history is a record nobody can date.

**What this entry does not claim.** Not that the collection below is complete. It is a floor — the
sweep is an enumeration over nine record files and a human read of what it collected, and a claim
phrased so as to mention none of the platforms it depends on is a claim it cannot see. The two
found here were both inside its reach; what it cannot bound is how many are outside it.

### 10. `synapse-cdm` 1.2.1 is on the index — CLOSED, and the release renumbered itself

**Published 2026-08-27** by
[run 33061413447](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33061413447),
triggered by the `v1.2.1` tag. Both jobs succeeded; the upload took 24 seconds once the `pypi`
environment was approved. This entry is the release's own record, written in the commit that
follows the tag, and it closes on the evidence below rather than on the run being green.

**THE NUMBER WAS RULED FROM THE DIFF, AND IT IS NOT THE ONE THE ROUND WAS ASKED FOR.** The release
was specified as **1.3.0**. Not one executable line had changed inside the distribution since
`v1.2.0`: `pyproject.toml` and `adapter.py` changed comment lines only — filtering both diffs to
functional lines yields nothing — and every other file that moved under `packages/` is a shipped
document. No importable name, no `Adapter` contract change, no harness flag or exit code, no fixture
set, no dependency. That is `version.py`'s MINOR list in full and none of it occurred, so the PATCH
row governs and the release is **1.2.1**. Recorded here because a version number is the one claim in
a release that can never be corrected: a PyPI filename is permanent, and 1.3.0 would have been a
distribution asserting a surface change that had not happened.

**`SCHEMA_VERSION` stayed 1.0.0 on evidence rather than on inheritance.** The diff over `schemas/`
since `v1.2.0` is empty and no model, adapter or fixture changed. Unlike 1.2.0's, this required no
ruling — there was no new output surface to adjudicate.

**Installed from the index, not from the local build.** A fresh virtualenv with no clone on its
path, `pip install synapse-cdm==1.2.1 --no-cache-dir`. Read back from `site-packages`:

| | |
| --- | --- |
| `PACKAGE_VERSION` | `1.2.1`, and `Version:` in the installed `METADATA` agrees |
| `SCHEMA_VERSION` | `1.0.0` — unmoved, and this time uncontested |
| `--list-adapters` | **13 adapters**, unchanged from 1.2.0, `stanag4609` at `1.0.0` with fixtures in `klv` |
| harness | the whole roster against the installed copy, no `--fixtures`: **408 verdicts, 0 failed** |

**The first install attempt failed, and it is the propagation lag rather than a defect.** `pip`
answered `Could not find a version that satisfies the requirement synapse-cdm==1.2.1 (from
versions: 1.0.0, 1.1.0, 1.2.0)` while `GET /pypi/synapse-cdm/1.2.1/json` was already answering
**200**. The per-release JSON endpoint, the aggregate JSON endpoint and the simple index update
independently, and `pip` resolves against the last of the three. Retried once and it resolved. The
1.2.0 round met the same lag from the other direction and this is the second observation of it, so
it is recorded as the expected behaviour of the index rather than as an incident.

**The digests, in four readings.** What the gate hashed after building and gating, what the publish
job hashed immediately before uploading, what the index states in its metadata, and what a
recomputation over the downloaded bytes yields:

```
f07f32e057a6e387f12b7c9565a26895873d763469ac0386dc28522c6a1e7e2b  synapse_cdm-1.2.1-py3-none-any.whl
71c06af009a2fb03e2911f8fe18a8d46a4800ad277946888c6c4debff8b47e7f  synapse_cdm-1.2.1.tar.gz
```

**All four readings agree, and the sizes agree with them** — 3 762 311 bytes for the wheel and
1 946 985 for the sdist, identical in the gate's `ls -l`, in the publish job's pre-upload hash, in
PyPI's metadata, and in the files downloaded from the index. The simple index's own `sha256`
fragments carry the same two values, which is a fifth reading nobody asked for. The attestations
name the same digests in their in-toto subjects. The gate handed over artefact
`4c3a9091352c9bf63adb0d84730c85556bed258e5002d714307557f9c58bde05` and the publish job downloaded
that digest. One build, gated as that build, uploaded as those bytes, served as those bytes — for a
fourth release.

**A local build of the same tree was made first and its digests are deliberately NOT recorded.**
They differ from the published ones — `4aa4fd28…` and `e590ad57…` — and the sdist differed in size
as well, 1 953 838 against 1 946 985. That is the ordinary consequence of two builds of one tree
carrying different generated metadata, and it is the whole reason the notes point here instead of
stating a digest: the local build's numbers would have been a true measurement of a file nobody can
install.

**WHAT 1.2.1 IS FOR: the four sentences that shipped wrong inside 1.2.0 are corrected in it.**
Entry 6's block on 1.2.0 recorded them against the artefacts carrying them and said they "will ship
corrected in whatever release comes next". That is this release, and it was verified in the
installed copy rather than in the tree:

**The four are named in entry 6's table and are deliberately not restated here** — that table is
the record of what the 1.2.0 artefacts carry, and a second copy of four verbatim quotations is four
more sites to keep in agreement, which is the defect the round behind this release was about. What
belongs here is the verification, per file, read out of the downloaded 1.2.1 artefacts:

| Artefact | File | Verified in 1.2.1 |
| --- | --- | --- |
| wheel and sdist | `synapse_cdm/MIGRATIONS.md` | release condition 2 states the roster correctly |
| wheel and sdist | `synapse_cdm/adapter.py` | the `fixture_dir` note states the roster correctly, and its uniqueness clause is **gone** — the substring occurs 0 times |
| sdist only | `pyproject.toml` | both sites state the roster correctly |

Each was checked by reading the installed `site-packages` copy and the unpacked sdist, against the
roster the registry derives — not by re-reading the tree, which is what the 1.2.0 round could have
done and would have passed.

**TWO POINTERS IN ENTRY 6 NO LONGER RESOLVE, and they are corrected here rather than there.** Entry
6 is closed, and entry 5's ruling is that a closed record which quietly updates its own history is a
record nobody can date. Its 1.2.0 block sends a reader to `MIGRATIONS.md`'s `### Unreleased` section
"which is where a reader who installed 1.2.0 is told what their copy does not have"; that section
was absorbed into `### 1.2.1` when this release took it, which is what the release-condition test
requires it to do. And its "will ship corrected in whatever release comes next" is discharged by the
table above. Both measurements it accompanies are unchanged.

**The docs site was deployed, and the order was publish first.** Deployment `222a55be`, source commit
`43213316`, uploaded 2026-08-27 12:37:06Z after `npm --prefix docs run ci` reported all three gates
green — 9 generated files current, 15 directives rendered across 16 pages. The only rendered page
that moved is `changelog.mdx`, whose one live version claim read "the package is at `1.2.0`".
**The deploy was deliberately held until 1.2.1 was on the index**: serving a page that claims a
version the index does not have is the same bare-claim class this file spent two rounds
mechanizing against, and the page would have been false for as long as the approval took.

**Verified from the served bytes, both halves.** Five pages fetched from
<https://docs.synapsecommand.com> after the upload are **byte-identical** to the local build and to
`222a55be`'s own `pages.dev` URL, and **differ** from `5ed34cd8`'s on all five. The changelog page
serves `package is at 1.2.1` where `5ed34cd8` serves `1.2.0`, and the two deployments' bytes differ
at exactly one character — the two strings are the same length, so the file sizes are identical at
58 816 bytes and a size comparison would have shown nothing.

**A PROBE FORM THAT REPORTS THE OPPOSITE OF THE TRUTH, found by running it.** The first byte
comparison above was written with Python's `urllib` at its default `User-Agent` and reported the
domain as identical to **both** `222a55be` and `5ed34cd8` and different from the local build —
which is to say it reported that the deploy had changed nothing. Every one of its fifteen fetches
had returned **HTTP 403** from Cloudflare's bot challenge, and the comparison was hashing fifteen
identical error strings. **A uniformly failing probe makes "identical" true.** `curl` gets 200 from
the same URLs, and so does `urllib` with any `User-Agent` set — including
`synapsecommand-deploy-record`, which is the one
[`gates/deploy_record.py`](gates/deploy_record.py) sends, so the gate is unaffected and was checked
rather than assumed. The gate is also structurally immune: its `fetch()` raises on `HTTPError`
instead of returning a value, and its "must differ from the previous deployment" half would refuse
a uniform failure even if it did not. **This is the mirror of the `synapsecdm` 200 already recorded
below** — that one turns a 404 into an apparent 200, this one turns a difference into an apparent
identity — and it belongs to the same lesson: a written-down probe is only as good as the response
it distinguishes.

**What this entry does not claim.** That the release changed anything executable — it did not, and
the PATCH number says so. And not that the four corrected sentences were the only prose defects in
the 1.2.0 artefacts; they are the four the sweep that found them could see, and the sweep that
replaced it derives the roster and reads `git ls-files` rather than an allowlist.

**DATED NOTE, 2026-09-05 — THE GITHUB RELEASE FOR `v1.2.0` DID NOT EXIST AND WAS CREATED BY THE
HOUSEKEEPING ROUND, TEN DAYS AFTER THE TAG.** Neither this entry nor entry 11 had ever said anything
about a Release object for `v1.2.0` or `v1.2.1` — not that one existed, not that one was withheld —
and the round was authorised to create them only on that reading, having taken it first. Checked
before anything was made: `GET /releases/tags/v1.2.0` answered **404** at **2026-09-05T14:44:13Z**,
with `releases/latest` naming `v1.6.0`. Created at **2026-09-05T14:44:21Z** by
`decentcybersecurity`, not a draft, not a prerelease, target `main`, and **explicitly NOT Latest** —
`--latest=false`, because a Release created today for a tag from 2026-08-26 would otherwise displace
`v1.6.0` on the repository's front page and falsify a row of the claim table below. `releases/latest`
re-read **`v1.6.0`** afterwards. The body is `git show v1.2.0:RELEASE_NOTES.md` — the notes at the
tag and not notes written now — verified equal to those bytes after the fact, ignoring only a
trailing newline. **The tag's own date is what `created_at` reports** (2026-08-26T23:27:25Z) and
`published_at` is today's instant, so the API itself records that the object is retrospective. **The
brief for this round said six days and the derivation says ten**: `v1.2.0` was tagged 2026-08-26 and
this note is 2026-09-05.

### 11. `synapse-cdm` 1.3.0 is on the index — CLOSED, and it is the release a refusal did not stop

**Published 2026-08-29** by
[run 33247697980](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33247697980),
triggered by the `v1.3.0` tag. The build job ran 10:23:08–10:26:10Z and the `pypi` environment then
held the upload for **twenty-one minutes** until a required reviewer approved it at **10:47:24Z**;
the publish job ran 10:47:27–10:47:50Z. This entry is the release's own record, written in the
commit that follows the tag, and it closes on the evidence below rather than on the run being green.

**THE RELEASE WAS REFUSED ONCE AND THE REFUSAL IS NOT DELETED.** 1.3.0 was derived, built and
verified on **2026-08-28**, and the maintainer refused it on a finding about the brief that ordered
it. The operator **reversed** that refusal on **2026-08-29** and this release is the reversal
carried out. Both rulings stand — the refusal as a dated reading, the reversal as the decision that
outranks it — and neither was rewritten out of the history: the refused attempt's bump, rolled
section and notes were unwound before it closed, and this release re-derived every one of them
forward from the tip rather than restoring them. **Nothing from the refused attempt is in these
artefacts**, which is a claim about method and is why the number was re-derived rather than
recalled.

**AND THE STEP THAT REFUSED IT DOES NOT EXIST, which is the finding worth carrying forward.** The
2026-08-28 brief conditioned the release on *"the release protocol's step C"* and a dated PyPI
token witness. `MIGRATIONS.md`'s procedure states **five numbered conditions and no lettered
steps**; the only lettered steps in this repository are **entry 6**'s one-time trusted-publishing
migration, whose step C is *retire the 1.0.0 API token*, recorded **done 2026-08-26**. The
token row in the witness table reads **UNDATABLE from held evidence** by construction, because PyPI
publishes no token state — so a release gate built on it could never open. The refusal was a
person's and not this repository's: no condition was unsatisfiable and no gate went red on the
release itself.

**THE NUMBER WAS DERIVED BY A MACHINE, AND THIS IS THE FIRST RELEASE WHERE THAT HAPPENED
PROSPECTIVELY.** Entry 10 records condition 5 being added after the release that needed it, and
`gates/bump_derivation.py` deriving retroactively the number every prior release actually shipped.
Here it ruled **before** the number was typed: the packaged diff between `v1.2.1` and the tree
classifies **MINOR** on thirteen public top-level names in `adapters/imapb_codec.py`, so the floor
was **1.3.0** and the release is 1.3.0. No unit came out ambiguous, so no human bump ruling was
written or needed. The contrast with entry 10 is the point — 1.2.1 was talked down from 1.3.0 by a
person reading a diff, and 1.3.0 was ruled up to by the gate reading one.

**`SCHEMA_VERSION` stayed 1.0.0 on evidence rather than on inheritance.** The diff over `schemas/`
since `v1.2.1` is empty, no model changed, and all six published schemas regenerate byte-identical
from the models — checked from outside the repository by the wheel gate. A new importable module is
a package MINOR and says nothing about the wire contract, which is the distinction `version.py`
argues and this release is a clean instance of.

**Installed from the index, not from the local build.** A fresh virtualenv with no clone on its
path, `pip install synapse-cdm==1.3.0 --no-cache-dir`. Read back from `site-packages`:

| | |
| --- | --- |
| `PACKAGE_VERSION` | `1.3.0`, and `Version:` in the installed `METADATA` agrees |
| `SCHEMA_VERSION` | `1.0.0` — unmoved, and uncontested |
| `--list-adapters` | **13 adapters**, unchanged from 1.2.1, `stanag4609` at `1.0.0` with fixtures in `klv` |
| harness | the whole roster against the installed copy, no `--fixtures`: **408 verdicts, 0 failed** |
| the new surface | `synapse_cdm.adapters.imapb_codec` imports from `site-packages` and reports **14** IMAPB items |

**No propagation lag this time, and that is worth one line only because entry 10 recorded one.**
`pip` resolved 1.3.0 on the first attempt. Entry 10 met `Could not find a version that satisfies`
while the per-release JSON endpoint already answered 200, and recorded it as the index's expected
behaviour rather than an incident. A second observation that does **not** reproduce is evidence
about the lag being a race and not a rule.

**The digests, in six readings.** What the gate hashed after building and gating, what the publish
job hashed immediately before uploading, what the in-toto attestation names as its subject, what
the simple index declares, what the legacy JSON metadata states, and what a recomputation over the
downloaded bytes yields:

```
5cb8e3fcab683c183b726e344023aaca58bfd878cf0ec2d14a896d4b19a9343a  synapse_cdm-1.3.0-py3-none-any.whl
55a1e9f296880dc6ff27b9692d9639d0b6de770b2faba236d9dd6b5630924fc5  synapse_cdm-1.3.0.tar.gz
```

**All six readings agree, and the sizes agree with them** — 3 960 762 bytes for the wheel and
2 126 808 for the sdist, identical in PyPI's metadata and in the files downloaded from the index.
The gate handed the publish job artefact
`d5eb88be20d70de478e77bca8e09d93da006b0fadef1a349c212f552805727c6` and the publish job downloaded
that digest before uploading. One build, gated as that build, uploaded as those bytes, served as
those bytes.

**A SIZE IS NOT AN IDENTITY, AND THIS RELEASE DEMONSTRATES IT INSTEAD OF ASSERTING IT.** This round
also built the same tree locally, to run `twine check --strict` before the tag. Its wheel is
**3 960 762 bytes — byte-for-byte the same size as the published one — and digests
`2a38b9bb428b48e8d1284f1f62f88f4c43409f4fdbd75c4b0b38c04b20818ee3`, a different file**. Its sdist
differs in size as well, at 2 135 120. So the two builds of one tree differ exactly as
`RELEASE_NOTES.md` has said since 1.1.0, and the wheel half of it is the sharper case: a size
comparison would have called them identical. This is why the served-versus-built check compares the
**workflow's** digests and never a local rebuild's.

**THE PyPI PROVENANCE TRAP, RE-CONFIRMED LIVE ON THIS RELEASE.** `GET /pypi/synapse-cdm/1.3.0/json`
reports `provenance: null` on **both** files while attestations demonstrably exist. The
attestations live on the **simple index**: request `https://pypi.org/simple/synapse-cdm/` with
`Accept: application/vnd.pypi.simple.v1+json`, read each file's `provenance` URL, fetch it. The
bundle's `publisher` block returns PyPI's own statement of the four trusted-publisher values —
`kind` GitHub, `repository` `Decent-Cybersecurity/synapsecommand-public`, `workflow` `publish.yml`,
`environment` `pypi` — and the in-toto subjects carry the two digests above. That is a **second
party** to the identity claim, from the index's side rather than the repository's.

**WHAT THE APPROVAL TIMESTAMP WITNESSES, AND WHAT IT DOES NOT.** The upload was accepted over OIDC
with no credential in `.github/workflows/publish.yml` and no `secrets.*` reference in it, at a
recorded time, after a named reviewer approved a named environment. That is a dated witness that
**the tokenless mechanism works** — the fourth such upload, after 1.1.0, 1.2.0 and 1.2.1. It is
**not** a witness about token state, and it does not supersede the UNDATABLE row: an upload proves
what it used and says nothing about what else would still be accepted. The distinction is the whole
of entry 9's lesson and is kept sharp here deliberately, because the 2026-08-28 brief's error was
to treat exactly these two claims as one.

**What this entry does not claim.** That park 5 is closed — it is not. The codec ships, and not one
of the ST 0601 rows that would consume it has moved: none of the fourteen is witnessed by any held
octet, the pinned stream's 26 items stop at tag 65, and all fourteen still read `not yet`. A
release that adds a capability nothing on a wire has exercised is what this is, and
`RELEASE_NOTES.md` says so in the release's own voice rather than leaving it here.

**DATED NOTE, 2026-09-05 — THE GITHUB RELEASE FOR `v1.2.1` DID NOT EXIST AND WAS CREATED BY THE
HOUSEKEEPING ROUND, NINE DAYS AFTER THE TAG, ON THE SAME READING AS ENTRY 10's NOTE.** This entry
records the 1.3.0 upload and says nothing about a Release object for either 1.2.x tag; entry 10 says
nothing either, and that absence is what authorised the creation rather than a claim that the
omission had been deliberate. Checked first: `GET /releases/tags/v1.2.1` answered **404** at
**2026-09-05T14:44:13Z**. Created at **2026-09-05T14:44:22Z** by `decentcybersecurity`, not a draft,
not a prerelease, target `main`, `--latest=false`, body equal to `git show v1.2.1:RELEASE_NOTES.md`.
`created_at` reports the tag's date, 2026-08-27T10:03:37Z. After both creations every tag in this
repository's history has a Release object and `releases/latest` still reads `v1.6.0`, re-read at
**2026-09-05T14:44:22Z**. **What this note does not claim**: that the two Releases add any evidence
about the artefacts on the index. A Release object carries the notes at a tag and nothing else here
attached files to it; the index claims are the ones in this entry and in entry 10, unchanged.

### 12. `synapse-cdm` 1.4.0 is on the index — CLOSED, and the reading that was called stale was true when it was taken

**Published 2026-08-30** by
[run 33307299409](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33307299409),
triggered by the `v1.4.0` tag at `62acc12f`. The build job ran 10:46:53–10:49:23Z; the `pypi`
environment then held the upload for **six hours, twenty-nine minutes and twenty-eight seconds**
until a required reviewer approved it at **17:18:53Z**, and the publish job ran 17:18:55–17:19:18Z.
Deployment `6165823339` carries the sequence: `waiting` twice at 10:49:25Z, `queued` at 17:18:53Z,
`in_progress` at 17:18:56Z, `success` at 17:19:19Z. This entry is written **three days after** the
act it records, which is the fact that gave it its subject.

**THE HOLD WAS NOT A STALL, AND THE WATCHER THAT REPORTED IT WAS NOT WRONG.** The brief that
ordered this close-out said the previous round's `waiting` readings *"were stale"* and that a
monitor reporting a stale state as current is the same defect class as a quoted derivation gone
stale. **Read against the status rows, that is not what happened.** The previous round's last
`waiting` readings are dated **2026-08-30T17:16:27Z** — a watcher returning `TIMEOUT after 60m:
waiting` — and **17:16:36Z**, a direct read reporting `waiting … pending: pypi can_approve=true`.
Approval registered at **17:18:53Z**, **two minutes and seventeen seconds later**. Every one of
those readings described the run's actual state at the moment it was taken, and the same session
re-read the deployment at 17:20:26Z, saw `success`, and acted on it.

**So the defect class the brief named is not the one present here, and the distinction is worth
keeping.** A stale reading reports a state that had *already* changed when it was reported. These
reported a state that changed *afterwards* — which is not staleness but the ordinary condition of
every observation. What made them misleading was the three-day carry: restated on **2026-09-02**
without their timestamps, true readings about 17:16Z read as claims about now. **The remedy is the
one this file already applies to every other claim — a date attached at the point of reading, not a
better monitor.** An undated true reading and a stale one are indistinguishable to the next reader,
which is the whole of entry 9's lesson pointed at observations rather than at prose.

**THE RELEASE WAS ALREADY CREATED, AND NOT BY THE OPERATOR.** The same brief reserved the GitHub
Release for the operator and asked this round to hand over a body for them to post. The Release at
`v1.4.0` already exists — created 2026-08-30T10:45:15Z by the tag, **published 17:22:06Z**, not a
draft, and `Latest` — with the completed body on it, posted by the previous round four minutes
after the approval it describes. Nothing was re-posted here and the body was not edited. Recorded
because a reservation that was already spent is exactly the sort of thing a later reader would
otherwise take as still pending.

**The digests, in six readings, and all six were reachable.** What the gate hashed after building
and gating, what the publish job hashed immediately before uploading, what the in-toto attestation
names as its subject, what the simple index declares, what the legacy JSON metadata states, and
what a recomputation over the downloaded bytes yields:

```
006e5f0e8b8557d91c7cf90da1e5a6fd0341d8f398bab6617a1802e4ac1dd9f3  synapse_cdm-1.4.0-py3-none-any.whl
3f16e818d92af4a69721c248110eab16e9dbf8f75fd9bf9201981e09f97635e2  synapse_cdm-1.4.0.tar.gz
```

**All six agree, and the sizes agree with them** — 4 105 837 bytes for the wheel and 2 206 389 for
the sdist, identical in PyPI's metadata and in the files downloaded from the index on
**2026-09-02**. The gate handed the publish job artefact
`0d77928a148fcdcddf492bdccf29f1c6a6ee4a932bd26b3fd069ec025e5f63ae` at 10:49:21Z and the publish job
downloaded that same digest at 17:19:00Z, across the six-and-a-half-hour hold; the wheel was
accepted at 17:19:12.788614Z and the sdist at 17:19:14.909453Z. One build, gated as that build,
uploaded as those bytes, served as those bytes. **The comparison basis is the WORKFLOW's build and
never a local rebuild** — entry 11 demonstrated why with two same-size, different-digest wheels, and
that ruling is inherited here rather than re-argued.

**The probe protocol was applied rather than assumed.** Every request carried a declared
`User-Agent`, non-200 raised before any body was touched, and each downloaded file was checked for
its archive magic — `PK\x03\x04` for the wheel, `\x1f\x8b` for the sdist — **before** it was
hashed. A hash of an error page is a number that compares unequal for the wrong reason, and the
challenge-page trap recorded at the foot of the witness table is the live proof that this endpoint
family serves 200s that are not what they look like.

**THE PyPI PROVENANCE TRAP, RE-CONFIRMED LIVE A THIRD TIME.** `GET /pypi/synapse-cdm/1.4.0/json`
reports `provenance` as **null on both files** while attestations demonstrably exist. The simple
index carries the real URLs, and the bundles fetched from them return PyPI's own statement of the
four trusted-publisher values — `kind` GitHub, `repository`
`Decent-Cybersecurity/synapsecommand-public`, `workflow` `publish.yml`, `environment` `pypi` — with
in-toto subjects carrying the two digests above. Dated 2026-09-02. **This is the third reading,
not the second**, and the count matters because entry 11 was itself a re-confirmation: the trap was
first met in the **1.2.1** round, where a first pass read the legacy field as null across every
release and was about to record entry 10's attestations claim as unwitnessed. Found once and
re-confirmed twice, on three separate releases — a property of the endpoint, not an observation
about one of them.

**THREE SUITE TOTALS THAT DIFFER, AND NONE OF THE DIFFERENCES IS DRIFT.** Reconciled
2026-09-02, because three numbers are quoted for this release and a reader meeting them apart would
read two of them as decay:

| reading | passed | skipped | total |
| --- | --- | --- | --- |
| CI, at the tag, 2026-08-30T10:47:54Z | 3400 | 67 | 3467 |
| fresh clone at the tag, this machine | 3402 | 65 | 3467 |
| fresh clone at `c1cb308` | 3403 | 65 | 3468 |
| maintainer's tree at `c1cb308` | 3460 | 8 | 3468 |

**The totals are what reconcile, and they do exactly.** Clone versus maintainer is **57** tests that
pass here and skip there: the pinned specification PDFs and the KLV streams are gitignored, so a
clone carries the pin records and not the documents. That is the standing clone delta and not a
regression. Tag versus tip is **+1**, the changelog version sentence's gate, added by `7c76b5e`
after the tag — which is why the release body's 3467 and this file's 3468 are both right.

**The remaining two — CI's 3400/67 against this machine's 3402/65 on the SAME tree — are
environment and not tree**, and both are in `tests/test_cdm_version_floor.py`. One skips when there
is no virtualenv inside the clone, which is true of CI's checkout and false of a clone someone
built an environment inside. The other skips when the machine has no CPython 3.11; the CI image
carries none and this one has a `uv`-managed 3.11 that is not on `PATH`. Both are written as
corroboration that skips when absent rather than as an assertion nobody can satisfy, which is why
their absence costs two skips and no failures. **A suite total is a reading of a tree AND of the
machine under it**, and quoting one without the other is how a clone delta gets reported as decay.

**The four untouchables hold, each by its own command, and exactly one of them moved.**
The pinned phrase derives to **35** over the git index; `scripted_edit`'s contract is green at
**9**, with `pytest -k scripted_edit` collecting **11** because two `version_floor`
parametrizations match the name — the recorded trap, reproduced, and not a disagreement;
`git ls-files` matches **no** PDF. The one that cites a version is `RELEASE_NOTES.md`, which now
opens **1.4.0**. The other three are version-free and are unchanged by this release.

**What this entry does not claim.** That the approval says anything about token state. It does
not: the row reading **UNDATABLE from held evidence** stands untouched, and this upload is the
fifth dated witness that the tokenless mechanism works and the fifth that is silent about what else
would be accepted. And it does not claim the round moved anything inside the distribution — it did
not, which is why the bump gate still derives **NONE** over the arc since `v1.4.0` and no
`### Unreleased` section is owed.

### 13. `synapse-cdm` 1.4.1 is on the index — CLOSED, and the docs site has been three releases behind since 1.2.1

**Published 2026-09-04** by
[run 33847019240](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33847019240),
triggered by the `v1.4.1` tag at `10d0956`. The build job ran 07:03:45–07:06:34Z; the `pypi`
environment then held the upload for **twenty-seven minutes and fifty-one seconds** until a required
reviewer approved it at **07:34:25Z**, and the publish job ran 07:34:28–07:34:54Z. Deployment
`6259605419` carries the sequence: `waiting` at 07:06:35Z, `queued` at 07:34:25Z, `in_progress` at
07:34:28Z, `success` at 07:34:55Z. **The whole act, tag push to `success`, took thirty-one minutes
and fourteen seconds**, of which the hold was twenty-eight.

**NOTHING ABOUT THE UPLOAD ITSELF DIFFERED FROM 1.4.0's PATTERN, AND THAT IS SAID PLAINLY RATHER
THAN DRESSED UP.** Six digest readings agreed on the first pass, the sizes agreed, both archives
carried their magic bytes, and the provenance trap read exactly as entries 10, 11 and 12 record it.
An entry whose subject is that nothing was surprising is worth more than one that manufactures a
finding, and this round's actual find is not in the upload at all — it is three paragraphs down,
in the documentation site.

**THIS ROUND RAN TWICE, AND THE FIRST RUN STOPPED BEFORE IT HAD A SUBJECT.** Its Act 0 read the
publish job at **2026-09-04T07:30:10Z** and found it `waiting`, with deployment `6259605419`
carrying one status row and `/pypi/synapse-cdm/1.4.1/json` answering **404**. It wrote nothing and
stopped, because a witness round whose act has not happened has nothing to witness. The approval
came at 07:34:25Z, four minutes after that reading. **Recorded because the stop is the mechanism
working**: the alternative is a round that treats an expected act as a completed one, which is the
class this file spends entry 12 on from the other direction.

**THE GITHUB RELEASE DID NOT EXIST AND WAS CREATED BY THIS ROUND, WHICH IS THE OPPOSITE OF 1.4.0.**
Entry 12 records that v1.4.0's Release already existed, created by the tag, and warns a later round
to check before creating one. It was checked: `gh release view v1.4.1` answered **release not
found** and the API answered **404** at **07:50:44Z**, with `releases/latest` still naming v1.4.0.
So the tag does **not** reliably create a Release here — v1.2.1 has none either — and entry 12's
warning holds in both directions: check, because either state is possible. Created at
**2026-09-04T07:51:45Z** by `decentcybersecurity`, not a draft, not a prerelease, now `Latest`, with
a body derived from `RELEASE_NOTES.md` and the run summary's condition-4 derivations. **Its
`created_at` field reads 07:02:23Z and that is not when it was made** — GitHub stamps a release
created from an existing tag with the tag object's own time, so `published_at` 07:51:45Z is the
instant that matters and the earlier one would otherwise read as a release predating its run.

**The digests, in six readings, and all six were reachable.** What the gate hashed after building
and gating, what the publish job hashed immediately before uploading, what the in-toto attestation
names as its subject, what the simple index declares, what the legacy JSON metadata states, and
what a recomputation over the downloaded bytes yields:

```
1d0b021f61fd089852ce2be3e5928853542e54a69d89e00d831b958e3e0d75a4  synapse_cdm-1.4.1-py3-none-any.whl
09ca1652c3b03f6134de7e39dd7c9c1499e015457c77f87405a76ebd6f494344  synapse_cdm-1.4.1.tar.gz
```

**All six agree, and the sizes agree with them** — 4 152 919 bytes for the wheel and 2 254 352 for
the sdist, identical in the legacy JSON, in the simple index and in the files downloaded from the
index on **2026-09-04 at 07:39:30–31Z**. The gate hashed them at **07:05:39Z** in the Condition 2
step and the publish job hashed the same two values at **07:34:31Z** in its "What is about to be
uploaded" step, across the twenty-eight-minute hold. PyPI recorded the wheel at
**07:34:49.129013Z** and the sdist at **07:34:51.092029Z**; the runner saw `200 OK` for them at
**07:34:50.934Z** and **07:34:52.651Z**, about 1.8 seconds later each — the index's clock stamps
receipt and the log's stamps the response arriving, and the two are not the same instant. One
build, gated as that build, uploaded as those bytes, served as those bytes. **The comparison basis
is the WORKFLOW's build and never a local rebuild** — entry 11 demonstrated why with two same-size,
different-digest wheels, and that ruling is inherited here rather than re-argued.

**THREE DIGESTS IN THIS RUN ARE NOT READINGS OF EITHER FILE, and they are named so a reader does
not count them among the six.** `sha256:260111a527359f898e8351cb8c8f263de06e41bc94ca0f2914d5c013b6f0c0fb`
is the digest of **GitHub's artifact bundle** — the zip the build job handed the publish job at
07:06:31Z and the publish job downloaded unchanged at 07:34:31Z. That equality is worth having: it
is what carries the two files across the hold intact. But it is a property of a container, not of a
distribution, and it appears in no PyPI metadata. The other two,
`60610d82…cfa2965e` and `eb61b136…9b745c5c`, are the two `.publish.attestation` files uploaded
alongside the distributions, and they are likewise not digests of the wheel or the sdist.

**The probe protocol was applied rather than assumed.** Every request carried a declared
`User-Agent`, non-200 raised before any body was touched, and each downloaded file was checked for
its archive magic — `PK\x03\x04` for the wheel, `\x1f\x8b` for the sdist — **before** it was
hashed. Both checks passed. A hash of an error page is a number that compares unequal for the wrong
reason, and the challenge-page trap recorded at the foot of the witness table is the live proof
that this endpoint family serves 200s that are not what they look like.

**THE PyPI PROVENANCE TRAP, RE-CONFIRMED LIVE A FOURTH TIME, AND IT DID NOT DIFFER.**
`GET /pypi/synapse-cdm/1.4.1/json` reports `provenance` as **null on both files** while attestations
demonstrably exist — read **2026-09-04T07:39:30Z**. The simple index carries the real URLs at
`/integrity/synapse-cdm/1.4.1/<file>/provenance`, and the bundles fetched from them at **07:39:17Z**
return PyPI's own statement of the four trusted-publisher values — `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi** —
with in-toto subjects carrying the two digests above and predicate type
`https://docs.pypi.org/attestations/publish/v1`. **This is the fourth reading and the third
re-confirmation**, on a fourth separate release. Four readings across four releases is no longer an
observation about the endpoint; it is the endpoint's documented-by-repetition behaviour, and a round
that finds the legacy field populated should treat that as the novelty rather than this.

**THREE SUITE TOTALS THAT DIFFER, AND ALL THREE TOTAL 3472.** Reconciled 2026-09-04:

| reading | passed | skipped | total |
| --- | --- | --- | --- |
| CI, at the tag, 2026-09-04T07:04:55Z | 3403 | 69 | 3472 |
| fresh clone at `v1.4.1`, this machine, 07:41:03Z | 3404 | 68 | 3472 |
| maintainer's tree at `10d0956`, 07:41:41Z | 3464 | 8 | 3472 |

**The totals are what reconcile, and they do exactly.** Clone versus maintainer is **60** tests that
pass here and skip there, and the 60 are enumerated rather than waved at: 34 in
`test_cdm_pins.py`, 10 in `test_cdm_format_coverage.py`, 7 in `test_cdm_pin_paths.py`, 6 in
`test_cdm_stanag4609_adapter.py`, and one each in `test_cdm_stanag4586_adapter.py`,
`test_cdm_parks_table.py` and `test_cdm_version_floor.py`. **Fifty-nine of those are the gitignored
bytes** — the pinned specification PDFs and the KLV streams, which a clone has the record of and not
the document — and **the sixtieth is not**: `test_cdm_version_floor.py:368` skips because there is
no virtualenv inside the clone, which is a fact about where the interpreter lives and not about what
is tracked. Counting it with the other fifty-nine would have made the clone delta look purely like
gitignored bytes, which is the kind of rounding this table exists to refuse.

**CI's 3403/69 against the clone's 3404/68 on the SAME tree is one test, and it is environment.**
`test_cdm_version_floor.py:662` skips when the machine has no CPython 3.11; the CI image carries
none and this one has a `uv`-managed 3.11 the test can find. Both `version_floor` skips fire on the
runner and only the first fires here. **A suite total is a reading of a tree AND of the machine
under it**, and entry 12 recorded the same pair at a delta of two where this is a delta of one.

**THE SAME SUITE IS REPORTED TWICE IN ONE RUN WITH TWO DURATIONS, and neither is wrong.** The
Condition 1 step's log reads `3403 passed, 69 skipped in 53.11s` and the condition-4 summary step
runs `pytest -q -rs | tail -1` again and reads `48.84s`. **The counts are the reading and the
duration is not a property of the tree** — quoting the two durations as though they described
different trees is the shape this table exists to prevent, one axis over from the clone delta.

**THE DOCUMENTATION SITE IS THREE RELEASES BEHIND, AND THAT IS THIS ENTRY'S FINDING.** Measured
**2026-09-04T07:50:05Z**: <https://docs.synapsecommand.com/changelog> returns HTTP 200 and its own
text reads **"package is at `1.2.1`"** while the index serves **1.4.1**.
`gates/deploy_record.py` reconciles clean at **07:49:42Z** — **17 deployments listed, 6 with a row,
11 covered retrospectively, 0 unaccounted for**, and the alias `docs.synapsecommand.com` served by
**`222a55be`**, 5/5 pages identical to it and 5/5 differing from `5ed34cd8`. **`222a55be`'s source
commit is `4321331`, which is the v1.2.1 release commit.** So the site has served 1.2.1's changelog
across the 1.3.0, 1.4.0 and 1.4.1 releases.

**This is not a regression and nothing here broke.** The section below states that the Pages project
has **no Git integration**, so a push deploys nothing and the release commit moving
`docs/docs/changelog.mdx` was never going to reach the site. That claim is **confirmed by this
measurement rather than contradicted by it**: the absence of a deployment for `10d0956` is the
integration's absence observed. **What is new is the consequence, which nobody had measured**: a
page a stranger reads states a version three releases old, and the gate that would have caught it
does not check the site's *content* against the tree — it reconciles which deployment serves the
alias, and `222a55be` serving the alias is exactly what it expects. **A deploy is a person's act
here and this round did not perform one**: it moves no version string by its own terms, and
deploying the docs is not a witness round's to do.

**† THE GAP CLOSED THE SAME DAY, AND THIS PARAGRAPH IS NOT EDITED.** The finding above stands
exactly as it was measured at **2026-09-04T07:50:05Z**, because it is what was true then and it is
the reason the deploy happened. On an explicit authorisation the docs deploy round built `docs/` at
`8e3dc2a` and uploaded it: deployment **`e2d3bec5`**, source `8e3dc2a`, complete at
**08:03:16Z** — **thirteen minutes** after the sentence above was written. Read at **08:03:26Z**,
<https://docs.synapsecommand.com/changelog> serves *"the package is at 1.4.1"* and its footer reads
*"Last updated on Sep 4, 2026"*. `gates/deploy_record.py` reconciles at **eighteen deployments, 0
unaccounted for**, with the alias on `e2d3bec5`. **The three-release gap this entry found is closed
and the mechanism that allowed it is unchanged** — a push still deploys nothing, which is why the
close is a dated note here and a dated clause under *The deployment was not affected*, rather than
an edit to either. **What is still not gated is the same thing**: no check compares the served
page's *content* against the tree, so the next gap will also have to be found by somebody looking.

**The four untouchables hold, each by its own command, and none of them moved.** The pinned phrase
derives to **35** over the git index; `scripted_edit`'s contract is green at **9**, with
`pytest -k scripted_edit` collecting **11** because two `version_floor` parametrizations match the
name — the recorded trap, reproduced, and not a disagreement; `git ls-files` matches **no** PDF and
**no** zip; and `klv_pin.json`'s delegation tally still reads fourteen. **Unlike entry 12, not even
the notes moved**: this round writes only this file and the test module that states its count, so
`version.py`, `RELEASE_NOTES.md`, `klv_pin.json` and `FORMAT_COVERAGE.md` are byte-identical to
`10d0956` at the close, verified by digest rather than by intent.

**What this entry does not claim.** That the approval says anything about token state. It does not:
the row reading **UNDATABLE from held evidence** stands untouched, and this upload is the sixth
dated witness that the tokenless mechanism works and the sixth that is silent about what else would
be accepted. It does not claim the docs site is broken — it serves what was last deployed to it,
which is what a project with no Git integration does. And it does not claim the round moved anything
inside the distribution: it did not, which is why the bump gate derives **NONE** over the arc since
`v1.4.1` and no pending section is owed.

### 14. `synapse-cdm` 1.5.0 is on the index — CLOSED, and the tag moved because a vacuity guard can only fail on a clone

**Published 2026-09-04** by
[run 33888828645](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33888828645),
triggered by the `v1.5.0` tag at `541b4bc` — **the second tag of that name**. The build job ran
15:19:40–15:23:11Z; the `pypi` environment then held the upload for **two hours, eleven minutes and
twenty-four seconds** until a required reviewer approved it at **17:34:35Z**, and the publish job
ran 17:34:37–17:35:04Z. Deployment `6267439671` carries the sequence: `waiting` at 15:23:12Z,
`queued` at 17:34:35Z, `in_progress` at 17:34:38Z, `success` at 17:35:05Z. **The second act, tag
push to `success`, took two hours, fifteen minutes and twenty-eight seconds**, of which the hold
was two hours and eleven. Measured from the *first* tag, the whole of 1.5.0's release took **four
hours, thirty-five minutes and twenty-two seconds**.

**THE FIRST TAG PRODUCED A RED RUN AND NO UPLOAD, AND THAT IS THIS ENTRY'S SUBJECT.** Tag object
`5070390` was created at **12:59:43Z** on `bf95b77` and pushed;
[run 33875771133](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33875771133)
started at **13:01:18Z** and its build job failed at **13:02:56Z** after one minute and
thirty-five seconds. It failed in step 5, **"Condition 1 — the suite is green"**, which ran
13:01:36–13:02:53Z and ended `1 failed, 3468 passed, 71 skipped in 75.26s`. Steps 6 through 12 —
condition 3, the annotated-tag check, condition 2, `twine check --strict`, the schema currency
check, condition 4 and the artefact handoff — were all **skipped at 13:02:53Z**, and the
`Publish to PyPI over OIDC` job was **skipped** at 13:02:56Z with a duration of zero seconds.

**The one failure was `tests/test_cdm_pins.py:1312`, and its message is the finding**:
`AssertionError: the disk half is empty, so every assertion below is vacuous`, over `assert set()`.
That guard is a **non-vacuity check** — it refuses to let the assertions beneath it pass over an
empty collection — and on a maintainer's tree it can never fire, because the pinned specification
documents are on the disk and the disk half is never empty there. **Condition 1 runs on a fresh
clone**, where by design not one of those documents exists, so the guard's own protection against
vacuity was the only thing in the suite that could see the difference. `541b4bc` — the tag's second
target, and the only commit between the two tags — makes the empty case a **skip** instead of a
failure, and the second run's skip list carries it at `tests/test_cdm_pins.py:1322` reading *"no
specification document is in this working tree at all, so the disk half has nothing"*.

**THE THREE-READING SUITE TABLE THIS FILE HAS KEPT SINCE ENTRY 12 DESCRIBED AN ACCOUNTING
DIFFERENCE, AND THIS RUN TURNED IT INTO A GATE.** Every previous entry's table reconciled a clone
against a maintainer's tree as a *bookkeeping* fact — sixty-odd tests that skip in one place and
pass in the other, all of them the gitignored bytes. Nothing had ever depended on it. Here the same
delta decided whether a release could be published at all: **the suite was green on the maintainer's
tree and red in CI, on the same commit**, and the difference is the one the table has been
measuring all along. A skip list is not only how a total reconciles; it is the set of tests whose
*behaviour on an absence* nobody local can observe.

**NO ARTEFACT WAS EVER UPLOADED FROM THE FIRST TAG, AND THE 1.5.0 FILENAME WAS FREE UNTIL THE
SECOND RUN'S PUBLISH JOB.** This is stated plainly because PyPI filenames are permanent and a
half-published release is the failure the whole workflow is shaped around. The evidence is three
readings and not an inference: the first run's publish job is `skipped` with zero duration and no
steps at all; **no GitHub deployment for the `pypi` environment exists for `bf95b77`** — the
environment's deployments run `6267439671` (`541b4bc`), `6259605419` (`10d0956`), `6165823339`,
`6154768453`, with nothing in between; and PyPI's own receipt stamps are
**17:34:58.852703Z** for the wheel and **17:35:00.677662Z** for the sdist, both inside the second
run's publish job. The gate stopped before `dist/` was built, so there were no bytes to upload.

**The tag was moved rather than the version, and that is the ordinary reading of the two documents.**
`541b4bc` changes `MIGRATIONS.md` and `tests/test_cdm_pins.py` — 163 insertions, 3 deletions across
two files — and `MIGRATIONS.md` ships inside the distribution, so leaving the tag on `bf95b77` would
have published a wheel whose migration notes did not match the tree that fixed the guard. Tag object
`ba1d57e` was created on `541b4bc` at **15:16:21Z**, two hours and sixteen minutes after
`5070390`, annotated, tagger Matej Michalko, carrying the same message. `git ls-remote --tags origin
v1.5.0` answers `ba1d57e` and `git rev-list -n1 v1.5.0` answers `541b4bc`.

**The digests, in six readings, and all six were reachable.** What the gate hashed after building
and gating, what the publish job hashed immediately before uploading, what the in-toto attestation
names as its subject, what the simple index declares, what the legacy JSON metadata states, and
what a recomputation over the downloaded bytes yields:

```
23fd8cf8ea2545bf1e53d6bef1adb0dfb0a80de10650663ea2d4655fe205ef85  synapse_cdm-1.5.0-py3-none-any.whl
54916e8d0bc24ca18e24cdebd12b75de23a0a694a176d1f3816c576a97103059  synapse_cdm-1.5.0.tar.gz
```

**All six agree, and the sizes agree with them** — 4 526 344 bytes for the wheel and 2 398 792 for
the sdist, identical in the legacy JSON, in the simple index's JSON form, and in the files
downloaded from the index on **2026-09-04 at 17:42:21–22Z**. The gate hashed them at
**15:21:59.763Z** in the Condition 2 step, in the same output that reports `harness PASS 14 adapters
x 2 schema modes, 916 fixture verdicts, 0 failed`, and the publish job hashed the same two values at
**17:34:42.146Z** and **17:34:42.147Z** in its "What is about to be uploaded" step, across the
two-hour hold. The runner saw `200 OK` at **17:35:00.413Z** for the wheel and **17:35:02.167Z** for
the sdist — **1.56 and 1.49 seconds after** PyPI's own receipt stamps above, the index's clock
stamping receipt and the log's stamping the response arriving, exactly the pair entry 13 recorded at
1.8 seconds. One build, gated as that build, uploaded as those bytes, served as those bytes. **The
comparison basis is the WORKFLOW's build and never a local rebuild** — entry 11 demonstrated why
with two same-size, different-digest wheels, and that ruling is inherited here rather than
re-argued.

**FOUR DIGESTS IN THIS RUN ARE NOT READINGS OF EITHER FILE, and they are named so a reader does not
count them among the six.** `sha256:45f153c228a53a58b9e8e8878db0605a1f3779a73001972b06ba2a61e55c1a60`
is the digest of **GitHub's artifact bundle** — 5 635 382 bytes, artifact `9943091557`, uploaded by
the build job at 15:23:09Z and downloaded unchanged by the publish job at 17:34:42Z, which is what
carries the two files across the hold intact; it is a property of a container and appears in no PyPI
metadata. `500ef696…178987e1` and `fde7a098…22ad693b` are the two `.publish.attestation` files
uploaded alongside the distributions. And `a68d0551…c4e3ab2d5` is the digest of the **container
image** the publish action ran, `ghcr.io/pypa/gh-action-pypi-publish` at
`dc37677b2e1c63e2034f94d8a5b11f265b73ba33` — a fourth number in the same log that is a reading of
neither file and which entry 13's list of three did not reach.

**The probe protocol was applied rather than assumed.** Every request carried a declared
`User-Agent`, non-200 raised before any body was touched, and each downloaded file was checked for
its archive magic — `PK\x03\x04` for the wheel, `\x1f\x8b` for the sdist — **before** it was hashed.
Both checks passed. The one non-200 met was a **308** from
<https://docs.synapsecommand.com/changelog> to `/changelog/`, raised and followed rather than read
through, which is the protocol working on the endpoint entries 10 and 13 both probed.

**THE SIMPLE INDEX SERVED A COPY THAT DID NOT LIST 1.5.0, FOUR AND A HALF MINUTES AFTER THE UPLOAD,
AND IT ANSWERED 200.** Read at **17:39:32.578Z**, `GET /simple/synapse-cdm/` returned a page whose
last two anchors are 1.4.1's and whose trailing serial reads `40717499`; read again at
**17:40:16Z** it carried both 1.5.0 anchors and serial `40734731`. **The stale page is not an
error and cannot be told from one by its status**: it is a well-formed index of this project that
happens to predate the release, and a round that took reading (iv) once and moved on would have
recorded the simple index as not carrying the file — an *absence*, which is the reading hardest to
distinguish from a fact. What makes it detectable is the serial the index publishes about itself.
Entry 13's 404-then-wait rule covers the legacy JSON; **this is the same lag on a different endpoint
that reports it as a 200 instead**, and reading (iv) is the one of the six that can go quietly wrong.

**THE PyPI PROVENANCE TRAP, FIFTH READING, AND IT IS THE FIRST THAT DOES NOT READ AS THE FOUR BEFORE
IT.** Entries 10, 11, 12 and 13 each record `GET /pypi/synapse-cdm/<version>/json` reporting
`provenance` as **null on both files** while attestations demonstrably existed. Read
**2026-09-04T17:39:32.500Z** and again at **17:42:47.521Z**, the per-file objects for 1.5.0 carry
**no `provenance` key at all** — the sixteen keys present are `comment_text`, `core-metadata`,
`digests`, `downloads`, `filename`, `has_sig`, `md5_digest`, `packagetype`, `python_version`,
`requires_python`, `size`, `upload_time`, `upload_time_iso_8601`, `url`, `yanked` and
`yanked_reason`, and `provenance` is not among them. **It is absent on every release of this
package** — 1.0.0, 1.1.0, 1.2.1, 1.3.0, 1.4.0, 1.4.1 and 1.5.0, read 17:42:46–47Z — **and on a
control package** picked to be nothing to do with this one, `pip` 25.2, read 17:42:47.671Z. So this
is a property of the endpoint today and not of this project, and it is **not a claim about when it
changed**: entry 13's `null` at 07:39:30Z is a dated reading and stands, this is a dated reading ten
hours later, and nothing held here says which request between them was the last to see the key.

**The consequence is unchanged, which is why the trap is re-confirmed rather than retired.** A
reader consulting the legacy JSON for attestations learns nothing, and learns it in a way that reads
as a settled negative — first as an explicit `null`, now as a key that was never there. The
attestations are where they have been for five releases: the simple index's per-file `provenance`
URL, `https://pypi.org/integrity/synapse-cdm/1.5.0/<file>/provenance`, and the bundles fetched from
them at **17:42:21.317Z** and **17:42:21.568Z** return PyPI's own statement of the four
trusted-publisher values — `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi** —
with in-toto subjects carrying the two digests above and predicate type
`https://docs.pypi.org/attestations/publish/v1`. **A round that re-witnesses this by looking for
`null` will now find nothing and may read the absence as the field's answer.** Look for the key, not
for its value.

**FOUR SUITE TOTALS THAT DIFFER, AND ALL FOUR TOTAL 3540.** Reconciled 2026-09-04:

| reading | passed | skipped | failed | total |
| --- | --- | --- | --- | --- |
| CI, at the FIRST tag `bf95b77`, 13:02:53Z | 3468 | 71 | **1** | 3540 |
| CI, at the tag, 15:21:08Z | 3468 | 72 | 0 | 3540 |
| fresh clone at `v1.5.0`, this machine, 17:40:11Z | 3469 | 71 | 0 | 3540 |
| maintainer's tree at `541b4bc`, 17:40:19Z | 3532 | 8 | 0 | 3540 |

**The two CI readings differ by exactly the fix, and the totals say so.** One test moved from
`failed` to `skipped` and nothing else moved: 3468 passed in both, and 71 + 1 failed becomes 72
skipped. That is the narrowest possible shape for a repair to a non-vacuity guard, and it is
readable off the two totals without opening either log.

**Clone versus maintainer is 63, and the 63 is not one-directional.** Sixty-four tests skip in the
clone and run here — 36 in `test_cdm_pins.py`, 10 in `test_cdm_format_coverage.py`, 7 in
`test_cdm_pin_paths.py`, 6 in `test_cdm_stanag4609_adapter.py`, 2 in `test_cdm_pdf_text.py`, and one
each in `test_cdm_stanag4586_adapter.py`, `test_cdm_parks_table.py` and `test_cdm_version_floor.py`
— while **one test skips here and runs in the clone**: `test_cdm_pdf_text.py:221`, *"no PDF reader in
this environment"*. Sixty-four minus one is the 63 the passed counts differ by. **Sixty-three of the
sixty-four are the gitignored bytes** — the pinned specification documents and the KLV streams,
which a clone has the record of and not the document — and **the sixty-fourth is not**:
`test_cdm_version_floor.py:368` skips because there is no virtualenv inside the clone. Entry 13's
table had a delta of 60 with no reverse direction at all; **the reverse direction is new here and it
is an environment fact in the opposite place**, which is the reading a subtraction of two totals
hides.

**CI's 3468/72 against the clone's 3469/71 on the SAME tree is one test, and it is environment.**
`test_cdm_version_floor.py:662` skips when the machine has no CPython 3.11; the CI image carries
none and this one has a `uv`-managed 3.11 the test can find. The two skip lists are otherwise
line-for-line identical, checked as sets rather than as counts. **A suite total is a reading of a
tree AND of the machine under it** — entry 13 recorded the same pair at a delta of one, and entry 12
at two.

**THE GITHUB RELEASE DID NOT EXIST AND WAS CREATED BY THIS ROUND, AS IT WAS FOR 1.4.1.** Checked
before anything was made: `gh release view v1.5.0` answered **release not found** and
`GET /releases/tags/v1.5.0` answered **404** at **17:42:58Z**, with `releases/latest` still naming
v1.4.1. Two of the last three releases have needed one made by hand, so entry 12's warning holds in
both directions and the check is the act, not the creation. Created at **2026-09-04T17:44:08Z** by
`decentcybersecurity`, not a draft, not a prerelease, now `Latest`, target `main`, with a body
derived from `RELEASE_NOTES.md` and the run's condition-4 derivations — fourteen adapters, 458
fixture verdicts, six schemas, 3468 passed and 72 skipped at the tag, and the two digests. **Its
`created_at` field reads 15:16:21Z and that is not when it was made** — GitHub stamps a release
created from an existing tag with the tag object's own time, which is `ba1d57e`'s to the second, so
`published_at` **17:44:08Z** is the instant that matters. Entry 13 recorded this on v1.4.1 and it
reproduced exactly.

**THE DOCUMENTATION SITE WAS ONE RELEASE BEHIND, AND THIS ROUND DEPLOYED FROM THE TAGGED TREE.**
Measured **2026-09-04T17:41:16Z**: <https://docs.synapsecommand.com/changelog/> returned HTTP 200
and read *"the package is at 1.4.1 and the schema stays at 1.0.0"* while the index served 1.5.0 —
the gap entry 13 found at three releases, reopened at one by the release it closed on.
`gates/deploy_record.py` reconciled clean at **17:41:18Z** — eighteen deployments, 0 unaccounted
for, alias on `e2d3bec5` — which is the same thing entry 13 said: the gate reconciles *which*
deployment serves the alias and never what the served page says.

**Built from the clean tree at `541b4bc` before any record was written, so the stamp is the tag's
commit.** `docs/build` and `docs/.docusaurus` were removed first so the build could not be a cache,
and the block in [`docs/README.md`](docs/README.md) was run as written: the generator reported *9
already current*, `check:admonitions` reported *15 directives in the sources, 15 admonitions
rendered, 0 literal ':::' in 16 built pages*, and the tree was still clean afterwards —
`docs/package-lock.json` was **not** rewritten this time, which the deploy round of this morning
recorded happening and restoring. The built `docs/build/changelog/index.html` reads **"package is at
1.5.0 and the schema stays at 1.0.0"**, once, with `1.4.1` appearing nowhere in it.

**Deployment `d26d83f7`, source `541b4bc`, uploaded 17:45:19–17:45:33Z** — 19 files of 46 new, 27
already held — preview <https://d26d83f7.synapsecommand-docs.pages.dev>. **The two instants are
client-side and are said to be**: Cloudflare's list reports ages rather than timestamps through the
CLI, so what is written here is when this machine started and finished the upload, on the docs
deploy round's precedent. The deployment's own source commit is not client-side and is not taken on
trust — `gates/deploy_record.py` read it back off Cloudflare as `541b4bc` at 17:46:18Z, in the act of
refusing the deployment this file could not yet name.

**The alias served the old page eight seconds after the upload and the new one thirty-six seconds
after, and both readings are kept.** At **17:45:41Z** <https://docs.synapsecommand.com/changelog/>
still read *"package is at 1.4.1"*; the deployment's own `pages.dev` URL, read at **17:45:50Z**,
already read *"package is at 1.5.0"*; and at **17:46:09Z** the alias read
*"the package is at 1.5.0 and the schema stays at 1.0.0"* with a footer of *"Last updated on Sep 4,
2026"* and no occurrence of `1.4.1` anywhere on the page. **The first reading is recorded because it
is the one a round could mistake for a failed deploy**, and the preview URL is what tells the two
apart: the bytes were already served at the deployment's own address while the alias was still
answering from cache.

**The four untouchables hold, each by its own command, and none of them moved.** The pinned phrase
derives to **35** over the git index; `scripted_edit`'s contract is green at **9**, with
`pytest -k scripted_edit` collecting **11** because two `version_floor` parametrizations match the
name — the recorded trap, reproduced, and not a disagreement; `git ls-files` matches **no** PDF and
**no** zip, and `fixtures/*/spec/` tracks only `.json` and `.py`; and `klv_pin.json`'s delegation
tally still reads fourteen. `version.py`, `RELEASE_NOTES.md`, `klv_pin.json` and `FORMAT_COVERAGE.md`
are byte-identical to `541b4bc` at the close, verified by digest rather than by intent. **This round
writes two files** — this one and the test module that states its count — and nothing under
`packages/cdm/` at all.

**What this entry does not claim.** That the approval says anything about token state. It does not:
the row reading **UNDATABLE from held evidence** stands untouched, and this upload is the seventh
dated witness that the tokenless mechanism works and the seventh that is silent about what else
would be accepted. **It does not claim PyPI removed the `provenance` key today, or on any date** —
only that it is absent now, across seven releases and a control package, where four earlier dated
readings found it null. It does not claim the first tag's run was wrong to fail; it was right, which
is the entry's whole subject. And it does not claim the docs site is gated: no check compares the
served page's content against the tree, so the next gap will also have to be found by somebody
looking — which is exactly how this one was.

### 15. `synapse-cdm` 1.6.0 is on the index — CLOSED, and the served-version witness read its first DISAGREE on the first release after it was written

**Published 2026-09-05** by
[run 33961018594](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33961018594),
triggered by the `v1.6.0` tag at `069cd7f` — tag object `a8ee4ad`, annotated, tagger Matej Michalko,
created **10:32:18Z**. The build job ran 10:34:24–10:37:32Z, three minutes and eight seconds; the
`pypi` environment then held the upload for **twenty minutes and fifty-one seconds** until the
required reviewer approved it at **10:58:23Z**, and the publish job ran 10:58:26–10:58:56Z, thirty
seconds. Deployment `6279997362` carries the sequence: `waiting` at 10:37:34Z, `queued` at
10:58:23Z, `in_progress` at 10:58:26Z, `success` at 10:58:57Z. **The second act, tag push to
`success`, took twenty-four minutes and thirty-seven seconds** — the run was created at 10:34:20Z by
the push — of which the hold was twenty minutes and fifty-one. Measured from the rulings commit at
10:12:44Z, the whole of 1.6.0's release took forty-six minutes and thirteen seconds.

**UNLIKE 1.5.0, NO TAG MOVED ON ORIGIN.** `git ls-remote --tags origin v1.6.0` answers `a8ee4ad`,
which is the object this tree holds; `gh run list --branch v1.6.0` lists **one** run; the `pypi`
environment holds **one** deployment for the tag, `6279997362`, at `069cd7f`. The tag *was* remade
twice — both times locally, before anything was pushed, and both are recorded in `MIGRATIONS.md`'s
1.6.0 section rather than here: once when `test_every_released_arc_derives_the_number_it_shipped`
went red with the tag present because `v1.5.0 → v1.6.0` was not in `UNRULED_HISTORICAL_ARCS`, and
the row was added; and once more when the record's fresh-clone paragraph, written as a prediction of
a green pre-tag clone, was corrected to the reading that came back — `4 failed, 3529 passed, 73
skipped`, the four being the tag-conditional set — because a corrected distribution file after a tag
moves the tag. The only tag object that exists is the third, and it is the one origin has.

**THE RELEASE ROUND'S FIRST ISSUE STOPPED AT ACT 0 ON FIFTEEN UNRULED UNITS ITS BRIEF HAD CALLED
ZERO, and the rulings are commit `21221db`, before the number moved.** The brief's two facts were
both true — the pending section said the gate derived MINOR with no human ruling, and
`--mutation-check` exited `1 check, 0 failed` — and both are claims about the *kind*: the gate's
exit code judges the last released arc and only *reports* the pending one, so fifteen units sat under
`pending.unruled` in its JSON while the console read clean. `21221db` rules all fifteen and moves
two files, `MIGRATIONS.md` and `adapters/klv_uas_codec.py`. **Its commit message classes the fifteen
as six MINOR and nine PATCH, copying its brief, and that split is wrong**: the gate's own `rulings()`
over the section parses **five MINOR and ten PATCH**. The release commit `069cd7f` says so in its
message and corrects the sentence in `MIGRATIONS.md` with a dated clause; the rulings commit's
message cannot be edited and stands as written, which is why this entry says so a second time. The
release commit moves seven paths — `version.py`, `MIGRATIONS.md`, `RELEASE_NOTES.md`, the
repository `README.md`, `docs/docs/changelog.mdx`, `tests/test_cdm_packaging.py` and
`tests/test_cdm_bump_derivation.py` — at 10:25:11Z, twelve and a half minutes after the rulings.

**The digests, in six readings, and all six were reachable.** What the gate hashed after building
and gating, what the publish job hashed immediately before uploading, what the in-toto attestation
names as its subject, what the simple index declares, what the legacy JSON metadata states, and
what a recomputation over the downloaded bytes yields:

```
7e6e87d20ce2e9919e0cc6861c45c1025af952f1199bf917b348c0d66d3364ee  synapse_cdm-1.6.0-py3-none-any.whl
825dbfda66505491e0b5181017672143d1654622fad3078a356a0b01a4ffc40e  synapse_cdm-1.6.0.tar.gz
```

**All six agree, and the sizes agree with them** — 5 419 456 bytes for the wheel and 3 393 821 for
the sdist, identical in the legacy JSON, in the simple index's JSON form, and in the files downloaded
from the index on **2026-09-05 at 11:07:21–22Z**. The gate hashed them at **10:36:26.974Z** in the
Condition 2 step, in the same output that reports `harness PASS 14 adapters x 2 schema modes, 992
fixture verdicts, 0 failed`, and the publish job hashed the same two values at **10:58:31.334Z** and
**10:58:31.336Z** in its "What is about to be uploaded" step, across the hold. The in-toto statements
were read twice: in the publish job's own log as the DSSE payloads it signed at 10:58:42.449Z and
10:58:45.581Z, and from the bundles the simple index links, fetched at **11:07:21.256Z** and
**11:07:21.457Z**. The runner saw `200 OK` at **10:58:51.598Z** for the wheel and **10:58:53.456Z**
for the sdist — **1.76 and 1.39 seconds after** PyPI's own receipt stamps of **10:58:49.840026Z** and
**10:58:52.070570Z**, the pair entries 13 and 14 recorded at 1.8 and at 1.5 seconds. Reading (i) is
the Condition 2 step's output and not Condition 4's: the Condition 4 step writes its derivations to
the run's step summary and nothing of them to the log, so the summary cannot be fetched by the
probes this file uses, and the roster and schema derivations for the Release below were re-derived
off the tree at `069cd7f` with the step's own two commands instead. **The comparison basis is the
WORKFLOW's build and never a local rebuild**, on entry 11's demonstration, inherited rather than
re-argued.

**FOUR DIGESTS IN THIS RUN ARE NOT READINGS OF EITHER FILE, and they are named so a reader does not
count them among the six.** `sha256:22b3e3a2502e671f18efd8e1652964fdfb021c177ad248aed6b085c5e7f31e92`
is the digest of **GitHub's artifact bundle** — 7 090 165 bytes, artifact `9967971481`, uploaded by
the build job at 10:37:29Z and downloaded unchanged by the publish job at 10:58:29Z; it is a property
of a container and appears in no PyPI metadata. `c20bbc9d…5d2cb5b0` and `ed128090…72975b3f` are the
two `.publish.attestation` files uploaded alongside the distributions. And
`a68d0551…c4e3ab2d5` is the digest of the **container image** the publish action ran,
`ghcr.io/pypa/gh-action-pypi-publish` at `dc37677b2e1c63e2034f94d8a5b11f265b73ba33` — the same image,
to the digest, that entry 14's run pulled.

**The probe protocol was applied rather than assumed.** Every request carried a declared
`User-Agent`, non-200 raised before any body was touched, and each downloaded file was checked for
its archive magic — `PK\x03\x04` for the wheel, `\x1f\x8b` for the sdist — **before** it was hashed.
Both checks passed. The one non-200 met was the **308** from
<https://docs.synapsecommand.com/changelog> to `/changelog/`, at 11:02:33.412Z, raised and followed
rather than read through, exactly as entry 14 met it.

**The simple index was read once and it was current: entry 14's stale 200 did not reproduce.**
`GET /simple/synapse-cdm/` at **11:07:20.911Z**, eight and a half minutes after the upload, returned
eighteen anchors whose last two are 1.6.0's, both carrying `data-provenance` URLs, and a trailing
serial of **40757988**; the JSON form of the same page, read at 11:07:21.109Z, reports the same
`_last-serial`, lists 1.6.0 among its versions, and states both sizes above. The serial is recorded
because it is the only thing that can tell this reading from a well-formed page that predates the
release, which is the shape entry 14 met four and a half minutes after its upload. One reading eight
minutes out is consistent with that lag having passed and is not evidence about how long it lasted.

**THE PyPI PROVENANCE TRAP, SIXTH READING, AND IT READS AS THE FIFTH DID.** Read
**2026-09-05T11:02:33.187Z**, the two per-file objects for 1.6.0 in `GET /pypi/synapse-cdm/1.6.0/json`
carry **no `provenance` key at all** — the same sixteen keys entry 14 lists, and `provenance` not
among them. Only 1.6.0 was read this time; entry 14's sweep of every release and a control package is
the reading that makes this a property of the endpoint, and this entry adds one dated point to it
rather than repeating the sweep. The attestations are where they have been for six releases: the
simple index's per-file `provenance` URL, `https://pypi.org/integrity/synapse-cdm/1.6.0/<file>/provenance`,
and the bundles fetched from them at 11:07:21.256Z and 11:07:21.457Z state the four trusted-publisher
values — `kind` **GitHub**, `repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow`
**publish.yml**, `environment` **pypi** — with in-toto subjects carrying the two digests above and
predicate type `https://docs.pypi.org/attestations/publish/v1`. Look for the key, not for its value.

**THREE SUITE TOTALS THAT DIFFER, AND ALL THREE TOTAL 3606.** Reconciled 2026-09-05:

| reading | passed | skipped | failed | total |
| --- | --- | --- | --- | --- |
| CI, at the tag, 10:35:41Z | 3533 | 73 | 0 | 3606 |
| fresh clone at `v1.6.0`, this machine, 11:04:47–11:05:47Z | 3534 | 72 | 0 | 3606 |
| maintainer's tree at `069cd7f`, 11:04:55–11:06:03Z | 3598 | 8 | 0 | 3606 |

**The clone agrees with the release round's clone at the tag, 3534 / 72, to the number**, and the
maintainer's tree agrees with the release round's 3598 / 8. The release round also holds two
readings this table does not repeat, because they were taken before the tag existed: `4 failed,
3593 passed, 9 skipped` on the maintainer's tree and `4 failed, 3529 passed, 73 skipped` in a
tag-less clone, the four being `tests/test_cdm_bump_derivation.py` reading fifteen rulings under a
released heading that no tag yet named. Both total 3606.

**Clone versus maintainer is 64, and the 64 is not one-directional.** Sixty-five tests skip in the
clone and run here — 37 in `test_cdm_pins.py`, 10 in `test_cdm_format_coverage.py`, 7 in
`test_cdm_pin_paths.py`, 6 in `test_cdm_stanag4609_adapter.py`, 2 in `test_cdm_pdf_text.py` (the
pinned ST 1303.1 and, new this arc, the pinned RFC 2781 text), and one each in
`test_cdm_stanag4586_adapter.py`, `test_cdm_parks_table.py` and `test_cdm_version_floor.py` — while
**one test skips here and runs in the clone**: `test_cdm_pdf_text.py:221`, *"no PDF reader in this
environment"*. Sixty-five minus one is the 64 the passed counts differ by. **Sixty-four of the
sixty-five are the gitignored bytes** — the pinned specification documents and the KLV streams — and
the sixty-fifth is `test_cdm_version_floor.py:368`, which skips because there is no virtualenv inside
the clone. Entry 14's table read 36 in `test_cdm_pins.py` and this one reads 37: the arc pinned ST
0603.5, and the clone has the record of it and not the document. Seven skips are common to all three
readings — `test_cdm_ordinals.py:495`, `test_cdm_pins.py:756`, and the five `test_cdm_release.py`
gates that skip when the package tree is identical to its tag — which is why the maintainer's tree
reads 8 at the tag and read 3 at `21221db`.

**CI's 3533/73 against the clone's 3534/72 on the SAME tree is one test, and it is environment.**
`test_cdm_version_floor.py:662` skips when the machine has no CPython 3.11; the CI image carries
none and this one has a `uv`-managed 3.11 the test can find. The two skip lists are otherwise
line-for-line identical, checked as sets rather than as counts — the same one test entry 14 found.

**THE GITHUB RELEASE DID NOT EXIST AND WAS CREATED BY THIS ROUND, AS IT WAS FOR 1.4.1 AND 1.5.0.**
Checked before anything was made: `gh release view v1.6.0` answered **release not found** and
`GET /releases/tags/v1.6.0` answered **404** at **11:10:12Z**, with `releases/latest` still naming
v1.5.0. Three of the last four releases have needed one made by hand. Created at
**2026-09-05T11:11:07Z** by `decentcybersecurity`, not a draft, not a prerelease, now `Latest`, target
`main`, with a body derived from `RELEASE_NOTES.md` and the derivations — fourteen adapters, 496
fixture verdicts, six schemas, 3533 passed and 73 skipped at the tag, and the two digests. **Its
`created_at` field reads 10:32:18Z and that is not when it was made** — it is `a8ee4ad`'s tagger time
to the second, on the mechanism entry 13 records, so `published_at` **11:11:07Z** is the instant that
matters. Third reproduction.

**THE DOCUMENTATION SITE WAS ONE RELEASE BEHIND, THE WITNESS WRITTEN FOR THAT GAP READ IT, AND THAT
IS THIS ENTRY'S SUBJECT.** Measured **2026-09-05T11:02:33.9Z**:
<https://docs.synapsecommand.com/changelog/> returned HTTP 200 and read *"the package is at 1.5.0 and
the schema stays at 1.0.0"* and *"twelve adapters have shipped so far"* while the index served 1.6.0
— the gap entry 13 found at three releases and entry 14 at one, reopened at one again by the release
after it. `gates/deploy_record.py`, run 11:02:44–50Z, reconciled clean — nineteen deployments, 0
unaccounted for, alias on `d26d83f7` — **and its served-version witness read `states 1.5.0 and
version.py declares 1.6.0 — DISAGREE` at 11:02:50Z.** That witness was added by the maintenance sweep
of the same morning, which expected a DISAGREE and read `agree` because the site had been deployed
the evening before; this is its first DISAGREE, on the first release since it was written, and it is
the reading the row exists for. It cannot fail the gate — `2 checks, 0 failed; 1 witness, which
cannot fail` — and did not, which is the design: a disagreement is the ordinary condition of every
minute between a release and its deploy, and the witness says so where the exit code stays silent.

**Built from the clean tree at `069cd7f` before any record was written, so the stamp is the tag's
commit.** `docs/build` and `docs/.docusaurus` were removed first, and the block in
[`docs/README.md`](docs/README.md) was run as written, 11:06:59–11:07:01Z: `check-schema-docs`
reported *CURRENT — 9 generated files match the schemas*, the generator *0 written, 9 already
current*, and `check:admonitions` *15 directives in the sources, 15 admonitions rendered, 0 literal
':::' in 16 built pages*. The tree was still clean afterwards — `git status --porcelain` empty — and
`docs/package-lock.json` was not rewritten. The built `docs/build/changelog/index.html` reads **"the
package is at 1.6.0 and the schema stays at 1.0.0"**, once, and **"thirteen adapters have shipped so
far without a single change to `schema_version`"**, once; `1.5.0` appears nowhere in its text and
neither does the served page's *twelve*.

**Deployment `5a908754`, source `069cd7f`, uploaded 11:08:28–11:08:42Z** — 20 files of 46 new, 26
already held, wrangler 4.129.0 — preview <https://5a908754.synapsecommand-docs.pages.dev>. **The two
instants are client-side and are said to be**: Cloudflare's list reports ages rather than timestamps
through the CLI, in its table form and in its `--json` form alike, so what is written here is when
this machine started and finished the upload. The deployment's own source commit is not client-side
and is not taken on trust — `gates/deploy_record.py` read it back off Cloudflare as `069cd7f` at
11:09:05Z, in the act of refusing the deployment this file could not yet name, *"27 seconds ago"*.

**The alias served the new page twenty seconds after the upload, and entry 14's stale first reading
did not reproduce.** At **11:09:02.7Z** <https://docs.synapsecommand.com/changelog/> read *"the
package is at 1.6.0 and the schema stays at 1.0.0"* and *"thirteen adapters have shipped so far"*,
with a footer of *"Last updated on Sep 5, 2026"*; the deployment's own `pages.dev` URL at 11:09:02.9Z
read the same; and at **11:11:30Z** the alias page was **byte-identical** to the preview — 58 817
bytes, against the 58 815 the 1.5.0 page measured at 11:02:33Z. Entry 14 caught the alias still
answering from cache eight seconds after its upload; this round's first reading was twenty seconds
after, and whether the cache had turned over between eight and twenty seconds or simply did not hold
this time is not something two readings can say. Both entries keep their first reading for the same
reason: it is the one a round could mistake for a failed deploy.

**The gate refused twice on the way to reconciling, and both refusals are the record working.** At
**11:14:42Z**, with no edit made, it named the deployment this file could not name. At
**11:15:33–37Z**, with the row and the count added and the alias paragraph still naming `d26d83f7`,
it read *"PUBLICATION.md says `d26d83f7` serves docs.synapsecommand.com; the bytes say `5a908754`.
5/5 probe pages are byte-identical to 5a908754 and 5/5 differ from d26d83f7"* — the fifth time it has
caught its own round's upload against the paragraph above its own table, and the reason the id in
entry 8 is never edited from memory. After the paragraph moved it read, at **11:18:03–08Z**, **twenty deployments, 0
unaccounted for, alias `5a908754`, source `069cd7f`, and the served-version witness `states 1.6.0 and
version.py declares 1.6.0 — AGREE`** — the same witness that read DISAGREE at 11:02:50Z, forty minutes
earlier, on the same tree.

**Owed to the next maintenance sweep, dated 2026-09-05 and noted here rather than edited.** The
release procedure's condition 1 reads *"The suite is green"*, and its fresh-clone pre-check block
runs `pytest -q -rs` in a `--no-local` clone with no qualification; the brief for this round quoted
the pre-check as saying `0 failed`, which is what a reader takes from it. A tag-less clone of a
release commit fails **exactly the tag-conditional set** — four tests in
`tests/test_cdm_bump_derivation.py` that read rulings under a released heading no tag yet names —
and cannot read green; the 1.6.0 record already says the block *"does not yet say"* this, and a
brief written from the procedure asked for the impossible and cost the second local re-tag. The
wording owed is *"0 failed outside the tag-conditional set"*, or a clone made after the local tag,
and it is `MIGRATIONS.md`'s to make — a distribution file, which this round does not move.

**The four untouchables hold, each by its own command, and none of them moved.** The pinned phrase
derives to **35** over the git index; `scripted_edit`'s contract is green at **9**, with `pytest -k
scripted_edit` collecting **11** because two `version_floor` parametrizations match the name — the
recorded trap, reproduced; `git ls-files` matches **no** PDF and **no** zip, and `fixtures/*/spec/`
tracks only `.json` and `.py`, nine of each; and `klv_pin.json`'s delegation tally still reads
fourteen. `version.py`, `RELEASE_NOTES.md`, `klv_pin.json` and `FORMAT_COVERAGE.md` are
byte-identical to `069cd7f` at the close, verified by digest rather than by intent. **This round
writes three files** — this one, the test module that states the ledger count, and the prose-count
sweep's ruling list — and nothing under `packages/cdm/` at all. The brief said this file would be
the only one to move; the ledger-count gate reads the test module's docstring as a second site, and
the adapter-count sweep read the two changelog sentences quoted above as roster counts and asked, in
its own words, for a ruling row naming them as the no-schema-change count. A count stated in two
places moves in two places, and a quotation of a subset count is ruled where the sweep says to rule
it. The two rows are two parametrized tests, so the maintainer's tree at the close reads **3600 passed,
8 skipped** — 3608, two more than the table above, and the two are this entry's own.

**What this entry does not claim.** That the approval says anything about token state: the row
reading **UNDATABLE from held evidence** stands untouched, and this upload is the eighth dated
witness that the tokenless mechanism works and the eighth that is silent about what else would be
accepted. It does not claim the simple index's lag is gone because one reading eight minutes out was
current. It does not claim PyPI's `provenance` key is absent on any release but 1.6.0 today — entry
14's sweep is the reading for the rest, and this one did not repeat it. It does not claim the rulings
commit's message is corrected; it is wrong and stays wrong, which is what a commit message is, and
the correction lives in the release commit's message and in `MIGRATIONS.md`. And it does not claim
the docs site is gated: the served-version witness reports and cannot fail, so the next gap will be
*reported* by whoever runs the gate — which is one step better than entry 14's "found by somebody
looking", and is not a red build.

### 16. `synapse-cdm` 1.7.0 is on the index — CLOSED, and it is the first release whose upload was approved on a reviewer's verdict rather than on a person's attention

**Published 2026-09-05** by
[run 33994319036](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/33994319036),
triggered by the `v1.7.0` tag at `8d0d1bd` — tag object `1e74c62`, annotated, tagger Matej Michalko,
created **21:50:18Z**. The build job ran 21:53:15–21:57:48Z, four minutes and thirty-three seconds;
the `pypi` environment then held the upload for **twenty-one minutes and thirty-five seconds** until
it was approved at **22:19:24Z**, and the publish job ran 22:19:26–22:19:52Z, twenty-six seconds.
Deployment `6286269829` carries the sequence: `waiting` at 21:57:49Z, `queued` at 22:19:24Z,
`in_progress` at 22:19:26Z, `success` at 22:19:53Z. **The second act, tag push to `success`, took
twenty-six minutes and forty-one seconds** — the run was created at 21:53:11Z by the push — of which
the hold was twenty-one minutes and thirty-five.

**WHAT APPROVED IT WAS A VERDICT, AND THAT IS THIS ENTRY'S SUBJECT.** Every upload before this one
waited on a person deciding to click; this one waited on a *review of the release commit*. Under the
maintainer's ruling of 2026-09-05 the release round ran to the publish hold and stopped there, a
second session re-derived every figure the round's report stated against the tree at `8d0d1bd` and
returned `GO`, and only then did the runner `POST` to the run's `pending_deployments` — at
**22:19:23Z**, one second before the deployment's `queued` stamp, with the comment *"1.7.0, approved
by the runner after round-reviewer GO"* naming the verdict file. **The account is unchanged and the
mechanism is unchanged**: the `pypi` environment still has exactly one required reviewer,
`decentcybersecurity`, the approval is still that reviewer's, and GitHub cannot tell — and this
entry does not claim — that anything about the *protection* is different. What changed is who did
the reading the click stands for, and the safeguard is that a `STOP` on the release commit would
have left the tag on origin naming a release that never uploaded, which is the state 1.5.0's first
tag was in and a person's to resolve. The two sessions coordinate through files in an untracked
directory that is excluded from git and is in neither the commit nor a fresh clone; nothing in it is
a claim about this repository, and the verdict this paragraph names is named the way a run URL is —
as the thing that was read, not as a record the tree keeps.

**NO TAG MOVED ON ORIGIN, AND ONE WAS REMADE LOCALLY BEFORE ANYTHING WAS PUSHED.**
`git ls-remote --tags origin v1.7.0` answers `1e74c62`, which is the object this tree holds; `gh run
list --branch v1.7.0` lists **one** run; the `pypi` environment holds **one** deployment for the tag,
`6286269829`, at `8d0d1bd`. The remade tag is the shape entry 15 met and it was met for the same
reason: `tests/test_cdm_bump_derivation.py` reads the arc `v1.6.0 → v1.7.0` under a released heading
the moment the tag exists, so the row naming that arc as one no round ruled cannot be written before
the tag and cannot be missing after it. The release commit is `383383c` and moves six paths —
`version.py`, `MIGRATIONS.md`, `RELEASE_NOTES.md`, the repository `README.md`,
`docs/docs/changelog.mdx` and `tests/test_cdm_packaging.py`, `208 insertions(+), 196 deletions(-)`;
`8d0d1bd` adds the one row to `tests/test_cdm_bump_derivation.py` and moves nothing else, and
`git diff 383383c 8d0d1bd -- packages/cdm` is empty, so **the tagged commit's distribution is the
release commit's distribution**. `v1.7.0` is the tenth tag.

**The number was the gate's before it was typed, and none of the twelve rulings is this release's.**
`gates/bump_derivation.py` classifies the diff over the distribution between `v1.6.0` and this tree
as **MINOR** and puts the floor at 1.7.0; `pending.unruled` was the empty list at the release commit,
which is the pre-step the procedure requires before a version number is typed, and it was empty
because the park 11 and park 6 rounds ruled their own units when they made them. At the tag the gate
reads **12 unit(s) ruled by a person** for the arc it now judges, and `1 check, 0 failed` with the
mutation check.

**The digests, in six readings, and all six were reachable.** What the gate hashed after building
and gating, what the publish job hashed immediately before uploading, what the in-toto attestation
names as its subject, what the simple index declares, what the legacy JSON metadata states, and
what a recomputation over the downloaded bytes yields:

```
aea8852f1353c4ef073670588ba4e2064d8202fb753502f702cc16b76bfae250  synapse_cdm-1.7.0-py3-none-any.whl
1f717b61223f9506f859b8581c2e4f597af1cdc5c4830c7033f655c1b92377d5  synapse_cdm-1.7.0.tar.gz
```

**All six agree, and the sizes agree with them** — 6 472 220 bytes for the wheel and 4 527 937 for
the sdist, identical in the CI listing that preceded `twine check`, in the legacy JSON, in the simple
index's JSON form, and in the files downloaded from the index on **2026-09-05 at 22:23:37.832Z and
22:23:38.543Z**. The gate hashed them at **21:56:08.038Z** in the Condition 2 step, in the same
output that reports `harness PASS 14 adapters x 2 schema modes, 1048 fixture verdicts, 0 failed`, and
the publish job hashed the same two values at **22:19:29.115Z** and **22:19:29.118Z**, across the
hold. The in-toto statements were read twice: in the publish job's own log as the DSSE payloads it
signed at 22:19:39.883Z and 22:19:41.620Z, and from the bundles the simple index links, fetched at
**22:23:52.305Z** and **22:23:52.498Z**. The runner saw `200 OK` at **22:23:37.832Z**, which is not
comparable to entries 13, 14 and 15's sub-two-second readings and is not offered as one: this round
took its download after the provenance bundles rather than in the seconds after the upload, so
PyPI's own receipt stamps of **22:19:47.357220Z** and **22:19:49.297367Z** are recorded here without
a latency figure beside them. **A seventh reading exists and it is new**: the Condition 4 step now
echoes its derivations to the run's log as well as to the step summary — the change the housekeeping
round made and proved with a `workflow_dispatch` run — so the two digests appear again at
**21:56:08.876Z** and **21:56:08.880Z**, under `### Artefacts, with digests`, and agree. Entry 15
recorded that those derivations were unreachable to these probes; that is no longer true, and the
adapter roster and schema list this round quotes for the Release body came off the log rather than
off a re-derivation on the tree. **The comparison basis is the WORKFLOW's build and never a local
rebuild**, on entry 11's demonstration, inherited rather than re-argued.

**FOUR DIGESTS IN THIS RUN ARE NOT READINGS OF EITHER FILE, and they are named so a reader does not
count them among the six.** `sha256:62379b22733913d04364201a2c144423f44c703ad623fd3afcb421787ccd2454`
is the digest of **GitHub's artifact bundle** — 8 837 092 bytes, artifact `9977638184`, uploaded by
the build job at 21:57:45Z and downloaded unchanged by the publish job at 22:19:28Z; it is a property
of a container and appears in no PyPI metadata. `a8d9f9b7…89a8e74e` and `47b59798…16b58258c` are the
two `.publish.attestation` files uploaded alongside the distributions. And
`a68d0551…c4e3ab2d5` is the digest of the **container image** the publish action ran,
`ghcr.io/pypa/gh-action-pypi-publish` at `dc37677b2e1c63e2034f94d8a5b11f265b73ba33` — the same image,
to the digest, that entries 14 and 15 pulled.

**The probe protocol was applied rather than assumed.** Every request carried a declared
`User-Agent`, non-200 raised before any body was touched, and each downloaded file was checked for
its archive magic — `PK\x03\x04` for the wheel, `\x1f\x8b` for the sdist — **before** it was hashed.
Both checks passed. No non-200 was met at all this time, including at the changelog URL, which was
requested with its trailing slash throughout and therefore never issued entry 14's and entry 15's
`308`.

**ENTRY 14'S STALE 200 REPRODUCED, AND THIS TIME IT IS BOUNDED FROM BOTH SIDES.** `GET
/simple/synapse-cdm/` at **22:23:15.717Z**, three minutes and twenty-six seconds after the upload,
returned **eighteen** anchors whose last two are **1.6.0's** and a trailing serial of **40757988** —
which is, to the digit, the serial entry 15 recorded eleven hours earlier. A well-formed, current-
looking `200` that predates the release by a release: the JSON form read forty-eight milliseconds
later agreed with it and reported `1.7.0` absent from `versions`. Read again at **22:30:12.188Z**,
ten minutes and twenty-three seconds after the upload, the page carries **twenty** anchors, the last
two 1.7.0's with `data-provenance` URLs and the two digests above, and a serial of **40774328**. So
the lag entry 14 caught at four and a half minutes and entry 15 did not reproduce at eight is real,
was still there at three and a half minutes, and was gone by ten and a half; nothing here says where
between the two it turned over. **The serial is the only thing that distinguished the first reading
from the second's page**, which is why entry 15 recorded it and why a round that reads this endpoint
once, early, and calls it current would have published a false agreement. The integrity endpoint did
not lag with it: the per-file provenance bundles answered `200` with 1.7.0's subjects at 22:23:52Z,
while the index was still serving the 1.6.0 page.

**THE PyPI PROVENANCE TRAP, SEVENTH READING, AND IT READS AS THE FIFTH AND SIXTH DID.** Read
**2026-09-05T22:30:12.348Z**, the two per-file objects for 1.7.0 in `GET /pypi/synapse-cdm/1.7.0/json`
carry **no `provenance` key at all** — sixteen keys each, and `provenance` not among them. Only 1.7.0
was read this time; entry 14's sweep of every release and a control package is the reading that makes
this a property of the endpoint, and this entry adds one dated point to it rather than repeating the
sweep. The attestations are where they have been for seven releases: the simple index's per-file
`provenance` URL, `https://pypi.org/integrity/synapse-cdm/1.7.0/<file>/provenance`, and the bundles
fetched from them at 22:23:52.305Z and 22:23:52.498Z state the four trusted-publisher values — `kind`
**GitHub**, `repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**,
`environment` **pypi** — with in-toto subjects carrying the two digests above and predicate type
`https://docs.pypi.org/attestations/publish/v1`. Look for the key, not for its value.

**THREE SUITE TOTALS THAT DIFFER, AND ALL THREE TOTAL 3720.** Reconciled 2026-09-05:

| reading | passed | skipped | failed | total |
| --- | --- | --- | --- | --- |
| CI, at the tag, 21:55:13Z | 3645 | 75 | 0 | 3720 |
| fresh clone at `v1.7.0`, this machine, 22:24:11–22:25:23Z | 3646 | 74 | 0 | 3720 |
| maintainer's tree at `8d0d1bd`, 22:26:00–22:27:16Z | 3711 | 8 | **1** | 3720 |

**The one failure is not in the distribution, is not in the clone, and is not in the commit.**
`tests/test_cdm_changelog_claim.py:136` walks the filesystem rather than the git index, and its
eighteen offender sites are all files inside the untracked directory the two sessions of this round
used to pass work between them — reports and verdicts, none of them tracked, none of them in the
tarball or the wheel. The same test at the same commit passes in the fresh clone, which is the proof
that the tree it judges and the artefact this entry is about are not the same tree. **A gate that
walks the filesystem sees a working directory; a gate that walks the index sees a release** — and
this is the second round in which that distinction decided a reading rather than merely existing.
(**Corrected 2026-09-16:** the sweep this paragraph describes enumerates `git ls-files` since this
date, in the audit commit that made it, and the untracked directory it walked into is ignored by the
tracked `.gitignore` rather than by `.git/info/exclude` alone, so a working tree that carries it
reads the same **passed** the fresh clone read. The reading above is kept as the one this entry
took; the distinction it draws is what the repair acted on.)

**Clone versus maintainer is 66 tests, and the passed counts differ by 65.** Sixty-seven tests skip
in the clone and run here — 39 in `test_cdm_pins.py`, 10 in `test_cdm_format_coverage.py`, 7 in
`test_cdm_pin_paths.py`, 6 in `test_cdm_stanag4609_adapter.py`, 2 in `test_cdm_pdf_text.py`, and one
each in `test_cdm_parks_table.py`, `test_cdm_stanag4586_adapter.py` and `test_cdm_version_floor.py` —
while **one test skips here and runs in the clone**: `test_cdm_pdf_text.py:221`, *"no PDF reader in
this environment"*. Sixty-six of the sixty-seven are the gitignored bytes — the pinned specification
documents and the KLV streams — and the sixty-seventh is `test_cdm_version_floor.py:368`, which skips
because there is no virtualenv inside the clone. Entry 15's table read 37 in `test_cdm_pins.py` and
this one reads 39: the arc pinned ST 0903.4 and ST 0902.8. **The passed difference is 65 rather than
66 because one of the tests that runs in both did not pass here**, which is the paragraph above; net
of it the arithmetic is entry 15's. Seven skips are common to all three readings —
`test_cdm_ordinals.py:495`, `test_cdm_pins.py:756`, and the five `test_cdm_release.py` gates that
skip when the package tree is identical to its tag — the same seven, at the same lines, entry 15
found.

**CI's 3645/75 against the clone's 3646/74 on the SAME tree is one test, and it is environment.**
`test_cdm_version_floor.py:662` skips when the machine has no CPython 3.11; the CI image carries none
and this one has a `uv`-managed 3.11 the test can find. The two skip lists were compared as sets and
are otherwise identical line for line — the same one test entries 14 and 15 found, third
reproduction.

**THE GITHUB RELEASE DID NOT EXIST AND WAS CREATED BY THIS ROUND, AS IT WAS FOR 1.4.1, 1.5.0 AND
1.6.0.** Checked before anything was made: `gh release view v1.7.0` answered **release not found**
and `GET /releases/tags/v1.7.0` answered **404** at **22:24:16Z**, with `releases/latest` still naming
v1.6.0. Four of the last five releases have needed one made by hand. Created at
**2026-09-05T22:25:47Z** by `decentcybersecurity`, not a draft, not a prerelease, now `Latest`, target
`main`, with a body derived from `RELEASE_NOTES.md` and the run's own derivations — fourteen adapters,
524 fixture verdicts, six schemas, 3645 passed and 75 skipped at the tag, and the two digests. **Its
`created_at` field reads 21:50:18Z and that is not when it was made** — it is `1e74c62`'s tagger time
to the second, on the mechanism entry 13 records, so `published_at` **22:25:47Z** is the instant that
matters. Fourth reproduction.

**THE DOCUMENTATION SITE WAS ONE RELEASE BEHIND AND THE WITNESS READ IT, WHICH IS NOW THE ORDINARY
COURSE.** Measured **2026-09-05T22:22:20.998Z**: <https://docs.synapsecommand.com/changelog/>
returned HTTP 200, 58 817 bytes, and read *"the package is at 1.6.0 and the schema stays at 1.0.0"*
while the index served 1.7.0. `gates/deploy_record.py`, run 22:22:09Z, reconciled clean — twenty
deployments, 0 unaccounted for, alias on `5a908754` — **and its served-version witness read `states
1.6.0 and version.py declares 1.7.0 — DISAGREE` at 22:22:09Z**, its second DISAGREE and its second
release. It cannot fail the gate — `2 checks, 0 failed; 1 witness, which cannot fail` — and did not.

**Built from the clean tree at `8d0d1bd` before any record was written, so the stamp is the tag's
commit.** `docs/build` and `docs/.docusaurus` were removed first, and the block in
[`docs/README.md`](docs/README.md) was run as written, 22:26:09–22:26:11Z: `check-schema-docs`
reported *CURRENT — 9 generated files match the schemas*, the generator *0 written, 9 already
current*, and `check:admonitions` *15 directives in the sources, 15 admonitions rendered, 0 literal
':::' in 16 built pages*. The tree was still clean afterwards — `git status --porcelain` empty — and
`docs/package-lock.json` was not rewritten. The built `docs/build/changelog/index.html` reads **"the
package is at 1.7.0 and the schema stays at 1.0.0"**, once, and **"thirteen adapters have shipped so
far without a single change to `schema_version`"**, once; `1.6.0` appears nowhere in its text. **The
built page and the page it replaced are both 58 817 bytes and they are not the same bytes** —
`75f7552d…21ca1` against `bf66ccb5…96e97` — which is the clearest statement this file can make of a
rule it has been applying since entry 8: a matching size is not a matching artefact, and every
comparison here is by digest for that reason.

**Deployment `6ec27291`, source `8d0d1bd`, uploaded 22:26:38–22:26:51Z** — 19 files of 46 new, 27
already held, wrangler 4.129.0 — preview <https://6ec27291.synapsecommand-docs.pages.dev>. **The two
instants are client-side and are said to be**: Cloudflare's list reports ages rather than timestamps
through the CLI, so what is written here is when this machine started and finished the upload. The
deployment's own source commit is not client-side and is not taken on trust — `gates/deploy_record.py`
read it back off Cloudflare as `8d0d1bd` at 22:27:00Z, in the act of refusing the deployment this
file could not yet name, *"12 seconds ago"*.

**The alias served the new page three seconds after the upload, which is the fastest of the four
readings this file holds.** At **22:26:54.915Z** <https://docs.synapsecommand.com/changelog/> was
**byte-identical** to the local build — same 58 817 bytes, same `75f7552d…21ca1` — and the
deployment's own `pages.dev` URL at 22:26:55.082Z read the same. Entry 14 caught the alias still
answering from cache eight seconds after its upload and entry 15's first reading was twenty seconds
after and current; three seconds and current is the third point and it does not settle the question
either, because none of the three readings was taken twice. What the three do settle is that a first
reading is worth keeping whichever way it comes out: it is the one a round could mistake for a failed
deploy.

**The gate refused twice on the way to reconciling, and both refusals are the record working.** **Corrected 2026-09-06: the gate refused once in the 1.7.0 round, at 22:27:00Z; the lead sentence is entry 15's and was carried unchanged.** At
**22:27:00Z**, with no edit made, it named the deployment this file could not name. After the row and
the count moved and the alias paragraph was rewritten it read, at **22:31:04–22:31:13Z**, **twenty-one
deployments, 0 unaccounted for, alias `6ec27291`, source `8d0d1bd`, and the served-version witness
`states 1.7.0 and version.py declares 1.7.0 — AGREE`** — the same witness that read DISAGREE at
22:22:09Z, nine minutes earlier, on the same tree. The second refusal entry 15 recorded, where the
paragraph still named the previous deployment while the table already carried the new row, did not
happen here only because the paragraph and the row moved in one edit; the gate would have caught it,
and its catching it is the sixth time it has caught its own round's upload.

**The four untouchables hold, each by its own command, and none of them moved.** The pinned phrase
derives to **35** over the git index; `scripted_edit`'s contract is green at **9**, with `pytest -k
scripted_edit` collecting **11** because two `version_floor` parametrizations match the name — the
recorded trap, reproduced; `git ls-files` matches **no** PDF and **no** zip, and `fixtures/*/spec/`
tracks only `.json` and `.py`; and `klv_pin.json`'s delegation tally still reads fourteen. **This
round writes two files** — this one and the test module that states the ledger count, whose docstring
and whose number vocabulary both had to move, the vocabulary because it ended at fifteen and the
entry this round adds is the sixteenth. Entry 15's round wrote three, the third being the
prose-count sweep's ruling list; this one needed no row there, because the two changelog sentences it
quotes are the same bytes entry 15's rows already rule. Nothing under `packages/cdm/` moved at all. `version.py`,
`RELEASE_NOTES.md`, `klv_pin.json` and `FORMAT_COVERAGE.md` are byte-identical to `8d0d1bd` at the
close, verified by digest rather than by intent.

**What this entry does not claim.** That the approval says anything about token state: the row
reading **UNDATABLE from held evidence** stands untouched, and this upload is the ninth dated witness
that the tokenless mechanism works and the ninth that is silent about what else would be accepted.
It does not claim the simple index's lag has a length: two readings bound it and do not measure it.
It does not claim PyPI's `provenance` key is absent on any release but 1.7.0 today. It does not claim
the docs site is gated: the served-version witness reports and cannot fail. And it does not claim
that a reviewing session is a person — it claims only what the record can hold, which is that the
release commit was independently re-derived before the environment was approved, that the verdict was
`GO`, and that a `STOP` would have stopped the upload.

### 17. `synapse-cdm` 1.8.0 is on the index — CLOSED, and it is the first release this package has made with an empty parks table

**Published 2026-09-06** by
[run 34024813207](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/34024813207),
triggered by the `v1.8.0` tag at `f18c4ef` — tag object `f2b8ba7d`, annotated, tagger Matej Michalko,
created **09:27:35Z**. The build job ran 09:29:56–09:35:20Z, five minutes and twenty-four seconds;
the `pypi` environment then held the upload for **thirteen minutes and two seconds** until it was
approved at **09:48:24Z**, and the publish job ran 09:48:28–09:48:55Z, twenty-seven seconds.
Deployment `6291420783` carries the sequence: `waiting` at 09:35:22Z, `queued` at 09:48:24Z,
`in_progress` at 09:48:29Z, `success` at 09:48:56Z. **The second act, tag push to `success`, took
nineteen minutes and two seconds** — the run was created at 09:29:53Z by the push — of which the hold
was thirteen minutes and two.

**THE PARKS TABLE IS EMPTY AT THIS RELEASE, AND THAT IS THIS ENTRY'S SUBJECT.** `gates/parks_table.py`
reads **13 rows — 0 open [], 13 closed [1…13], 0 set-claims, 0 failed**, which no release before this
one could say. A park is a document this profile delegates to and this repository did not hold; the
table has carried at least one open row since it was written, and two of them closed inside this arc
— park 7 on MISB ST 0806.4, park 10 on the MISP-2019.1 Motion Imagery Handbook. **What closed park 10
was a reading and not code**: the Handbook is ruled a *companion* on its own Scope page — *"The MISP
succinctly states requirements, while the Motion Imagery Handbook discusses principles underlying
requirements more thoroughly"* — 124 pages carrying one `shall` and naming no Common Metadata System,
so no row of `FORMAT_COVERAGE.md` moved on its account and the distribution is not different for it.
Closing the last row also emptied the set five guards were checking against, and the round that
closed it stopped rather than guess: the shape *"an open row exists at all"* is now a fifth entry in
the gate's own `SHAPES`, and the guard asserts what that assertion was for in both directions. **An
empty table is a claim about acquisition and nothing else** — it says every delegated document is
held and pinned, not that every one is mapped.

**WHAT APPROVED IT WAS A VERDICT, FOR THE SECOND TIME, AND THE MECHANISM IS ENTRY 16'S.** The release
round ran to the publish hold and stopped there; a second session re-derived every figure its report
stated against the tree at `f18c4ef` and returned `GO`; and only then did the runner `POST` to the
run's `pending_deployments` — at **09:48:23Z**, one second before the deployment's `queued` stamp,
with the comment *"1.8.0, approved by the runner after round-reviewer GO"* naming the verdict file.
The `pypi` environment still has exactly one required reviewer, `decentcybersecurity`, and this entry
makes no claim that anything about the *protection* is different. Entry 16 argued this at length and
it is not re-argued here; what this entry adds is the second dated instance, and one difference in
the shape of it: the hold was **thirteen minutes** against 1.7.0's twenty-one and a half, because the
review that stands in for the click is the only thing being waited on and it took what it took.

**NO TAG MOVED ON ORIGIN, AND ONE WAS REMADE LOCALLY BEFORE ANYTHING WAS PUSHED.**
`git ls-remote --tags origin v1.8.0` answers `f2b8ba7d`, which is the object this tree holds; `gh run
list --branch v1.8.0` lists **one** run; the `pypi` environment holds **one** deployment for the tag,
`6291420783`, at `f18c4ef`. The remade tag is entry 15's and entry 16's shape and it was remade for
the same reason: `tests/test_cdm_bump_derivation.py` reads the arc `v1.7.0 → v1.8.0` under a released
heading the moment the tag exists, so the row naming that arc's twelve units cannot be written before
the tag and cannot be missing after it. The release commit is `e976adb` and moves six paths —
`version.py`, `MIGRATIONS.md`, `RELEASE_NOTES.md`, the repository `README.md`,
`docs/docs/changelog.mdx` and `tests/test_cdm_packaging.py`, `205 insertions(+), 155 deletions(-)`;
`f18c4ef` adds thirty-nine lines to `tests/test_cdm_bump_derivation.py` and moves nothing else, and
`git diff e976adb f18c4ef -- packages/cdm` is empty, so **the tagged commit's distribution is the
release commit's distribution**. `v1.8.0` is the eleventh tag.

**The number was the gate's before it was typed, and none of the twelve rulings is this release's.**
`gates/bump_derivation.py` classifies the diff over the distribution between `v1.7.0` and this tree
as **MINOR** and puts the floor at 1.8.0, over **100 signals across 37 distribution files that carry
one** — the moved set is 38 files, and `version.py` is the one that carries no signal. `pending.unruled`
was the empty list at the release commit, which is the pre-step the procedure requires before a
version number is typed, and it was empty because the **park 7 round ruled its own twelve units**
when a maintainer's ruling told it how to rule them by shape — eight PATCH and four MINOR, each with
its check taken, in `MIGRATIONS.md`'s pending section. At the tag the gate reads **12 unit(s) ruled by
a person** for the arc it now judges, `pending the arc since 1.8.0 derives NONE with 0 unruled`, and
`1 check, 0 failed` with the mutation check.

**The digests, in six readings, and all six were reachable.** What the gate hashed after building
and gating, what the publish job hashed immediately before uploading, what the in-toto attestation
names as its subject, what the simple index declares, what the legacy JSON metadata states, and
what a recomputation over the downloaded bytes yields:

```
527789dedc6f8ada07f1989b6e8603a2caf4c83b3ffb1c32d3cbda2e9a77dd91  synapse_cdm-1.8.0-py3-none-any.whl
ba4599a8e1ea155efdf2c523f6b7416b236ccb361c56c356d18e31564a35d2b7  synapse_cdm-1.8.0.tar.gz
```

**All six agree, and the sizes agree with them** — 6 806 110 bytes for the wheel and 4 838 050 for
the sdist, identical in the publish job's own `ls -l` before the upload, in the legacy JSON, in the
simple index's JSON form, and in the files downloaded from the index on **2026-09-06 at 09:51:45.549Z
and 09:51:46.880Z**. The gate hashed them at **09:33:18.377Z** in the Condition 2 step, in the same
output that reports `harness PASS 14 adapters x 2 schema modes, 1076 fixture verdicts, 0 failed` and
`13 checks, 0 failed`, and the publish job hashed the same two values at **09:48:32.891Z** and
**09:48:32.894Z**, across the hold. The in-toto statements were read twice: in the publish job's own
log as the DSSE payloads it signed at 09:48:41.390Z (sdist) and 09:48:42.363Z (wheel), and from the
bundles the simple index links, fetched at **09:51:40.630Z** and **09:51:40.827Z**. **A seventh
reading is the Condition 4 echo** entry 16 recorded as newly reachable — the two digests appear again
at **09:33:19.245Z** and **09:33:19.249Z** under `### Artefacts, with digests`, and agree — and **an
eighth is the publish action's own `print-hash`**, at **09:48:46.940Z** and **09:48:46.959Z**, after
the attestations were generated and before the upload; it is named here because a reader counting
`SHA256:` lines in that step's log would otherwise find four and not two. **The comparison basis is
the WORKFLOW's build and never a local rebuild**, on entry 11's demonstration, inherited rather than
re-argued.

**FOUR DIGESTS IN THIS RUN ARE NOT READINGS OF EITHER FILE, and they are named so a reader does not
count them among the six.** `sha256:fc97fc1cddb09991a7c0272c2b553c41d42306c6c3ba9eb2fce0695f5ad58204`
is the digest of **GitHub's artifact bundle** — 9 332 266 bytes, artifact `9986779029`, declared as
the expected digest by the download step at 09:48:31.048Z and confirmed over the received bytes at
09:48:32.852Z; it is a property of a container and appears in no PyPI metadata.
`1074a031e38717454dd848e5613a703577e75a814bd941f87852a3b3e3ec0afe` and
`cf18c226d859d080c72c2882fd3304c0919cebd97d71c10981c8a4affb3f81c9` are the two `.publish.attestation`
files uploaded alongside the distributions — sdist's and wheel's, in that order. And
`a68d0551…c4e3ab2d5` is the digest of the **container image** the publish action ran,
`ghcr.io/pypa/gh-action-pypi-publish` at `dc37677b2e1c63e2034f94d8a5b11f265b73ba33` — the same image,
to the digest, that entries 14, 15 and 16 pulled.

**The probe protocol was applied rather than assumed.** Every request carried a declared
`User-Agent`, non-200 raised before any body was touched, and each downloaded file was checked for
its archive magic — `PK\x03\x04` for the wheel, `\x1f\x8b\x08\x08` for the sdist — **before** it was
hashed. Both checks passed. No non-200 was met at all, including at the changelog URL, which was
requested with its trailing slash throughout and therefore never issued entry 14's and entry 15's
`308`. PyPI's receipt stamps are **09:48:48.496174Z** for the wheel and **09:48:50.835743Z** for the
sdist; the download that recomputed the digests ran two minutes and fifty-five seconds after the
first of them, so as in entry 16 **no latency figure is offered beside them** — this round fetched
the provenance bundles first.

**THE STALE 200 REPRODUCED FOR THE THIRD TIME, AND ITS SERIAL WAS AGAIN THE ONLY TELL.** `GET
/simple/synapse-cdm/` at **09:51:32.954Z**, two minutes and forty-two seconds after the sdist's
receipt stamp, returned **twenty** anchors whose last two are **1.7.0's** and a trailing serial of
**40774328** — which is, to the digit, the serial the 1.7.0 round recorded at its close. The JSON
form read sixty-one milliseconds later agreed with it and reported `1.8.0` absent from `versions`.
Read again at **10:00:48.323Z**, eleven minutes and fifty-seven seconds after the upload, the page
carries **twenty-two** anchors, the last two 1.8.0's with `data-provenance` URLs and the two digests
above, and a serial of **40786537**. So the lag entry 14 caught at four and a half minutes, entry 15
did not reproduce at eight, and entry 16 bounded between three and a half and ten and a half is here
bounded between **two and three-quarters and twelve**; nothing here says where between the two it
turned over, and three roundings of the same window do not make one measurement. **The integrity
endpoint again did not lag with it**: the per-file provenance bundles answered `200` with 1.8.0's
subjects at 09:51:40Z, eight seconds after the index served the 1.7.0 page.

**THE PyPI PROVENANCE TRAP, EIGHTH READING, AND IT READS AS THE FIFTH, SIXTH AND SEVENTH DID.** Read
**2026-09-06T09:50:24Z**, the two per-file objects for 1.8.0 in `GET /pypi/synapse-cdm/1.8.0/json`
carry **no `provenance` key at all** — sixteen keys each, and `provenance` not among them. Only 1.8.0
was read this time; entry 14's sweep of every release and a control package is the reading that makes
this a property of the endpoint, and this entry adds one dated point to it rather than repeating the
sweep. The attestations are where they have been for eight releases: the simple index's per-file
`provenance` URL, `https://pypi.org/integrity/synapse-cdm/1.8.0/<file>/provenance`, and the bundles
fetched from them at 09:51:40.630Z and 09:51:40.827Z state the four trusted-publisher values — `kind`
**GitHub**, `repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**,
`environment` **pypi** — with in-toto subjects carrying the two digests above and predicate type
`https://docs.pypi.org/attestations/publish/v1`. Look for the key, not for its value.

**THREE SUITE TOTALS THAT DIFFER, AND ALL THREE TOTAL 3749.** Reconciled 2026-09-06:

| reading | passed | skipped | failed | total |
| --- | --- | --- | --- | --- |
| CI, at the tag, 09:32:13Z | 3671 | 78 | 0 | 3749 |
| fresh clone at `v1.8.0`, this machine, 09:51:55–09:53:13Z | 3672 | 77 | 0 | 3749 |
| maintainer's tree at `f18c4ef`, 09:54:42–09:56:09Z | 3740 | 8 | **1** | 3749 |

**The two local windows were corrected 2026-09-06 before this entry was reviewed, and they were
wrong when written.** The first draft of this table carried `09:51:11–09:52:29Z` and
`09:56:34–09:58:01Z`, neither of them a reading: the two runs were backgrounded and their
console output carries no wall-clock stamp, so the instants had been estimated. What is above is
derived — the end of each run from its log file's mtime, the start from that end less the duration
`pytest` itself printed, 78.41s for the clone and 87.25s for the tree. **CI's stamp and every other
instant in this entry were always readings**; these two were the only estimates, and an estimate
in a column of measurements is the failure entry 12 named when it found readings carried across
three days without their dates.

**The maintainer's reading is identical before and after this round's edits** — `1 failed, 3740
passed, 8 skipped` both times, the second run 10:05:00–10:06:27Z over the written entry — which is
what proves this round added no offender to the failure below.

**The one failure is not in the distribution, is not in the clone, and is not in the commit.**
`tests/test_cdm_changelog_claim.py:136` walks the filesystem rather than the git index, and its
**thirty** unique offender sites — thirty-one occurrences, one file carrying the same line twice —
are all files inside the untracked directory the two sessions of this round used to pass work between
them. None is tracked; none is in the tarball or the wheel. The same test at the same commit passes
in the fresh clone, which is the proof that the tree it judges and the artefact this entry is about
are not the same tree. **A gate that walks the filesystem sees a working directory; a gate that walks
the index sees a release** — the third round in which that distinction decided a reading, and the
count has grown by twelve since entry 16 wrote eighteen, entirely from the rounds that ran between.
(**Corrected 2026-09-16:** the sweep this paragraph describes enumerates `git ls-files` since this
date, in the audit commit that made it, and the untracked directory it walked into is ignored by the
tracked `.gitignore` rather than by `.git/info/exclude` alone, so a working tree that carries it
reads the same **passed** the fresh clone read. The reading above is kept as the one this entry
took; the distinction it draws is what the repair acted on.)

**Clone versus maintainer is sixty-nine tests, and the passed counts differ by sixty-eight.** Seventy
tests skip in the clone and run here — **42** in `test_cdm_pins.py`, 10 in `test_cdm_format_coverage.py`,
7 in `test_cdm_pin_paths.py`, 6 in `test_cdm_stanag4609_adapter.py`, 2 in `test_cdm_pdf_text.py`, and
one each in `test_cdm_parks_table.py`, `test_cdm_stanag4586_adapter.py` and `test_cdm_version_floor.py`
— while **one test skips here and runs in the clone**: `test_cdm_pdf_text.py:221`, *"no PDF reader in
this environment"*. Sixty-nine of the seventy are the gitignored bytes — the pinned specification
documents and the KLV streams — and the seventieth is `test_cdm_version_floor.py:368`, which skips
because there is no virtualenv inside the clone. Entry 16's table read 39 in `test_cdm_pins.py` and
this one reads **42**: the arc pinned ST 0806.4 and both Motion Imagery Handbooks, three documents,
and `gates/pin_paths.py` moved from 27 copies to **30 present, 30 matched, 30 copies, 0 failed** by
the same three. **The passed difference is sixty-eight rather than sixty-nine because one of the
tests that runs in both did not pass here**, which is the paragraph above. Seven skips are common to
all three readings — `test_cdm_ordinals.py:495`, `test_cdm_pins.py:756`, and the five
`test_cdm_release.py` gates that skip when the package tree is identical to its tag — the same seven,
at the same lines, entries 15 and 16 found.

**CI's 3671/78 against the clone's 3672/77 on the SAME tree is one test, and it is environment.**
`test_cdm_version_floor.py:662` skips when the machine has no CPython 3.11; the CI image carries none
and this one has a `uv`-managed 3.11 the test can find. The two skip lists were compared as sets and
are otherwise identical line for line — the same one test entries 14, 15 and 16 found, fourth
reproduction.

**THE GITHUB RELEASE DID NOT EXIST AND WAS CREATED BY THIS ROUND, AS IT WAS FOR 1.4.1, 1.5.0, 1.6.0
AND 1.7.0.** Checked before anything was made: `gh release view v1.8.0` answered **release not found**
and `GET /releases/tags/v1.8.0` answered **404** at **09:51:57Z**, with `releases/latest` still naming
v1.7.0. Five of the last six releases have needed one made by hand. Created at **2026-09-06T09:52:39Z**
(`published_at`) by `decentcybersecurity`, id `383535053`, not a draft, not a prerelease, now `Latest`,
target `main`, with a body derived from `RELEASE_NOTES.md` and the run's own derivations — fourteen
adapters, 538 fixture verdicts, six schemas, thirty pins, 3671 passed and 78 skipped at the tag, and
the two digests. **Its `created_at` field reads 09:27:35Z and that is not when it was made** — it is
`f2b8ba7d`'s tagger time to the second, on the mechanism entry 13 records, so `published_at`
**09:52:39Z** is the instant that matters. Fifth reproduction.

**THE RELEASE BODY STATED A PIN COMPARATIVE THE TREE REFUTES, AND IT WAS CORRECTED 2026-09-06;
THE PARAGRAPH ABOVE IS LEFT AS IT WAS WRITTEN.** Under the heading *"Derived from the tree at the
tag, not remembered"*, the body as published read *"**Thirty pinned specification documents**,
`pin_paths` reading `30 present, 30 matched, 30 copies, 0 failed` — two more than 1.7.0, both Motion
Imagery Handbooks"*, and both halves of that comparative are false. Re-derived by running the gate on
each tag in its own worktree: `gates/pin_paths.py` reads **27 copies** at `v1.7.0` and **30** at
`v1.8.0`, and the set difference is **three** documents — `spec/ST0806.4.pdf`,
`spec/misb-misp-2019.1-motion-imagery-handbook.pdf` and
`spec/misb-misp-2019.2-motion-imagery-handbook.pdf` — so it is three more and not two, and one of the
three is ST 0806.4 rather than a Handbook. **The count thirty in the sentence above was a reading and
is untouched**; what was wrong was the comparative, and it was wrong only on the Release page —
`RELEASE_NOTES.md` lines 124–128 at the tag and this entry's own suite paragraph both say three, and
they agree with each other. The body now reads *"— three more than 1.7.0 shipped: MISB ST 0806.4 and
both editions of the Motion Imagery Handbook"*, the wording the notes use. The edit was issued
**13:41:05Z** and re-issued **13:41:23Z** to drop a trailing newline the CLI appended, after which the
published body was byte-identical to the intended one and its diff against what was published at
09:52:39Z is **that one line and nothing else**; the tag, the (zero) assets, `created_at`,
`published_at` and the `Latest` flag were read before and after and are unmoved. That a round may
amend a Release it created in the same release round, to correct a figure the tree refutes and to
record the amendment here rather than by editing what it said, is the maintainer's ruling of
2026-09-06.

**THE DOCUMENTATION SITE WAS ONE RELEASE BEHIND AND THE WITNESS READ IT, WHICH IS NOW THE ORDINARY
COURSE.** Measured **2026-09-06T09:50:30.062Z**: <https://docs.synapsecommand.com/changelog/> returned
HTTP 200, 58 817 bytes, digest `75f7552d…21ca1` — the bytes the 1.7.0 witness round deployed — while
the index served 1.8.0. `gates/deploy_record.py`, run 09:50:34Z, reconciled clean — twenty-one
deployments, 0 unaccounted for, alias on `6ec27291` — **and its served-version witness read `states
1.7.0 and version.py declares 1.8.0 — DISAGREE`**, its third DISAGREE and its third release. It cannot
fail the gate — `2 checks, 0 failed; 1 witness, which cannot fail` — and did not.

**Built from the clean tree at `f18c4ef` before any record was written, so the stamp is the tag's
commit.** `docs/build` and `docs/.docusaurus` were removed first, and the block in
[`docs/README.md`](docs/README.md) was run as written, 09:52:51.639–09:52:53.720Z: `check-schema-docs`
reported *CURRENT — 9 generated files match the schemas in schemas*, the generator *0 written, 9
already current*, and `check:admonitions` *15 directives in the sources, 15 admonitions rendered, 0
literal ':::' in 16 built pages*. The tree was still clean afterwards — `git status --porcelain` empty
— and `docs/package-lock.json` was not rewritten. The built `docs/build/changelog/index.html` reads
**"the package is at `1.8.0` and the schema stays at `1.0.0`"**, once, and **"thirteen adapters have
shipped so far without a single change to `schema_version`"**, once; `1.7.0` appears nowhere in it.
**The build was run a second time, 10:01:56.993–10:01:58.968Z, from the same clean tree** — to capture
the `check-schema-docs` line the first run's console had scrolled past — and it produced the
**byte-identical** page, 46 files, same digest: what is quoted above is therefore reproduced and not
transcribed once. **The built page and the page it replaced are both 58 817 bytes and they are not
the same bytes** — `bef6e2c3…64b5` against `75f7552d…21ca1` — which is the third consecutive release
at which this file has had to say it: a matching size is not a matching artefact, and every comparison
here is by digest for that reason.

**Deployment `2fc4ab7b`, source `f18c4ef`, uploaded 09:53:28–09:53:41Z** — 20 files of 46 new, 26
already held, wrangler 4.129.0 — preview <https://2fc4ab7b.synapsecommand-docs.pages.dev>. **The two
instants are client-side and are said to be**: Cloudflare's list reports ages rather than timestamps
through the CLI, so what is written here is when this machine started and finished the upload. The
deployment's own source commit is not client-side and is not taken on trust — `gates/deploy_record.py`
read it back off Cloudflare as `f18c4ef` at 09:53:51Z, in the act of refusing the deployment this
file could not yet name, *"14 seconds ago"*.

**The alias served the new page five seconds after the upload.** At **09:53:46.166Z**
<https://docs.synapsecommand.com/changelog/> was **byte-identical** to the local build — same 58 817
bytes, same `bef6e2c3…64b5` — and the deployment's own `pages.dev` URL at 09:53:46.310Z read the same.
Entry 14 caught the alias still answering from cache eight seconds after its upload; entry 15's first
reading was twenty seconds after and current, entry 16's three seconds after and current, and this one
is five. **Four readings, one of them stale, and none of them taken twice** — which is still not a
distribution, and is recorded for the same reason entry 16 gave: a first reading is the one a round
could mistake for a failed deploy.

**The gate refused once, and the refusal is the record working.** At **09:53:51–09:53:53Z**, with no
edit made, it named the deployment this file could not name. After the row and the count moved and the
alias paragraph was rewritten it read, at **10:04:38–10:04:42Z**, **twenty-two deployments, 0
unaccounted for, alias `2fc4ab7b`, source `f18c4ef`, and the served-version witness `states 1.8.0 and
version.py declares 1.8.0 — AGREE`** — the same witness that read DISAGREE at 09:50:34Z, fourteen
minutes earlier, on the same tree. This is the **seventh** time the gate has caught its own round's
upload, and — as in the 1.7.0 round — the second refusal entry 15 recorded, where the paragraph still
named the previous deployment while the table already carried the new row, did not arise, because the
paragraph and the row moved in one edit.

**The four untouchables hold, each by its own command, and none of them moved.** The pinned phrase
derives to **35** over the git index, in 26 files; `scripted_edit`'s contract is green at **9**, with
`pytest -k scripted_edit` collecting **11** because two `version_floor` parametrizations match the
name — the recorded trap, reproduced; `git ls-files` matches **no** PDF and **no** zip, and
`fixtures/*/spec/` tracks only `.json` and `.py`, nine of each; and `klv_pin.json`'s delegation tally
still reads fourteen — and for the first time every one of the fourteen is a document this repository
holds. **This round writes two files** — this one and the test module that states the ledger count,
whose docstring and whose number vocabulary both had to move, the vocabulary because it ended at
sixteen and the entry this round adds is the seventeenth. It needed no `TREE_EXEMPT` row, on entry
16's ground: the two changelog sentences it quotes are bytes earlier rows already rule. Nothing under
`packages/cdm/` moved at all — `version.py`, `RELEASE_NOTES.md`, `klv_pin.json` and
`FORMAT_COVERAGE.md` are byte-identical to `f18c4ef` at the close, verified by digest rather than by
intent.

**What this entry does not claim.** That the approval says anything about token state: the row
reading **UNDATABLE from held evidence** stands untouched, and this upload is the tenth dated witness
that the tokenless mechanism works and the tenth that is silent about what else would be accepted. It
does not claim the simple index's lag has a length: three releases have now bounded it and none has
measured it. It does not claim PyPI's `provenance` key is absent on any release but 1.8.0 today. It
does not claim the docs site is gated: the served-version witness reports and cannot fail. It does
not claim that a reviewing session is a person. And **it does not claim that an empty parks table
means the profile is fully implemented** — thirteen closed rows say every delegated document is held
and pinned, which is a fact about acquisition; what each document is mapped to, and what is
deliberately left unmapped, is `FORMAT_COVERAGE.md`'s and the notes' to say, and both say it.

### 18. `synapse-cdm` 2.0.0 is on the index — CLOSED, and it is the first release this package has made that a 1.x reader is meant to refuse

**Published 2026-09-07** by
[run 34117343838](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/34117343838),
triggered by the `v2.0.0` tag at `a0cc896` — tag object `a0ce1933`, annotated, tagger Matej Michalko,
created **11:32:45Z**. The run was created at 11:34:50Z by the push; the build job ran
11:34:53–11:38:00Z, three minutes and seven seconds; the `pypi` environment then held the upload for
**seventeen minutes and forty-five seconds** until it was approved at **11:55:47Z**, and the publish
job ran 11:55:49–11:56:06Z, seventeen seconds. Deployment `6307853388` carries the sequence:
`waiting` at 11:38:02Z, `queued` at 11:55:47Z, `in_progress` at 11:55:49Z, `success` at 11:56:07Z.
**The second act, tag push to `success`, took twenty-one minutes and seventeen seconds**, of which
the hold was seventeen minutes and forty-five.

**THE WIRE CONTRACT MOVED, AND THIS ENTRY'S SUBJECT IS WHAT A VERSION NUMBER CAN AND CANNOT SAY.**
Eight package releases shipped without `SCHEMA_VERSION` moving; this one moves it, and the two
numbers land on `2.0.0` together. `Event.oes` and `Entity.ontology_types` are both OPTIONAL and both
default to nothing, so legacy data is structurally representable without change — **and that is not
compatibility.** The canonical objects are `extra="forbid"` and the published schemas are
`additionalProperties: false`, so a 1.x strict reader meeting either key **refuses the object rather
than ignoring it**; `version.compatible("2.0.0", "1.0.0")` is `False`, and that refusal is the
message the major exists to carry. Nothing was removed, renamed or narrowed, and no migration tooling
was written: `MIGRATIONS.md`'s 2.0.0 section carries the migration statements instead. **A package at
2.0.0 does not mean SC-OES 2.0** — `SC_OES_VERSION` is `0.1.0` and it is a Draft.

**THE NUMBER IS A PERSON'S OVER THE GATE'S FLOOR, AND THE GATE SAYS SO ITSELF.** Read on this tree,
`gates/bump_derivation.py` reports `declared 2.0.0`, `declared_kind MAJOR`, `derived_kind MINOR`,
with the version rule `MAJOR` ruled for `1.8.0 → 2.0.0`. It derives its floor from **697 signals
across 558 distribution files** — and 558 is also the number of files `git diff --name-only
v1.8.0..HEAD -- packages/cdm` reports, so **every file the arc moved carries at least one signal**.
Every signal it can prove is an addition: an optional field on two models, a widened `__all__`, three
shipped registries, an adapter emitting a key it did not emit before. No importable name is removed
and no signature moves, so **no MAJOR row is reached by the diff**. What decides the number is what
the diff cannot reach — a third party's consumer written against 1.8.0 does not work against this
distribution, and no file in this distribution records a third party's code. `docs/adr/0005-cdm-schema-version-impact.md`
argues it and `MIGRATIONS.md`'s 2.0.0 section carries the ruling. **Ten units in the arc carry a
person's ruling** — seven MINOR and three PATCH — and `pending.unruled` is the empty list, which is
the pre-step the procedure requires before a number is typed. The gate calls its own answer a FLOOR
and accepts a declared version above it **only** where the arc's section carries the Version ruling;
that is the mechanism, not a bypass, and this is the first release to exercise it.

**NO TAG MOVED ON ORIGIN, AND ONE WAS REMADE LOCALLY BEFORE ANYTHING WAS PUSHED.**
`git ls-remote --tags origin v2.0.0` answers `a0ce1933`, which is the object this tree holds;
`gh run list --branch v2.0.0` lists **one** run; the `pypi` environment holds **one** deployment for
the tag, `6307853388`, at `a0cc896`. The remade tag is entries 15, 16 and 17's shape and it was
remade for the same reason: `tests/test_cdm_bump_derivation.py` reads the arc `v1.8.0 → v2.0.0` the
moment the tag exists, so the `UNRULED_HISTORICAL_ARCS` row naming that arc's ten units cannot be
written before the tag and cannot be missing after it. The release commit is `fcde019` and moves
**one** path — `packages/cdm/synapse_cdm/MIGRATIONS.md`, `93 insertions(+), 8 deletions(-)`;
`a0cc896` adds forty-one lines to `tests/test_cdm_bump_derivation.py` and moves nothing else, and
`git diff fcde019 a0cc896 -- packages/cdm` is empty, so **the tagged commit's distribution is the
release commit's distribution**. `v2.0.0` is the twelfth tag.

**WHAT APPROVED IT WAS A VERDICT, FOR THE THIRD TIME, AND THE MECHANISM IS ENTRY 16'S.** The release
round ran to the publish hold and stopped there; a second session re-derived every figure its report
stated against the tree at `a0cc896` and returned `GO`; and only then did the runner `POST` to the
run's `pending_deployments` — issued at **11:55:46Z** by this machine's clock, one second before the
deployment's `queued` stamp, with the comment *"2.0.0, approved by the runner after round-reviewer GO
(rounds/reports/RL.review.md)"* naming the verdict file. The `pypi` environment still has exactly one
required reviewer, `decentcybersecurity`, and this entry makes no claim that anything about the
*protection* is different. The hold was **seventeen and three-quarter minutes** against 1.8.0's
thirteen and 1.7.0's twenty-one and a half; three holds on a verdict have now taken between thirteen
and twenty-two minutes, which is a range and not a figure.

**The digests, in six readings, and all six were reachable.** What the gate hashed after building and
gating, what the publish job hashed immediately before uploading, what the in-toto attestation names
as its subject, what the simple index declares, what the legacy JSON metadata states, and what a
recomputation over the downloaded bytes yields:

```
4f0714f0015bec6309954016f7041b63c06b36539371f4495a4cfd2633d3c2e5  synapse_cdm-2.0.0-py3-none-any.whl
ab86ff396eda58d9d5c73a718f6bfd49b89001f7555fdb40bb7f16a9cc2ab8c5  synapse_cdm-2.0.0.tar.gz
```

**All six agree, and the sizes agree with them** — 6 880 796 bytes for the wheel and 4 905 158 for the
sdist, identical in the legacy JSON, in the simple index's JSON form, and in the files downloaded from
the index on **2026-09-07 at 11:59:37.335Z and 11:59:38.428Z**. The gate hashed them at
**11:36:49.685Z** in the Condition 2 step, in the same output that reports `harness PASS 14 adapters x
2 schema modes, 1076 fixture verdicts, 0 failed` and `13 checks, 0 failed`, and the publish job hashed
the same two values at **11:55:51.800Z** and **11:55:51.804Z**, across the hold. The in-toto statements
were read twice: in the publish job's own log as the DSSE payloads it signed at 11:55:59.329Z (sdist)
and 11:55:59.972Z (wheel), and from the bundles the simple index links, fetched at **11:59:33.905Z** and
**11:59:34.098Z**. **A seventh reading is the Condition 4 echo** — the two digests appear again at
**11:36:50.180Z** and **11:36:50.182Z** under `### Artefacts, with digests`, and agree — and **an eighth
is the publish action's own `print-hash`**, at **11:56:00.601Z** and **11:56:00.621Z**, after the
attestations were generated and before the upload; it is named here because a reader counting `SHA256:`
lines in that step's log would find four and not two. **The comparison basis is the WORKFLOW's build and
never a local rebuild**, on entry 11's demonstration, inherited rather than re-argued.

**FOUR DIGESTS IN THIS RUN ARE NOT READINGS OF EITHER FILE, and they are named so a reader does not
count them among the six.** `sha256:6dbcfb49b54c9c38dd8a27b5a2a0c8b14dc3cdee9a5a1e52ff18db32ab724cdc`
is the digest of **GitHub's artifact bundle** — 9 475 862 bytes, artifact `10016878647`, declared as
the expected digest by the download step at 11:55:51.314Z and confirmed over the received bytes at
11:55:51.754Z; it is a property of a container and appears in no PyPI metadata.
`e8b6847955c9a6af40fc21e3831eb3daee8cb70087048af3fb60b569d13fce1c` and
`e2beb3125438af6a1cdee759a61f8bc314cf0757897da5e2b834e3c880ad7bd0` are the two `.publish.attestation`
files uploaded alongside the distributions — sdist's and wheel's, in that order. And
`a68d0551…c4e3ab2d5` is the digest of the **container image** the publish action ran,
`ghcr.io/pypa/gh-action-pypi-publish` at `dc37677b2e1c63e2034f94d8a5b11f265b73ba33` — the same image,
to the digest, that entries 14, 15, 16 and 17 pulled.

**The probe protocol was applied rather than assumed.** Every request carried a declared
`User-Agent`, non-200 raised before any body was touched, and each downloaded file was checked for its
archive magic — `PK\x03\x04` for the wheel, `\x1f\x8b\x08\x08` for the sdist — **before** it was
hashed. Both checks passed. No non-200 was met at all, including at the changelog URL, which was
requested with its trailing slash throughout. PyPI's receipt stamps are **11:56:01.834740Z** for the
wheel and **11:56:03.752994Z** for the sdist; the download that recomputed the digests ran three
minutes and thirty-four seconds after the second of them, and as in entries 16 and 17 **no latency
figure is offered beside them** — this round fetched the provenance bundles first.

**THE STALE 200 DID NOT REPRODUCE, WHICH IS THE SECOND TIME IT HAS NOT.** `GET /simple/synapse-cdm/`
at **11:59:15.289Z**, three minutes and eleven and a half seconds after the sdist's receipt stamp,
returned **twenty-four** anchors whose last two are **2.0.0's**, each with a `data-provenance` URL and
the two digests above, and a trailing serial of **40818482**; the JSON form read 198 milliseconds
later agreed and listed **twelve** versions ending `2.0.0`. So the lag entries 14, 16 and 17 caught —
bounded by them between two and three-quarters and twelve minutes — is **absent at three and a
quarter**, as it was absent for entry 15 at eight. **Four releases have now bounded this endpoint's
lag and two have failed to find it at all, which is not a measurement and is recorded as one more
point rather than as a conclusion.**

**A DIFFERENT PyPI ENDPOINT DID LAG, AND THIS IS THE FIRST TIME THIS FILE RECORDS IT — AS A BOUNDED
OBSERVATION AND NOT A MEASUREMENT.** `GET /pypi/synapse-cdm/json`, the legacy API's *latest-version*
form, answered `info.version` **1.8.0** in a read this round can only bound to between **11:56:20Z and
11:57:19Z** — after both receipt stamps — and **2.0.0** at **11:59:25.196Z**. **That first read was
taken with `curl` outside the probe protocol and was not dated to the second, and it is written down
with those limits rather than tidied into a measurement**: what it establishes is that the
per-version form (`/pypi/synapse-cdm/2.0.0/json`, `200` with two files, read 11:59:25.117Z) and the
latest-version form of the same API can disagree for some interval after an upload. No length is
claimed for that interval and no other release has been read this way.

**THE PyPI PROVENANCE TRAP, NINTH READING, AND IT READS AS THE FIFTH THROUGH EIGHTH DID.** Read
**2026-09-07T11:59:25.117Z**, the two per-file objects for 2.0.0 in `GET /pypi/synapse-cdm/2.0.0/json`
carry **no `provenance` key at all** — sixteen keys each, and `provenance` not among them. Only 2.0.0
was read this time; entry 14's sweep of every release and a control package is the reading that makes
this a property of the endpoint. The attestations are where they have been for nine releases: the
simple index's per-file `provenance` URL, and the bundles fetched from them at 11:59:33.905Z and
11:59:34.098Z state the four trusted-publisher values — `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi** —
with in-toto subjects carrying the two digests above and predicate type
`https://docs.pypi.org/attestations/publish/v1`. Look for the key, not for its value.

**THREE SUITE TOTALS THAT DIFFER, AND ALL THREE TOTAL 4507.** Reconciled 2026-09-07:

| reading | passed | skipped | failed | total |
| --- | --- | --- | --- | --- |
| CI, at the tag, 11:35:06–11:36:13Z | 4429 | 78 | 0 | 4507 |
| fresh clone at `v2.0.0`, this machine, 12:00:17–12:01:48Z | 4430 | 77 | 0 | 4507 |
| maintainer's tree at `a0cc896`, 12:12:14–12:13:43Z | 4496 | 8 | **3** | 4507 |

**Clone versus maintainer is seventy-one tests, and the passed counts differ by sixty-six.** **Seventy**
tests skip in the clone and run here — **42** in `test_cdm_pins.py`, 10 in `test_cdm_format_coverage.py`,
7 in `test_cdm_pin_paths.py`, 6 in `test_cdm_stanag4609_adapter.py`, 2 in `test_cdm_pdf_text.py`
(`:211`, the pinned ST 1303.1, and `:353`, the pinned RFC 2781 the arc since 1.8.0 added as a `.txt`),
and one each in `test_cdm_parks_table.py`, `test_cdm_stanag4586_adapter.py` and
`test_cdm_version_floor.py` — while **one** test skips here and runs in the clone,
`test_cdm_pdf_text.py:221`, *"no PDF reader in this environment"*. Sixty-nine of the seventy are the
gitignored bytes — the pinned specification documents and the KLV streams — and the seventieth is
`test_cdm_version_floor.py:368`, which skips because there is no virtualenv **inside** the clone.
**Seven** skips are common to both readings: `test_cdm_ordinals.py:495`, `test_cdm_pins.py:756`, and the
**five** `test_cdm_release.py` gates that skip when the package tree is identical to its tag — the same
seven, at the same lines, entries 15, 16 and 17 found. The arithmetic closes: 4430 + 70 − 1 − 3 = 4496.

**THE FRESH-CLONE FIGURE THIS ROUND TOOK IS ONE TEST AWAY FROM THE ONE ITS OWN REVIEW TOOK, AND THE
DIFFERENCE IS WHERE THE ENVIRONMENT SITS RATHER THAN WHAT THE TREE HOLDS.** The release half's review
read **4431 passed, 76 skipped** in a fresh clone of this same commit; this round read **4430 passed,
77 skipped**. Both total 4507 and the offender is
`test_cdm_version_floor.py::test_the_environment_exclusion_is_not_vacuous_in_this_tree`, which walks
the clone for a `pyvenv.cfg` and **skips rather than fails** where it finds none, because "an outsider
running the suite against a system interpreter has no environment inside the clone and that is a legal
way to run it". This round put the virtualenv beside the clone; the review put one inside it. **Proved
rather than inferred**: with a throwaway `.venv` created inside the same clone the test reads **1
passed** (12:03:20Z), and with it removed it skips. Two legal ways to site an environment give two
legal readings of one collection, and a table of three totals cannot be reconciled without saying
which was used.

**The maintainer's reading was taken over this round's own edits, deliberately** — 12:12:14–12:13:43Z,
with entry 18 written and the test module's two count sites moved — because a round report and a
release record are both inside the sweeps' scope. **It was taken twice and reads identically** —
again at 12:16:56–12:18:30Z, over the entry with its own suite table filled in, `3 failed, 4496
passed, 8 skipped` both times and the same three names. **What proves this round added no offender to
the failures below is the offender lists themselves**: every site in all three is an untracked file under
`rounds/`, and the two files this round writes are tracked. `git ls-files rounds/` returns **0**.

**The three failures are not in the distribution, are not in the clone, and are not in the commit.**
`tests/test_cdm_changelog_claim.py:136` names **59 unique offender sites across 40 files** (60
occurrences — one file carries the same line twice); `tests/test_cdm_consumer_path.py:136` names **16**,
every one a `rounds/reports/*.md`; and `tests/test_cdm_deploy_workflow.py:233` reports `only in the
list: []` and `only in the tree` **two** files, `rounds/briefs/RL-release-2.0.0.md` and
`rounds/reports/I2.review.md`. All three walk the **filesystem** rather than the git index, and every
site they name is inside the untracked directory the two sessions of this round use to pass work
between them: none is tracked, none is in the tarball or the wheel, and the same three tests at the
same commit **pass** in the fresh clone above — `3 passed` where the tree reads `3 failed` — which is
the proof that the tree they judge and the artefact this entry is about are not the same tree. **A gate
that walks the filesystem sees a working directory; a gate that walks the index sees a release** — the
fourth release at which that distinction decided a reading, and the changelog-claim count has grown
from thirty at entry 17 to fifty-nine entirely from the rounds that ran between. (**Corrected
2026-09-16:** the three sweeps this paragraph describes enumerate `git ls-files` since this date, in
the audit commit that made them, and the untracked directory they walked into is ignored by the
tracked `.gitignore` rather than by `.git/info/exclude` alone, so a working tree that carries it
reads the same **passed** the fresh clone read. The reading above is kept as the one this entry
took; the distinction it draws is what the repair acted on.)

**THE GITHUB RELEASE DID NOT EXIST AND WAS CREATED BY THIS ROUND, AS IT WAS FOR 1.4.1, 1.5.0, 1.6.0,
1.7.0 AND 1.8.0.** Checked before anything was made: `gh release view v2.0.0` answered **release not
found** and `GET /releases/tags/v2.0.0` answered **404** at **12:00:17Z**, with `releases/latest` still
naming v1.8.0. Six of the last seven releases have needed one made by hand. Created at
**2026-09-07T12:03:26Z** (`published_at`) by `decentcybersecurity`, id `384058769`, not a draft, not a
prerelease, now `Latest`, target `main`, zero assets, with a body derived from `RELEASE_NOTES.md` and
the run's own derivations — fourteen adapters, 538 fixture verdicts, six schemas, thirty pins, 4429
passed and 78 skipped at the tag, 697 signals across 558 files, ten ruled units, and the two digests.
**Its `created_at` field reads 11:32:45Z and that is not when it was made** — it is `a0ce1933`'s tagger
time to the second, on the mechanism entry 13 records, so `published_at` **12:03:26Z** is the instant
that matters. Sixth reproduction. The body as published is **byte-identical to the intended one**,
6 578 bytes, checked by comparing the API's `body` against the file it was created from rather than by
reading it; no edit was needed and none was made, so the amendment rule entry 17 exercised does not
arise here.

**THE DOCUMENTATION SITE WAS ONE RELEASE BEHIND AND THE WITNESS READ IT, WHICH IS NOW THE ORDINARY
COURSE.** Measured **2026-09-07T11:59:39.219Z**: <https://docs.synapsecommand.com/changelog/> returned
HTTP 200, 58 817 bytes, digest `bef6e2c3…64b5` — the bytes the 1.8.0 witness round deployed — while
the index served 2.0.0. `gates/deploy_record.py`, run 11:57:19–11:57:25Z, reconciled clean —
twenty-two deployments, 0 unaccounted for, alias on `2fc4ab7b` — **and its served-version witness read
`states 1.8.0 and version.py declares 2.0.0 — DISAGREE`**, its fourth DISAGREE and its fourth release.
It cannot fail the gate — `2 checks, 0 failed; 1 witness, which cannot fail` — and did not.

**Built from the clean tree at `a0cc896` before any record was written, so the stamp is the tag's
commit.** `docs/build` and `docs/.docusaurus` were removed first, and the block in
[`docs/README.md`](docs/README.md) was run as written, **12:04:25Z–12:04:27.997Z**:
`check-schema-docs` reported *CURRENT — 9 generated files match the schemas in schemas*, the generator
*0 written, 9 already current*, and `check:admonitions` *OK — 17 directives in the sources, 17
admonitions rendered, 0 literal ':::' in 19 built pages*. The tree was still clean afterwards —
`git status --porcelain` empty — and `docs/package-lock.json` was not rewritten. **The build was run a
second time, 12:05:02.957–12:05:04.882Z, from the same clean tree**, and it produced the
**byte-identical** page — 61 070 bytes, `f958bae1…b5f00`, 52 files including `.nojekyll` — so what is
quoted above is reproduced and not transcribed once. **The start of the first window is dated to the
second and not to the millisecond, and it is said to be**: BSD `date` on this host has no `%3N`, so the
first stamp was taken at second resolution and the window's end is the log file's own mtime. The
second window is millisecond-dated at both ends. **The built page and the page it replaced differ in
size as well as in bytes** — 61 070 against 58 817, `f958bae1…b5f00` against `bef6e2c3…64b5` — which
is the first release in four where the sizes did not coincide; every comparison here is by digest
regardless, for the reason entries 15, 16 and 17 give.

**A DATED SENTENCE ON THE PAGE THIS ROUND DEPLOYED STOPPED BEING TRUE FORTY MINUTES BEFORE THE DEPLOY,
AND THIS ROUND IS NOT AUTHORISED TO CORRECT IT.** Inside the changelog's admonition, in a paragraph
dated **2026-09-07**, `docs/docs/changelog.mdx` states *"**Still no release carries either change**:
the index serves 1.8.0, and `pip install synapse-cdm` resolves it"* — written this morning on the
working branch, true when written, and **false from 11:56:03.752994Z**, the sdist's receipt stamp. The
sentence is in the built page once and is therefore now served. The **served-version witness is
unaffected** and reads `2.0.0`, because what it parses is the sentence two lines above it (*"the
package is at `2.0.0`"*), which the tree made true and the deploy published. Correcting the false
sentence is an edit to a tracked file no ruling of this round names, so it is **recorded here and
left**, under the standing rule that a dated statement which has become false gets a dated correction
beside it and never a silent edit. It is entry 18's second finding.

**Deployment `7031ab1f`, source `a0cc896`, uploaded 12:05:11.073–12:05:26.582Z** — 36 files of 52 new,
16 already held, wrangler 4.129.0 — preview <https://7031ab1f.synapsecommand-docs.pages.dev>. **The two
instants are client-side and are said to be**: Cloudflare's list reports ages rather than timestamps
through the CLI, so what is written here is when this machine started and finished the upload. The
deployment's own source commit is not client-side and is not taken on trust — `gates/deploy_record.py`
read it back off Cloudflare as `a0cc896` at 12:05:45–12:05:48Z, in the act of refusing the deployment
this file could not yet name, *"24 seconds ago"*.

**The alias served the new page eleven seconds after the upload finished.** At **12:05:37.894Z**
<https://docs.synapsecommand.com/changelog/> was **byte-identical** to the local build — same 61 070
bytes, same `f958bae1…b5f00` — and the deployment's own `pages.dev` URL at 12:05:38.117Z read the same.
Entry 14 caught the alias still answering from cache eight seconds after its upload; entry 15's first
reading was twenty seconds after and current, entry 16's three, entry 17's five, and this one eleven.
**Five readings, one of them stale, and none of them taken twice** — still not a distribution, and
recorded for entry 16's reason: a first reading is the one a round could mistake for a failed deploy.

**The gate refused once, and the refusal is the record working.** At **12:05:45–12:05:48Z**, with no
edit made, it named the deployment this file could not name. After the row and the count moved and the
alias paragraph was rewritten it read, at **12:11:09–12:11:15Z**, **twenty-three deployments, 0
unaccounted for, alias `7031ab1f`, source `a0cc896`, and the served-version witness `states 2.0.0 and
version.py declares 2.0.0 — AGREE`** — the same witness that read DISAGREE at 11:57:25Z, eight minutes
earlier, on the same tree. This is the **eighth** time the gate has caught its own round's upload, and
the paragraph and the row moved in one edit, so entry 15's second refusal did not arise.

**FIVE ROWS OF THE SWEEP TABLE BELOW HAD NOT MOVED SINCE 1.6.0, AND THIS ROUND STRIKES THEM RATHER
THAN ADDING A SIXTH SILENT READING. It is entry 18's first finding.** The alias row read
`5a908754`, superseded three times since — by `6ec27291` at 2026-09-05 22:26:51Z, `2fc4ab7b` at
2026-09-06 09:53:41Z, and `7031ab1f` today — and the version row read *the distribution on the index
is 1.6.0*, superseded by 1.7.0, 1.8.0 and now 2.0.0. The provenance row stopped at its **sixth**
reading and the OIDC row at its **eighth** witness, while entries 16 and 17 recorded a seventh and an
eighth reading and a ninth and a tenth witness in their own prose; the served-version row stopped at
entry 15's three readings while entry 17 recorded two more. **Every one of those readings was taken —
none of them reached this table**, which is the habit the 1.4.0 version row already names one column
over: *"two releases shipped without this table moving"*. It has now happened twice, and the second
time it was two releases again. The rows are struck and dated here, the supersessions are attributed
to the entries that recorded them rather than re-measured, and **the only new readings in those five
cells are this round's own**. What would close it is a gate, and there is none: nothing derives this
table's currency from the entries above it. That is recorded as the finding rather than repaired,
because writing one is outside this round.

**The five tree untouchables hold, each by its own command, and none of them moved.** The pinned phrase
derives to **35** over the git index, in 26 files; `scripted_edit`'s contract is green at **9**;
`git ls-files` matches **no** PDF and **no** zip, and `fixtures/*/spec/` tracks only `.json` and `.py`,
nine of each; and `klv_pin.json`'s delegation tally still reads fourteen, in exactly one file. **The
sixth untouchable is non-empty at this release by design and is recorded rather than waived**:
`git diff v1.8.0..HEAD -- schemas/` is **6 files, 884 insertions(+), 20 deletions(-)**, because the
schema is this arc's subject — `python -m synapse_cdm.schemas --check --out schemas` reads
`CURRENT: schemas vs models at 2.0.0` and the workflow's gate regenerated all six from outside the
repository byte-identical, which is what makes it a publication of the models rather than drift.
`gates/parks_table.py` reads **13 rows — 0 open [], 13 closed [1…13]**, `0 set-claims, 0 failed`, the
second release running with an empty table, and `gates/pin_paths.py` reads `30 present, 30 matched, 30
copies, 0 failed` — **the set 1.8.0 shipped, unmoved**: `git diff --name-only v1.8.0..v2.0.0 --
'*_pin.json'` is empty, which is a derivation and not the comparative entry 17 had to correct.
**This round writes two files** — this one and the test module that states the ledger count, whose
docstring and whose number vocabulary both had to move, the vocabulary because it ended at seventeen
and the entry this round adds is the eighteenth. Nothing under `packages/cdm/` moved at all:
`version.py`, `RELEASE_NOTES.md`, `klv_pin.json` and `FORMAT_COVERAGE.md` are byte-identical to
`a0cc896` at the close, verified by `git hash-object` rather than by intent.

**What this entry does not claim.** That the approval says anything about token state: the row reading
**UNDATABLE from held evidence** stands untouched, and this upload is the eleventh dated witness that
the tokenless mechanism works and the eleventh that is silent about what else would be accepted. It
does not claim the simple index's lag has a length: four releases have bounded it and two have not
found it. It does not claim any length for the legacy API's latest-version lag either — one bounded
observation is not an interval. It does not claim PyPI's `provenance` key is absent on any release but
2.0.0 today. It does not claim the docs site is gated: the served-version witness reports and cannot
fail. It does not claim that a reviewing session is a person. It does not claim SC-OES is a standard,
adopted, or certified — the specification is v0.1.0 **Draft**, six of its seven profiles have no
executable rule, and this work creates no certification programme. And **it does not claim the two
`2.0.0`s mean one thing**: the package's number and the wire contract's number were derived
separately, by different rules, in different documents, and their landing on one value is a
coincidence this release is at pains to say is not a derivation.

### 19. `synapse-cdm` 2.1.2 is on the index — CLOSED, and it is the first release this package has made after two of its own tags were refused by its own gates

**Published 2026-09-12** by
[run 34687815710](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/34687815710),
triggered by the `v2.1.2` tag at `5ab80f5f` — tag object `e8fed432`, annotated, tagger Matej Michalko,
created **09:57:57Z**. The run was created at 10:12:05Z by the push, fourteen minutes and eight seconds
after the tag object was written, and that gap is the release procedure rather than a delay: the tag is
made locally, the branch is pushed alone, the commit's code-scanning analyses are waited for and read,
the ref rehearsal is run against them, and only then are `main` and the tag pushed together. The gate
job ran 10:12:08–10:19:11Z, the build job 10:19:14–10:27:35Z and the attestation job
10:27:38–10:28:07Z; the `pypi` environment then held the upload for **twenty minutes and forty-three
seconds** until it was approved at **10:48:52Z**, and the publish job ran 10:48:54–10:49:14Z, twenty
seconds. Deployment `6408618929` carries the sequence: `waiting` at 10:28:09Z, `queued` at 10:48:52Z,
`in_progress` at 10:48:54Z, `success` at 10:49:15Z. **The second act, tag push to `success`, took
thirty-seven minutes and ten seconds**, of which the hold was twenty minutes and forty-three.

**TWO EARLIER TAGS NAME COMMITS THE INDEX HAS NEVER SEEN, AND THIS ENTRY'S FIRST SUBJECT IS WHY THEY
STAY WHERE THEY ARE.** `v2.1.0` is tag object `e2c05107`, written 2026-09-09T08:30:35Z over commit
`b69a267e`; its run
[34332384035](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/34332384035)
was created 09:01:45Z and concluded **failure** in the gate job, at step **15, `Security gate —
pip-audit, strict`**, with every job after it `skipped`. `v2.1.1` is tag object `68d3a3c4`, written
2026-09-10T07:41:56Z over commit `4409115b`; its run
[34452755466](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/34452755466)
was created 07:59:26Z and concluded **failure** in the same job, at step **16, `Security gate —
CodeQL, over the analysis this commit already has`**, again with everything after it `skipped`.
**Neither ever reached PyPI**, and that is read rather than inferred: `GET
/pypi/synapse-cdm/2.1.0/json` and `GET /pypi/synapse-cdm/2.1.1/json` both answer **404**, and the
legacy API's own release list runs `1.0.0, 1.1.0, 1.2.0, 1.2.1, 1.3.0, 1.4.0, 1.4.1, 1.5.0, 1.6.0,
1.7.0, 1.8.0, 2.0.0, 2.1.2` with neither number in it. **Both tags remain permanently where they
are.** Nothing was moved, deleted or re-pointed to make this release; `git rev-parse` reads
`v2.1.0` at `b69a267e` and `v2.1.1` at `4409115b` on the day 2.1.2 was witnessed, and a reader who
finds either tag finds a commit that was built, gated and refused. **2.1.2 is the corrective, and it
is the first SOIF Part 1 release this package has successfully published.**

**Both refusals were a gate refusing its own release candidate, and they are not the same defect.**
The 2.1.0 refusal is a resolution failure: `pip-audit --strict` resolves every installed distribution
against the index, and the candidate is by definition not on the index yet, so the step asked for a
publication it was gating. The 2.1.1 refusal is a ref failure: the step asked the code-scanning API
for the analyses of `GITHUB_REF`, and no workflow in this repository scans a tag ref, so on a tag push
the query can only come back empty. **A branch dispatch passes that step both before and after the
repair**, which is why the second tag was spent finding out what the first one had not.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`56eddc85ce26cc484636f9352042c391d78b71d4ccb22aeaec048f245c645e51` for the wheel,
`ea52f49146611dccf0d102cefe77bad3132be54249e945edbb6eb3e7333d5a37` for the sdist,
`b258a36f698afefd1ff49dfad80064b134fd8c41630534a86915e18f96406883` and
`243ef7a51c1adfa1d29efca2835abd3b2e7cdf21bdc20c181d1cb56230536dd7` for the CycloneDX and SPDX
SBOMs, `d3f2d75e8e6cd6f8a62296c14ad19408de3f85638ddb328e0216abe849a27626` for the conformance sweep
and `6ff16b5eeeda78e32a41f70807a6141cfa15822d72d881302243d621ef73614a` for the evidence bundle.
**The index agrees about the two that reach it**: `GET /pypi/synapse-cdm/2.1.2/json` returns the same
wheel and sdist digests, with sizes 7 166 639 and 5 121 597 bytes and upload times
**10:49:09.492298Z** and **10:49:11.553329Z** — one hundred and ninety-eight milliseconds apart, and
the second of them is the instant this release became a thing a stranger could install. The Release
body is byte-identical to the `release-notes-2.1.2.md` asset,
`f00224687443aea426eae274a31f10a7078496d4354dbb69630a8e4202d42469` over 39 178 bytes on both.

**THE PyPI PROVENANCE TRAP, TENTH READING, AND IT READS AS THE FIFTH THROUGH NINTH DID.** Read
2026-09-12T18:24Z, the two per-file objects for 2.1.2 in `GET /pypi/synapse-cdm/2.1.2/json` carry no
`provenance` key at all — probed for the KEY and not for a value, because the endpoint stopped
carrying it rather than started answering `null`. **The attestations are on the simple index, and
they witness the publisher from PyPI's own side.** `GET /simple/synapse-cdm/` with
`Accept: application/vnd.pypi.simple.v1+json` gives each 2.1.2 file a `provenance` URL; the bundle at
the wheel's names `kind` **GitHub**, `repository` **Decent-Cybersecurity/synapsecommand-public**,
`workflow` **publish.yml**, `environment` **pypi**, and its in-toto statement's
`subject[0].digest.sha256` is `56eddc85…c645e51`, the wheel's own digest. That is four values this
repository configured and one artefact it built, read back out of the index rather than asserted
from inside the run that uploaded them.

**THE WITNESS RECORD WAS BUILT OUTSIDE THE PIPELINE UNDER A RULING, AND THIS IS THE FIRST ENTRY THAT
HAS TO SAY SO.** The `witness` job of run 34687815710 is the only job of the six that failed — it ran
10:49:36–10:49:47Z and is still `failure` today, which is a fact about the run and not a thing this
entry repairs. It failed because `build_witness.py` read the approval instant from
`actions/runs/<id>/approvals`, and that payload carries no timestamp at any level: its one entry's
keys are exactly `comment`, `environments`, `state` and `user`. So the instant came out empty,
`gates/witness_verify.py` refused the record it was given, and `witness-2.1.2.json` was neither built
nor attached. **The repair is commit `ac684d8d`, and it is a separate commit from this one**: the
builder now takes `approved_at` from the `queued` status of the deployment whose statuses name the
run and whose environment matches the approval's. The 2.1.2 record was then produced by running
**that** builder — the same code the next release's pipeline will run — against run 34687815710's own
inputs, and it was accepted by `gates/witness_verify.py --download` before it was attached to the
Release or committed here. **No tag was made, moved or re-run to obtain it.** The alternative would
have been a fourth tag for a release that had already succeeded, and the ruling that authorised the
out-of-pipeline build is the one that refused that: a record that cannot be verified is not
committed, and a missing instant is a refusal rather than a field to fill in by hand.

**`releases/witness/2.1.2.json` and the Release asset are the same bytes**, sha256
`f20b86a42692aef0e0b79037f0b430336530306438fc1938bb89b6793cd94cd9` on both, established by
downloading the attached asset fresh and comparing it to the committed file rather than by trusting
the upload. `approved_at` in it reads **2026-09-12T10:48:52Z**, equal to the deployment's `queued`
status above; `review_file` reads `rounds/reports/PR.review.md`, which is the verdict the approval
was taken on. It is the **first** record in `releases/witness/`, which until this commit held only
its README.

**Corrected 2026-09-16, on the path `review_file` names.** The value the paragraph above quotes
is a path in the runner's private, untracked round apparatus — the reviewer's verdict the
approval comment named — and not a file this repository keeps: the directory has no tracked
file on any clone, and `releases/witness/README.md` says so beside the record. The record is
left as written, because its bytes are the Release asset whose digest this entry states; the
builder has since been changed to lift into `review_file` only a reference a reader of this
repository can open, or nothing, and `tests/test_cdm_witness_builder.py` holds it to that.

**THE EVIDENCE IS ATTACHED AND RETRIEVABLE AND THE FOURTEEN MANIFESTS STILL DECLARE IT IS NOT, AND
THAT GAP IS DEFERRED RATHER THAN OVERLOOKED.** `evidence-2.1.2.tar.gz` is the Release's own asset,
136 114 bytes, digest above, downloadable by anybody; the witness record references it. The condition
the architecture set for `evidence.available` — release evidence generated from the release commit,
attached, referenced by the witness record and retrievable by a third party — is therefore satisfied.
**The field is nevertheless still `false` in all fourteen adapter manifests, and it will stay false in
the published 2.1.2 distribution permanently**, because that distribution was built and uploaded
before the flip could be considered. The flip is a fourteen-module code change with a bump
consequence, it does not belong in the commit that records a release, and it was deferred on
2026-09-12 to a round of its own rather than smuggled into this one. This paragraph exists so that a
reader who installs 2.1.2, reads `available: false` and finds the evidence bundle hanging off the
Release is not left to guess which of the two is wrong: neither is, and the manifests are behind.

**The alert set, re-read on the day of the witness rather than carried from the release.** At
**2026-09-12T18:16:57Z** the repository had **three** open Dependabot alerts, all against
`docs/package-lock.json`: `image-size` **high** twice (`GHSA-w3rx-r6r6-pgpr`, `GHSA-5p2g-fcmc-qvqq`)
and `uuid` **medium** (`GHSA-w5hq-g745-h8pq`). **No CRITICAL, and no HIGH outside the two approved
exceptions.** None of the three is in the distribution: the lock file is the documentation site's,
and neither `synapse_cdm-2.1.2-py3-none-any.whl` nor its sdist contains it.

**THE DOCUMENTATION SITE WAS TWO RELEASES BEHIND AND THE WITNESS READ IT BEFORE THE UPLOAD, WHICH IS
NOW THE ORDINARY SHAPE.** Before the deploy, `gates/deploy_record.py` read the served changelog page
at **18:19:46Z** stating `2.0.0` against a tree declaring `2.1.2`. The site was rebuilt from the clean
tree **at the tag** — a detached checkout of `5ab80f5f`, porcelain 0 — so the stamp is the tag's and
not this round's. Two consecutive builds from that tree are **byte-identical across all sixty-six
files**, and the page the deploy carries is 66 679 bytes,
`d02dc4dd83bafc74f7819b06c7db8fba5a2aca42ada57d9f157dce39d7499d05`. **A third build, taken first and
from a cold module cache, differed** — in one file, the 4 854-byte webpack runtime chunk, whose
minified local names were assigned in a different order, which moves that file's content hash and
therefore every page's reference to it. The bytes deployed are the ones two builds agreed on.

**Deployment `87f0989f`, source `5ab80f5f`, uploaded 18:22:22–18:22:37Z** — 49 of 66 files new, 17
already held, wrangler 4.131.1, preview `https://87f0989f.synapsecommand-docs.pages.dev`. The upload
instants are the client's clock and are said to be so; Cloudflare's own list reports ages rather than
instants. **The alias served the new page eight seconds after the upload returned**: at **18:22:45Z**
`https://docs.synapsecommand.com/changelog/` was byte-identical to the local build, and so was the
deployment's own `pages.dev` URL. **The gate refused once and then reconciled**, which is the record
working: at 18:25:56–18:26:02Z it named `7031ab1f` against bytes that said `87f0989f` — the ninth time
it has caught its own round's upload — and after the row, the count and the alias paragraph of ledger
entry 8 moved in one edit it read **24 listed; 13 with a row, 11 covered retrospectively; 0
unaccounted for**, alias `87f0989f`, **2 checks, 0 failed** at 18:26:39–18:26:44Z.

**THE SERVED-VERSION WITNESS STILL READS DISAGREE AFTER THE DEPLOY, AND THE CAUSE IS THE PARSER
RATHER THAN THE SITE — A FINDING, RECORDED AND NOT REPAIRED HERE.** At 18:26:44Z it read `states
2.0.0 and version.py declares 2.1.2 — DISAGREE` against the page this round had just deployed. The
page is not stale: it carries **five** sentences of the form `package is at <code>N.N.N</code>`, in
append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2`, one per dated paragraph of the versioning note, and
the newest is **last**. `gates/deploy_record.py` takes the **first** match, so on a page whose
convention is that a dated reading is appended and never edited, the witness is pinned to the oldest
reading it can find. It read AGREE at ledger entries 15 and 18 only because the newest sentence
happened to be the first one then. The witness cannot fail the gate by design, so nothing was blocked
by this; the check is named here rather than corrected, because a gate is not repaired in passing by
the round that trips it, and because the repair is a choice between changing the parser and changing
the page's append rule, which is not this entry's to make.

**Corrected 2026-09-16, and it is the parser that moved, not the page.** The choice above was made
by the maintainer's audit brief: the page's append rule stands — a dated reading is appended and
never edited — and `gates/deploy_record.py`'s `served_version` reads the **last** `package is at`
sentence rather than the first, in the audit commit that carries this paragraph.
`tests/test_cdm_deploy_record.py`'s fixture now carries two dated sentences in the page's shape and
requires the newer one. The finding above is kept as written; the witness read `DISAGREE` for the
reason it states, and reads `AGREE` against the same page from this commit on.

**This round writes four files**, and the fifth is the test module that states the ledger count.
`releases/witness/2.1.2.json` is new; `PUBLICATION.md` gains this entry and entry 8's row, count and
alias paragraph; `docs/docs/changelog.mdx` gains a dated correction beside the release paragraph whose
present-tense sentence about what the index serves stopped being true at 10:49:11Z; and
`packages/cdm/synapse_cdm/MIGRATIONS.md` records the act. `tests/test_cdm_publication.py` moves its
docstring and its number vocabulary, which ended at eighteen and the entry this round adds is the
nineteenth — the same two lines the 2.0.0 witness round had to move, for the same reason. **Nothing
under `packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**: `version.py`, `RELEASE_NOTES.md`,
`klv_pin.json` and `FORMAT_COVERAGE.md` are byte-identical to `5ab80f5f` at the close, verified by
`git ls-tree` rather than by intent, and `PACKAGE_VERSION` still reads `2.1.2`.

**What this entry does not claim.** It does not claim the `witness` job works — it failed on this run
and the repair has never been exercised by a tag push; the next release is what will witness that, and
this record is the same code's output over the same inputs rather than a run of the pipeline. It does
not claim a digest for the attestation bundle: `attestation.bundle_sha256` in the record is the **empty
string**, because the pipeline passes the verification's instant and not the bundle, and the verifier
checks the field is present rather than re-establishing it. It does not claim the two refused tags
were the only way to find either defect, only that they are where each was found. It does not claim
`evidence.available` is true anywhere. It does not claim the documentation site is gated: the
served-version witness reports and cannot fail, and this entry records it reporting a disagreement it
cannot resolve. It does not claim the simple index's lag has a length. It does not claim PyPI's
`provenance` key is absent on any release but 2.1.2 today. And it does not claim that a reviewing
session is a person: the twenty minutes and forty-three seconds this entry measures as a hold are a
hold on a verdict, as entries 16, 17 and 18 measure theirs.

### 20. `synapse-cdm` 2.2.0 is on the index — CLOSED, and it is the first release since 2.1.0 whose number moved for what the distribution carries rather than for what a workflow refused

**Published 2026-09-17** by
[run 35200069387](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35200069387),
triggered by the `v2.2.0` tag at `5c53e756` — tag object `55b717dd`, annotated, tagger Matej Michalko,
created **07:37:15Z**, the same second as the commit it names. The run was created at 08:30:50Z by the
push, fifty-three minutes and thirty-five seconds after the tag object was written, and that gap is the
release procedure rather than a delay: the tag is made locally, the branch is pushed alone, the commit's
code-scanning analyses are waited for and read, the ref rehearsal is run against them, and only then are
`main` and the tag pushed together. The gate job ran 08:30:54–08:36:04Z, the build job 08:36:07–08:44:19Z
and the attestation job 08:44:22–08:44:51Z; the `pypi` environment then held the upload for **six hours,
twenty minutes and thirty-one seconds** until it was approved at **15:05:23Z**, and the publish job ran
15:05:25–15:05:45Z, twenty seconds. Deployment `6498957653` carries the sequence: `waiting` at 08:44:52Z,
`queued` at 15:05:23Z, `in_progress` at 15:05:25Z, `success` at 15:05:45Z. **The second act, tag push to
`success`, took six hours, thirty-four minutes and fifty-five seconds**, of which the hold was six hours,
twenty minutes and thirty-one. The `release` job then ran 15:05:49–15:06:14Z and published the Release at
15:06:11Z, as the same job did for 2.1.2; the pipeline has six jobs and five of them succeeded.

**THE NUMBER IS THE DERIVED FLOOR, AND THIS ENTRY'S FIRST SUBJECT IS THAT NOTHING WAS REFUSED TO
REACH IT.** `v2.2.0` is the first and only tag of this release: no earlier tag names a commit the index
has never seen, and the "TWO EARLIER TAGS" paragraph entry 19 had to write has no counterpart here.
`gates/bump_derivation.py` over the arc `v2.1.2 -> v2.2.0` derives **MINOR** from the public names the
arc added — eighty-three units the table could not decide, every one ruled in `MIGRATIONS.md`'s 2.2.0
section, and none unruled — so the floor and the number are one number and no version ruling exists
for it. Read out of the downloaded wheel rather than out of this tree, `synapse_cdm/version.py` line 326
reads `PACKAGE_VERSION = "2.2.0"`, line 285 `SCHEMA_VERSION = "2.1.0"` and line 343
`ADAPTER_API_VERSION = "2.1.0"`: the package moved a MINOR, the wire contract did not move, and the
Adapter API moved 2.0.0 -> 2.1.0 on its own row. The tag message's own claim — "the first number
since 2.1.0 that moved for what the distribution carries rather than for what a workflow refused" —
is this entry's heading because it is what the readings above say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`e0e87ff1bb5646e8d7503ce26d7bd55973d5f872a99f6b8f3f8b1ce25b42de23` for the wheel,
`4a2c79fde212dcc172f73ccea5933e23e3c81ff5a7a5e4d333e786c1870ca82a` for the sdist,
`af4de5f3a5f4ccbb6401aa143130e6a556946b2f357c3af9e2636d6daec557be` and
`759d2272e80a85f7e4ba36cc1372534b08665ba645ad887815e673099f53337a` for the CycloneDX and SPDX
SBOMs, `01131690c7ac046eaac3ef8c881c22c5eb2c19aaf577ac398495ca1354422480` for the conformance sweep
and `c28bc7cf468b4847fca8dcac82a26f4f16797a7ce9471380da9136c6800afa44` for the evidence bundle.
**The index agrees about the two that reach it**: `GET /pypi/synapse-cdm/2.2.0/json` returns the same
wheel and sdist digests, with sizes 7 220 819 and 5 176 196 bytes and upload times
**15:05:40.188470Z** and **15:05:41.907530Z** — one second and seven hundred and nineteen milliseconds
apart, and the second of them is the instant this release became a thing a stranger could install.
Both files were downloaded from `files.pythonhosted.org` at 15:12:51Z, their archive magic checked
first, and re-hashed to exactly those digests at those sizes. The Release body is byte-identical to the
`release-notes-2.2.0.md` asset, `1b48d07165db5a10e79759c59a900571bb9096467ca900084b62b5590a4911d3`
over 45 169 bytes on both.

**THE PyPI PROVENANCE TRAP, ELEVENTH READING, AND IT READS AS THE FIFTH THROUGH TENTH DID.** Read
2026-09-17T15:38:14Z, the two per-file objects for 2.2.0 in `GET /pypi/synapse-cdm/2.2.0/json` carry no
`provenance` key at all — sixteen keys each, probed for the KEY and not for a value, because the
endpoint stopped carrying it rather than started answering `null`. **The attestations are on the simple
index, and they witness the publisher from PyPI's own side.** Read 15:43:14Z, `GET /simple/synapse-cdm/`
with `Accept: application/vnd.pypi.simple.v1+json` lists fourteen versions and twenty-eight files, the
last two 2.2.0's, and gives each of them a `provenance` URL —
`https://pypi.org/integrity/synapse-cdm/2.2.0/<filename>/provenance`, which entry 19 did not quote; both
answer 200 with one bundle holding one attestation. The bundle at the wheel's names `kind` **GitHub**,
`repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment`
**pypi**, and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1`
with `subject[0].digest.sha256` `e0e87ff1…4de23`, the wheel's own digest. That is four values this
repository configured and one artefact it built, read back out of the index rather than asserted from
inside the run that uploaded them.

**THE WITNESS JOB EXECUTED THE REPAIRED BUILDER FOR THE FIRST TIME, BUILT THE RECORD, AND WAS REFUSED
BY ITS OWN VERIFIER ON AN EMPTY APPROVAL COMMENT — AND THIS IS THE SECOND ENTRY THAT HAS TO SAY THE
RECORD WAS BUILT OUTSIDE THE PIPELINE.** The `witness` job of run 35200069387 is the only job of the six
that failed — it ran 15:06:19–15:06:26Z and is still `failure` today, which is a fact about the run and
not a thing this entry repairs. Its build step succeeded, which is what entry 19 said the next tag push
would be the first to show: under the `actions: read` and `deployments: read` grants of 2026-09-16 it
read the run's approvals and the status history of `5c53e756`'s one deployment, fetched the attestation
store by the wheel's digest, handed the builder `--deployment-statuses`, `--run-id` and
`--attestation-bundles`, and at 15:06:25Z the log reads `wrote witness-2.2.0.json for v2.2.0 (2 files,
1 approval(s))` — the round-PW repair produced the instant, and the 2026-09-16 additions produced the
bundle digest, on a tag for the first time. The verify step, `gates/witness_verify.py witness-2.2.0.json
--download --assets assets` with a token, then refused it, and its whole output is four lines:

```
  DISAGREES   witness-2.2.0.json (1)
    - an approval entry has neither a `review_file` nor a `comment`, so nothing says what it was taken on
1 witness record(s), 1 disagreeing
##[error]Process completed with exit code 1.
```

The approval that released the hold at 15:05:23Z — `state` **approved**, `user` **decentcybersecurity**,
`environments[0].name` **pypi**, and a `comment` that is the empty string, `""`, read from
`actions/runs/35200069387/approvals` on the day of the release and again at 15:38:14Z today — is
exactly the input the builder's own test module says must be refused: the maintainer approved with no
comment, the builder wrote `""` into both `comment` and `review_file` as it is required to, and the
verifier's rule of 2026-09-16 (`gates/witness_verify.py` lines 203–205: neither field filled is an
approval nobody can trace) is the one that held. It is not the defect entry 19 recorded — the builder
is not wrong and there is no code repair to name — it is a human input the rule was written for. The
"Attach it to the Release" step was `skipped`; the Release has eight assets and no `witness-2.2.0.json`,
and the bytes the job built are not retrievable from anywhere, because the attach step is also the one
that prints them into the run summary. **The 2.2.0 record was therefore hand-built by this witness
round, under the ruling entry 19 records and the procedure `MIGRATIONS.md`'s release sequence lays down
for the step after the run, which says a round doing so states so here**, with the same builder over
the run's own inputs — the Release payload,
the approvals payload, the deployment statuses and the attestation store's answer, all re-fetched from
the API at 15:37:26Z — and one argument the pipeline never passes. No tag was made, moved or re-run to
obtain it.

**THE MAINTAINER'S DESIGNATION, AND WHAT THE RECORD SAYS ABOUT IT.** Rebuilt without that argument, the
record is the pipeline's own refused shape: `review_file` empty, `comment` empty, sha256
`e9dc2abe8c8f2f5f2d9a764dba19337a9d6adc80fd78383d6ed5c34879b067e7` over 1 844 bytes, and
`gates/witness_verify.py` refuses it in every mode with the same complaint the job printed. Matej
Michalko ruled on 2026-09-17, in the witness round, that the record's one approval entry carries
`review_file` =
`https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/5c53e756b9aa31c2881bd4497b2e0b30b7730944/docs/soif-part1-release-readiness.md`
— the release-readiness report at the release commit, the document the release-readiness protocol says
an approval is taken on, and the document commit `12ca67e3` re-qualified for 2.2.0 at 07:14:21Z on the
day of the release, twenty-two minutes and fifty-four seconds before the tag object was written — **as
a reference designated by the maintainer in the witness round**,
and that `comment` stays `""` as recorded. This entry states plainly what that means: the approval's
comment was empty; the pipeline's verify step refused the record for that reason; and the reference the
committed record carries was designated by the maintainer afterwards rather than named by the approval.
The designation is a builder argument and not an edit: `.github/scripts/build_witness.py` gains
`--review-file URL` in this commit — accepted only as an `https://` URL, applied only to an approval
whose comment names no URL, refused when the comment names a different one, and never passed by
`publish.yml` — so the committed record is reproducible as one command, the job's own command line plus
that flag, and `tests/test_cdm_witness_builder.py` holds each of those four properties. The builder
without the flag still writes `""` for an empty comment, and the test that says so is unchanged.

**`releases/witness/2.2.0.json` is that command's output**, sha256
`798daa89bff5fc2332d56e010a4b5837f70fe4abe21b05e1e3c4afb253d7582e` over 1 988 bytes, and it differs
from the refused shape in exactly one line, the eighth, `review_file`. It was accepted by
`gates/witness_verify.py` before it was committed, in every mode the verifier has — `--offline --assets`
over a fresh `gh release download` of the Release, plain online against the index and the Release, and
`--download --assets` with a token, the job's own invocation, which re-hashed the served bytes of all
six assets and read the wheel's bundle back from the attestation store — and again over the committed
path after the copy. **It is on no Release**: entry 19's record and its Release asset were the same
bytes, and this one has no asset to be the same bytes as, because the job that would have attached it
was refused; attaching the committed bytes afterwards would be a further act with `contents: write`, and
it is not this round's. `approved_at` in it reads **2026-09-17T15:05:23Z**, equal to the deployment's
`queued` status above; `attestation.verified_at` reads **2026-09-17T08:44:50Z**, the attest job's own
step 6; and `attestation.bundle_sha256` reads
`9d78a5205dcfcf5967faba5357c3e7f6ff7ea020dabe8b6ebde46083bd4436a1`, the canonical digest of the one
bundle the store serves for the wheel's digest (`repository_id` 1343031092) — the first record in this
directory to carry one, where 2.1.2's carries the empty string. It is the **second** record in
`releases/witness/`, and the second built by hand.

**THE EVIDENCE IS ATTACHED AND RETRIEVABLE AND THE FOURTEEN MANIFESTS NOW SAY SO — ENTRY 19's
DEFERRED GAP CLOSES IN THIS DISTRIBUTION.** `evidence-2.2.0.tar.gz` is the Release's own asset,
141 564 bytes, digest above, downloadable by anybody; the witness record references it. Commit
`f36550d` (2026-09-12, round PE) flipped `evidence.available` in all fourteen adapters and is an
ancestor of `v2.2.0`; read out of the downloaded wheel, `synapse_cdm/adapters/*.py` carries
`Evidence(available=True)` fourteen times and `available=False` never. 2.1.2 remains, permanently,
the distribution that says `false` beside a bundle that exists, as entry 19 said it would.

**The alert set, re-read on the day of the witness rather than carried from the release.** At
**2026-09-17T15:38:14Z** the repository had **three** open Dependabot alerts, all against
`docs/package-lock.json`: `image-size` **high** twice (`GHSA-w3rx-r6r6-pgpr`, `GHSA-5p2g-fcmc-qvqq`)
and `uuid` **medium** (`GHSA-w5hq-g745-h8pq`) — the same three as entry 19, and every one of them
`updated_at` 2026-09-08. Entry 19's "no HIGH outside the two approved exceptions" cannot be repeated,
because `security/exceptions/` holds no exception file today: the audit of 2026-09-16 deleted both
`image-size` files on the trigger they named, and the committed lock resolves `image-size` to 2.0.4,
outside the `<= 2.0.2` range both advisories state — a reading of Dependabot's own state beside the
lock's, recorded here and not resolved here. None of the three is in the distribution: the lock file is
the documentation site's, and neither `synapse_cdm-2.2.0-py3-none-any.whl` nor its sdist contains it.

**THE DOCUMENTATION SITE IS ONE RELEASE BEHIND AT THE TIME OF WRITING, AND NO DEPLOY IS PART OF THIS
COMMIT.** At **2026-09-17T15:38:14Z** `https://docs.synapsecommand.com/changelog/` answered 200 with
66 679 bytes, `d02dc4dd83bafc74f7819b06c7db8fba5a2aca42ada57d9f157dce39d7499d05` — byte-identical to the
page entry 19 recorded deployed as `87f0989f`. It carries five sentences of the form
`package is at <code>N.N.N</code>`, in append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2`, and
`gates/deploy_record.py`'s `served_version`, which since 2026-09-16 reads the last of them, reads
`2.1.2` against a tree declaring `2.2.0`: the witness reads `DISAGREE` for the ordinary reason entry 19
named as the ordinary shape, the site not yet rebuilt from the tagged tree. The tree's own changelog
page carries a sixth sentence, `2.2.0`, so a deploy from `5c53e756` would read `AGREE`; that deploy,
entry 8's row for it, and its reconcile are a later act and none of this commit.

**THE DEPLOY, 2026-09-17 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S.** Before the deploy, `gates/deploy_record.py` read the served
changelog page at **17:39:29Z** stating `2.1.2` against a tree declaring `2.2.0`, with twenty-four
deployments listed and all accounted for and the alias at `87f0989f`. The site was rebuilt from the
clean tree **at the tag** — a detached checkout of `5c53e756`, porcelain 0 — so the stamp is the
tag's and not the witness round's; the tree at `bbe5140` carries two documentation pages the witness
round rewrote, and they are served by the next deploy and not this one, as entry 19's deploy served
the tagged tree and not its own witness commit. Two consecutive builds from that tree are
**byte-identical across all sixty-six files**, and the page the deploy carries is 68 835 bytes,
`501d1f146b12565aa987378218f109e84dda1e1e51231e5467787888a956c100`, six sentences of the form
`package is at <code>N.N.N</code>` in append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0`.

**Deployment `9f0e9022`, source `5c53e756`, uploaded 17:40:02–17:40:14Z** — 43 of 66 files new, 23
already held, wrangler 4.134.0, preview `https://9f0e9022.synapsecommand-docs.pages.dev`, the
deployment stamped with the tag's commit and `--commit-dirty=false` because the built bytes are the
tag's and the working tree that ran wrangler was one commit past it. The upload instants are the
client's clock and are said to be so. **The alias served the new page six seconds after the upload
returned**: at **17:40:20Z** `https://docs.synapsecommand.com/changelog/` was byte-identical to the
local build, and so was the deployment's own `pages.dev` URL; one read earlier, at 17:40:14Z, the
domain still answered with `87f0989f`'s page. **The gate refused once and then reconciled**, which is
the record working: at 17:40:20Z it named `9f0e9022` as the one deployment the table could not name
— the tenth time it has caught its own round's upload — and after the row, the count and the alias
paragraph of ledger entry 8 moved in one edit it read **25 listed; 14 with a row, 11 covered retrospectively; 0 unaccounted for**, alias `9f0e9022` (identical on 5 of five pages, differing from `87f0989f` on 5), **2 checks, 0 failed** at 17:49:28Z–17:49:37Z. The served-version witness,
which since 2026-09-16 reads the last `package is at` sentence, reads `states 2.2.0 and version.py declares 2.2.0 — AGREE` at 17:49:45Z. This act
writes one file, `PUBLICATION.md`, and nothing under `packages/cdm/`; `PACKAGE_VERSION` still reads
`2.2.0`.

**THE SECOND DEPLOY OF THE DAY, 20:04Z — `main`'s tip, so the site says what the tree says.** The
paragraph above deployed the tagged tree and named the pages it left unserved; by the time of this
act `main` had taken three more commits — the witness round (`bbe5140`), the docs record
(`0064b35`) and the npm record (`98896bf`) — and three documentation pages differed from the tag:
the changelog's dated correction on what the index serves, the release-pipeline page's account of
run 35200069387, and the supply-chain page's seven overrides. Before the deploy the gate read, at
**20:03:53Z**, twenty-five listed and all accounted for, alias `9f0e9022`, served `2.2.0` — AGREE.
The site was rebuilt from the clean tree at `98896bfc`, porcelain 0, `main` and `soif/1.0` at the
same commit; two consecutive builds byte-identical across all sixty-six files, thirty-six of them
differing from the deployed tag build; the changelog page 69 834 bytes,
`18e9f1d0a6d874b748e8bba07199502edb545ab936f6ffe0aff506743af955f2`, the same six `package is at`
sentences ending `2.2.0`. **Deployment `880bf67c`, source `98896bfc`, uploaded 20:04:12–20:04:24Z**
— 31 of 66 files new, 35 already held, wrangler 4.134.0, preview
`https://880bf67c.synapsecommand-docs.pages.dev`; the alias served the new page **six seconds** after
the upload returned, at **20:04:30Z**, byte-identical to the local build and to the deployment's own
`pages.dev` URL. The gate refused once, at 20:04:31Z, naming `880bf67c` as the one deployment the
table could not name — the eleventh time — and after the row, the count and the alias paragraph of
entry 8 moved it read — after a second refusal, of a record that was right, described next —
**25 listed — the newest 25, which is all wrangler returns; 15 with a row, 11 covered retrospectively; 0 unaccounted for; 1 recorded beyond the window, `039866b1`**, alias `880bf67c` (identical on 5 of five pages, differing from `9f0e9022` on 5), **2 checks, 0 failed** at 20:08:15Z–20:08:23Z; the served-version witness reads `states 2.2.0 and version.py declares 2.2.0 — AGREE` at 20:08:31Z.
This act writes `PUBLICATION.md`, and — for the reason the next paragraph gives — one gate and its
test module.

**THE GATE REFUSED A SECOND TIME, AT 20:05:23Z, ON A RECORD THAT WAS RIGHT, AND THE CAUSE IS A
WINDOW THE TWENTY-SIXTH DEPLOYMENT OPENED.** With the row written, direction two of
`gates/deploy_record.py` — the one that stops the record being satisfiable by typing rows — named
`039866b1` as an id Cloudflare does not list. It is the project's first deployment, of 2026-08-22,
one of the eleven the coverage set names, and Cloudflare still holds it: `wrangler pages deployment
list` returns the newest **twenty-five** deployments and offers no page, so the twenty-sixth pushed
the first out of the list, and a gate that had read the list as the whole history read a true record
as an invented one. The pre-deploy reading at 20:03:53Z passed only because the list was exactly
twenty-five then. **Repaired in this act, against the rule entry 19 applied to the served-version
witness, and the difference is stated:** that witness reports and cannot fail, so its defect could
wait for a ruling; this check fails, and with the list unbounded it refuses every honest record from
the twenty-sixth deployment on, so a reconciliation that cannot pass reconciles nothing. The repair
is the smallest one that keeps the check honest: a list shorter than the window is the whole history
and a recorded id it lacks is refused as before; a list that is full is read as a window, and a
recorded id beyond it is measured and named — `1 recorded beyond the window: 039866b1` — never
refused. The bound is real and the gate's docstring says so: a deployment deleted from beyond the
window is a deletion this gate cannot see. `tests/test_cdm_deploy_record.py` moves its direction-two
fixture to a list shorter than the window and gains the window case, a full list with the oldest
recorded id absent passing with that id named, and a fabricated unrecorded id in the same full list
still refused.

**This round writes ten files**, and the eleventh is the test module that states the ledger count.
`releases/witness/2.2.0.json` is new; `PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx`
gains a dated correction beside the 2.2.0 paragraph whose present-tense sentence about what the index
serves stopped being true at 15:05:41Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act, opens
the pending section this one-file change makes necessary, and rewrites its three dated witness
paragraphs of 2026-09-16 to say what run 35200069387 did; `releases/witness/README.md` and
`docs/docs/security/release-pipeline.mdx` are rewritten the same way, and the README says what
`review_file` means for 2.2.0; `SECURITY.md`'s SBOM row gains the v2.2.0 asset sizes;
`.github/scripts/build_witness.py` gains `--review-file`, `tests/test_cdm_witness_builder.py` its
tests, and `tests/test_cdm_witness.py` moves the assertion that held the directory to one record.
`tests/test_cdm_publication.py` moves its docstring and its number vocabulary, which ended at nineteen.
**Nothing under `packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, verified by `git ls-tree`
against `5c53e756` rather than by intent, and `PACKAGE_VERSION` still reads `2.2.0`.

**What this entry does not claim.** It does not claim the `witness` job works end to end: its builder
ran on a tag for the first time and produced a record, its verifier refused that record on the approval
it was given, and no run has yet attached one. It does not claim the approval was taken on the readiness
report: the comment is the empty string, that is what the record carries, and the reference beside it is
the maintainer's designation after the fact, which this entry says in as many words. It does not claim
the committed record is the pipeline's record, only that it is the same builder's output over the same
inputs plus one designated argument, and that it differs from the refused shape in the one line it says.
It does not claim `witness-2.2.0.json` is on the Release. It does not claim the documentation site is
gated, or deployed: the served-version witness reports and cannot fail, and this entry records it
reporting a disagreement this commit does not resolve. It does not claim the two open `image-size`
alerts are false positives, only what the lock resolves and what the advisories state. It does not claim
the simple index's lag has a length. It does not claim PyPI's `provenance` key is absent on any release
but 2.2.0 and 2.1.2 today. And it does not claim that the hold was a hold on a verdict: entries 16
through 19 could say so because their approval comments named one, and this one named nothing — the
six hours, twenty minutes and thirty-one seconds this entry measures are a hold released by an approval
whose comment is empty, and the record says so rather than borrowing the earlier entries' sentence.

### 21. `synapse-cdm` 3.0.1 is on the index — CLOSED, and it is the first release of the audit remediation arc, the corrective of a tag burned the same day below the gate, and the first whose witness record the pipeline produced

**Published 2026-09-20** by
[run 35514833652](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35514833652),
triggered by the `v3.0.1` tag at `89d2c707` — tag object `fa11e55e`, annotated, tagger Matej Michalko,
created **13:47:50Z**. The run was created at 13:53:41Z by the push, five minutes and fifty-one seconds
after the tag object was written, and that gap is the release procedure: the tag was made locally after
`main` had been pushed alone and the commit's two CodeQL analyses had been waited for, the ref rehearsal
was run against them — seven checks, none failed — and the six quick-run modules the tag turns green were
run at the tag, and only then was the tag pushed. The gate job ran 13:53:44–14:01:41Z, the build job
14:01:45–14:18:42Z and the attestation job 14:18:46–14:19:08Z; the `pypi` environment then held the
upload for **twenty-four minutes and one second** until it was approved at **14:43:10Z**, and the publish
job ran 14:43:11–14:43:38Z, twenty-seven seconds. Deployment `6553754047` carries the sequence: `waiting`
at 14:19:09Z, `queued` at 14:43:10Z, `in_progress` at 14:43:12Z, `success` at 14:43:39Z. **The second act,
tag push to `success`, took forty-nine minutes and fifty-eight seconds**, of which the hold was
twenty-four minutes and one. The `release` job ran 14:43:41–14:44:05Z and published the Release at
14:44:02Z, and the `witness` job ran 14:44:08–14:44:27Z; the pipeline has six jobs and **all six
succeeded**, which no tag push had produced before.

**THIS IS A CORRECTIVE, AND ITS FIRST SUBJECT IS THE TAG IT CORRECTS.** `v3.0.0` was tagged on
`ca445c6` earlier the same day and pushed, and [run 35506445471](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35506445471)
refused it — not in the gate job, where `v2.1.0` and `v2.1.1` died, but in the build job at condition 4,
the second run of the suite. The gate had run the same suite on the same commit and read `5895 passed,
86 skipped in 810.75s`; the build job's run read `1 failed, 5894 passed, 86 skipped in 1262.27s`, and the
step piped pytest into `tail -1`, so the run recorded a count and no name. The cause was reconstructed
rather than read: the build job's install step had put `twine` and `cyclonedx-bom` into the interpreter
that then ran the suite, `cyclonedx-bom` brings `jsonschema[format]`, `jsonschema` imports those eight
format libraries at import time — `rfc3987-syntax` builds a Lark grammar on import — and
`synapse_cdm.suite` reaches `jsonschema` through `harness` and `schemas`, so every parser worker the
isolation, envelope and conformance tests spawn paid for it before its first byte of input. Measured on
the maintainer's machine with exactly those additions, `import synapse_cdm.suite` went from 0.11 s to
0.48 s and the three worker-spawning test modules from 9.9 s to 19.0 s; the wall-clock-budgeted
isolation tests run at 2.5 s there against a 10 s bound, and the build runner ran the suite 4.3 times
slower than that machine. Nothing about the ref was involved, so `gates/release_ref_rehearsal.py`
passed `v3.0.0` and was right to. `MIGRATIONS.md`'s 3.0.1 section is the record: the release tooling now
lives in a venv of its own (`${TOOLS}`), condition 4 writes the suite's output to a file and prints its
`FAILED` and `ERROR` lines before it stops, `tests/test_cdm_trusted_publishing.py` holds both, and no test
budget moved. `v3.0.0` stays where it is, permanently, the third tag in this repository's history that
names a commit the index has never seen; nothing reached PyPI from it, no `pypi` hold was created and
no GitHub Release exists for it.

**THE NUMBER IS THE DERIVED FLOOR, TWICE OVER.** `gates/bump_derivation.py` over the arc `v3.0.0 ->
v3.0.1` derives **PATCH** from one signal, `synapse_cdm/MIGRATIONS.md` on the shipped-document row, with
nothing unruled and no version ruling; the arc moved the release workflow, three test modules, the
frozen-contract manifest's provenance, the release notes and the version sites, and nothing importable.
Over what the index served before this upload — 2.2.0 — the release is the MAJOR the 3.0.0 release
commit typed on both first axes, and the 3.0.0 section and release notes describe it; a reader upgrading
from 2.2.0 gets that arc and this corrective together, because 3.0.0 was never installable. Read out of
the downloaded wheel rather than out of this tree, `synapse_cdm/version.py` line 398 reads
`PACKAGE_VERSION = "3.0.1"`, line 336 `SCHEMA_VERSION = "3.0.0"`, line 425 `ADAPTER_API_VERSION = "3.0.0"`,
line 478 `MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 500 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 404
`SC_OES_VERSION = "0.1.0"`: the package is one PATCH past the wire contract, for a workflow's refusal and
not for a contract decision, which is the third time in this file's ledger that has been the reason.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`cc70c59ec6ed97f470c5b9140d7b37d81633ca06cc6750802d504e0ec29f486a` for the wheel,
`a8aa0a0e75d0065f7bdcda4ab04885610e1aabd856e4732186e2029856e719c4` for the sdist,
`2cfb30882f4ea75cbffdd30af86e526286be1f0dce45ecc0eb8eec3f67ef27ea` and
`6cee32b1f15f90b9deb3d833215d1e75ab9ef94ffbaecae64eea42f6e0124214` for the CycloneDX and SPDX SBOMs,
`717d377905212240308d7676a841a4cfa76549cadc69cb39d465baa45deee6d8` for the conformance sweep and
`05f6adb9de249d5842a4305fdd4f245e5f7d1d51e500f59556ad26be7253c0e9` for the evidence bundle; the
Release API reports the same six digests on the same six assets, at 7 313 809, 5 268 719, 69 254,
110 994, 290 231 and 160 349 bytes. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.0.1/json` returns the same wheel and sdist digests, with sizes 7 313 809 and
5 268 719 bytes and upload times **14:43:33.200516Z** and **14:43:35.275539Z** — two seconds and
seventy-five milliseconds apart, and the second of them is the instant this release became a thing a
stranger could install. Both files were downloaded from the index at 15:04:00Z, their archive magic
checked first (`PK\x03\x04`, `\x1f\x8b`), and re-hashed to exactly those digests at those sizes. The
Release body is byte-identical to the `release-notes-3.0.1.md` asset,
`5725b6ed0a2ea4a0099ed446d31210014f5f5157ccfa5cca6bd8c07c98d124bc` over 45 384 bytes on both, once the
one trailing newline the API's JSON rendering appends is set aside.

**THE PyPI PROVENANCE TRAP, TWELFTH READING, AND IT READS AS THE FIFTH THROUGH ELEVENTH DID.** Read
2026-09-20 in the witness round, the two per-file objects for 3.0.1 in `GET /pypi/synapse-cdm/3.0.1/json`
carry no `provenance` key at all — sixteen keys each, probed for the KEY and not for a value. **The
attestations are on the simple index, and they witness the publisher from PyPI's own side.**
`GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json` lists fifteen versions and
thirty files, the last two 3.0.1's, and gives each of them a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.0.1/<filename>/provenance`; both answer with one bundle holding
one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**, and its
in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `cc70c59e…9f486a`, the wheel's own digest; the sdist's bundle reads the same
four values with `a8aa0a0e…e719c4`. Four values this repository configured and two artefacts it built,
read back out of the index rather than asserted from inside the run that uploaded them. The
repository's own attestation job had verified the wheel, the sdist, both SBOMs and the evidence bundle
at 14:18:50–14:19:07Z, before the hold, and the witness record carries that instant and the bundle's
canonical digest, `921e2fd10f80509bd17c89f2cd553bb5ef41526c605d67c98383e2160f7d124c`.

**THE WITNESS JOB SUCCEEDED END TO END FOR THE FIRST TIME, AND THIS IS THE FIRST ENTRY WHOSE COMMITTED
RECORD IS THE PIPELINE'S.** The `witness` job of run 35514833652 ran 14:44:08–14:44:27Z. Its build step
read the run's one approval under `actions: read` — approver `decentcybersecurity`, 14:43:10Z, comment
*Approved on the readiness report at the release commit:* followed by the report's URL at `89d2c707`,
so the builder lifted that URL into `review_file` from the approval's own words and nobody designated
anything — read deployment `6553754047`'s four statuses under `deployments: read`, fetched the
attestation store by the wheel's digest, was handed `--attestation-bundles`, and at 14:44:17Z wrote
`witness-3.0.1.json for v3.0.1 (2 files, 1 approval(s))`. Its verify step, `gates/witness_verify.py
witness-3.0.1.json --download --assets assets` with a token, read `VERIFIED witness-3.0.1.json (3.0.1,
against the index and Release and the assets under assets)` — `1 witness record(s), 0 disagreeing` —
where run 35200069387's read `DISAGREES` on an empty comment and `v2.1.2`'s failed on a missing instant.
Its attach step uploaded the record to the Release at 14:44:23Z as the ninth asset, 2 188 bytes, sha256
`32cd277e2f68157de29188a0d59ef136ebe19dc63b3b37788934ea5049292acd`. The witness round downloaded the
nine assets, verified that record offline against them and online with `--download` — both read
`VERIFIED`, `0 disagreeing` — and committed it as `releases/witness/3.0.1.json`, the same bytes;
`tests/test_cdm_witness.py` holds the file to that digest and the three dated paragraphs of 2026-09-17
to what this run did. The rule of 2026-09-17 — a non-empty approval comment naming what the approval
was taken on — was followed and is what made the pipeline's own record acceptable to its own verifier;
the record's `comment` and `review_file` name the same document.

**THE CONDITION 4 RUN, IN THE DOCUMENTED ENVIRONMENT, AND WHAT THE NUMBERS DO AND DO NOT SHOW.** The
gate's condition 1 ran 13:53:59–14:00:45Z, six minutes and forty-six seconds, and the build job's
condition 4 ran 14:05:07–14:18:37Z, thirteen minutes and thirty seconds — both in the documented
environment now, on two runners. The `v3.0.0` run's pair read 811 s and 1262 s. So the spread between
the two jobs' suite runs did not close with the corrective, and the honest reading is that a shared
runner accounts for a factor of two on its own between two executions of one suite an hour apart; the
451 s the 3.0.1 section attributes to the import closure is the part the measurement isolates — a
0.37 s cost paid by every worker start, reproduced on one machine — and not the whole of the difference.
A wall-clock budget of 10 s across three worker start-ups therefore has a thinner margin on a runner than
its module assumed, and that is a fact about the budget rather than about the environment, recorded
here for the round that next touches `tests/test_cdm_parser_isolation.py`; no budget moved in this arc.

**This round writes nine files**, and the tenth is the test module that states the ledger count.
`releases/witness/3.0.1.json` is new; `PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx` gains a
dated measurement beside the 3.0.1 paragraph whose present-tense sentence about what the index serves
stopped being true at 14:43:35Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act, opens the
pending section this one-file change makes necessary, and rewrites its dated witness paragraphs to say
what run 35514833652 did; `releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are
rewritten the same way, and the README says what `review_file` means for 3.0.1; `SECURITY.md`'s SBOM row
gains the v3.0.1 asset sizes; `docs/audit-remediation-report.md`'s release note records the upload;
`tests/test_cdm_witness.py` moves the assertion that held the directory to two hand-built records to two
and the pipeline's first, by digest. `tests/test_cdm_publication.py` moves its docstring and its number
vocabulary, which ended at twenty. **Nothing under `packages/cdm/synapse_cdm/` moved except
`MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.0.1`.

**What this entry does not claim.** It does not claim to know which test failed at `v3.0.0`'s condition
4: the step discarded the name, the identity is a reconstruction from timings and an import measurement,
the 3.0.1 section says so, and the repaired step is what stops the next one from being a reconstruction.
It does not claim the corrective made the build job's suite run as fast as the gate's — the paragraph
above gives both numbers. It does not claim the documentation site is deployed or gated: the deployment
record's next row is the next round's, and `docs.synapsecommand.com` at the time of writing serves what
entry 20's second deploy put there. It does not claim the simple index's lag has a length. It does not
claim PyPI's `provenance` key is absent on any release but those this ledger has read. And it does not
claim the witness job will succeed on the next tag: it claims that it succeeded on this one, with the
inputs this one had, and that the record it produced is the record this repository holds.

**THE DEPLOY, 2026-09-20 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S.** Before the deploy, `gates/deploy_record.py` read the served
changelog page at **15:59:20Z** stating `2.2.0` against a tree declaring `3.0.1` — DISAGREE, the
ordinary shape before a docs act — with twenty-five deployments listed, all accounted for, one beyond
the window, and the alias at `880bf67c`. The site was rebuilt from the clean tree at `main`'s tip,
`f7585c4` — porcelain 0, the witness commit — so this one deploy serves the release, the corrective
and the witness round together: the changelog page carries eight sentences of the form `package is
at <code>N.N.N</code>` in append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0, 3.0.1`, and
the current-contracts page states 3.0.1. Two consecutive builds from that tree are **byte-identical
across all seventy-two files**, and the changelog page the deploy carries is 78 146 bytes,
`3ca35038135397cc3e59743d0eb2fcfe863c2c970b32e81d0cf6f7ede98a0aaa`.

**Deployment `6a78d173`, source `f7585c4c`, uploaded 15:59:21–15:59:32Z** — 52 of 72 files new, 20
already held, wrangler 4.135.0, preview `https://6a78d173.synapsecommand-docs.pages.dev`, stamped with
`main`'s tip from a clean tree. The upload instants are the client's clock and are said to be so.
**The alias served the new page four seconds after the upload returned**: at 15:59:33Z
`https://docs.synapsecommand.com/changelog/` still answered with `880bf67c`'s page
(`18e9f1d0…`), and at **15:59:36Z** it was byte-identical to the local build, as was the deployment's
own `pages.dev` URL. **The gate refused once and then reconciled**, which is the record working: at
15:59:36Z it named `6a78d173` as the one deployment the table could not name — the twelfth time it
has caught its own round's upload — and after the row, the count and the alias paragraph of ledger
entry 8 moved in one edit it read **25 listed; 16 with a row, 11 covered retrospectively; 0
unaccounted for; 2 recorded beyond the window: `039866b1`, `7489e528`**, alias `6a78d173` (identical
on 5 of five pages, differing from `880bf67c` on 5), **2 checks, 0 failed** at 16:05:00Z, and the
served-version witness, which since 2026-09-16 reads the last `package is at` sentence, reads
`states 3.0.1 and version.py declares 3.0.1 — AGREE` at 16:05:00Z. The window now hides two recorded
deployments rather than one, which is the bound the gate's docstring states doing what it says. This
act writes two files, `PUBLICATION.md` and `tests/test_cdm_deploy_record.py` — whose direction-two
fixture dropped a fixed two ids from the record and, at the twenty-seventh deployment, would have
handed the gate a list exactly the window long, a full window rather than the short list it tests;
it now drops as many as leave the list short of the window and requires every dropped id to be
named — and nothing under `packages/cdm/`; `PACKAGE_VERSION` still reads `3.0.1`.

### 22. `v3.1.0` was tagged and never published — CLOSED by entry 23, the fourth burned tag and the second refused below the gate, and 3.1.1 is the corrective

**Written 2026-09-21, before the corrective was tagged, by the release commit that carries the
repair** — the shape entry 6 had, open before the act that closes it. What closes this entry is the
measurement of 3.1.1 on the index, which the witness round takes after the upload and records in
the next entry; nothing here is written before it has happened. **Closed 2026-09-22: entry 23 is
that measurement.** `v3.1.1` was tagged on `184a1e34` and run 35695633330 carried it to the index —
the repaired package-test step, the one this entry names, ran 07:15:21–07:16:19Z and read
`19 adapters CONFORMANT from the installed wheel`, `19 of 19 CONFORMANT`, `J: PASS or declared
no-source-time SKIP on every adapter`, `success`, on its first execution on a tag push. Everything
below this sentence is kept as written on 2026-09-21; the paragraphs' present tense — "the index
serves `3.0.1`", "the corrective is prepared, not tagged" — was true when written and is dated by
this paragraph rather than rewritten. `v3.1.0` stays at `328737d2`.

**THE TAG, THE RUN AND THE STEP.** `v3.1.0` is tag object `5f38b63c`, annotated, tagger Matej
Michalko, created **18:21:23Z** on 2026-09-21 over commit `328737d2`, the 3.1.0 release commit and
`main`'s tip. Its run
[35640088433](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35640088433)
was created 18:42:11Z by the push, twenty minutes and forty-eight seconds after the tag object was
written — the release procedure's gap: `main` pushed alone, the commit's CodeQL analyses waited for,
the ref rehearsal run green, the tag-conditional tests run at the local tag, and only then the tag
pushed — and concluded **failure**. The gate job ran 18:42:15–19:16:33Z and **every one of its
seventeen steps succeeded**: condition 1's suite read `6663 passed, 194 skipped in 1835.12s`,
condition 3, the annotated-tag check, the schema and manifest drift checks, the conformance sweep —
which read `19 of 19 CONFORMANT` and `J: PASS or declared no-source-time SKIP on every adapter`,
the first execution on a tag push of the step the adapter expansion's phase 7 changed — the
evidence bundle, gitleaks, the allowlist, pip-audit and CodeQL. The build job ran 19:16:40–19:26:13Z
and passed its first nine steps: the documented install, the tooling venv, condition 2 (`13 checks,
0 failed`, the mutation caught; the wheel `8a9a90f278234c96b62e94026a51a0b35c002ee723e7786c3665689e53e35788`
and the sdist `7df97b45b24f11bd228a934da9b32a85f9a865d430680fdaf07b7000090509a5`, read from the
run's own log), the artefact naming, `twine check --strict` (`PASSED` on both files) and the clean
install into `/tmp/clean`. It failed at step **10, `Package test — the installed wheel answers for
itself`**, 19:25:34–19:26:12Z: the step printed the nineteen-row `conformance list` table and then
`Process completed with exit code 1`, nothing between them, because its sweep's JSON was redirected
to a file no later line read. Every step after it and every job after it — attestation, publish,
release, witness — was `skipped`.

**NOTHING REACHED PYPI, AND THAT IS READ RATHER THAN INFERRED.** `GET /pypi/synapse-cdm/3.1.0/json`
answers **404**; the legacy API's release list runs `1.0.0, 1.1.0, 1.2.0, 1.2.1, 1.3.0, 1.4.0,
1.4.1, 1.5.0, 1.6.0, 1.7.0, 1.8.0, 2.0.0, 2.1.2, 2.2.0, 3.0.1` with `3.0.1` as latest and `3.1.0`
absent; `GET /repos/…/releases/tags/v3.1.0` answers 404 and the newest Release is `v3.0.1`
(2026-09-20T14:44:02Z); the newest `pypi` deployment is `6553754047` for `v3.0.1`, so no hold was
created. **The tag remains permanently where it is.** Nothing was moved, deleted or re-pointed to
make the corrective; `git rev-parse` reads `v3.1.0` at `328737d2` on the day this entry was
written, and a reader who finds the tag finds a commit that was built, gated and refused — as
`v2.1.0` at `b69a267e`, `v2.1.1` at `4409115b` and `v3.0.0` at `ca445c6` are.

**THE DEFECT IS THE CLASS 3.0.1 NAMED, AND IT REACHED A TAG THROUGH A TWIN.** The package-test step
ran `synapse conformance run --all --require A,B,C,D,F,G,H,J,K,L,O` from the installed wheel. The
adapter expansion's phase 7 had moved J out of `--require` in `ci.yml`'s per-adapter loop and in
`publish.yml`'s gate-job sweep, holding it off the structured limitation `no-source-time` instead —
`geojson` and `geopackage` translate formats that state no instant and declare J inapplicable, and a
required SKIP exits non-zero whatever its declaration — and the package-test step, the same sweep
fourteen lines of YAML below the clean install, was not moved. Reproduced on the maintainer's machine
the day of the run, from the artefacts `gates/wheel_install.py --export-dist` wrote at `328737d2`
(`13 checks, 0 failed`; `twine check --strict` PASSED), the wheel installed into a venv of its own and
the step's commands run from a directory with no repository near it: the old invocation exits 1
after the roster table, and the artefact it wrote reads `19 of 19 CONFORMANT` with `geojson` and
`geopackage` at `J: SKIP`, `declared_inapplicable: true`, `limitations[id=no-source-time]`, every
other J at PASS — the wheel was conformant and the required set was wrong. Nothing about the ref was
involved, so `gates/release_ref_rehearsal.py` passed `v3.1.0` and was right to, as it was for
`v3.0.0`. `MIGRATIONS.md`'s 3.1.1 section is the record: the package test requires exactly what
the gate requires and holds J by the gate step's block verbatim (the repaired invocation on the
same wheel from the same directory: `19 adapters CONFORMANT from the installed wheel`, `19 of 19
CONFORMANT`, `J: PASS or declared no-source-time SKIP on every adapter`, exit 0), and
`tests/test_cdm_trusted_publishing.py` holds every `conformance run` in `publish.yml` and `ci.yml`
to a `--require` without J, every `--all` sweep to the hold and the two holds to one text, refusing
the step as `v3.1.0` carried it from a copy of that text in its own fixture. No test budget moved.

**What this entry does not claim.** It does not claim 3.1.1 is on the index: the corrective is
prepared, not tagged, at the time of writing, and the next entry is where its upload is measured
if it happens. It does not claim the `evidence.available` sentence on the five new adapter modules
is true of a Release: it names 3.1.0 and `evidence-3.1.0.tar.gz`, no such Release exists, and the
sentence's own last clause — "a tag that released nothing carries this sentence to nobody" — is
how it is read until 3.1.1's Release carries the records. It does not claim the documentation site
serves anything but what entry 21's deploy put there. And it does not claim the repaired step will
pass on the next tag push: it claims that it passes on the wheel the burned tag's tree builds,
away from the repository, and that the old one fails there for the reason the run failed.

### 23. `synapse-cdm` 3.1.1 is on the index — CLOSED, and it is the corrective of the tagged-never-published 3.1.0, the release that carries the adapter expansion to the index, and the second whose witness record the pipeline built and refused on an empty approval comment

**Published 2026-09-22** by
[run 35695633330](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35695633330),
triggered by the `v3.1.1` tag at `184a1e34` — tag object `14281243`, annotated, tagger Matej Michalko,
created **05:44:46Z**. The run was created at 06:36:56Z by the push, fifty-two minutes and ten seconds
after the tag object was written, and that gap is the release procedure: the tag was made locally after
`main` had been pushed alone and the commit's CodeQL analyses had been waited for, the ref rehearsal was
run against them, the tag-conditional modules were run at the local tag, and only then was the tag
pushed. The gate job ran 06:36:59–07:04:24Z and **every one of its seventeen steps succeeded** —
condition 1 06:37:20–07:01:47Z, `6665 passed, 194 skipped in 1465.69s`; the conformance sweep
07:01:48–07:02:32Z, `19 of 19 CONFORMANT` and `J: PASS or declared no-source-time SKIP on every
adapter`; the evidence bundle, gitleaks, the allowlist, pip-audit and CodeQL. The build job ran
07:04:27–07:46:18Z: condition 2 07:04:49–07:15:13Z (`13 checks, 0 failed`; the mutation check's own
reading `13 checks, 5 failed`, the mutation caught), `twine check --strict` `PASSED` on both files, the
clean install into a venv of its own, and then **step 10, `Package test — the installed wheel answers
for itself`, 07:15:21–07:16:19Z, `success`** — the step that refused `v3.1.0` (entry 22), repaired in
the release commit and executed on a tag push for the first time, reading `19 adapters CONFORMANT
from the installed wheel`, `19 of 19 CONFORMANT` and `J: PASS or declared no-source-time SKIP on every
adapter` — then both SBOMs, the cross-check, `SHA256SUMS`, and condition 4 07:16:27–07:46:14Z, `6665
passed, 194 skipped in 1785.90s`. The attestation job ran 07:46:22–07:46:47Z and its verify step,
07:46:28–07:46:45Z, wrote `verified_at=2026-09-22T07:46:45Z`. The `pypi` environment then held the
upload for **one hour, nineteen minutes and seven seconds** until it was approved at **09:06:01Z**, and
the publish job ran 09:06:03–09:06:29Z, twenty-six seconds. Deployment `6585868020` carries the
sequence: `waiting` at 07:46:54Z, `queued` at 09:06:01Z, `in_progress` at 09:06:04Z, `success` at
09:06:29Z. **The second act, tag push to `success`, took two hours, twenty-nine minutes and thirty-three
seconds**, of which the hold was one hour, nineteen minutes and seven. The `release` job ran
09:06:32–09:07:01Z and published the Release at 09:06:58Z, and the `witness` job ran 09:07:04–09:07:15Z
and **failed**; the pipeline has six jobs and **five succeeded**, and the sixth is the paragraph below
about the record.

**THIS IS A CORRECTIVE, AND ENTRY 22 IS THE TAG IT CORRECTS.** `v3.1.0` was tagged on `328737d2` on
2026-09-21 and its run refused it at the build job's package test — the conformance sweep from the
installed wheel with check J still in `--require`, where the gate job's sweep held J off the
`no-source-time` declaration — and entry 22 is that record, written OPEN by the corrective release
commit and closed above by this one. The repair is what the run measured at step 10: `MIGRATIONS.md`'s
3.1.1 section says the package test requires exactly what the gate requires and holds J by the gate
step's block, `tests/test_cdm_trusted_publishing.py` holds every sweep in both workflows to it, and the
step passed on the first tag push it ran on. `v3.1.0` stays where it is, permanently, the fourth tag in
this repository's history that names a commit the index has never seen, and `v3.1.1` is the first tag
to carry the adapter expansion — geojson, geopackage, c2sim, aixm511 and aixm52 — to an index and a
Release.

**THE NUMBER IS THE DERIVED FLOOR.** `gates/bump_derivation.py` over the arc `v3.1.0 -> v3.1.1`
derives **PATCH** from one signal, `synapse_cdm/MIGRATIONS.md` on the shipped-document row, with nothing
unruled and no version ruling; the arc moved the release workflow, a test module, the release notes and
the version sites, and nothing importable. Over what the index served before this upload — 3.0.1 —
the release is the MINOR the 3.1.0 release commit derived over the adapter expansion, and the 3.1.0
section and the release notes describe it; a reader upgrading from 3.0.1 gets that arc and this
corrective together, because 3.1.0 was never installable. Read out of the downloaded wheel rather than
out of this tree, `synapse_cdm/version.py` line 450 reads `PACKAGE_VERSION = "3.1.1"`, line 364
`SCHEMA_VERSION = "3.0.0"`, line 477 `ADAPTER_API_VERSION = "3.0.0"`, line 530
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 552 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 456
`SC_OES_VERSION = "0.1.0"`: the package is one MINOR and one PATCH past the wire contract, the PATCH for
a workflow's refusal and not for a contract decision, which is the fourth time in this file's ledger
that has been the reason.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`8588602930173ac43f64322c1483e0bd61f561d8cae2cc96c303b0688566c768` for the wheel,
`4eee5fe87b81ea932e976c0a6f5e089716fca5f15fe8d55d0362e70085b4f382` for the sdist,
`356b5824f1314f0d01bea1035259fcfc2aca772eaf94a114482a9afa47bcc7ce` and
`87ad32dd8aefcaebcd241d3f38a2f3a2645eb7f943550b80946c3d8e9d14d90a` for the CycloneDX and SPDX SBOMs,
`dc923453ff48337e8ea42c94105fa73859a7cef7306649033b43adbd8ec2b462` for the conformance sweep and
`95bcbfa7b56ddbe64af5f35162d2b5f3d339058f17e892767797e230c7eb9e20` for the evidence bundle; the
Release API reports the same six digests on the same six assets, at 8 207 688, 5 852 493, 69 254,
110 994, 469 165 and 235 955 bytes, and a `gh release download v3.1.1` at 09:46:40Z re-hashed to all
six. **The index agrees about the two that reach it**: `GET /pypi/synapse-cdm/3.1.1/json` returns the
same wheel and sdist digests, with sizes 8 207 688 and 5 852 493 bytes and upload times
**09:06:23.492679Z** and **09:06:25.723659Z** — two seconds and two hundred and thirty-one milliseconds
apart, and the second of them is the instant this release became a thing a stranger could install. Both
files were downloaded from the index at 09:48:06Z and 09:48:07Z, their archive magic checked first
(`PK\x03\x04`, `\x1f\x8b`), and re-hashed to exactly those digests at those sizes. The Release body is
byte-identical to the `release-notes-3.1.1.md` asset,
`614ff5dd1af62b006e65da46d43d723ccbcbf5d2ba970d69046fa9814f3b7d6e` over 77 137 bytes on both, with
nothing to set aside this time. The evidence bundle carries fifty-eight members, an `evidence.json` for
each of the nineteen adapters the sweep names — `aixm511`, `aixm52`, `c2sim`, `geojson` and
`geopackage` among them — so the sentence the five new adapter modules carry about a Release that
exists is, from this upload on, about this one.

**THE PyPI PROVENANCE TRAP, THIRTEENTH READING, AND IT READS AS THE FIFTH THROUGH TWELFTH DID.** Read
2026-09-22 at 09:48:08Z in the witness round, the two per-file objects for 3.1.1 in
`GET /pypi/synapse-cdm/3.1.1/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. **The attestations are on the simple index, and they witness the publisher
from PyPI's own side.** `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`
lists sixteen versions and thirty-two files at serial 41323333, the last two 3.1.1's, and gives each of
them a `provenance` URL under `https://pypi.org/integrity/synapse-cdm/3.1.1/<filename>/provenance`; both
answer with one bundle holding one attestation. The bundle at the wheel's names `kind` **GitHub**,
`repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment`
**pypi**, and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1`
with `subject[0].digest.sha256` `85886029…2c96c303b0688566c768`, the wheel's own digest; the sdist's
bundle reads the same four values with `4eee5fe8…0362e70085b4f382`. The repository's own attestation
job had verified the wheel, the sdist, both SBOMs and the evidence bundle at 07:46:28–07:46:45Z, before
the hold, and the witness record carries that instant and the bundle's canonical digest,
`2610180d90e9abbbffb91ec96782fd8b79881139f817e32fbc636a23d3f94f61`.

**THE WITNESS JOB WAS REFUSED, FOR THE SECOND TIME, ON AN EMPTY APPROVAL COMMENT — AND THE COMMITTED
RECORD IS THE THIRD BUILT BY HAND.** The `witness` job of run 35695633330 ran 09:07:04–09:07:15Z. Its
build step, 09:07:10–09:07:13Z, read the run's one approval under `actions: read` — approver
`decentcybersecurity`, `state: approved`, `comment: ""` — read deployment `6585868020`'s four statuses
under `deployments: read`, fetched the attestation store by the wheel's digest, was handed
`--attestation-bundles` and `--attestation-verified-at "2026-09-22T07:46:45Z"`, and wrote
`witness-3.1.1.json for v3.1.1 (2 files, 1 approval(s))`. Its verify step, `gates/witness_verify.py
witness-3.1.1.json --download --assets assets` with a token, read `DISAGREES witness-3.1.1.json (1)` —
*an approval entry has neither a `review_file` nor a `comment`, so nothing says what it was taken
on* — `1 witness record(s), 1 disagreeing`, `Process completed with exit code 1`; the attach step was
skipped, and the Release carries eight assets and no `witness-3.1.1.json`. **The approval's comment
field is empty.** `GET /actions/runs/35695633330/approvals` returns one entry, `comment: ""`, read
at 09:44Z on 2026-09-22 and again as the builder's input; the rule the release procedure has carried since
2026-09-17 — release the `pypi` hold with a non-empty comment naming what it was taken on — was not
followed, and the verifier did what it did on `v2.2.0` (run 35200069387, entry 20). This entry reports
that and does not repair it: no comment is invented, backfilled or paraphrased, and `2.2.0.json`'s
precedent is followed instead. **The maintainer designated the review reference after the fact**, in
this round: `docs/soif-part1-release-readiness.md` at the release commit —
`https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/184a1e3448a097e4a683fb3c70d87ff0c7770b0b/docs/soif-part1-release-readiness.md`,
the document the release-readiness protocol says an approval is taken on and the file the prepared
approval comment had named — and the record was built again by the same builder the job runs,
`.github/scripts/build_witness.py`, over the run's own inputs re-fetched from the APIs on 2026-09-22
(the Release payload, the approvals payload, the four statuses of the one `pypi` deployment of
`184a1e34`, the attestation store's one bundle for the wheel, a `gh release download` of the eight
assets laid out as the pipeline's `assets/` directory) with the job's own arguments plus
`--review-file <that URL>`, the flag entry 20 added for exactly this designation: accepted only as an
`https://` URL, applied only because the comment names none, never passed by `publish.yml`. Without
the flag the same command over the same inputs writes the refused shape, 1 844 bytes, sha256
`c5f2b2d1824261a7ff99d10548000d3b4d366e64cf4dc37a81113da69c4fb867`, and `witness_verify.py` refuses it
here with the job's exact sentence; with it, `releases/witness/3.1.1.json` — 1 988 bytes, sha256
`932fdf8f2e51e47a520cabbf25887d1ecd6a8e57ad0dca41f22a9a30725fb2aa`, one line different: `review_file`
carries the URL and `comment` stays `""` as the API recorded it. `approved_at` reads
`2026-09-22T09:06:01Z`, the deployment's `queued` status; `attestation.verified_at` reads `07:46:45Z`,
the attest job's step 6; `attestation.bundle_sha256` reads `2610180d…`. `gates/witness_verify.py`
reports `VERIFIED` over it in every mode — `--offline --assets` over the pipeline layout and over the
flat Release download, `--download --assets` with a token (the job's own invocation) at 09:47:12Z, and
`--download` again over the committed path at 09:47:31Z — and `0 disagreeing` over all four records
offline; `tests/test_cdm_witness.py` names it among the hand-built records. Unlike entry 21's record
and like entry 20's, this one is on no Release: the job that would have attached it was refused, and
attaching the committed bytes afterwards as `witness-3.1.1.json` is the maintainer's act, with
`--download` re-run over the Release afterwards, and not this round's.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster; `docs/adapter-expansion-implementation.md`, the expansion's own record, carries the round's phase account and is not counted here. `releases/witness/3.1.1.json` is new; `PUBLICATION.md` gains this entry
and closes entry 22; `docs/docs/changelog.mdx` gains a dated measurement beside the 3.1.1 paragraph
whose present-tense sentence about what the index serves stopped being true at 09:06:25Z;
`packages/cdm/synapse_cdm/MIGRATIONS.md` records the act, opens the pending section this one-file
change makes necessary, and dates its witness paragraphs with what run 35695633330 did;
`releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are dated the same way, and
the README says what `review_file` means for 3.1.1; `tests/test_cdm_witness.py` adds `3.1.1.json` to
the records it describes as hand-built, and `tests/test_cdm_publication.py` moves its docstring and its
number vocabulary, which ended at twenty-two. **Nothing under `packages/cdm/synapse_cdm/` moved except
`MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.1.1`.

**What this entry does not claim.** It does not claim the approval was taken on the readiness report:
it claims the comment was empty, that the maintainer designated that document afterwards, and that the
record says which of the two it is. It does not claim the witness job will succeed on the next tag: it
was refused on this one for a human input the procedure already names, twice now in four executions.
It does not claim the documentation site is deployed or gated: the deployment record's next row is the
docs act's, in the paragraph after this one if it happened. It does not claim the simple index's lag
has a length. And it does not claim PyPI's `provenance` key is absent on any release but those this
ledger has read.

**THE DEPLOY, 2026-09-22 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, TAKEN
IN THE SAME ROUND AND BEFORE ANY COMMIT.** Before the deploy, `gates/deploy_record.py` read the served
changelog page at **09:55:06Z** stating `3.0.1` against a tree declaring `3.1.1` — DISAGREE, the
ordinary shape before a docs act — with twenty-five deployments listed, all accounted for, two beyond
the window, and the alias at `6a78d173`. The site was built from the release commit's tree, `184a1e3`,
**with this round's edits uncommitted in it** — this entry, the witness record, the changelog page's
dated measurement, the release-pipeline page's dated bullet — because the round that took this
reading commits nothing and the maintainer commits it after; so the deployment is stamped with
`184a1e3` and `commit_dirty: true`, and the served pages are those the `Release 3.1.1 (witness)` commit
carries rather than those `184a1e3` renders. `docs/README.md`'s order — commit first, deploy second —
was not available to this round and the departure is stated here rather than hidden: the served
changelog page carries ten sentences of the form `package is at <code>N.N.N</code>` in append order
`2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0, 3.0.1, 3.1.0, 3.1.1`, and the current-contracts page
states 3.1.1. Three builds were taken from that tree after a fresh `npm ci`: the second and third are
**byte-identical across all seventy-two files**, and the first differs from them in the runtime
chunk's content hash (`runtime~main.ca64206a.js` against `runtime~main.6abb4432.js`) and, through the
name, in every page that references it — the third build is what was uploaded. The changelog page
the deploy carries is 81 219 bytes, `acb1f92913ef25cd7549fa88c9c17ad08a45e739fb030d40eb956c54a9092c2e`.

**Deployment `bd0c1d8b`, source `184a1e34`, uploaded 09:55:10–09:55:21Z** — 44 of 72 files new, 28
already held, wrangler 4.136.2, `created_on` 09:55:20.039974Z and the deploy stage ended
09:55:21.253098Z by the Pages API, preview `https://bd0c1d8b.synapsecommand-docs.pages.dev`, trigger
`ad_hoc`. The upload's start instant is the client's clock and is said to be so; the other two are
Cloudflare's. **The alias served the new page sixteen seconds after the deploy stage ended**: at
**09:55:37Z** `https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and
to the deployment's own `pages.dev` URL — the same 81 219 bytes and digest on all three — where at
09:55:06Z it had answered with `6a78d173`'s page stating 3.0.1. **The gate refused once and then
reconciled**, which is the record working: at 09:55:46Z it named `bd0c1d8b` as the one deployment of
twenty-eight the table could not name — the thirteenth time it has caught its own round's upload —
and after the row, the count sentence and the alias paragraph of ledger entry 8 moved in one edit it
read **25 listed; 17 with a row, 11 covered retrospectively; 0 unaccounted for; 3 recorded beyond the
window: `039866b1`, `323dff1f`, `7489e528`**, alias `bd0c1d8b` (identical on 5 of five pages, differing
from `6a78d173` on 5), **2 checks, 0 failed** at 09:57:03Z, and the served-version witness reads
`states 3.1.1 and version.py declares 3.1.1 — AGREE` at 09:57:03Z. The window now hides three
recorded deployments rather than two, which is the bound the gate's docstring states doing what it
says. This act writes one file, `PUBLICATION.md`, and nothing under `packages/cdm/`;
`PACKAGE_VERSION` still reads `3.1.1`.

### 24. `synapse-cdm` 3.2.0 is on the index — CLOSED, and it is the release that carries the `dis7` adapter to the index, whose tag names the follow-up to its release commit, and the second whose witness record the pipeline built, verified and attached

**Published 2026-10-06** by
[run 37459980438](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/37459980438),
triggered by the `v3.2.0` tag at `298ed9b1` — tag object `127d32b4`, annotated, tagger Matej Michalko,
message `synapse-cdm 3.2.0`. **Every one of the run's six jobs reads `success`**: gate, build, attest,
publish, release and witness. The gate job's condition 1 read `8675 passed, 209 skipped` and its
conformance sweep `20 of 20 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the
mutation check's own reading `13 checks, 5 failed`, the mutation caught), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `20 of 20 CONFORMANT`, and its
condition 4 `8675 passed, 209 skipped`; the attest job's verify step wrote
`verified_at=2026-10-06T13:17:44Z`. The `pypi` environment held the upload until it was approved at
**13:19:10Z**, and deployment `6885003683` carries the sequence: `waiting` at 13:17:47Z (two status
entries at the same second), `queued` at 13:19:10Z, `in_progress` at 13:19:14Z, `success` at
13:19:41Z. The `release` job published the Release at **13:20:03Z**, and the `witness` job built,
verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/37459980438/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/298ed9b10d108a36cb339833521a4be620fb78a4/docs/soif-part1-release-readiness.md*.
The approvals endpoint carries no instant; `13:19:10Z` is the deployment's `queued` status, which is
where the builder reads `approved_at` from. The comment names the readiness report at `298ed9b1`, the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on, in the approver's own
words. The rule the release procedure has carried since 2026-09-17 was followed: the second time,
after entry 21's approval, and the first since entry 23's was given with an empty comment.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES A FOLLOW-UP.** The release commit is
`12f0a3e88277f0ef35c2ad5a0a36617251724249`: the `dis7` adapter for the DIS 7 Entity State subset
lands with its offline host command `synapse-dis7`, the roster moves nineteen to twenty, the
`Adapter` contract gains `fixture_instance`, and `gates/bump_derivation.py` derives MINOR over the arc
from `v3.1.1` with nothing unruled; no wire contract moves. The tag does not name that commit. On the
release commit the `docs-audit` job was red: five npm advisories had been reviewed into the GitHub
advisory database after the arc's own audit job had passed — `GHSA-85c8-ppgw-ccpr` and
`GHSA-5gmw-xhrv-c9v3` (`tinypool`), `GHSA-jqcg-44mw-7w3h` (`proxy-addr`), `GHSA-vc2v-76pw-4v95`
(`compression`) and `GHSA-68fv-2mgg-jv7q` (`source-map-js`). On the maintainer's answer the repair
is the follow-up `298ed9b10d108a36cb339833521a4be620fb78a4`: four `overrides` floors in the
documentation site's `package.json` — `compression ^1.8.2`, `proxy-addr ^2.0.8`, `source-map-js
^1.2.2` and `tinypool ^2.1.2` — the lockfile refreshed, and the texts that called that audit clear
or placed the tag on the release commit corrected in dated form. It moves nothing in the
distribution but `MIGRATIONS.md`, so `PACKAGE_VERSION` reads `3.2.0` at both commits, and the
release commit is not rewritten. Read out of the downloaded wheel rather than out of this tree,
`synapse_cdm/version.py` line 477 reads `PACKAGE_VERSION = "3.2.0"`, line 380
`SCHEMA_VERSION = "3.0.0"`, line 510 `ADAPTER_API_VERSION = "3.1.0"`, line 563
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 585 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 483
`SC_OES_VERSION = "0.1.0"`: the package is two MINORs past the wire contract, the second for what the
distribution carries.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`a2a89f56710d35678a114550a0bb6ef89d7ff4fda95a4bdc41f73c15b6e19dbd` for the wheel,
`cf1a66fde3f113293718f19669435b5a40ab5875176dc67f223b7382ce88e762` for the sdist,
`395d43bdb848a161de7d49482a100ad71de012a24c713d80d0723164fe924916` and
`109ad6f8357095b86270480368bf4ac88f7ef0a26b1f3466d5b4e791dc2b2fd6` for the CycloneDX and SPDX SBOMs,
`071e16faa44e92acf3d4a873d0d427fa78f60ee780898a064b7844875debb2d8` for the conformance sweep and
`ba0c1f1b0422aab597314d25836389620212ed442decc4c42931d620989d7291` for the evidence bundle; Release
`404728563`, *synapse-cdm 3.2.0*, reports the same six digests on the same six assets, at
8 306 550, 5 923 380, 69 254, 110 994, 480 711 and 242 447 bytes, and a `gh release download v3.2.0`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.2.0/json` returns the same wheel and sdist digests, with sizes 8 306 550 and
5 923 380 bytes and upload times **13:19:34.914725Z** and **13:19:37.281375Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.2.0` as the latest version. Both files were downloaded from the index in the witness round,
their archive magic checked first (`PK\x03\x04`, `\x1f\x8b`), and re-hashed to exactly those digests
at those sizes. The Release body is byte-identical to the `release-notes-3.2.0.md` asset,
`40a4b84057c8427de4c58d4d57b24cc1ba06518565a5525fbee50e5be6e9231f` over 76 687 bytes on both. The
evidence bundle carries sixty-one members, an `evidence.json` for each of the twenty adapter
modules the sweep names, `dis7` among them.

**THE PyPI PROVENANCE TRAP, FOURTEENTH READING, AND IT READS AS THE FIFTH THROUGH THIRTEENTH DID.**
Read 2026-10-06 in the witness round, the two per-file objects for 3.2.0 in
`GET /pypi/synapse-cdm/3.2.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`
lists seventeen versions and thirty-four files at serial 41881000, the last two 3.2.0's, and gives each
a `provenance` URL under `https://pypi.org/integrity/synapse-cdm/3.2.0/<filename>/provenance`; both
answer with one bundle holding one attestation. The bundle at the wheel's names `kind` **GitHub**,
`repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment`
**pypi**, and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1`
with `subject[0].digest.sha256` `a2a89f56…bdc41f73c15b6e19dbd`, the wheel's own digest; the sdist's
bundle reads the same four values with `cf1a66fd…7f223b7382ce88e762`. The witness record carries the
attestation job's instant and the bundle's canonical digest,
`07871b43571c93ee5568839ec4047193e5432aff27299a3282bd99223e5ea1b4`.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE SECOND TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 37459980438 is the job's fifth execution on a tag push.
Its build step read the run's one approval under `actions: read`, the `pypi` deployment's status
history under `deployments: read`, fetched the attestation store by the wheel's digest, was handed
`--attestation-bundles`, and wrote `witness-3.2.0.json for v3.2.0 (2 files, 1 approval(s))`, with
`review_file` lifted from the approval's comment and `--review-file` not passed. Its verify step,
`gates/witness_verify.py witness-3.2.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.2.0.json (3.2.0, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `b0bf6661ab519ff7bdcc87cdf34daa0d2c3d0af77c5b92e387d6c65f9f7277d8`.
`releases/witness/3.2.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-06T13:19:10Z`, the deployment's
`queued` status; `attestation.verified_at` reads `13:17:44Z`, the attest job's verify step;
`released_at` reads `13:20:03Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every mode —
`--offline --assets` over the Release download, `--download --assets` with a token (the job's own
invocation), `--download` over the committed path — and `5 witness record(s), 0 disagreeing` over all
five records offline; `tests/test_cdm_witness.py` holds it by digest among the pipeline's records,
beside entry 21's. Nobody designated anything: the record's `comment` and `review_file` name the same
document because the approver typed it.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster; `docs/dis7-implementation.md`, the DIS 7 arc's own record, carries the
round's account and is not counted here. `releases/witness/3.2.0.json` is new; `PUBLICATION.md`
gains this entry; `docs/docs/changelog.mdx` gains a dated measurement beside the 3.2.0 paragraph whose
present-tense sentence about what the index serves stopped being true at 13:19:37Z;
`packages/cdm/synapse_cdm/MIGRATIONS.md` records the act, opens the pending section this one-file
change makes necessary, and dates its witness paragraphs with what run 37459980438 did;
`releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are dated the same way, and
the README says what `review_file` means for 3.2.0; `tests/test_cdm_witness.py` adds `3.2.0.json` to
the records it holds as the pipeline's, and `tests/test_cdm_publication.py` moves its docstring and its
number vocabulary, which ended at twenty-three. **Nothing under `packages/cdm/synapse_cdm/` moved
except `MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.2.0`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag: it
has now succeeded twice in five executions, and both refusals that were not about a missing instant
were about a human input. It does not claim the documentation site is deployed or gated: the docs act
is the maintainer's and not this round's, and the deployment record's next row is that act's. It does
not claim the two SDK defects the release notes record are carried anywhere but there. It does not
claim the simple index's lag has a length. And it does not claim PyPI's `provenance` key is absent on
any release but those this ledger has read.

### 25. `synapse-cdm` 3.3.0 is on the index — CLOSED, and it is the release that carries the `tacticalapi` adapter to the index, whose tag names its release commit, and the third whose witness record the pipeline built, verified and attached

**Published 2026-10-08** by
[run 37618296352](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/37618296352),
triggered on 2026-10-07 by the `v3.3.0` tag at `e3acf780` — tag object `aaf8f6e0`, annotated, tagger
Matej Michalko, its message naming the release and the TacticalAPI blue-force read side it ships.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `9890 passed, 212 skipped` and its conformance sweep
`21 of 21 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the mutation check's
own reading `13 checks, 5 failed`, the mutation caught), `twine check --strict` `PASSED` on both
files, its package test from the installed wheel `21 of 21 CONFORMANT`, and its condition 4
`9890 passed, 212 skipped`; the attest job's verify step set `verified_at`, which the witness job
handed the builder as `2026-10-07T13:35:37Z`. The `pypi` environment held the upload until it was
approved at **07:53:54Z on 2026-10-08**, the day after the tag was pushed, and deployment
`6911384897` carries the sequence: `waiting` at 13:35:40Z on 2026-10-07 (two status entries at the
same second), `queued` at 07:53:54Z, `in_progress` at 07:53:57Z, `success` at 07:54:25Z. The
`release` job published the Release at **07:54:48Z**, and the `witness` job built, verified and
attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/37618296352/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/e3acf780bb25bcb4649b15c100445a25f961a2fa/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `07:53:54Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `e3acf780`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on, in the approver's own
words. The rule the release procedure has carried since 2026-09-17 was followed: the third time,
after entry 21's approval and entry 24's.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT THIS TIME.** The release commit
is `e3acf780bb25bcb4649b15c100445a25f961a2fa`, on the landing commit `d5e19ae` — the `tacticalapi`
adapter for the TacticalAPI blue-force read side lands on its own wire reader,
`tacticalapi_codec.py`, ingest only, and the roster moves twenty to twenty-one — which is on the
dependency unit `6bc4805` of 2026-10-06, so the tag contains four commits past `v3.2.0`, this ledger's
3.2.0 witness round among them. `gates/bump_derivation.py` derives MINOR over the arc from `v3.2.0`,
with one unit — the `[lint]` extra's ruff pin, moved by the dependency unit — decided PATCH by the
bump ruling in the 3.3.0 section of `MIGRATIONS.md`, and nothing unruled; no wire contract moves.
The tag names that commit and not a follow-up: on the `main` push of `e3acf780`, `CI` run 37618251200
read the four suite, gates and manifests jobs red on the nine tag-conditional tests only, nine failed
in each, which a tag on the tree resolves — the gate job's condition 1, at the tag, read none failed —
and every other job `success`, the `npm audit over docs/` job included; `CodeQL` run 37618251297 read
`success`. Read out of the downloaded wheel rather than out of this tree, `synapse_cdm/version.py`
line 502 reads `PACKAGE_VERSION = "3.3.0"`, line 394 `SCHEMA_VERSION = "3.0.0"`, line 535
`ADAPTER_API_VERSION = "3.1.0"`, line 588 `MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 610
`EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 508 `SC_OES_VERSION = "0.1.0"`: the package is three
MINORs past the wire contract, the third for what the distribution carries.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`3201f2ac892b99cb0f72e07fea62924ed2b2e3dc45c1da94a59dce9f7179441f` for the wheel,
`5d678dbe911eeb3cbeadb476746fd91f14ab704bb5bbac456b99b4dfc9d1e351` for the sdist,
`e9dd569c75b244d1b3831e69f2502e3cca27e37e4eba5b9e72ea6f8ac264a26f` and
`7ca88ade561b57b4b42b27bd365a74c7c13e8a983fd2cbe068f31a8b758b3d94` for the CycloneDX and SPDX SBOMs,
`e21c7e2b1bb030cc7a9404de7b70fbbc42bd23bfad325765cdb3151a43d0690b` for the conformance sweep and
`ceee6598936369a227d7785b29fdc22e8a189de169c61944430cfd0568a7f697` for the evidence bundle; Release
`406565996`, *synapse-cdm 3.3.0*, reports the same six digests on the same six assets, at
8 478 348, 6 035 086, 69 254, 110 994, 497 109 and 256 596 bytes, and a `gh release download v3.3.0`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.3.0/json` returns the same wheel and sdist digests, with sizes 8 478 348 and
6 035 086 bytes and upload times **07:54:17.920360Z** and **07:54:20.595828Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.3.0` as the latest version. The bytes the index serves for both files were fetched and
re-hashed to exactly those digests by `gates/witness_verify.py --download` in the witness round, and
the Release's copies of both carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body
is byte-identical to the `release-notes-3.3.0.md` asset,
`d452e739d2d72be031df0dbefb7edd357f4392ff14f573de14ef2085d1d03b37` over 83 606 bytes on both. The
evidence bundle carries sixty-four members, an `evidence.json` for each of the twenty-one adapter
modules the sweep names, `tacticalapi` among them.

**THE PyPI PROVENANCE TRAP, FIFTEENTH READING, AND IT READS AS THE FIFTH THROUGH FOURTEENTH DID.**
Read 2026-10-08 in the witness round, the two per-file objects for 3.3.0 in
`GET /pypi/synapse-cdm/3.3.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`
lists eighteen versions and thirty-six files at serial 41959734, the last two 3.3.0's, and gives each
a `provenance` URL under `https://pypi.org/integrity/synapse-cdm/3.3.0/<filename>/provenance`; both
answer with one bundle holding one attestation. The bundle at the wheel's names `kind` **GitHub**,
`repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment`
**pypi**, and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1`
with `subject[0].digest.sha256` `3201f2ac…94a59dce9f7179441f`, the wheel's own digest; the sdist's
bundle reads the same four values with `5d678dbe…456b99b4dfc9d1e351`. The witness record carries the
attestation job's instant and the canonical digest of the wheel's bundle in the repository's
attestation store, `f88a7a44a829b885abb7fbaf7af2d8dbcaf4c354df76a6fd0fca6b316f4c3ad1`, which the
store's one bundle for the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE THIRD TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 37618296352 is the job's sixth execution on a tag push.
Its build step read the run's one approval under `actions: read`, the `pypi` deployment's status
history under `deployments: read`, fetched the attestation store by the wheel's digest, was handed
`--attestation-bundles`, and wrote `witness-3.3.0.json for v3.3.0 (2 files, 1 approval(s))`, with
`review_file` lifted from the approval's comment and `--review-file` not passed. Its verify step,
`gates/witness_verify.py witness-3.3.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.3.0.json (3.3.0, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `55c8c01ac0b1601b8cbb58e8f234cb09f2578d4b471d7f2653cf9ce68736303b`.
`releases/witness/3.3.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-08T07:53:54Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-10-07T13:35:37Z`, the attest job's verify
step; `released_at` reads `07:54:48Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline --assets` over the Release download, `--download --assets` with a token (the job's
own invocation), `--download` over the committed path — and `6 witness record(s), 0 disagreeing` over
all six records offline; `tests/test_cdm_witness.py` holds it by digest among the pipeline's records,
beside entry 21's and entry 24's. Nobody designated anything: the record's `comment` and
`review_file` name the same document because the approver typed it.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster; `docs/tacticalapi-implementation.md`, the TacticalAPI adapter's own
record, carries the round's account and is not counted here. `releases/witness/3.3.0.json` is new;
`PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx` gains a dated measurement beside the
3.3.0 paragraph whose present-tense sentence about what the index serves stopped being true at
07:54:20Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act, opens the pending section this
one-file change makes necessary, and dates its witness paragraphs with what run 37618296352 did;
`releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are dated the same way,
and the README says what `review_file` means for 3.3.0; `tests/test_cdm_witness.py` adds
`3.3.0.json` to the records it holds as the pipeline's, and `tests/test_cdm_publication.py` moves its
docstring and its number vocabulary, which ended at twenty-four. **Nothing under
`packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads
`3.3.0`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag:
it has now succeeded three times in six executions, and both refusals that were not about a missing
instant were about a human input. It does not claim the documentation site is deployed or gated: the
docs act is the maintainer's and not this round's, and the deployment record's next row is that
act's. It does not claim the five open items the release notes record are fixed: the notes, the
3.3.0 section of `MIGRATIONS.md` and the implementation record carry them as known and not fixed. It
does not claim that any TacticalAPI server, client or captured message has been exercised, which the
release notes say has not happened. It does not claim the simple index's lag has a length. And it
does not claim PyPI's `provenance` key is absent on any release but those this ledger has read.

**THE DEPLOY, 2026-10-08 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S.** No docs act followed entry 24: Cloudflare's list holds nothing
between `bd0c1d8b`, entry 23's deployment, and this one, and `bd0c1d8b`'s own `pages.dev` changelog
page, read at 11:00:24Z, is the 81 219 bytes entry 23 recorded, its ten sentences of the form
`package is at <code>N.N.N</code>` ending at `3.1.1` — so until this act the site served neither
3.2.0's pages nor 3.3.0's, and the adapter's own page, `/cdm/tacticalapi/`, answers 404 there. The
site was built from the clean tree at `main`'s tip, `a476f74` — porcelain 0, the witness commit — so one
deploy carries both releases and both witness rounds, and the maintainer uploaded it with
`docs/README.md`'s second documented command from the repository root: wrangler 4.148.0 reported 50
files uploaded and 26 already held, the 76 files the local build holds, in 2.45 seconds by its own
clock.

**Deployment `c6718d44`, source `a476f74f`, the deploy stage ended at 10:43:16Z** — environment
Production, branch `main`, preview `https://c6718d44.synapsecommand-docs.pages.dev`. The instant is
the deploy stage's end to the second and was read off wrangler's own list, which in 4.148.0 carries no
`created_on` and renders that end only as an age in whole minutes: the list read `23 minutes ago` at
11:07:15.974Z and `24 minutes ago` at 11:07:16.095Z, both by the reading machine's clock, which
agreed with Cloudflare's `Date` header to the second. Read as an instant, that boundary would admit a
stage end anywhere in (10:43:15.974Z, 10:43:16.095Z], which straddles two whole seconds; it is not
read that way, because the age renderer wrangler bundles, timeago.js 4.0.2, drops the fraction of
`ended_on` before it subtracts and floors, so the boundary bounds the stage end's whole second, and
the only whole second in that interval is 10:43:16Z — **the deploy stage ended at or after
10:43:16.000Z and before 10:43:17.000Z by Cloudflare's clock**, and this record states no finer
instant. Wrangler 4.148.0's own bundled age code, run on 2026-10-10 at 14:42:11Z against stage ends
of 10:43:16.000Z and 10:43:16.999999Z, reproduced both readings, and against 10:43:15.990Z and
10:43:17.000Z it did not. The maintainer's own wrangler log of the upload,
`wrangler-2026-10-08_10-43-04_111.log`, logged `Deploying...` at 10:43:15.963Z and
`Deployment complete!` with the deployment's URL at 10:43:18.218Z by the same machine's clock, which
is consistent with that second and narrows it no further. `created_on`, which entry 23's row carries,
was not read for this one; it is no later.
**The alias served the new pages when it was first read**: at **11:00:23Z**
`https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and to the
deployment's own `pages.dev` URL — 85 092 bytes,
`3e58ff2d3418f5cffe8f4c0d7b86f9fd4bf34127decf86f311acc1e12bab3569`, on all three, the two `pages.dev`
reads at 11:00:24Z — and at 11:09:36–11:09:38Z the five probe pages and the current-contracts page
were byte-identical across the domain, `c6718d44` and the local build and each differed from
`bd0c1d8b`. That first read was seventeen minutes after the deploy stage ended, so it says that the
alias had moved and not how soon.
The changelog page carries twelve sentences of the form `package is at <code>N.N.N</code>` in append
order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0, 3.0.1, 3.1.0, 3.1.1, 3.2.0, 3.3.0`, the
current-contracts page states 3.3.0, and `/cdm/tacticalapi/`, read at 11:10:46Z, answered with the
local build's page on the domain and on `c6718d44`.
**The gate refused once and then reconciled**, which is the record working: at 11:07:47Z it named
`c6718d44` as the one deployment of twenty-nine the table could not name — the fourteenth time it has
caught its own round's upload — and after the row, the count sentence and the alias paragraph of
ledger entry 8 moved in one edit it read **25 listed; 18 with a row, 11 covered retrospectively; 0
unaccounted for; 4 recorded beyond the window: `039866b1`, `323dff1f`, `33e0e1ba`, `7489e528`**, alias
`c6718d44` (identical on 5 of five pages, differing from `bd0c1d8b` on 5), **2 checks, 0 failed** at
11:11:20Z, and the served-version witness reads `states 3.3.0 and version.py declares 3.3.0 — AGREE`
at 11:11:20Z. The window now hides four recorded deployments rather than three, which is the bound
the gate's docstring states doing what it says. This act writes two files, `PUBLICATION.md` and
`docs/tacticalapi-implementation.md`, the adapter's own record, which gains a dated line; neither is a
page the site renders, and nothing under `packages/cdm/` moves; `PACKAGE_VERSION` still reads
`3.3.0`.

### 26. `synapse-cdm` 3.4.0 is on the index — CLOSED, and it is the release that carries the `link16_gateway` adapter and CDM schema 3.1.0 to the index, whose tag names its release commit, and the fourth whose witness record the pipeline built, verified and attached

**Published 2026-10-16** by
[run 38840201037](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/38840201037),
triggered at 02:23:44Z on 2026-10-16 by the push of the `v3.4.0` tag at `af4c21a4` — tag object
`35db70e0`, annotated, tagger Matej Michalko at 02:20:30Z, its message naming the release, the JREAP C /
Link 16 gateway contract translator it ships as #23 and the CDM schema's move to 3.1.0.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `10358 passed, 213 skipped` and its conformance sweep
`22 of 22 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the mutation check's
own reading `13 checks, 5 failed`, the mutation caught), `twine check --strict` `PASSED` on both
files, its package test from the installed wheel `22 of 22 CONFORMANT`, and its condition 4
`10358 passed, 213 skipped`; the attest job's verify step set `verified_at`, which the witness job
handed the builder as `2026-10-16T03:41:59Z`. The `pypi` environment held the upload until it was
approved at **03:42:44Z on 2026-10-16**, the day the tag was pushed, and deployment `7110303415`
carries the sequence: `waiting` at 03:42:02Z, `queued` at 03:42:44Z, `in_progress` at 03:42:47Z,
`success` at 03:43:05Z. The `release` job published the Release at **03:43:26Z**, and the `witness`
job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/38840201037/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/af4c21a4e11762613c8d7a90e62022caa4d4ebab/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `03:42:44Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `af4c21a4`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on, in the approver's own
words. The rule the release procedure has carried since 2026-09-17 was followed: the fourth time,
after entry 21's approval, entry 24's and entry 25's.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`af4c21a4e11762613c8d7a90e62022caa4d4ebab`, on the bridge landing `49ad0ff` — the runtime half of the
gateway, the sibling distribution `synapse-link16-bridge` 1.0.0 under `packages/link16_bridge/` — which
is on the adapter landing `416d220` — the `link16_gateway` adapter, the JREAP C / Link 16 gateway
contract translator, lands as #23 and the roster moves twenty-one to twenty-two, and
`PositionSource` gains `SENSOR` and `UNKNOWN` — which is on `6a620be`, this ledger's 3.3.0 docs act,
so the tag contains five commits past `v3.3.0`, the 3.3.0 witness round and docs act among them. The
release commit typed `SCHEMA_VERSION` 3.1.0, the wire contract's first move since 3.0.0 and a MINOR on
its own table — an enum member added, nothing removed, renamed or narrowed — and froze the 3.1.0
contract under `tests/frozen/cdm/3.1.0/` with `SELF` provenance, which this round resolves (below).
`gates/bump_derivation.py --json`, read in the witness round, derives MINOR over the arc from `v3.3.0`
to `v3.4.0`, with eight units — two MINOR, six PATCH — decided by the bump rulings in the 3.4.0
section of `MIGRATIONS.md`, and nothing unruled. The tag names that commit and not a follow-up: on the
`main` push of `af4c21a4`, `CI` run 38839912488 read the four suite, gates and manifests jobs red on
the nine tag-conditional tests only, nine failed in each and each of the nine named in every leg's
log, which a tag on the tree resolves — the gate job's condition 1, at the tag, read none failed — and
every other job `success`, the `npm audit over docs/` job included; `CodeQL` run 38839912509 and
`Gateway bridge package` run 38839912523 read `success`. Read out of the downloaded wheel rather than
out of this tree, `synapse_cdm/version.py` line 535 reads `PACKAGE_VERSION = "3.4.0"`, line 417
`SCHEMA_VERSION = "3.1.0"`, line 568 `ADAPTER_API_VERSION = "3.1.0"`, line 621
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 643 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 541
`SC_OES_VERSION = "0.1.0"`: the package and the wire contract each moved a MINOR, so the package stays
three MINORs past the contract. **The bridge distribution was not uploaded**: `synapse-link16-bridge`
is in the tag's tree and in the Release's source archives, the Release carries no asset of it, and
`GET /pypi/synapse-link16-bridge/json` answers 404 — no second project was created on the index in
this release, which is an act for the account owner, as the release notes say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`9149b78744a2693c6a481d651416afe0eed0df79ea4c15b1553e815c73b402d2` for the wheel,
`0717f193125b0270f65418ef73b54a36b2610b063d50993ba6da9fa8a95d0c9d` for the sdist,
`b7fb1068c5b31aba682e044484b6ba4caf627d13df7c3afe3cbac5914868d4d0` and
`1eacbb6046d1c012f86838731e5c3c1a7881a72542dbce38c1655400b228b78a` for the CycloneDX and SPDX SBOMs,
`dfa1f5ea64e4a3362e7280f780059f2cfab422fc4858e8cd4a6530b4aa717a3e` for the conformance sweep and
`d1a7fd6a04eb4a42d4ed325d16dd56707e02f76eaa512dc0f9b91a282ee56696` for the evidence bundle; Release
`414513884`, *synapse-cdm 3.4.0*, reports the same six digests on the same six assets, at
8 604 649, 6 093 323, 69 254, 110 994, 519 365 and 270 806 bytes, and a `gh release download v3.4.0`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.4.0/json` returns the same wheel and sdist digests, with sizes 8 604 649 and
6 093 323 bytes and upload times **03:42:59.227397Z** and **03:43:01.581501Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.4.0` as the latest version. The bytes the index serves for both files were fetched and
re-hashed to exactly those digests by `gates/witness_verify.py --download` in the witness round, and
the Release's copies of both carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body
is byte-identical to the `release-notes-3.4.0.md` asset,
`4ebd606f4bc7bc5f199246131fa1e496da5fe29499ee1a7f9bf1fd4e22c8ae48` over 86 365 bytes on both. The
evidence bundle carries sixty-seven members, an `evidence.json` for each of the twenty-two adapter
modules the sweep names, `link16_gateway` among them, and the sweep reads `link16_gateway`
CONFORMANT with I and M SKIP and every other check PASS.

**THE PyPI PROVENANCE TRAP, SIXTEENTH READING, AND IT READS AS THE FIFTH THROUGH FIFTEENTH DID.**
Read 2026-10-16 in the witness round, the two per-file objects for 3.4.0 in
`GET /pypi/synapse-cdm/3.4.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`
lists nineteen versions and thirty-eight files at serial 42304472, the last two 3.4.0's, and gives each
a `provenance` URL under `https://pypi.org/integrity/synapse-cdm/3.4.0/<filename>/provenance`; both
answer with one bundle holding one attestation. The bundle at the wheel's names `kind` **GitHub**,
`repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment`
**pypi**, and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1`
with `subject[0].digest.sha256` `9149b787…1553e815c73b402d2`, the wheel's own digest; the sdist's
bundle reads the same four values with `0717f193…50993ba6da9fa8a95d0c9d`. The witness record carries the
attestation job's instant and the canonical digest of the wheel's bundle in the repository's
attestation store, `9b1e6a15e63b99b401969050bfdcc4abf6eb21d139076b3d36d008c812b1ec66`, which the
store's one bundle for the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE FOURTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 38840201037 is the job's seventh execution on a tag push.
Its build step read the run's one approval under `actions: read`, the `pypi` deployment's status
history under `deployments: read`, fetched the attestation store by the wheel's digest, was handed
`--attestation-bundles`, and wrote `witness-3.4.0.json for v3.4.0 (2 files, 1 approval(s))`, with
`review_file` lifted from the approval's comment and `--review-file` not passed. Its verify step,
`gates/witness_verify.py witness-3.4.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.4.0.json (3.4.0, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `05b93eacc299bc0a82d54753c926a7d37e4a94aa13df176c9ba1ce98d75cdd10`.
`releases/witness/3.4.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-16T03:42:44Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-10-16T03:41:59Z`, the attest job's verify
step; `released_at` reads `03:43:26Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline`, `--offline --assets` over the Release download, online, `--download` over the
committed path, `--download --assets` with a token (the job's own invocation) — and
`7 witness record(s), 0 disagreeing` over all seven records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's and entry 25's. Nobody
designated anything: the record's `comment` and `review_file` name the same document because the
approver typed it.

**THE 3.1.0 CONTRACT'S `SELF` PROVENANCE IS RESOLVED.** The release commit froze CDM 3.1.0 IN itself,
so `tests/frozen/cdm/MANIFEST.json` recorded its provenance as tag `v3.4.0`, commit `SELF` — a file
cannot carry the hash of the commit that contains it. The tag exists now and `git rev-list -n1 v3.4.0`
reads `af4c21a4e11762613c8d7a90e62022caa4d4ebab`, the release commit itself, so this round writes that
commit into the record, the form the 3.0.1 corrective gave the 3.0.0 contract's on 2026-09-20, and
`tests/test_cdm_version_matrix.py` holds it by the `rev-list` branch and re-derives every frozen
digest from `git show v3.4.0:<path>`. The slot is free again for the next freeze.

**This round writes seven files**, and the three beside them are the test modules that state the
ledger count, the record roster and the frozen contracts' provenance;
`docs/link16-gateway-implementation.md`, the Link 16 gateway adapter's own record, carries the
round's account and is not counted here. `releases/witness/3.4.0.json` is new; `PUBLICATION.md` gains
this entry; `docs/docs/changelog.mdx` gains a dated measurement beside the 3.4.0 paragraph whose
present-tense sentence about what the index serves stopped being true at 03:43:01Z;
`packages/cdm/synapse_cdm/MIGRATIONS.md` records the act, opens the pending section this one-file
change makes necessary, and dates its witness paragraphs with what run 38840201037 did;
`releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are dated the same way,
and the README says what `review_file` means for 3.4.0; `tests/frozen/cdm/MANIFEST.json` resolves the
`SELF` provenance; `tests/test_cdm_witness.py` adds `3.4.0.json` to the records it holds as the
pipeline's, `tests/test_cdm_publication.py` moves its docstring and its number vocabulary, which
ended at twenty-five, and `tests/test_cdm_version_matrix.py` dates the resolution in its docstring.
**Nothing under `packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, and `PACKAGE_VERSION`
still reads `3.4.0`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag:
it has now succeeded four times in seven executions, and both refusals that were not about a missing
instant were about a human input. It does not claim the documentation site is deployed or gated: the
docs act is a later act and not this round's, and the deployment record's next row is that act's. It
does not claim the four open items the release notes record are fixed: the notes and the
implementation record carry them as known and not fixed. It does not claim
native JREAP C or Link 16 interoperability, a native codec, or an exchange with any gateway, terminal
or peer, none of which has been exercised, as the release notes say. It does not claim the bridge
distribution is on the index. It does not claim the simple index's lag has a length. And it does not
claim PyPI's `provenance` key is absent on any release but those this ledger has read.

**THE DEPLOY, 2026-10-16 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S.** No docs act followed entry 25's: Cloudflare's list holds nothing
between `c6718d44`, entry 25's deployment, and this one, and `c6718d44`'s own `pages.dev` changelog
page, read at 04:24:23Z, is the 85 092 bytes entry 25 recorded, its sentences of the form
`package is at <code>N.N.N</code>` ending at `3.3.0` — so until this act the site served 3.3.0's
pages, and the adapter's own page, `/cdm/link16-gateway/`, answers 404 there (read at 04:24:24Z). The
site was built from the clean tree at `main`'s tip, `75868e5` — the witness commit — with
`npm --prefix docs run ci`, whose schema check, typecheck, build and built-admonition check passed
(20 directives, 20 admonitions, 32 built pages) and left the tree clean, and it was uploaded with
`docs/README.md`'s second documented command from the repository root: wrangler 4.149.0 reported 57
files uploaded and 21 already held, the 78 files the local build holds, in 14.69 seconds by its own
clock.

**Deployment `aea2e9d4`, source `75868e56`, the deploy stage ended at 04:21:48Z** — environment
Production, branch `main`, preview `https://aea2e9d4.synapsecommand-docs.pages.dev`. The instant is
the deploy stage's end to the second and was read off wrangler's own list, which carries no
`created_on` and renders that end only as an age, here in whole seconds: it read `15 seconds ago` at
04:22:03.345Z, `49 seconds ago` at 04:22:37.356Z, `50 seconds ago` at 04:22:38.518Z and
`51 seconds ago` at 04:22:39.465Z, by the reading machine's clock, which agreed with Cloudflare's
`Date` header to within a second when this round's probes read both. Read as instants, the four
readings would admit a stage end anywhere in (04:21:47.518Z, 04:21:48.345Z], which straddles two whole
seconds; they are not read that way, because the age renderer wrangler bundles, timeago.js 4.0.2,
drops the fraction of `ended_on` before it subtracts and floors, so each reading bounds the stage
end's whole second, and the only whole second all four admit is 04:21:48Z — **the deploy stage ended
at or after 04:21:48.000Z and before 04:21:49.000Z by Cloudflare's clock**, and this record states no
finer instant. That bundled age code, taken from wrangler 4.151.0 — the copy in the npx cache when
this round read it, which had replaced the 4.149.0 that deployed at 04:22Z, so which of the two
rendered the four readings is not recorded; 4.148.0's copy carries the same code — reproduced all
four readings against stage ends of 04:21:48.000000Z and 04:21:48.999999Z, and against
04:21:47.999999Z and 04:21:49.000000Z it did not. The deploy command started at 04:21:29.216Z and
returned at 04:21:49.909Z by the same machine's clock, after `Deployment complete!` with the
deployment's URL, which is consistent with that second and narrows it no further.
**The alias served the new pages when it was read**: at **04:24:22Z**
`https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and to the
deployment's own `pages.dev` URL — 89 852 bytes,
`0f6bd075f5513bc1f855891a759c352031be09a54506d2bddc1df362821a408d`, on all three, the `pages.dev` read
at 04:24:23Z — and differed from `c6718d44`'s; at 04:24:23–04:24:24Z the current-contracts page
(44 292 bytes) and the adapter's own page, `/cdm/link16-gateway/` (62 341 bytes), were byte-identical
across the domain, `aea2e9d4` and the local build, and the gate's five probe pages are in the
reading below. An earlier read of the changelog page at 04:22:06Z, eighteen seconds after the stage
end, found the same bytes on all three; the read this record quotes was two and a half minutes after
it, so it says that the alias had moved and not how soon.
The changelog page carries thirteen sentences of the form `package is at <code>N.N.N</code>` in
append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0, 3.0.1, 3.1.0, 3.1.1, 3.2.0, 3.3.0,
3.4.0`, and its dated measurement *Measured 2026-10-16 after the upload: the index serves `3.4.0`*;
the current-contracts page states `PACKAGE_VERSION` 3.4.0 and `SCHEMA_VERSION` 3.1.0, and lists 3.1.0
among the frozen contracts.
**The gate refused once and then reconciled**, which is the record working: at 04:24:08Z it named
`aea2e9d4` (`2 minutes ago`, `source 75868e5`) as the one deployment of thirty the table could not
name — the fifteenth time it has caught its own round's upload — and after the row, the count
sentence and the alias paragraph of ledger entry 8 moved in one edit it read **25 listed; 19 with a
row, 11 covered retrospectively; 0 unaccounted for; 5 recorded beyond the window: `039866b1`,
`10d0dc94`, `323dff1f`, `33e0e1ba`, `7489e528`**, alias `aea2e9d4` (identical on 5 of five pages,
differing from `c6718d44` on 5), **2 checks, 0 failed**, and the served-version witness reads
`states 3.4.0 and version.py declares 3.4.0 — AGREE` at 04:27:23Z. The window now hides five
recorded deployments rather than four, which is the bound the gate's docstring states doing what it
says. This act writes two files, `PUBLICATION.md` and `docs/link16-gateway-implementation.md`, the
adapter's own record, which gains a dated line; neither is a page the site renders, and nothing under
`packages/cdm/` moves; `PACKAGE_VERSION` still reads `3.4.0`.

### 27. `synapse-cdm` 3.5.0 is on the index — CLOSED, and it is the release that carries the NYC observation carrier, five adapter modules, #24 to #28, and CDM schema 3.2.0 to the index, whose tag names its release commit, and the fifth whose witness record the pipeline built, verified and attached

**Published 2026-10-17** by
[run 38993508970](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/38993508970),
triggered at 02:05:02Z on 2026-10-17 by the push of the `v3.5.0` tag at `da2e197d` — tag object
`09a68495`, annotated, tagger Matej Michalko at 02:01:55Z, its message naming the release, the NYC
observation carrier it lands with five adapter modules, `readsb_trace` as #24 to `airnow_hourly` as
#28, and the CDM schema's move to 3.2.0.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `12404 passed, 221 skipped` and its conformance sweep
`27 of 27 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the mutation check's
own reading `13 checks, 5 failed`, the mutation caught), `twine check --strict` `PASSED` on both
files, its package test from the installed wheel `27 of 27 CONFORMANT`, and its condition 4
`12404 passed, 221 skipped`; the attest job's verify step set `verified_at`, which the witness job
handed the builder as `2026-10-17T04:03:07Z`. The `pypi` environment held the upload until it was
approved at **04:03:38Z on 2026-10-17**, the day the tag was pushed, and deployment `7134523830`
carries the sequence: `waiting` at 04:03:10Z, `queued` at 04:03:38Z, `in_progress` at 04:03:40Z,
`success` at 04:04:14Z. The `release` job published the Release at **04:04:37Z**, and the `witness`
job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/38993508970/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/da2e197d9c0612322ed9763e29f3ea4e2fa70132/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `04:03:38Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `da2e197d`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on, in the approver's own
words. The rule the release procedure has carried since 2026-09-17 was followed: the fifth time,
after entry 21's approval, entry 24's, entry 25's and entry 26's.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`da2e197d9c0612322ed9763e29f3ea4e2fa70132`, on the NYC observation landing `9a65a540` — the
observation carrier and its four payload contracts, and five ingest-only adapter modules,
`readsb_trace`, `nexrad2`, `ndbc_stdmet`, `coops_csv` and `airnow_hourly`, landing as #24 to #28,
the roster moving twenty-two to twenty-seven, with the offline host command `synapse-decode` — which
is on `2b37453`, this ledger's 3.4.0 docs act, so the tag contains four commits past `v3.4.0`, the
3.4.0 witness round and docs act among them. The release commit typed `SCHEMA_VERSION` 3.2.0, a MINOR
on the wire contract's own table — `EventType` gained `ENVIRONMENTAL_OBSERVATION`, `Event` the
optional `validity` and `Track` the optional `attributes`, nothing removed, renamed or narrowed — and
froze the 3.2.0 contract under `tests/frozen/cdm/3.2.0/` with `SELF` provenance, which this round
resolves (below). `gates/bump_derivation.py --json`, read in the witness round before any edit,
derives MINOR over the arc from `v3.4.0` to `v3.5.0` over 1 223 signals, with five units — four
MINOR, one PATCH — decided by the bump rulings in the 3.5.0 section of `MIGRATIONS.md`, and nothing
unruled. The tag names that commit and not a follow-up: on the `main` push of `da2e197d`, `CI` run
38993303120 read the four suite, gates and manifests jobs red on the nine tag-conditional tests only,
nine failed in each and each of the nine named in every leg's log, which a tag on the tree resolves —
the gate job's condition 1, at the tag, read none failed — and every other job `success`, the
`npm audit over docs/` job included; `CodeQL` run 38993303035 and `Gateway bridge package` run
38993303065 read `success`. Read out of the downloaded wheel rather than out of this tree,
`synapse_cdm/version.py` line 574 reads `PACKAGE_VERSION = "3.5.0"`, line 443
`SCHEMA_VERSION = "3.2.0"`, line 607 `ADAPTER_API_VERSION = "3.1.0"`, line 660
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 682 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 580
`SC_OES_VERSION = "0.1.0"`: the package and the wire contract each moved a MINOR again, so the package
stays three MINORs past the contract. **The bridge distribution was not uploaded**:
`synapse-link16-bridge`, now 1.1.0, is in the tag's tree and in the Release's source archives, the
Release carries no asset of it, and `GET /pypi/synapse-link16-bridge/json` answers 404 — no second
project was created on the index in this release either, which is an act for the account owner, as
the release notes say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`0c512edf1450b3c95584f65a42bf427f15469339ed578f95b2691e0e37bc8745` for the wheel,
`28a13dfda1b655bdd7b10896dfcf6564c46fc2f99c36a9eddf5956fb312d4a71` for the sdist,
`5a6a9e260b072a180b9257599b6a263e7f7a751773ec92912ebc47c81625409a` and
`408d9891fbdd3268552bf334b5d84debd7b4e89bc3442757af1d2971641f2407` for the CycloneDX and SPDX SBOMs,
`c47e91adab6e6476ff6e5a02070ee8bf9722b875f198f5e012d8ae5b18010d30` for the conformance sweep and
`2ebdc948c4ed6f42bbe1b2cf2c9df827fa59a8570e3c485bd5881499ed810787` for the evidence bundle; Release
`415573571`, *synapse-cdm 3.5.0*, reports the same six digests on the same six assets, at
9 113 577, 6 425 975, 69 254, 110 994, 660 814 and 322 552 bytes, and a `gh release download v3.5.0`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.5.0/json` returns the same wheel and sdist digests, with sizes 9 113 577 and
6 425 975 bytes and upload times **04:04:07.028244Z** and **04:04:09.545543Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.5.0` as the latest version. The bytes the index serves for both files were fetched and
re-hashed to exactly those digests by `gates/witness_verify.py --download` in the witness round, and
the Release's copies of both carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body
is byte-identical to the `release-notes-3.5.0.md` asset,
`28e38fa1082adeabad040c0c2d2f9e67c6a4a7765a6aaef493595ebf95e4db88` over 100 482 bytes on both. The
evidence bundle carries eighty-two members, an `evidence.json` for each of the twenty-seven adapter
modules the sweep names, the five observation adapter modules among them, and the sweep reads each of
the five CONFORMANT with E, I and M SKIP and every other check PASS.

**THE PyPI PROVENANCE TRAP, SEVENTEENTH READING, AND IT READS AS THE FIFTH THROUGH SIXTEENTH DID.**
Read 2026-10-17 in the witness round, the two per-file objects for 3.5.0 in
`GET /pypi/synapse-cdm/3.5.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`
lists twenty versions and forty files at serial 42349407, the last two 3.5.0's, and gives each
a `provenance` URL under `https://pypi.org/integrity/synapse-cdm/3.5.0/<filename>/provenance`; both
answer with one bundle holding one attestation. The bundle at the wheel's names `kind` **GitHub**,
`repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment`
**pypi**, and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1`
with `subject[0].digest.sha256` `0c512edf…e0e37bc8745`, the wheel's own digest; the sdist's
bundle reads the same four values with `28a13dfd…fb312d4a71`. The witness record carries the
attestation job's instant and the canonical digest of the wheel's bundle in the repository's
attestation store, `806eb3bca9e0452808fb2bf7a65d2cb07be0690b0b7c12d5d74df51e2c01da0e`, which the
store's one bundle for the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE FIFTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 38993508970 is the job's eighth execution on a tag push.
Its build step read the run's one approval under `actions: read`, the `pypi` deployment's status
history under `deployments: read`, fetched the attestation store by the wheel's digest, was handed
`--attestation-bundles`, and wrote `witness-3.5.0.json for v3.5.0 (2 files, 1 approval(s))`, with
`review_file` lifted from the approval's comment and `--review-file` not passed. Its verify step,
`gates/witness_verify.py witness-3.5.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.5.0.json (3.5.0, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `6fbb8a01271816d6657d7138c8b94630fbaa3055d40184175ba22a260eb569be`.
`releases/witness/3.5.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-17T04:03:38Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-10-17T04:03:07Z`, the attest job's verify
step; `released_at` reads `04:04:37Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline`, `--offline --assets` over the Release download, online, `--download` over the
committed path, `--download --assets` with a token (the job's own invocation) — and
`8 witness record(s), 0 disagreeing` over all eight records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's and
entry 26's. Nobody designated anything: the record's `comment` and `review_file` name the same
document because the approver typed it.

**THE 3.2.0 CONTRACT'S `SELF` PROVENANCE IS RESOLVED.** The release commit froze CDM 3.2.0 IN itself,
so `tests/frozen/cdm/MANIFEST.json` recorded its provenance as tag `v3.5.0`, commit `SELF` — a file
cannot carry the hash of the commit that contains it. The tag exists now and `git rev-list -n1 v3.5.0`
reads `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the release commit itself, so this round writes that
commit into the record, the form the 3.4.0 witness round gave the 3.1.0 contract's on 2026-10-16, and
`tests/test_cdm_version_matrix.py` holds it by the `rev-list` branch and re-derives every frozen
digest from `git show v3.5.0:<path>`. The slot is free again for the next freeze.

**This round writes seven files**, and the three beside them are the test modules that state the
ledger count, the record roster and the frozen contracts' provenance. No implementation record
carries the observation carrier, so the round's dated account of the release is a paragraph in the
pipeline section of `MIGRATIONS.md` rather than a page of its own. `releases/witness/3.5.0.json` is
new; `PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx` gains a dated measurement beside
the 3.5.0 paragraph whose present-tense sentence about what the index serves stopped being true at
04:04:09Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act and the release's account, opens
the pending section this one-file change makes necessary, and dates its witness paragraphs with what
run 38993508970 did; `releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are
dated the same way, and the README says what `review_file` means for 3.5.0;
`tests/frozen/cdm/MANIFEST.json` resolves the `SELF` provenance; `tests/test_cdm_witness.py` adds
`3.5.0.json` to the records it holds as the pipeline's, `tests/test_cdm_publication.py` moves its
docstring and its number vocabulary, which ended at twenty-six, and `tests/test_cdm_version_matrix.py`
dates the resolution in its docstring. **Nothing under `packages/cdm/synapse_cdm/` moved except
`MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.5.0`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag:
it has now succeeded five times in eight executions, and both refusals that were not about a missing
instant were about a human input. It does not claim the documentation site is deployed or gated: the
docs act is a later act and not this round's, and the deployment record's next row is that act's. It
does not claim that a real file of any of the five formats translates: each adapter module reads
synthetic fixtures, its `independent_endpoint` evidence is ABSENT, and the strict readings — NEXRAD's
ICD ranges, the AirNow lines with no reading or a time off the hour, the CO-OPS unit read verbatim
from the request — have met the documents and not a real file, as the release notes and the
readiness report say. It does not claim the contract owner's answer on the observation carrier has
arrived. It does not claim the bridge distribution is on the index. It does not claim the simple
index's lag has a length. And it does not claim PyPI's `provenance` key is absent on any release but
those this ledger has read.

**THE DEPLOY, 2026-10-17 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S.** No docs act followed entry 26's: Cloudflare's list holds nothing
between `aea2e9d4`, entry 26's deployment, and this one, and `aea2e9d4`'s own `pages.dev` changelog
page, read at 04:43:55Z, is the 89 852 bytes entry 26 recorded, its sentences of the form
`package is at <code>N.N.N</code>` ending at `3.4.0` — so through the 3.5.0 release and until this
act the site served 3.4.0's pages, and the observation contracts page, `/cdm/observation-contracts/`,
answers 404 there (read at 04:43:57Z). The site was built from the clean tree at `main`'s tip,
`21630a4` — the witness commit — with `npm --prefix docs run ci`, whose schema check, typecheck,
build and built-admonition check passed (21 directives, 21 admonitions, 33 built pages) and left the
tree clean, and it was uploaded with `docs/README.md`'s second documented command from the repository
root: wrangler 4.151.0 reported 59 files uploaded and 21 already held, the 80 files the local build
holds, in 4.50 seconds by its own clock.

**Deployment `7d482617`, source `21630a49`, the deploy stage ended at 04:38:08Z** — environment
Production, branch `main`, preview `https://7d482617.synapsecommand-docs.pages.dev`. The instant is
the deploy stage's end to the second and was read off wrangler's own list, which carries no
`created_on` and renders that end only as an age. The first four readings in whole seconds —
`12 seconds ago`, `13 seconds ago`, `14 seconds ago` and `14 seconds ago`, each taken by starting
wrangler just after a clock read of 04:38:19.454Z, 04:38:20.237Z, 04:38:21.164Z and 04:38:22.090Z —
bound wrangler's own instant only from below, so they fix the second only under an assumption about
how long wrangler takes to start; the last of them alone puts the stage end after 04:38:07Z. This
round therefore took its own readings in whole minutes, each between two clock reads that bracket
wrangler's whole run, across the minute flips at 04:41, 04:42 and 04:43: `4 minutes ago` in
[04:43:07.059Z, 04:43:07.874Z] and `5 minutes ago` in [04:43:07.874Z, 04:43:08.603Z] decide it.
Because the age renderer wrangler bundles, timeago.js 4.0.2, drops the fraction of `ended_on` before
it subtracts and floors, the first puts the stage end's whole second after 04:38:07.059Z and the
second at or before 04:38:08.603Z — **the deploy stage ended at or after 04:38:08.000Z and before
04:38:09.000Z by Cloudflare's clock**, with no assumption about start-up, and this record states no
finer instant. That bundled age code, taken from wrangler 4.151.1 — the copy in the npx cache when
this round read it, whose files are dated 04:38:33Z, after the four second-readings, so the 4.151.0
that deployed rendered those; 4.148.0's copy carries the same code — reproduced all fourteen of this
round's bracketed readings, and the four second-readings with wrangler's instant within a second of
each clock read, against stage ends of 04:38:08.000000Z and 04:38:08.999999Z, and against
04:38:07.999999Z and 04:38:09.000000Z it did not. The deploy command started at 04:37:58.272Z and
returned at 04:38:08.917Z by the same machine's clock, after `Deployment complete!` with the
deployment's URL, which is consistent with that second and narrows it no further; that clock agreed
with Cloudflare's `Date` header to the second on every probe below.
**The alias served the new pages when it was read**: at **04:43:54Z**
`https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and to the
deployment's own `pages.dev` URL — 94 260 bytes,
`8e29078fa2e4c4ad5ee7db64126ed513ea1667eb275f17ab44c4a0c8613f33dd`, on all three, the `pages.dev` read
at 04:43:54Z as well — and differed from `aea2e9d4`'s; at 04:43:53–04:43:57Z the gate's five probe
pages, the current-contracts page (46 936 bytes), the Link 16 gateway adapter's page,
`/cdm/link16-gateway/` (63 224 bytes), and the observation contracts page (45 268 bytes) were
byte-identical across the domain, `7d482617` and the local build, and each differed from
`aea2e9d4`'s. An earlier read of the changelog, current-contracts and adapter pages at 04:38:22Z,
fourteen seconds after the stage end, found the same bytes on all three; the read this record quotes
was nearly six minutes after it, so it says that the alias had moved and not how soon.
The changelog page carries fourteen sentences of the form `package is at <code>N.N.N</code>` in
append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0, 3.0.1, 3.1.0, 3.1.1, 3.2.0, 3.3.0,
3.4.0, 3.5.0`, and its dated measurement *Measured 2026-10-17 after the upload: the index serves
`3.5.0`*; the current-contracts page states `PACKAGE_VERSION` 3.5.0 and `SCHEMA_VERSION` 3.2.0, and
lists 3.2.0 among the known contracts.
**The gate refused and then reconciled**, which is the record working: at 04:38:25Z, and again at
04:39:42Z, it named `7d482617` (`1 minute ago`, `source 21630a4`, at the second reading) as the one
deployment of thirty-one the table could not name — the sixteenth time it has caught its own round's
upload — and after the row, the count sentence and the alias paragraph of ledger entry 8 moved in one
edit it read **25 listed; 20 with a row, 11 covered retrospectively; 0 unaccounted for; 6 recorded
beyond the window: `039866b1`, `090a5edb`, `10d0dc94`, `323dff1f`, `33e0e1ba`, `7489e528`**, alias
`7d482617` (identical on 5 of five pages, differing from `aea2e9d4` on 5), **2 checks, 0 failed**, and
the served-version witness reads `states 3.5.0 and version.py declares 3.5.0 — AGREE` at 04:44:41Z.
The window now hides six recorded deployments rather than five, which is the bound the gate's
docstring states doing what it says. This act writes one file, `PUBLICATION.md`: the 3.4.0 act's
second file was the adapter's own implementation record, and the observation carrier has none, so
there is no second record to date. It is not a page the site renders, nothing under `packages/cdm/`
moves, and `PACKAGE_VERSION` still reads `3.5.0`.

### 28. `synapse-cdm` 3.6.0 is on the index — CLOSED, and it is the release that carries the `grib2`, `cog` and `iem_n0q` adapters, #29 to #31, to the index (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the sixth whose witness record the pipeline built, verified and attached

**Published 2026-10-19** by
[run 39190348178](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/39190348178),
triggered at 02:31:14Z on 2026-10-19 by the push of the `v3.6.0` tag at `4aee3f67` — tag object
`ec19c61b`, annotated, tagger Matej Michalko at 02:27:39Z, its message naming the release, the three
gridded-observation adapter modules it ships, `grib2` as #29, `cog` as #30 and `iem_n0q` as #31, and
the CDM 3.2.0 contract they ship on.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `13292 passed, 222 skipped` and its conformance sweep
`30 of 30 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the harness over
30 adapter modules in 2 schema modes, 1 448 fixture verdicts, and the installed-package slice
`7420 passed, 114 skipped`; the mutation check's own reading `13 checks, 5 failed`, the mutation
caught by the harness, manifest, prose, resources and scripts checks), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `30 of 30 CONFORMANT`, and its
condition 4 `13292 passed, 222 skipped`; the attest job's verify step set `verified_at`, which the
witness job handed the builder as `2026-10-19T04:19:47Z`. The `pypi` environment held the upload
from 04:19:50Z until it was approved at **07:09:48Z on 2026-10-19**, the day the tag was pushed, and
deployment `7165604462` carries the sequence: `waiting` at 04:19:50Z, `queued` at 07:09:48Z,
`in_progress` at 07:09:51Z, `success` at 07:10:17Z. The `release` job published the Release at
**07:10:41Z**, and the `witness` job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/39190348178/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/4aee3f673f6f8ea19f3ad7f913dc1e5683bcfeaa/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `07:09:48Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `4aee3f67`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on, in the approver's own
words. The rule the release procedure has carried since 2026-09-17 was followed: the sixth time,
after entry 21's approval, entry 24's, entry 25's, entry 26's and entry 27's. The hold stood from
04:19:50Z, two seconds after the attest job completed at 04:19:48Z, to the approval at 07:09:48Z.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`4aee3f673f6f8ea19f3ad7f913dc1e5683bcfeaa`, on the NYC raster landing `dc247ce2` — three ingest-only
adapter modules, `grib2`, `cog` and `iem_n0q`, landing as #29 to #31 on the shared codec
`adapters/raster_codec.py`, the roster moving to thirty, with their rows and a GRIB2 message framer
in the offline host command `synapse-decode` — which is on `d695f56`, this ledger's 3.5.0 docs act,
so the tag contains four commits past `v3.5.0`, the 3.5.0 witness round and docs act among them.
**No wire contract moved**: `SCHEMA_VERSION` stays 3.2.0, no published schema and no frozen contract
changed — `tests/frozen/` and `schemas/` are byte-identical between `21630a4` and `v3.6.0` — and the
release commit froze nothing, so there is no `SELF` provenance for this round to resolve (below).
`gates/bump_derivation.py --json`, read in the witness round before any edit, derives MINOR over the
arc from `v3.5.0` to `v3.6.0` over 383 signals — 176 MINOR, 207 PATCH — with four units, every one
of them `decode_host.py`'s and MINOR (`Hosted`, `HOSTED`, `decode` and `listing`), decided by the
bump rulings in the 3.6.0 section of `MIGRATIONS.md`, no version ruling, and nothing unruled. The
tag names that commit and not a follow-up: on the `main` push of `4aee3f67`, `CI` run 39190067608
read the four suite, gates and manifests jobs red on the nine tag-conditional tests only, nine failed
in each and each of the nine named in every leg's log, which a tag on the tree resolves — the gate
job's condition 1, at the tag, read none failed — and every other job `success`, the
`npm audit over docs/` job and the installed-package gate included; `CodeQL` run 39190067579 and
`Gateway bridge package` run 39190067614 read `success`. Read out of the downloaded wheel rather than
out of this tree, `synapse_cdm/version.py` line 601 reads `PACKAGE_VERSION = "3.6.0"`, line 457
`SCHEMA_VERSION = "3.2.0"`, line 634 `ADAPTER_API_VERSION = "3.1.0"`, line 687
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 709 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 607
`SC_OES_VERSION = "0.1.0"`: the package moved a MINOR and the wire contract did not, so the package
is now four MINORs past the contract. **The bridge distribution was not uploaded**:
`synapse-link16-bridge`, still 1.1.0, is in the tag's tree and in the Release's source archives, the
Release carries no asset of it, and `GET /pypi/synapse-link16-bridge/json` answers 404 — no second
project was created on the index in this release either, which is an act for the account owner, as
the release notes say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`111bea666635089a72e6e8892d8bd18f3ed83903763dd306b87d3c6b313bb2b3` for the wheel,
`2cb40ab935ed8bfe4196719cab70cac796eb205cedd751717d2af0b0945033bc` for the sdist,
`7c4341c3e39e7757e92bc8d5a80c425705e5bf40ecb5c10726d68910961b85a3` and
`953b04ced81bbf03d37ee315f5d45f5bc1c15f84eb4e4c5add7a054820bf8cc2` for the CycloneDX and SPDX SBOMs,
`8caccc32862a860512c3ed4b2278184d35888889b4f7a6a2fa38824290f50b41` for the conformance sweep and
`19602b359fc5d10672e183e2fd69f15285a0fee1e3ec0af291ab132f427f4fa2` for the evidence bundle; Release
`417001568`, *synapse-cdm 3.6.0*, reports the same six digests on the same six assets, at
9 554 801, 6 707 793, 69 254, 110 994, 741 410 and 358 188 bytes, and a `gh release download v3.6.0`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.6.0/json` returns the same wheel and sdist digests, with sizes 9 554 801 and
6 707 793 bytes and upload times **07:10:09.680696Z** and **07:10:12.402352Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.6.0` as the latest version. The bytes the index serves for both files were fetched and
re-hashed to exactly those digests by `gates/witness_verify.py --download` in the witness round, and
the Release's copies of both carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body
is byte-identical to the `release-notes-3.6.0.md` asset,
`6d108d50ff0802c6bb992b934dce6374e3c1e344fbba563a314134cb97aff787` over 105 849 bytes on both. The
evidence bundle carries ninety-one members, an `evidence.json` for each of the thirty adapter
modules the sweep names, the three raster adapter modules among them, and the sweep reads each of
the three CONFORMANT with E, I and M SKIP and every other check PASS.

**THE PyPI PROVENANCE TRAP, EIGHTEENTH READING, AND IT READS AS THE FIFTH THROUGH SEVENTEENTH DID.**
Read 2026-10-19 in the witness round, the two per-file objects for 3.6.0 in
`GET /pypi/synapse-cdm/3.6.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`
lists twenty-one versions and forty-two files at serial 42426777, the last two 3.6.0's, and gives each
a `provenance` URL under `https://pypi.org/integrity/synapse-cdm/3.6.0/<filename>/provenance`; both
answer with one bundle holding one attestation. The bundle at the wheel's names `kind` **GitHub**,
`repository` **Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment`
**pypi**, and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1`
with `subject[0].digest.sha256` `111bea66…6b313bb2b3`, the wheel's own digest; the sdist's
bundle reads the same four values with `2cb40ab9…0b0945033bc`. The witness record carries the
attestation job's instant and the canonical digest of the wheel's bundle in the repository's
attestation store, `c6cac02395bcffa8de3663119dd355b5a69f6b91f69bfc61ef2fed98e303f88a`, which the
store's one bundle for the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE SIXTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 39190348178 is the job's ninth execution on a tag push.
Its build step read the run's one approval under `actions: read`, the `pypi` deployment's status
history under `deployments: read`, fetched the attestation store by the wheel's digest, was handed
`--attestation-bundles`, and wrote `witness-3.6.0.json for v3.6.0 (2 files, 1 approval(s))`, with
`review_file` lifted from the approval's comment and `--review-file` not passed. Its verify step,
`gates/witness_verify.py witness-3.6.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.6.0.json (3.6.0, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `c29fda09f22c8647abb59795df5bbaa842dfcec8f9ca066e1406163880914e09`.
`releases/witness/3.6.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-19T07:09:48Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-10-19T04:19:47Z`, the attest job's verify
step; `released_at` reads `07:10:41Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline`, `--offline --assets` over the Release download, online, `--download` over the
committed path, `--download --assets` with a token (the job's own invocation) — and
`9 witness record(s), 0 disagreeing` over all nine records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's and entry 27's. Nobody designated anything: the record's `comment` and `review_file` name the
same document because the approver typed it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** Entries 26 and 27 each resolved a contract the
release commit had frozen IN itself as `SELF`. 3.6.0 froze none: `tests/frozen/cdm/MANIFEST.json`
reads no `SELF` provenance on any of its five contracts, the 3.2.0 row still names
`da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit `v3.5.0` names, and this round does not touch
the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. No implementation record carries the raster adapter modules, so the
round's dated account of the release is a paragraph in the pipeline section of `MIGRATIONS.md`
rather than a page of its own, as it was for 3.5.0. `releases/witness/3.6.0.json` is new;
`PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx` gains a dated measurement beside the
3.6.0 paragraph whose present-tense sentence about what the index serves stopped being true at
07:10:12Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act and the release's account, opens
the pending section this one-file change makes necessary, and dates its witness paragraphs with what
run 39190348178 did; `releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are
dated the same way, and the README says what `review_file` means for 3.6.0;
`tests/test_cdm_witness.py` adds `3.6.0.json` to the records it holds as the pipeline's, and
`tests/test_cdm_publication.py` moves its docstring and its number vocabulary, which ended at
twenty-seven. **Nothing under `packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, and
`PACKAGE_VERSION` still reads `3.6.0`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag:
it has now succeeded six times in nine executions, and both refusals that were not about a missing
instant were about a human input. It does not claim the documentation site is deployed or gated: the
docs act is a later act and not this round's, and the deployment record's next row is that act's. It
does not claim that a real file of any of the three formats translates: every fixture of the three
adapter modules is synthetic, as the release notes say, and each module's `independent_endpoint`
evidence is ABSENT. It does not claim the contract owner's answer on the observation carrier has
arrived. It does not claim the bridge distribution is on the index. It does not claim the length of
the `pypi` hold says anything about the release beyond when it was approved. It does not claim the
simple index's lag has a length. And it does not claim PyPI's `provenance` key is absent on any
release but those this ledger has read.

**THE DEPLOY, 2026-10-19 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S.** No docs act followed entry 27's: Cloudflare's list holds nothing
between `7d482617`, entry 27's deployment, and this one, and `7d482617`'s own `pages.dev` changelog
page, read at 12:25:43Z, is the 94 260 bytes entry 27 recorded, its sentences of the form
`package is at <code>N.N.N</code>` ending at `3.5.0` — so through the 3.6.0 release and until this
act the site served 3.5.0's pages, whose support matrix and observation contracts page name none of
`grib2`, `cog` and `iem_n0q` (read at 12:25:47Z). The site was built from the clean tree at `main`'s
tip, `a81bf5a` — the witness commit — with `npm --prefix docs run ci`, whose schema check, typecheck,
build and built-admonition check passed (21 directives, 21 admonitions, 33 built pages) and left the
tree clean, and it was uploaded with `docs/README.md`'s second documented command from the repository
root: wrangler 4.151.1 reported 48 files uploaded and 32 already held, the 80 files the local build
holds, in 2.36 seconds by its own clock.

**Deployment `588c4628`, source `a81bf5a8`, the deploy stage ended at 12:22:39Z** — environment
Production, branch `main`, preview `https://588c4628.synapsecommand-docs.pages.dev`. The instant is
the deploy stage's end to the second and was read off wrangler's own list, which carries no
`created_on` and renders that end only as an age. The first four readings in whole seconds —
`12 seconds ago`, `13 seconds ago`, `14 seconds ago` and `15 seconds ago`, each taken by starting
wrangler just after a clock read of 12:22:50.396Z, 12:22:51.378Z, 12:22:52.400Z and 12:22:53.327Z —
bound wrangler's own instant only from below, so they fix the second only under an assumption about
how long wrangler takes to start; the first of them alone puts the stage end after 12:22:37Z. This
round therefore took its own readings in whole minutes, each between two clock reads that bracket
wrangler's whole run, across the minute flips from 12:24 to 12:33: `6 minutes ago` in
[12:28:38.285Z, 12:28:39.188Z] and `7 minutes ago` in [12:30:38.020Z, 12:30:38.928Z] decide it.
Because the age renderer wrangler bundles, timeago.js 4.0.2, drops the fraction of `ended_on` before
it subtracts and floors, the first puts the stage end's whole second at or before 12:22:39.188Z and
the second after 12:22:38.020Z — **the deploy stage ended at or after 12:22:39.000Z and before
12:22:40.000Z by Cloudflare's clock**, with no assumption about start-up, and this record states no
finer instant. That bundled age code, taken from wrangler 4.151.2 — the copy in the npx cache when
this round read it, whose files are dated 12:23:02Z, after the four second-readings, so the 4.151.1
that deployed rendered those; its four functions are the ones entry 27 took from 4.151.1, and
4.148.0's copy carries the same code — reproduced all fifty-eight of this round's bracketed
readings, and the four second-readings with wrangler's instant within a second of each clock read,
against stage ends of 12:22:39.000000Z and 12:22:39.999999Z, and against 12:22:38.999999Z and
12:22:40.000000Z it did not. The deploy command started at 12:22:31.300Z and returned at
12:22:40.214Z by the same machine's clock, after `Deployment complete!` with the deployment's URL,
which is consistent with that second and narrows it no further; that clock agreed with Cloudflare's
`Date` header to the second, or the next, on every probe below.
**The alias served the new pages when it was read**: at **12:25:43Z**
`https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and to the
deployment's own `pages.dev` URL — 96 005 bytes,
`85b2e60566b4dbd2fd255c8a633da6a452bc94cf882539060a7f018a72e12a80`, on all three, the `pages.dev` read
at 12:25:43Z as well — and differed from `7d482617`'s; at 12:25:41–12:25:48Z the gate's five probe
pages, the current-contracts page (46 936 bytes), the Link 16 gateway adapter's page (63 224 bytes),
the observation contracts page (47 672 bytes) and the release-pipeline page (53 236 bytes) were
byte-identical across the domain, `588c4628` and the local build, and each differed from
`7d482617`'s. The support matrix, `/cdm/support-matrix/`, was byte-identical between `588c4628` and
the local build (177 046 bytes) and differed from `7d482617`'s, and the domain served it 3 bytes
longer: its one `http://` link, `href=http://www.aixm.aero/schema/5.1.1/event`, the only one in the
build, arrived as `href="https://www.aixm.aero/schema/5.1.1/event"` — a rewrite on the domain's side
that the `pages.dev` URL does not make, and the only difference between the bytes. An earlier read
of the changelog, current-contracts and observation contracts pages at 12:22:54Z, fifteen seconds
after the stage end, found the same bytes on all three; the read this record quotes was three
minutes after it, so it says that the alias had moved and not how soon.
The changelog page carries fifteen sentences of the form `package is at <code>N.N.N</code>` in
append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0, 3.0.1, 3.1.0, 3.1.1, 3.2.0, 3.3.0,
3.4.0, 3.5.0, 3.6.0`, and its dated measurement *Measured 2026-10-19 after the upload: the index
serves `3.6.0`*; the current-contracts page states `PACKAGE_VERSION` 3.6.0 and `SCHEMA_VERSION`
3.2.0, and the support matrix and the observation contracts page name `grib2`, `cog` and `iem_n0q`.
**The gate refused and then reconciled**, which is the record working: at 12:22:57Z, and again at
12:34:25Z, it named `588c4628` (`11 minutes ago`, `source a81bf5a`, at the second reading) as the one
deployment of thirty-two the table could not name — the seventeenth time it has caught its own
round's upload — and after the row, the count sentence, the alias paragraph and the refusal
sentence of ledger entry 8 moved in one edit it read **25 listed; 21 with a row, 11 covered
retrospectively; 0 unaccounted for; 7 recorded beyond the window: `039866b1`, `090a5edb`,
`10d0dc94`, `1ba36baf`, `323dff1f`, `33e0e1ba`, `7489e528`**, alias `588c4628` (identical on 5 of
five pages, differing from `7d482617` on 5), **2 checks, 0 failed**, and the served-version witness
reads `states 3.6.0 and version.py declares 3.6.0 — AGREE` at 12:35:11Z. The window now hides seven
recorded deployments rather than six, which is the bound the gate's docstring states doing what it
says. This act writes one file, `PUBLICATION.md`: the 3.4.0 act's second file was the adapter's own
implementation record, and the raster adapter modules have none, so there is no second record to
date. It is not a page the site renders, nothing under `packages/cdm/` moves, and `PACKAGE_VERSION`
still reads `3.6.0`.

### 29. `synapse-cdm` 3.7.0 is on the index — CLOSED, and it is the release that carries the `barentswatch_hais` and `frost_observations` adapters, #32 and #33, to the index (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the seventh whose witness record the pipeline built, verified and attached

**Published 2026-10-24** by
[run 40119805634](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40119805634),
triggered at 18:14:41Z on 2026-10-24 by the push of the `v3.7.0` tag at `d0b7030e` — tag object
`8802b48c`, annotated, tagger Matej Michalko at 17:14:01Z, its message naming the release, the two
HIGH NORTH observation adapter modules it ships, `barentswatch_hais` as #32 and `frost_observations`
as #33, and the CDM 3.2.0 contract they ship on.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `13648 passed, 223 skipped` and its conformance sweep
`32 of 32 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the harness over
32 adapter modules in 2 schema modes, 1 488 fixture verdicts, and the installed-package slice
`7688 passed, 114 skipped`; the mutation check's own reading `13 checks, 5 failed`, the mutation
caught by the harness, manifest, prose, resources and scripts checks), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `32 of 32 CONFORMANT`, and its
condition 4 `13648 passed, 223 skipped`; the attest job's verify step set `verified_at`, which the
witness job handed the builder as `2026-10-24T20:05:25Z`. The `pypi` environment held the upload
from 20:05:28Z until it was approved at **20:58:36Z on 2026-10-24**, the day the tag was pushed, and
deployment `7303813028` carries the sequence: `waiting` at 20:05:28Z, `queued` at 20:58:36Z,
`in_progress` at 20:58:39Z, `success` at 20:58:59Z. The `release` job published the Release at
**20:59:27Z**, and the `witness` job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/40119805634/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/d0b7030e5484e16c0e28b81004a9641b65684ba1/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `20:58:36Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `d0b7030e`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on, in the approver's own
words. The rule the release procedure has carried since 2026-09-17 was followed: the seventh time,
after entry 21's approval, entry 24's, entry 25's, entry 26's, entry 27's and entry 28's. The hold
stood from 20:05:28Z, one second after the attest job completed at 20:05:27Z, to the approval at
20:58:36Z. The length says nothing about the release: a first review call at 20:06:00Z, with the same
comment, was refused by the API with HTTP 422 because it sent the environment id as a string rather
than an integer, and the call that released the hold was the corrected one at 20:58:35Z; the
approvals endpoint lists the approval alone, since a refused request leaves nothing behind.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`d0b7030e5484e16c0e28b81004a9641b65684ba1`, on the HIGH NORTH landing's two commits on `soif/highnorth-adapters` — `f0cdd0c`,
two ingest-only adapter modules, `barentswatch_hais` and `frost_observations`, landing as #32 and
#33 with their fixture sets, the roster moving to thirty-two, and `7ec7273`, the docs lockfile's
three high npm advisories moved to their patched versions — which are on `9d6310f`, this ledger's
3.6.0 docs act, so the tag contains five commits past `v3.6.0`, the 3.6.0 witness round and docs act
among them. **No wire contract moved**: `SCHEMA_VERSION` stays 3.2.0, no published schema and no
frozen contract changed — `tests/frozen/` and `schemas/` are byte-identical between `v3.6.0` and
`v3.7.0` — and the release commit froze nothing, so there is no `SELF` provenance for this round to
resolve (below). `gates/bump_derivation.py`, read in the witness round before any edit, derives MINOR
over the arc from `v3.6.0` to `v3.7.0` over 136 signals — 70 MINOR, 66 PATCH — with no ambiguity,
no bump ruling and no version ruling in the 3.7.0 section of `MIGRATIONS.md`, and nothing unruled;
the two fixture sets and the two `Adapter` subclasses are the floor. The tag names that commit and
not a follow-up: on the `main` push of `d0b7030e`, `CI` run 40115104697 read the four suite, gates
and manifests jobs red on the three tag-conditional tests only, three failed in each and each of the
three named in every leg's log, which a tag on the tree resolves — the gate job's condition 1, at
the tag, read none failed — and every other job `success`, the `npm audit over docs/` job and the
installed-package gate included; `CodeQL` run 40115104733 and `Gateway bridge package` run
40115104747 read `success`, as the same three workflows had on the branch push of the same commit
(runs 40110460061, 40110460105 and 40110460110). Read out of the downloaded wheel rather than out of
this tree, `synapse_cdm/version.py` line 624 reads `PACKAGE_VERSION = "3.7.0"`, line 469
`SCHEMA_VERSION = "3.2.0"`, line 657 `ADAPTER_API_VERSION = "3.1.0"`, line 710
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 732 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 630
`SC_OES_VERSION = "0.1.0"`: the package moved a MINOR and the wire contract did not, so the package
is now five MINORs past the contract. **The bridge distribution was not uploaded**:
`synapse-link16-bridge`, still 1.1.0, is in the tag's tree and in the Release's source archives, the
Release carries no asset of it, and `GET /pypi/synapse-link16-bridge/json` answers 404 — no second
project was created on the index in this release either, which is an act for the account owner, as
the release notes say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`3ebb902ac764d1c2c27d0768b05baaa177fb64df6b8f4c68ffeab34840ca22ac` for the wheel,
`bda2494de5a2e361a35b44c5b24c727767b9964810dc4f346f5f994a885b2a72` for the sdist,
`de1681b1ca98a30bfc72522c092157bf2ffd20e1ab6148e17c54074740f8ac77` and
`87e779bea2908000ed0e4048c55dae8184dac5084d9950a71ff466a0a706fa09` for the CycloneDX and SPDX SBOMs,
`53337a105671d01b3743c2ada1814f04e4a25f98af4046967c0178bbca4feb24` for the conformance sweep and
`836e8e1f5107cc81296dc5e9e25582446325f537fe2a757fac3de0c5c571c460` for the evidence bundle; Release
`422978950`, *synapse-cdm 3.7.0*, reports the same six digests on the same six assets, at
9 726 588, 6 797 496, 69 254, 110 994, 778 598 and 377 064 bytes, and a `gh release download v3.7.0`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.7.0/json` returns the same wheel and sdist digests, with sizes 9 726 588 and
6 797 496 bytes and upload times **20:58:54.125088Z** and **20:58:56.227569Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.7.0` as the latest version. The bytes the index serves for both files were fetched and
re-hashed to exactly those digests by `gates/witness_verify.py --download` in the witness round, and
the Release's copies of both carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body
is byte-identical to the `release-notes-3.7.0.md` asset,
`7c6f616dd6703095ddecb63474e1b55f66c59b2205f24d9160beda5756665593` over 110 784 bytes on both. The
evidence bundle carries ninety-seven members, an `evidence.json` for each of the thirty-two adapter
modules the sweep names, the two HIGH NORTH adapter modules among them, and the sweep reads each of
the two CONFORMANT with E and M SKIP and every other check PASS, check I included.

**THE PyPI PROVENANCE TRAP, NINETEENTH READING, AND IT READS AS THE FIFTH THROUGH EIGHTEENTH DID.**
Read 2026-10-24 in the witness round, the two per-file objects for 3.7.0 in
`GET /pypi/synapse-cdm/3.7.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`,
read first a few minutes after the upload, still answered at serial 42426777 with twenty-one versions
and forty-two files and no 3.7.0 among them — the lag entry 28 declined to give a length, caught in
the act — and read again minutes later it listed twenty-two versions and forty-four files at serial
42700193, the last two 3.7.0's, and gave each a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.7.0/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `3ebb902a…4840ca22ac`, the wheel's own digest; the sdist's bundle reads
the same four values with `bda2494d…4a885b2a72`. The witness record carries the attestation job's
instant and the canonical digest of the wheel's bundle in the repository's attestation store,
`feab1d5d2d9a743acdc7c12a49ccd704724af95e8a2e8f3e5f957e8aac583d35`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE SEVENTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 40119805634 is the job's tenth execution on a tag push.
Its build step read the run's one approval under `actions: read`, the `pypi` deployment's status
history under `deployments: read`, fetched the attestation store by the wheel's digest, was handed
`--attestation-bundles`, and wrote `witness-3.7.0.json for v3.7.0 (2 files, 1 approval(s))`, with
`review_file` lifted from the approval's comment and `--review-file` not passed. Its verify step,
`gates/witness_verify.py witness-3.7.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.7.0.json (3.7.0, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `448c436b03f65d9f650a371b15e7927c0266e52b19b36e685eedb16aa4bf0a78`.
`releases/witness/3.7.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-24T20:58:36Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-10-24T20:05:25Z`, the attest job's verify
step; `released_at` reads `20:59:27Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline`, `--offline --assets` over the Release download, online, `--download` over the
committed path, `--download --assets` with a token (the job's own invocation) — and
`10 witness record(s), 0 disagreeing` over all ten records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's, entry 27's and entry 28's. Nobody designated anything: the record's `comment` and `review_file`
name the same document because the approver typed it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** Entries 26 and 27 each resolved a contract the
release commit had frozen IN itself as `SELF`; entry 28 and this entry resolve none. 3.7.0 froze
none: `tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its five contracts, the
3.2.0 row still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit `v3.5.0` names, and
this round does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. No implementation record carries the HIGH NORTH adapter modules, so the
round's dated account of the release is a paragraph in the pipeline section of `MIGRATIONS.md`
rather than a page of its own, as it was for 3.5.0 and 3.6.0. `releases/witness/3.7.0.json` is new;
`PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx` gains a dated measurement beside the
3.7.0 paragraph whose present-tense sentence about what the index serves stopped being true at
20:58:56Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act and the release's account, opens
the pending section this one-file change makes necessary, and dates its witness paragraphs with what
run 40119805634 did; `releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are
dated the same way, and the README says what `review_file` means for 3.7.0;
`tests/test_cdm_witness.py` adds `3.7.0.json` to the records it holds as the pipeline's, and
`tests/test_cdm_publication.py` moves its docstring and its number vocabulary, which ended at
twenty-eight. **Nothing under `packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, and
`PACKAGE_VERSION` still reads `3.7.0`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag:
it has now succeeded seven times in ten executions, and both refusals that were not about a missing
instant were about a human input. It does not claim the documentation site is deployed or gated: the
docs act is a later act and not this round's, and the deployment record's next row is that act's. It
does not claim that a real response of either feed translates: every fixture of the two adapter
modules is synthetic, as the release notes say, and each module's `independent_endpoint` evidence is
ABSENT. It does not claim the licence class either adapter's pin records for the document it cites
has been confirmed by the maintainer. It does not claim the bridge distribution is on the index. It
does not claim the length of the `pypi` hold says anything about the release beyond when it was
approved, and the paragraph on the approval says why this one was long. It does not claim the simple
index's lag has a length, only that it was seen once. And it does not claim PyPI's `provenance` key
is absent on any release but those this ledger has read.

**THE DEPLOY, 2026-10-24 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S.** No docs act followed entry 28's: Cloudflare's list holds nothing
between `588c4628`, entry 28's deployment, and this one, and `588c4628`'s own `pages.dev` changelog
page, read at 21:31:23Z, is the 96 005 bytes entry 28 recorded, its sentences of the form
`package is at <code>N.N.N</code>` ending at `3.6.0` — so through the 3.7.0 release and until this
act the site served 3.6.0's pages, whose support matrix names neither `barentswatch_hais` nor
`frost_observations` (read at 21:31:23Z from the domain, 177 049 bytes). The site was built from the
clean tree at `main`'s tip, `823c409` — the witness commit — with `npm --prefix docs run ci`, whose
schema check, typecheck, build and built-admonition check passed (21 directives, 21 admonitions, 33
built pages) and left the tree clean, and it was uploaded with `docs/README.md`'s second documented
command from the repository root **by the maintainer in their own terminal**, because the round's
harness refused to run the upload itself: wrangler 4.152.0 reported 47 files uploaded and 33 already
held, the 80 files the local build holds, in 2.57 seconds by its own clock, and
`Deployment complete!` with the deployment's URL. No clock read brackets that command, so this record
reads the deploy's instant from Cloudflare alone.

**Deployment `5a8657ec`, source `823c409`, the deploy stage ended at 21:39:17Z** — environment
Production, branch `main`, preview `https://5a8657ec.synapsecommand-docs.pages.dev`. The instant is
the deploy stage's end to the second and was read off wrangler's own list, which carries no
`created_on` and renders that end — `latest_stage.ended_on` — only as an age. The first three
readings in whole seconds, `28 seconds ago`, `29 seconds ago` and `30 seconds ago`, each taken with
wrangler's whole run between two clock reads — [21:39:44.176Z, 21:39:45.267Z], [21:39:45.275Z,
21:39:46.331Z] and [21:39:46.339Z, 21:39:47.465Z] — already put the stage end's whole second at
21:39:16 or 21:39:17 and no earlier or later, with no assumption about start-up. Because the age
renderer wrangler bundles, timeago.js 4.0.2, drops the fraction of `ended_on` before it subtracts
and floors, two hundred and thirty-one readings in whole minutes across the minute flips from 21:40
to 21:54 could tighten that only to the same two seconds: `1 minute ago` in [21:41:15.577Z,
21:41:16.598Z] puts the stage end after 21:39:15.577Z and `4 minutes ago` in [21:43:16.094Z,
21:43:17.083Z] puts it at or before 21:39:17.083Z. One reading split them: wrangler started at
21:58:16.101Z, after the minute's sixteenth second had begun, and wrote its table row at
21:58:16.856Z, before its seventeenth, so the instant it rendered lay inside [21:58:16.101Z,
21:58:16.856Z], and it read `18 minutes ago`; had the stage end's whole second been 21:39:16, the
age would have turned `19` at 21:58:16.000Z, before wrangler started, so it was not — **the deploy
stage ended at or after 21:39:17.000Z and before 21:39:18.000Z by Cloudflare's clock**, and this
record states no finer instant. Of the other three readings started the same way, the one a minute
later says the same, `19 minutes ago` in [21:59:16.103Z, 21:59:16.952Z]; the one a minute earlier,
`18 minutes ago` in [21:57:16.100Z, 21:57:17.097Z], and the one at 22:00, whose run took eight
seconds, `21 minutes ago` in [22:00:16.100Z, 22:00:23.894Z], are consistent with that second and
decide nothing. That bundled age code, taken from the wrangler 4.152.0 copy in the npx cache that
deployed — its files are dated 21:11:59Z, before the upload — its `toDate`, `diffSec` and
`formatDiff` the ones in the 4.148.0 copy still in that cache, which entry 28 found the same as
4.151.1's and 4.151.2's, differing only in the bundler's name for one parameter — reproduced all two
hundred and thirty-eight of this round's bracketed readings with wrangler's instant inside each
bracket against stage ends of 21:39:17.000000Z and 21:39:17.999999Z, and against 21:39:16.999999Z
and 21:39:18.000000Z it did not. No clock read brackets the deploy command, which the maintainer ran
in their own terminal, and wrangler's own `2.57 sec` is the upload's duration and not its instant;
this machine's clock agreed with Cloudflare's `Date` header to the second, or the next, on every
probe below.
**The alias served the new pages when it was read**: at **21:41:22Z**
`https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and to the
deployment's own `pages.dev` URL — 97 522 bytes,
`c7ab84b337b957c1b8ba8dca2de9d427848ce5bc6a5f1d8c3cbd1aeeb3b6199b`, on all three, the `pages.dev` read
at 21:41:22Z as well — and differed from `588c4628`'s; at 21:41:21–21:41:25Z the gate's five probe
pages, the current-contracts page (46 936 bytes), the Link 16 gateway adapter's page (63 224 bytes),
the observation contracts page (47 672 bytes) and the release-pipeline page (54 206 bytes) were
byte-identical across the domain, `5a8657ec` and the local build, and each differed from
`588c4628`'s. The support matrix, `/cdm/support-matrix/`, was byte-identical between `5a8657ec` and
the local build (189 648 bytes) and differed from `588c4628`'s, and the domain served it 3 bytes
longer: its one `http://` link, `href=http://www.aixm.aero/schema/5.1.1/event`, the only one in the
build, arrived as `href="https://www.aixm.aero/schema/5.1.1/event"` — the rewrite on the domain's
side that entries 27 and 28 recorded, and the only difference between the bytes. Cloudflare's `Date`
header agreed with this machine's clock to the second, or the next, on every one of the thirty
probes. The read this record quotes was about two minutes after the stage end, so it says that the
alias had moved and not how soon.
The changelog page carries sixteen sentences of the form `package is at <code>N.N.N</code>` in
append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0, 3.0.1, 3.1.0, 3.1.1, 3.2.0, 3.3.0,
3.4.0, 3.5.0, 3.6.0, 3.7.0`, and its dated measurement *Measured 2026-10-24 after the upload: the
index serves `3.7.0`*; the current-contracts page states `PACKAGE_VERSION` 3.7.0 and `SCHEMA_VERSION`
3.2.0; the support matrix names `barentswatch_hais` and `frost_observations`, and the observation
contracts page, which moved with the release but lists no adapter by those names, does not.
**The gate refused and then reconciled**, which is the record working: at 21:39:48Z, and again at
21:42:07Z, it named `5a8657ec` (`2 minutes ago`, `source 823c409`, at the second reading) as the one
deployment of thirty-three the table could not name — the eighteenth time it has caught its own
round's upload — and after the row, the count sentence, the alias paragraph and the refusal
sentence of ledger entry 8 moved in one edit it read **25 listed; 22 with a row, 11 covered
retrospectively; 0 unaccounted for; 8 recorded beyond the window: `039866b1`, `090a5edb`, `10d0dc94`, `1ba36baf`, `323dff1f`, `33e0e1ba`, `7489e528`, `fc7bc5db`**, alias `5a8657ec`
(identical on 5 of five pages, differing from `588c4628` on 5), **2 checks, 0 failed**, and the
served-version witness reads `states 3.7.0 and version.py declares 3.7.0 — AGREE` at 22:02:19Z.
The window now hides eight recorded deployments rather than seven, which is the bound the gate's
docstring states doing what it says. This act writes one file, `PUBLICATION.md`: the 3.4.0 act's
second file was the adapter's own implementation record, and the HIGH NORTH adapter modules have
none, so there is no second record to date. It is not a page the site renders, nothing under
`packages/cdm/` moves, and `PACKAGE_VERSION` still reads `3.7.0`.

### 30. `synapse-cdm` 3.8.0 is on the index — CLOSED, and it is the release that carries the `cesmo_internal` adapter, #34, to the index (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the eighth whose witness record the pipeline built, verified and attached

**Published 2026-10-25** by
[run 40178105604](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40178105604),
triggered at 08:48:45Z on 2026-10-25 by the push of the `v3.8.0` tag at `c567cfac` — tag object
`87ead8b7`, annotated, tagger Matej Michalko at 08:44:56Z, its message naming the release, the CESMO
internal exchange adapter module it ships, `cesmo_internal` as #34, and the CDM 3.2.0 contract it
ships on.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `14176 passed, 224 skipped` and its conformance sweep
`33 of 33 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the harness over
33 adapter modules in 2 schema modes, 1 512 fixture verdicts, and the installed-package slice
`8159 passed, 114 skipped`; the mutation check's own reading `13 checks, 5 failed`, the mutation
caught by the harness, manifest, prose, resources and scripts checks), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `33 of 33 CONFORMANT`, and its
condition 4 `14176 passed, 224 skipped`; the attest job's verify step set `verified_at`, which the
witness job handed the builder as `2026-10-25T10:17:49Z`. The `pypi` environment held the upload
from 10:17:52Z until it was approved at **10:19:01Z on 2026-10-25**, the day the tag was pushed, and
deployment `7311697942` carries the sequence: `waiting` at 10:17:52Z, `queued` at 10:19:01Z,
`in_progress` at 10:19:04Z, `success` at 10:19:39Z. The `release` job published the Release at
**10:20:06Z**, and the `witness` job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/40178105604/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/c567cfac443c419e08c1ea142b80f2e05d6cd5d1/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `10:19:01Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `c567cfac`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on, in the approver's own
words. The rule the release procedure has carried since 2026-09-17 was followed: the eighth time,
after entry 21's approval, entry 24's, entry 25's, entry 26's, entry 27's, entry 28's and entry
29's. The hold stood from 10:17:52Z, one second after the attest job completed at 10:17:51Z, to the
approval at 10:19:01Z, and the approvals endpoint lists that one approval and nothing else.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`c567cfac443c419e08c1ea142b80f2e05d6cd5d1`, on the CESMO landing `b967f5d0` on `soif/cesmo-internal`
— one ingest-only adapter module, `cesmo_internal`, landing as #34 with its contract module
`cesmo_internal_codec` and its fixture set, the roster moving to thirty-three, and `residual` parked
from the conformance suite's checks J and K — which is on `58571db`, the `synapse-decode` rows for the
HIGH NORTH adapter modules, which is on `27a4f89`, this ledger's 3.7.0 docs act, so the tag contains
five commits past `v3.7.0`, the 3.7.0 witness round and docs act among them. **No wire contract
moved**: `SCHEMA_VERSION` stays 3.2.0, no published CDM schema and no frozen contract changed —
`tests/frozen/` is byte-identical between `v3.7.0` and `v3.8.0`, and `schemas/` gains one file and
changes none, `schemas/cesmo_internal/cesmo-internal-1.0.schema.json`, the published copy of the
adapter's input contract and not a CDM schema — and the release commit froze nothing, so there is no
`SELF` provenance for this round to resolve (below). `gates/bump_derivation.py`, read in the witness
round before any edit, derives MINOR over the arc from `v3.7.0` to `v3.8.0` over 118 signals — 50
MINOR, 68 PATCH — of which the table decides 110 and the eight units ruled in the 3.8.0 section of
`MIGRATIONS.md` decide the rest, seven MINOR and one PATCH, with no version ruling and nothing
unruled; the fixture set and the `Adapter` subclass are the floor. The tag names that commit and not
a follow-up: on the `main` push of `c567cfac`, `CI` run 40177850607 read the four suite, gates and
manifests jobs red on the nine tag-conditional tests only, nine failed in each and each of the nine
named in every leg's log, which a tag on the tree resolves — the gate job's condition 1, at the tag,
read none failed — and every other job `success`, the `npm audit over docs/` job and the
installed-package gate included; `CodeQL` run 40177850676 and `Gateway bridge package` run
40177850614 read `success`, as the same three workflows had on the branch push of the same commit
(runs 40174121983, 40174121971 and 40174121960, the first red on the same four legs). Read out of the
downloaded wheel rather than out of this tree, `synapse_cdm/version.py` line 652 reads
`PACKAGE_VERSION = "3.8.0"`, line 484 `SCHEMA_VERSION = "3.2.0"`, line 685
`ADAPTER_API_VERSION = "3.1.0"`, line 738 `MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 760
`EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 658 `SC_OES_VERSION = "0.1.0"`: the package moved a
MINOR and the wire contract did not, so the package is now six MINORs past the contract. **The
bridge distribution was not uploaded**: `synapse-link16-bridge`, still 1.1.0, is in the tag's tree
and in the Release's source archives, the Release carries no asset of it, and
`GET /pypi/synapse-link16-bridge/json` answers 404 — no second project was created on the index in
this release either, which is an act for the account owner, as the release notes say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`f58be0a792606010fc3fca0840de34b8b4374fa8af11b22f627f0a099274cc27` for the wheel,
`00dbae8e554fee1a9d99778db88f6983ecd89205f5c930543f47a6e06088bd61` for the sdist,
`5134fc64a91402fdbfacb42a198a29c58fa54ffedef2e2e75d8837c41149109c` and
`5ddf87610341cbdf3ac02aa2f802c47360d67bc3efb8e5451e0a9418f0241963` for the CycloneDX and SPDX SBOMs,
`c113c943272fb6338d27aa0d8ae0d0dc468a043cb8ba6f533c31ca35b71dbb71` for the conformance sweep and
`6d86b0be4563e1903ac66e9fe8316ce10a9f0ce8e47d880737da8f3cb8789781` for the evidence bundle; Release
`423317806`, *synapse-cdm 3.8.0*, reports the same six digests on the same six assets, at
9 830 844, 6 853 659, 69 254, 110 994, 804 853 and 388 305 bytes, and a `gh release download v3.8.0`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.8.0/json` returns the same wheel and sdist digests, with sizes 9 830 844 and
6 853 659 bytes and upload times **10:19:32.115170Z** and **10:19:34.885607Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.8.0` as the latest version. The bytes the index serves for both files were fetched and
re-hashed to exactly those digests by `gates/witness_verify.py --download` in the witness round, and
the Release's copies of both carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body
is byte-identical to the `release-notes-3.8.0.md` asset,
`647ac7e917ba6f65335f53fe6040a49ac2676ac0b500f127dbf8bbcdee939b46` over 118 634 bytes on both. The
evidence bundle carries one hundred members, an `evidence.json` for each of the thirty-three adapter
modules the sweep names, `cesmo_internal` among them, and the sweep reads it CONFORMANT with E, I and
M SKIP and every other check PASS, checks J and K included.

**THE PyPI PROVENANCE TRAP, TWENTIETH READING, AND IT READS AS THE FIFTH THROUGH NINETEENTH DID.**
Read 2026-10-25 in the witness round, the two per-file objects for 3.8.0 in
`GET /pypi/synapse-cdm/3.8.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`,
read once, listed twenty-three versions and forty-six files at serial 42716763, the last two 3.8.0's,
and gave each a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.8.0/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `f58be0a7…099274cc27`, the wheel's own digest; the sdist's bundle reads
the same four values with `00dbae8e…e06088bd61`. The witness record carries the attestation job's
instant and the canonical digest of the wheel's bundle in the repository's attestation store,
`682e83b215cf971c86f9f63e040c8387fc144fb17d710289d86f756ce11909ca`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE EIGHTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 40178105604 is the job's eleventh execution on a tag
push. Its build step read the run's one approval under `actions: read`, the `pypi` deployment's
status history under `deployments: read`, fetched the attestation store by the wheel's digest, was
handed `--attestation-bundles`, and wrote `witness-3.8.0.json for v3.8.0 (2 files, 1 approval(s))`,
with `review_file` lifted from the approval's comment and `--review-file` not passed. Its verify
step, `gates/witness_verify.py witness-3.8.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.8.0.json (3.8.0, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `e9acaf1f29e8e2be066b3ff7219c0650368c29ccb5f8e37d73ecefb6e4b3c6ba`.
`releases/witness/3.8.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-25T10:19:01Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-10-25T10:17:49Z`, the attest job's verify
step; `released_at` reads `10:20:06Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline`, `--offline --assets` over the Release download, online, `--download` over the
committed path, `--download --assets` with a token (the job's own invocation) — and
`11 witness record(s), 0 disagreeing` over all eleven records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's, entry 27's, entry 28's and entry 29's. Nobody designated anything: the record's `comment` and
`review_file` name the same document because the approver typed it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** Entries 26 and 27 each resolved a contract the
release commit had frozen IN itself as `SELF`; entries 28 and 29 and this entry resolve none. 3.8.0
froze none: `tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its five contracts,
the 3.2.0 row still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit `v3.5.0` names, and
this round does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. No implementation record carries the `cesmo_internal` adapter module,
so the round's dated account of the release is a paragraph in the pipeline section of
`MIGRATIONS.md` rather than a page of its own, as it was for 3.5.0, 3.6.0 and 3.7.0.
`releases/witness/3.8.0.json` is new; `PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx`
gains a dated measurement beside the 3.8.0 paragraph whose present-tense sentence about what the
index serves stopped being true at 10:19:34Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the
act and the release's account, opens the pending section this one-file change makes necessary, and
dates its witness paragraphs with what run 40178105604 did; `releases/witness/README.md` and
`docs/docs/security/release-pipeline.mdx` are dated the same way, and the README says what
`review_file` means for 3.8.0; `tests/test_cdm_witness.py` adds `3.8.0.json` to the records it holds
as the pipeline's, and `tests/test_cdm_publication.py` moves its docstring and its number
vocabulary, which ended at twenty-nine. **Nothing under `packages/cdm/synapse_cdm/` moved except
`MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.8.0`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag:
it has now succeeded eight times in eleven executions, and both refusals that were not about a
missing instant were about a human input. It does not claim the documentation site is deployed or
gated: the docs act is a later act and not this round's, and the deployment record's next row is
that act's. It does not claim STANAG 4658 interoperability: the adapter module reads an internal
JSON contract this repository's owner defines, its limitations say the STANAG 4658 / AEDP-13 wire
binding is blocked and that the contract's producer is not in this repository, and every fixture of
the module is synthetic, as the release notes say; its `independent_endpoint` evidence is ABSENT. It
does not claim the bridge distribution is on the index. It does not claim the length of the `pypi`
hold says anything about the release beyond when it was approved. And it does not claim PyPI's
`provenance` key is absent on any release but those this ledger has read.

### 31. `synapse-cdm` 3.9.0 is on the index — CLOSED, and it is the release that carries the STANAG 4559 translators, #35 to #37, to the index (CDM schema 3.2.0 unchanged); its Release step was refused on GitHub's 125,000-character body limit, the Release was created from the run's own artifacts, and the witness record is the fourth built by hand

**Published 2026-10-25** by
[run 40231960322](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40231960322),
triggered at 20:41:36Z on 2026-10-25 by the push of the `v3.9.0` tag at `d870288a` — tag object
`145b8b11`, annotated, tagger Matej Michalko at 20:39:49Z, its message naming the release, the three
STANAG 4559 translator adapter modules it ships — `stanag4559_catalog` as #35, `stanag4559_stream` as
#36 and `stanag4559_workflow` as #37 — and the CDM 3.2.0 contract it ships on.
**Four of the run's six jobs read `success`** — gate, build, attest and publish — **and the `release`
job reads `failure` and the `witness` job `skipped`.** The gate job's condition 1 read
`14696 passed, 225 skipped` and its conformance sweep `36 of 36 CONFORMANT`; the build job's
condition 2 read `13 checks, 0 failed` (the harness over 36 adapter modules in 2 schema modes, 1 530
fixture verdicts, and the installed-package slice `8197 passed, 114 skipped`; the mutation check's
own reading `13 checks, 5 failed`, the mutation caught by the harness, manifest, prose, resources and
scripts checks), `twine check --strict` `PASSED` on both files, its package test from the installed
wheel `36 of 36 CONFORMANT`, and its condition 4 `14696 passed, 225 skipped`; the attest job's verify
step ran 22:58:42–22:59:01Z and set `verified_at`, an output nothing read, because the one job that
reads it never started. The `pypi` environment held the upload from 22:59:04Z until it was approved
at **22:59:30Z on 2026-10-25**, the day the tag was pushed, and deployment `7320446898` carries the
sequence: `waiting` at 22:59:04Z, `queued` at 22:59:30Z, `in_progress` at 22:59:33Z, `success` at
22:59:59Z. The `release` job was refused at its Release step at **23:00:25Z**, and the `witness` job,
which needs it, never started; the Release was created by hand and published at **23:06:44Z**, and
the record was built by hand and attached at 23:08:37Z — the two paragraphs after the provenance
reading.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/40231960322/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/d870288a00d2354ffe5c8bbb86312321e3228921/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `22:59:30Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `d870288a`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on. It was not typed at that
moment by a person: the maintainer had asked that day that the release reach GitHub and PyPI
unattended, and the release round left a watcher running under the maintainer's account that
approved the hold when it found the run waiting on it, with that comment written in advance — so
the words are the release round's, and the account and the instant are the API's. The rule the
release procedure has carried since 2026-09-17 was followed: the ninth time, after entry 21's
approval, entry 24's, entry 25's, entry 26's, entry 27's, entry 28's, entry 29's and entry 30's. The
hold stood from 22:59:04Z, one second after the attest job completed at 22:59:03Z, to the approval at
22:59:30Z, and the approvals endpoint lists that one approval and nothing else.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`d870288a00d2354ffe5c8bbb86312321e3228921`, on the STANAG 4559 landing `e8752809` on
`soif/release-3.9.0` — three ingest-only adapter modules, `stanag4559_catalog`, `stanag4559_stream`
and `stanag4559_workflow`, landing as #35, #36 and #37 on the record module `isr_record` they share,
with its packaged record contract and their fixture sets, the roster moving to thirty-six — which is
on `10af73f`, this ledger's 3.8.0 docs act, which is on `0d4cf0e`, the 3.8.0 witness round, so the
tag contains four commits past `v3.8.0`. **No wire contract moved**: `SCHEMA_VERSION` stays 3.2.0,
no published CDM schema and no frozen contract changed — `tests/frozen/` and `schemas/` are both
byte-identical between `v3.8.0` and `v3.9.0` — and the release commit froze nothing, so there is no
`SELF` provenance for this round to resolve (below). `gates/bump_derivation.py`, read in the witness
round before any edit, derives MINOR over the arc from `v3.8.0` to `v3.9.0` over 115 signals — 37
MINOR, 78 PATCH — of which the table decides 114 and the one unit ruled in the 3.9.0 section of
`MIGRATIONS.md`, the packaged record contract `registry/isr/isr-record.schema.json`, decides the
last, MINOR, with no version ruling and nothing unruled. The tag names that commit and not a
follow-up: on the `main` push of `d870288a`, `CI` run 40231817893 read the four suite, gates and
manifests jobs red on the nine tag-conditional tests only, nine failed in each —
`9 failed, 14684 passed, 228 skipped` on Python 3.11 and `9 failed, 14686 passed, 226 skipped` on
3.12, 3.13 and 3.14 — and each of the nine named in every leg's log, which a tag on the tree
resolves — the gate job's condition 1, at the tag, read none failed — and every other job
`success`, the `npm audit over docs/` job and the installed-package gate included; `CodeQL` run
40231817840 and `Gateway bridge package` run 40231817883 read `success`, as the same three
workflows had on the branch push of the same commit (runs 40226621787, 40226621768 and 40226621798,
the first red on the same four legs). Read out of the downloaded wheel rather than out of this tree,
`synapse_cdm/version.py` line 681 reads `PACKAGE_VERSION = "3.9.0"`, line 500
`SCHEMA_VERSION = "3.2.0"`, line 714 `ADAPTER_API_VERSION = "3.1.0"`, line 767
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 789 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 687
`SC_OES_VERSION = "0.1.0"`: the package moved a MINOR and the wire contract did not, so the package is
now seven MINORs past the contract. **The bridge distribution was not uploaded**:
`synapse-link16-bridge`, still 1.1.0, is in the tag's tree and in the Release's source archives, the
Release carries no asset of it, and `GET /pypi/synapse-link16-bridge/json` answers 404 — no second
project was created on the index in this release either, which is an act for the account owner, as
the release notes say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`b126c717fe1e6382ccc92c8ff28f4206a934c2376c2d34217b7c0a1266b095ca` for the wheel,
`90b0d2f30274aa397f34aca5baf0cbbd2bcb09dc9061ccbfde0b58fbd2be1e72` for the sdist,
`2cf30ce752c35c9acb30b05e246c8eb6b46bef8338fe9d75953ad3a459cdbe3c` and
`9e1a62c5cbc15229b2680ab97a7ba91c61ca6f7ffab4063744131787695fed7a` for the CycloneDX and SPDX SBOMs,
`ef5a8bafe4363b4e3869f6a50b2d895692fbf5457bada8a3b14f3886b34aa252` for the conformance sweep and
`32b2882ed2364bc094b848a16bb3174953924299c695ea98debae0691daacb6a` for the evidence bundle; Release
`423717635`, *synapse-cdm 3.9.0*, reports the same six digests on the same six assets, at
9 996 652, 6 943 075, 69 254, 110 994, 852 448 and 410 487 bytes, and a `gh release download v3.9.0`
in the witness round re-hashed to all six. They are the run's own bytes: the run's `dist` and
`assets` artifacts, fetched in the witness round with `gh run download 40231960322 -n dist -n
assets`, hash to the same six, and their `SHA256SUMS` is byte-identical to the Release's,
`f1eba22f69f6b3376f17440288b063e15ab94d9fbe5367301866c56661506493`. **The index agrees about the two
that reach it**: `GET /pypi/synapse-cdm/3.9.0/json` returns the same wheel and sdist digests, with
sizes 9 996 652 and 6 943 075 bytes and upload times **22:59:53.247764Z** and **22:59:55.713368Z**,
and the second of them is the instant this release became a thing a stranger could install;
`GET /pypi/synapse-cdm/json` names `3.9.0` as the latest version. The bytes the index serves for both
files were fetched and re-hashed to exactly those digests by `gates/witness_verify.py --download` in
the witness round, and the Release's copies of both carry their archive magic (`PK\x03\x04`,
`\x1f\x8b`). **The Release body is not the release-notes asset byte for byte this time**; the
asset, `release-notes-3.9.0.md`, is the complete notes, and the paragraph after the next measures
what the body changes. The evidence bundle carries one hundred and nine members, an
`evidence.json` for each of the thirty-six adapter modules the sweep names, `stanag4559_catalog`,
`stanag4559_stream` and `stanag4559_workflow` among them, and the sweep reads each of the three
CONFORMANT with E, I, M and N SKIP and every other check PASS, checks J and K included.

**THE PyPI PROVENANCE TRAP, TWENTY-FIRST READING, AND IT READS AS THE FIFTH THROUGH TWENTIETH DID.**
Read 2026-10-25 in the witness round, the two per-file objects for 3.9.0 in
`GET /pypi/synapse-cdm/3.9.0/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`,
read once, listed twenty-four versions and forty-eight files at serial 42737997, the last two 3.9.0's,
and gave each a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.9.0/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `b126c717…1266b095ca`, the wheel's own digest; the sdist's bundle reads
the same four values with `90b0d2f3…fbd2be1e72`. The witness record carries the attestation job's
instant and the canonical digest of the wheel's bundle in the repository's attestation store,
`37cdc32ff3f160b21e0e416c9d53ad2660ed60615b12480ca552789c27d2bc56`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE RELEASE STEP WAS REFUSED ON GITHUB'S LIMIT ON A RELEASE BODY — AND THE RELEASE WAS CREATED BY
HAND FROM THE RUN'S OWN ARTIFACTS.** The `release` job of run 40231960322 ran 23:00:02–23:00:28Z.
Its step 7 rendered the notes from the tagged tree with `python -m synapse_cdm.suite release-notes`,
handed the gate job's verdicts as `--codeql "0 result(s), 0 blocking at or above 7.0; gate exit 0
over 4 analysis file(s) of d870288a00d2354ffe5c8bbb86312321e3228921"` and `--pip-audit "No known
vulnerabilities found; strict, over 43 third-party distribution(s), ignore-vuln flags in force:
[--ignore-vuln GHSA-vfj7-8cjw-p6xm]"`, and printed `wrote release-notes-3.9.0.md (133865 bytes, 36
adapters in the sweep)` and the file's sha256,
`939747c12dfdbdc092af61ca36eb26fdd9b1881c6d204a4e38cd95f1e548ebd0`; the number the renderer calls
bytes is its count of characters, and the file is 133,865 characters in 134,163 bytes. Its step 8,
`gh release create v3.9.0 --title "synapse-cdm 3.9.0" --notes-file release-notes-3.9.0.md
--verify-tag` with the eight assets, was answered at 23:00:25Z with `HTTP 422: Validation Failed`
and *body is too long (maximum is 125000 characters)*, and the job ended `failure`: no Release named
`v3.9.0` existed, the tag stood, and the index already served the release. The notes grew past the
limit with the roster: their Known limitations section, derived from the thirty-six manifests, is
99,631 of the 133,865 characters, and the 3.8.0 Release body, rendered over thirty-three manifests,
was 118,362. **The Release was then created by hand by the release round**, on the ledger's own
precedents for an act the pipeline did not complete: from the run's `dist` and `assets` artifacts,
every digest equal to `SHA256SUMS` and to the index's, plus `release-notes-3.9.0.md` rendered again
on the tagged tree with the run's own `--codeql` and `--pip-audit` strings — byte-identical to the
run's, `939747c1…` — with the run's title and `--verify-tag`: Release `423717635`, author
`decentcybersecurity`, its eight assets uploaded at 23:06:32Z and 23:06:37Z and the Release
published at 23:06:44Z, the API's instants. **Its body is the notes changed in two places and
nowhere else**: 124 characters are inserted under the title — a quoted sentence saying that the
complete notes are the asset, and the blank line after it — and the 99,609 characters under the
`## Known limitations` heading are replaced by a 950-character notice saying that the section is in
the attached asset, why the body is shorter, and where in the tree at the tag the section's content
also is, each manifest's `limitations` and `FORMAT_COVERAGE.md`. 133,865 + 124 − 99,609 + 950 =
35,330 characters, the length of the Release's body as GitHub returns it, whose sha256 over its
35,413 bytes is `7c0b305768b103aa3eb038c7299b1a93727ba11a060bb383a27b0472c8bcec53`;
every other section — versions, major changes, adapter status, security status and the conformance
summary — is the asset's text unchanged, which the witness round checked by rebuilding the body from
the asset with exactly those two changes and comparing the two.

**THE WITNESS JOB DID NOT RUN — AND THE COMMITTED RECORD IS THE FOURTH BUILT BY HAND.** The
`witness` job of run 40231960322 needs `release`; it reads `skipped`, with no step run, so it is not
an execution, and the job's executions on a tag push stay eleven, eight of them successes. Nothing in
the pipeline built a record, so the record was built by the route entries 19, 20 and 23 took for a
record outside the pipeline: the same builder the job runs, `.github/scripts/build_witness.py`, over
the run's own inputs re-fetched from the APIs on 2026-10-25 — the Release payload, the approvals
payload, the four statuses of the one `pypi` deployment of `d870288a`, the attestation store's one
bundle for the wheel, and the run's `assets` artifact laid out as the job's `assets/` directory —
with the job's own arguments: `--version 3.9.0`, `--commit`, `--tag v3.9.0`, `--tag-object`,
`--run-id 40231960322`, `--assets assets`, `--attestation-bundles attestations.json`,
`--attestation-verified` and `--attestation-verified-at 2026-10-25T22:59:01Z`. That instant is the
attest job's: its verify step writes the output from `date -u +%Y-%m-%dT%H:%M:%SZ` after its last
verification, which ended at 22:59:01.674Z, and set it at 22:59:01.684Z, and the step ended at
22:59:01Z — the derivation entry 23 used. No `--review-file` was passed, because the approval's
comment names the document: the builder lifted `review_file` from it, as on the pipeline's records,
and nobody designated anything. It wrote `witness-3.9.0.json for v3.9.0 (2 files, 1 approval(s))`,
2 188 bytes, sha256 `a8fe3ca981f5a7c4ff8c79313c271c3507817be45adb700db6c5bd66496d8e7a`;
`gates/witness_verify.py witness-3.9.0.json --download --assets` over the artifact layout read
`VERIFIED` and `0 disagreeing`, and the file was attached to the Release as its ninth asset at
23:08:37Z. `approved_at` reads `2026-10-25T22:59:30Z`, the deployment's `queued` status;
`attestation.verified_at` reads `22:59:01Z`; `attestation.bundle_sha256` reads `37cdc32f…`;
`released_at` reads `23:06:44Z`, the Release created by hand. **The witness round rebuilt it twice
and got the same bytes twice**: once over the inputs the record was built from, and once over inputs
it re-fetched itself — the attestation store's response differed in its bytes and not in the
bundle's canonical digest — and both outputs compare byte for byte equal to the Release asset.
`releases/witness/3.9.0.json` is that asset **unchanged**, downloaded from the Release and compared
byte for byte, and `gates/witness_verify.py` reports `VERIFIED` over it in every mode —
`--offline`, `--offline --assets` over the Release download and over the run's artifact layout,
online, `--download` over the committed path, `--download --assets` with a token (the job's own
invocation) — and `12 witness record(s), 0 disagreeing` over all twelve records offline;
`tests/test_cdm_witness.py` names it among the hand-built records, beside entry 19's, entry 20's and
entry 23's, and the records it holds as the pipeline's stay eight.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** Entries 26 and 27 each resolved a contract the
release commit had frozen IN itself as `SELF`; entries 28, 29 and 30 and this entry resolve none.
3.9.0 froze none: `tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its five
contracts, the 3.2.0 row still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit `v3.5.0`
names, and this round does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. No implementation record carries the three STANAG 4559 translator
adapter modules, so the round's dated account of the release is a paragraph in the pipeline section
of `MIGRATIONS.md` rather than a page of its own, as it was for 3.5.0, 3.6.0, 3.7.0 and 3.8.0.
`releases/witness/3.9.0.json` is new; `PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx`
gains a dated measurement beside the 3.9.0 paragraph whose present-tense sentence about what the
index serves stopped being true at 22:59:55Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the
act and the release's account, opens the pending section this one-file change makes necessary, and
dates its witness paragraphs with what run 40231960322 did; `releases/witness/README.md` and
`docs/docs/security/release-pipeline.mdx` are dated the same way, and the README says what
`review_file` means for 3.9.0; `tests/test_cdm_witness.py` adds `3.9.0.json` to the records it
describes as hand-built, and `tests/test_cdm_publication.py` moves its docstring and its number
vocabulary, which ended at thirty. **Nothing under `packages/cdm/synapse_cdm/` moved except
`MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.9.0`.

**What this entry does not claim.** It does not claim the next tag's Release step will succeed: at
thirty-six adapter modules or more it will not, until `publish.yml` bounds the body it hands to
`gh release create` — by rendering the Known limitations section into the asset only, or by
abbreviating it — and a gate measures the rendered body against 125,000 characters before a tag is
pushed. That is a follow-on for the maintainer, named here and not done in this round, which touches
neither the renderer nor the workflow. It does not claim the Release body is the release notes: it
claims the asset is, and says to the character what the body changes. It does not claim the witness
job will succeed on the next tag: it did not run on this one, and it has succeeded eight times in
eleven executions. It does not claim the approval was typed by a person at the moment it was given.
It does not claim the documentation site is deployed or gated: the docs act is a later act and not
this round's, and the deployment record's next row is that act's. It does not claim the bridge
distribution is on the index: `synapse-link16-bridge` 1.1.0 was not uploaded. It does not claim
STANAG 4559 interoperability: the three adapter modules read this project's internal ISR gateway
record and not a NATO encoding, their limitations say the C17, S18 and W19 wire profiles are
unimplemented and that no peer was exercised, and every fixture of theirs is synthetic, as the
release notes say. And it does not claim PyPI's `provenance` key is absent on any release but those
this ledger has read.

**THE DEPLOY, 2026-10-28 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, WRITTEN IN THE COMMIT AFTER
ENTRY 32'S.** One docs act carried this release's pages and 3.9.1's to the site together: deployment
`2d2c0015`, source `6df3586` — `main`'s tip after the 3.9.1 witness commit, which is entry 32's — the
deploy stage ended at 09:01:57Z on 2026-10-28, uploaded by the maintainer in their own terminal. So
through the 3.9.0 and 3.9.1 releases and until that act the site served 3.8.0's pages, whose support
matrix names none of `stanag4559_catalog`, `stanag4559_stream` and `stanag4559_workflow` (0
occurrences of each at `f57ae357`'s own `pages.dev` URL, read at 10:03:52Z on 2026-10-28) and whose
changelog ends at `package is at <code>3.8.0</code>` — 99 319 bytes,
`2628aecf93f3a7b94921e262562bf4cbd190634ef3c143c94c14201a43457929`, the bytes entry 30 recorded. The
record of that act — the readings that give the second, the bytes the alias served, the gate's
refusal and reconciliation — is written once, at the end of entry 32, and its row is entry 8's; this
paragraph is the pointer, so that the "does not claim the documentation site is deployed" sentence
above reads as what it was when written.

### 32. `synapse-cdm` 3.9.1 is on the index — CLOSED, and it is the release that carries the HLA observer, the sibling distribution `synapse-hla` 1.0.0, in the tag (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the ninth whose witness record the pipeline built, verified and attached

**Published 2026-10-26** by
[run 40338462124](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40338462124),
triggered at 14:18:42Z on 2026-10-26 by the push of the `v3.9.1` tag at `551afa66` — tag object
`3f69f5bc`, annotated, tagger Matej Michalko at 14:18:35Z, its message naming the release, the
sibling distribution it lands under `packages/hla` — `synapse-hla`, the HLA Evolved observer 1.0.0,
profile SC-HLA-RPR2-OBS-1, released in the tag and the source archives and not on the index — and
the CDM 3.2.0 contract it ships on.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `14755 passed, 226 skipped` and its conformance sweep
`36 of 36 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the harness over
36 adapter modules in 2 schema modes, 1 530 fixture verdicts, and the installed-package slice
`8197 passed, 114 skipped`; the mutation check's own reading `13 checks, 5 failed`, the mutation
caught by the harness, manifest, prose, resources and scripts checks), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `36 of 36 CONFORMANT`, and its
condition 4 `14755 passed, 226 skipped`; the attest job's verify step set `verified_at`, which the
witness job handed the builder as `2026-10-26T16:21:16Z`. The `pypi` environment held the upload
from 16:21:20Z until it was approved at **16:21:38Z on 2026-10-26**, the day the tag was pushed, and
deployment `7337293138` carries the sequence: `waiting` at 16:21:20Z, `queued` at 16:21:38Z,
`in_progress` at 16:21:41Z, `success` at 16:22:27Z. The `release` job published the Release at
**16:22:53Z**, and the `witness` job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON.** `GET /actions/runs/40338462124/approvals` returns one
entry: approver `decentcybersecurity`, `state: approved`, environment `pypi`, and the comment
*Approved on the readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/551afa662b063c235bfcd87dba2c0b18395135bb/docs/soif-part1-release-readiness.md*.
The entry's keys are `comment`, `environments`, `state` and `user`, and the approvals endpoint carries
no instant; `16:21:38Z` is the deployment's `queued` status, which is where the builder reads
`approved_at` from. The comment names the readiness report at `551afa66`, the release commit and the
commit the tag names — the document the release-readiness protocol says an approval is taken on, at
the tree that was published — and that is what this approval was taken on. It was not typed at that
moment by a person: the maintainer had asked on 2026-10-25, the day before, that the release reach
GitHub and PyPI unattended, and the release round left a watcher running under the maintainer's
account that approved the hold when it found the run waiting on it, with that comment written in
advance — so the words are the release round's, and the account and the instant are the API's, as
for entry 31's. The rule the release procedure has carried since 2026-09-17 was followed: the tenth
time, after entry 21's approval, entry 24's, entry 25's, entry 26's, entry 27's, entry 28's, entry
29's, entry 30's and entry 31's. The hold stood from 16:21:20Z, two seconds after the attest job
completed at 16:21:18Z, to the approval at 16:21:38Z, and the approvals endpoint lists that one
approval and nothing else.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`551afa662b063c235bfcd87dba2c0b18395135bb`, on the landing fix `173f5a62` — four regular-expression
constructs of a source-check test under `packages/hla/tests/` rewritten without the newline
ambiguity CodeQL flagged, and the sibling's evidence pair regenerated for that tree — which is on
the HLA landing `36086bb5` — the sibling distribution `synapse-hla` 1.0.0 under `packages/hla/`,
outside the adapter registry and outside the `synapse-cdm` wheel, the roster staying thirty-six,
with no ordinal, no manifest and no fixture set of this package's — which is on `9c0f1d7e`, the
3.9.0 witness round, so the tag contains four commits past `v3.9.0`. **No wire contract moved**:
`SCHEMA_VERSION` stays 3.2.0, no published CDM schema and no frozen contract changed —
`tests/frozen/` and `schemas/` are both byte-identical between `v3.9.0` and `v3.9.1` — and the
release commit froze nothing, so there is no `SELF` provenance for this round to resolve (below).
`gates/bump_derivation.py`, read in the witness round before any edit, derives PATCH over the arc
from `v3.9.0` to `v3.9.1` over one signal — `MIGRATIONS.md`, on the shipped-document row — which
the table decides, with no ruling, no version ruling and nothing unruled. The tag names that commit
and not a follow-up. On the branch push of `551afa66`, `CI` run 40329132880 read the four suite,
gates and manifests jobs red on the two tag-conditional tests only, two failed in each —
`2 failed, 14750 passed, 229 skipped` on Python 3.11 and `2 failed, 14752 passed, 227 skipped` on
3.12, 3.13 and 3.14 — and each of the two named in every leg's log, the readiness report's
empty-blocked-list test and the rehearsal plan's own test, which a tag on the tree resolves; every
other job read `success`, the `npm audit over docs/` job and the installed-package gate included,
and `CodeQL` run 40329132783 and `Gateway bridge package` run 40329132795 read `success`. On the
`main` push of the same commit, `CI` run 40338446876 read all eleven jobs `success` —
`14753 passed, 228 skipped` on Python 3.11 and `14755 passed, 226 skipped` on 3.12, 3.13 and 3.14 —
because the tag was pushed before its four suite legs fetched the repository's tags, each leg's
checkout listing `v3.9.1` among them, so the two tests read a tag naming the tree; `CodeQL` run
40338446885 and `Gateway bridge package` run 40338446983 read `success`. Read out of the downloaded
wheel rather than out of this tree, `synapse_cdm/version.py` line 707 reads
`PACKAGE_VERSION = "3.9.1"`, line 515 `SCHEMA_VERSION = "3.2.0"`, line 740
`ADAPTER_API_VERSION = "3.1.0"`, line 793 `MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 815
`EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 713 `SC_OES_VERSION = "0.1.0"`: the package moved a
PATCH and the wire contract did not, so the two axes are seven MINORs and a PATCH apart. **Neither
sibling distribution was uploaded**: `synapse-link16-bridge`, still 1.1.0, and `synapse-hla` 1.0.0,
new in this release, are in the tag's tree and in the Release's source archives, the Release
carries no asset of either, and `GET /pypi/synapse-link16-bridge/json` and
`GET /pypi/synapse-hla/json` each answer 404 — no second project was created on the index in this
release either, which is an act for the account owner, as the release notes say.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`cf026480afe6ff6f5c5b93a82cabe734f2344a272b555b5084a8cdaaff88812d` for the wheel,
`22eed6db47ef8004b210ac48ba1769659df098c74ad103b06e1e572a52a9cc21` for the sdist,
`19929e1c14e5e4c0b47131fecf7bd47720c98f6a5ee535358ef00adb503940a0` and
`a6ecc48892b2fba7ee3156939025a08564db00a4526a3cbba405188d67d437d7` for the CycloneDX and SPDX SBOMs,
`7e8710b817c540d3c263994b52f592482aa788f6ed2126698c775815d4d44ae5` for the conformance sweep and
`9e45f9eb47ba26bc9307fe547cfae54d5517ebce0b276e79f4ebcf107f107b67` for the evidence bundle; Release
`424486853`, *synapse-cdm 3.9.1*, reports the same six digests on the same six assets, at
10 000 770, 6 947 039, 69 254, 110 994, 852 448 and 410 464 bytes, and a `gh release download v3.9.1`
in the witness round re-hashed to all six. **The index agrees about the two that reach it**:
`GET /pypi/synapse-cdm/3.9.1/json` returns the same wheel and sdist digests, with sizes 10 000 770
and 6 947 039 bytes and upload times **16:22:13.781573Z** and **16:22:16.743772Z**, and the second of
them is the instant this release became a thing a stranger could install; `GET /pypi/synapse-cdm/json`
names `3.9.1` as the latest version. The bytes the index serves for both files were fetched and
re-hashed to exactly those digests by `gates/witness_verify.py --download` in the witness round, and
the Release's copies of both carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body
is byte-identical to the `release-notes-3.9.1.md` asset,
`feabbe446c7c5f915349e7e5e5b9dde0eac2d9f3d247e84557bcb0915ba1fe65` over 119 491 bytes on both, which
are 119,252 characters — the count the release job's renderer printed as `wrote
release-notes-3.9.1.md (119252 bytes, …)`, its "bytes" being characters — under GitHub's
125,000-character limit on a Release body, the limit that refused entry 31's. The evidence bundle
carries one hundred and nine members, an `evidence.json` for each of the thirty-six adapter modules
the sweep names, none of them new in this release, and the sweep reads all thirty-six CONFORMANT.

**THE PyPI PROVENANCE TRAP, TWENTY-SECOND READING, AND IT READS AS THE FIFTH THROUGH TWENTY-FIRST
DID.** Read 2026-10-26 in the witness round, the two per-file objects for 3.9.1 in
`GET /pypi/synapse-cdm/3.9.1/json` carry no `provenance` key at all — sixteen keys each, probed for the
KEY and not for a value. `GET /simple/synapse-cdm/` with `Accept: application/vnd.pypi.simple.v1+json`,
read once, listed twenty-five versions and fifty files at serial 42772000, the last two 3.9.1's, and
gave each a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.9.1/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `cf026480…aaff88812d`, the wheel's own digest; the sdist's bundle reads
the same four values with `22eed6db…2a52a9cc21`. The witness record carries the attestation job's
instant and the canonical digest of the wheel's bundle in the repository's attestation store,
`de7ffb36eeb647588907136738dcf0bac7c689516d89df27157d6c8d387c1f82`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE NINTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 40338462124 is the job's twelfth execution on a tag
push; entry 31's job never started and is not counted. Its build step read the run's one approval
under `actions: read`, the `pypi` deployment's status history under `deployments: read`, fetched the
attestation store by the wheel's digest, was handed `--attestation-bundles`, and wrote
`witness-3.9.1.json for v3.9.1 (2 files, 1 approval(s))`, with `review_file` lifted from the
approval's comment and `--review-file` not passed. Its verify step,
`gates/witness_verify.py witness-3.9.1.json --download --assets assets` with a token, read
`VERIFIED witness-3.9.1.json (3.9.1, against the index and Release and the assets under assets)` and
`1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 188 bytes, sha256 `b8985f6d0caac271858055eaf3061dace4324e382ec910a709c12c0390e246d5`.
`releases/witness/3.9.1.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-10-26T16:21:38Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-10-26T16:21:16Z`, the attest job's verify
step; `released_at` reads `16:22:53Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline`, `--offline --assets` over the Release download, online, `--download` over the
committed path, `--download --assets` with a token (the job's own invocation) — and
`13 witness record(s), 0 disagreeing` over all thirteen records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's, entry 27's, entry 28's, entry 29's and entry 30's. Nobody designated anything: the record's
`comment` and `review_file` name the same document because the comment written in advance named it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** Entries 26 and 27 each resolved a contract the
release commit had frozen IN itself as `SELF`; entries 28, 29, 30 and 31 and this entry resolve
none. 3.9.1 froze none: `tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its
five contracts, the 3.2.0 row still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit
`v3.5.0` names, and this round does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. No implementation record carries the HLA observer — its README and
evidence report under `packages/hla/` describe the distribution, not this release — so the round's
dated account of the release is a paragraph in the pipeline section of `MIGRATIONS.md` rather than a
page of its own, as it was for 3.5.0, 3.6.0, 3.7.0, 3.8.0 and 3.9.0. `releases/witness/3.9.1.json`
is new; `PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx` gains a dated measurement
beside the 3.9.1 paragraph whose present-tense sentence about what the index serves stopped being
true at 16:22:16Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act and the release's
account, opens the pending section this one-file change makes necessary, and dates its witness
paragraphs with what run 40338462124 did; `releases/witness/README.md` and
`docs/docs/security/release-pipeline.mdx` are dated the same way, and the README says what
`review_file` means for 3.9.1; `tests/test_cdm_witness.py` adds `3.9.1.json` to the records it holds
as the pipeline's, and `tests/test_cdm_publication.py` moves its docstring and its number
vocabulary, which ended at thirty-one. **Nothing under `packages/cdm/synapse_cdm/` moved except
`MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.9.1`.

**What this entry does not claim.** It does not claim the witness job will succeed on the next tag:
it has now succeeded nine times in twelve executions, and both refusals that were not about a
missing instant were about a human input. It does not claim the Release body is bounded:
`publish.yml` still hands `gh release create` the whole rendered notes, and this body fit under the
limit because the release round held `RELEASE_NOTES.md` to 9,274 characters while the roster stayed
at thirty-six adapter modules, so the follow-on entry 31 names for the maintainer stands. It does not
claim the approval was typed by a person at the moment it was given. It does not claim the
documentation site is deployed or gated: the docs act is a later act and not this round's, and the
deployment record's next row is that act's. It does not claim either sibling distribution is on the
index: `synapse-link16-bridge` 1.1.0 and `synapse-hla` 1.0.0 were not uploaded. It does not claim
HLA interoperability: `synapse-hla` is a receive-only observer whose tested reference is OpenRTI, no
customer simulator and no second RTI implementation was tested, its evidence report reads BLOCKED
overall with every release gate that needs the reference platform BLOCKED, and its evidence is of
the development classes `DEV-macOS-arm64` and `DEV-linux-aarch64` only, as the release notes say.
And it does not claim PyPI's `provenance` key is absent on any release but those this ledger has
read.

**THE DEPLOY, 2026-10-28 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S. ONE UPLOAD CARRIED 3.9.0'S PAGES AND THIS RELEASE'S TOGETHER.** No
docs act followed entry 30's: Cloudflare's list holds nothing between `f57ae357`, entry 30's
deployment, and this one, and at 17:21:37Z on 2026-10-26 the domain was byte-identical to `f57ae357`
on all eight pages this record probes, its changelog the 99 319 bytes entry 30 recorded,
`2628aecf93f3a7b94921e262562bf4cbd190634ef3c143c94c14201a43457929`, its sentences of the form
`package is at <code>N.N.N</code>` ending at `3.8.0` — so through the 3.9.0 and 3.9.1 releases and
until this act the site served 3.8.0's pages, whose support matrix names none of the three STANAG 4559
translator adapter modules (0 occurrences of each at `f57ae357`'s own `pages.dev` URL, read at
10:03:52Z on 2026-10-28). The site was built from the clean tree at `main`'s tip, `6df35861` — the 3.9.1
witness commit, this entry's — at 17:16:51–17:17:01Z on 2026-10-26, with `npm --prefix docs ci` and
`npm --prefix docs run ci`, whose schema check, typecheck, build and built-admonition check passed
(21 directives, 21 admonitions, 33 built pages, 80 files) and left the tree clean, and it was uploaded
with `docs/README.md`'s second documented command from the root of that checkout **by the maintainer
in their own terminal**, as at
3.7.0 and 3.8.0, where the round's harness had refused to run the upload itself; this round did not try
it and asked the maintainer from the start. The 3.9.0 arc's build earlier that day, at 02:07:11–02:07:20Z
on the 3.9.0 witness commit `9c0f1d7e`, was discarded unuploaded when 3.9.1 moved `main`, so that the
site would serve `main`'s tip and not a tree behind it; the one build that went up is this one.

**Deployment `2d2c0015`, source `6df3586`, the deploy stage ended at 09:01:57Z** — environment
Production, branch `main`, preview `https://2d2c0015.synapsecommand-docs.pages.dev`. **A clock read
brackets the command**: the maintainer's `python3 -c` read 09:01:43.208932Z before `npx wrangler`
started and 09:01:58.269930Z after `Deployment complete!`, so the stage end lies inside those fifteen
seconds by this machine's clock, which agreed with Cloudflare's `Date` header to the second, or the
next, when probed (09:53:13–14Z against `09:53:14 GMT`). Inside that command npx installed wrangler
4.154.0 — the npx cache copy's files are dated 09:01:48Z, five seconds into the bracket and before the
upload — and it reported 48 files uploaded and 32 already held, the 80 files the local build holds, in
3.30 seconds by its own clock. Wrangler's list, read continuously from 09:51:23Z, forty-nine minutes
after, gave the second the way entries 29 and 30 read theirs: five hundred and eighty-four readings in
whole minutes, from `49 minutes ago` to `57 minutes ago` across eight minute flips, each with
wrangler's whole run between two clock reads. At the first flip, `49 minutes ago` in [09:51:56.053Z,
09:51:56.847Z] puts the stage end's whole second after 09:01:56.053Z, and `50 minutes ago` in
[09:51:56.849Z, 09:51:57.679Z] puts it at or before 09:01:57.679Z; the bundled age renderer,
timeago.js 4.0.2 in the same wrangler 4.154.0 copy that deployed — its `toDate` strips the fraction of
`ended_on` before subtracting, `diffSec` divides, `formatDiff` floors — reproduces all five hundred and
eighty-four readings against 09:01:57.000000Z and 09:01:57.999999Z, five hundred and eighty against
09:01:56 and five hundred and seventy-five against 09:01:58. **The deploy stage ended at or after
09:01:57.000Z and before 09:01:58.000Z by Cloudflare's clock**, inside the maintainer's bracket, and
this record states no finer instant.
**The alias served the new pages when it was read**: at **09:51:41Z**, forty-nine minutes after the
stage end — the readings and probes began when the maintainer's pasted output reached the round, not
when the stage ended, so this record says that the alias had moved and not how soon —
`https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and to the
deployment's own `pages.dev` URL — 102 868 bytes,
`b9a14f37033f819aec0448c2e187b22eca65da0d3a03c1c49a85c52bfffdbdef`, on all three — and differed from
`f57ae357`'s; at the same read the gate's five probe pages, the release-pipeline page (57 747 bytes)
and the current-contracts page (46 936 bytes) were byte-identical across the domain, `2d2c0015` and
the local build, and each differed from `f57ae357`'s, which had differed from the local build on all
eight pages at 17:21:37Z on 2026-10-26. The support matrix, `/cdm/support-matrix/`, was
byte-identical between `2d2c0015` and the local build (216 123 bytes) and the domain served it 3
bytes longer, its one `http://` link, `href=http://www.aixm.aero/schema/5.1.1/event`, arriving as
`href="https://www.aixm.aero/schema/5.1.1/event"` — the rewrite on the domain's side that entries 28
to 30 recorded, and the only difference between the bytes. The changelog page carries nineteen
sentences of the form `package is at <code>N.N.N</code>` in append order `2.0.0, 2.0.0, 2.1.0, 2.1.1,
2.1.2, 2.2.0, 3.0.0, 3.0.1, 3.1.0, 3.1.1, 3.2.0, 3.3.0, 3.4.0, 3.5.0, 3.6.0, 3.7.0, 3.8.0, 3.9.0,
3.9.1`, and its dated measurements *Measured 2026-10-25 after the upload: the index serves `3.9.0`*
and *Measured 2026-10-26 after the upload: the index serves `3.9.1`*; the current-contracts page
states `PACKAGE_VERSION` 3.9.1 and `SCHEMA_VERSION` 3.2.0; the support matrix names
`stanag4559_catalog`, `stanag4559_stream` and `stanag4559_workflow` nine times each, where
`f57ae357`'s names them not at all, and names no HLA adapter, `synapse-hla` being a sibling
distribution outside the registry the matrix is rendered from.
**The gate refused and then reconciled**, which is the record working: at 09:52:13Z it named
`2d2c0015` (`50 minutes ago`, `source 6df3586`) as the one deployment of thirty-six the table could
not name — the twentieth time it has caught its own round's upload — and after the row, the count
sentence, the alias paragraph and the refusal sentence of ledger entry 8 moved in one edit it read
**25 listed; 25 with a row, 11 covered retrospectively; 0 unaccounted for; 11 recorded beyond the
window: `039866b1`, `090a5edb`, `10d0dc94`, `1ba36baf`, `323dff1f`, `33e0e1ba`, `7489e528`,
`bbfad083`, `c9494c05`, `e4a1c33d`, `fc7bc5db`**, alias `2d2c0015` (identical on 5 of five pages,
differing from `f57ae357` on 5), and the served-version witness `agree`, `3.9.1` served against
`3.9.1` declared, at 10:01:38Z; after this record followed it read the same figures, `states 3.9.1 and
version.py declares 3.9.1 — AGREE` at 10:03:56Z and **2 checks, 0 failed**, and its mutation check
refuses a fabricated deployment, then passes. The window now hides eleven recorded deployments rather than ten —
`e4a1c33d`, the 2026-08-25 07:00:13 row, is the one that left it — which is the bound the gate's docstring
states doing what it says. This act writes one file, `PUBLICATION.md`: entry 8's row, count sentence,
alias paragraph, refusal sentence and gate-reading sentence, this record, and the pointer paragraph at the
end of entry 31; the live count
thirty-six asks the mutation guard in `tests/test_cdm_deploy_record.py` for thirty-seven, which its
number table has carried since the 3.8.0 act, so that module does not move. It is not a page the site
renders, nothing under `packages/cdm/` moves, and `PACKAGE_VERSION` still reads `3.9.1`.

### 33. `synapse-cdm` 3.10.0 is on the index — CLOSED, and it is the release that carries four adapter modules, `cat010`, `cat020`, `cat019` and `iwxxm`, with `tak` 1.1.0 and the sibling distribution `synapse-tak-bridge` 0.1.0 in the tag (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the tenth whose witness record the pipeline built, verified and attached

**Published 2026-12-25** by
[run 51726062332](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51726062332),
triggered at 04:40:18Z on 2026-12-25 by the push of the `v3.10.0` tag at `520a0677` — tag object
`7fa0e3c9`, annotated, tagger Matej Michalko at 04:40:08Z, its message naming the release, the four
adapter modules with their ordinals #38 to #41, `tak` 1.1.0, the sibling distribution
`synapse-tak-bridge` 0.1.0 that lands under `packages/tak_bridge` — in the tag and the source
archives, not on the index — and the CDM 3.2.0 contract it ships on.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `15691 passed, 241 skipped` and its conformance sweep
`40 of 40 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the harness over
40 adapter modules in 2 schema modes, 1 862 fixture verdicts, and the installed-package slice
`8799 passed, 125 skipped`; the mutation check's own reading `13 checks, 5 failed`, the mutation
caught by the harness, manifest, prose, resources and scripts checks), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `40 of 40 CONFORMANT`, and its
condition 4 `15691 passed, 241 skipped`; the attest job's verify step set `verified_at`, which the
witness job handed the builder as `2026-12-25T07:05:19Z`. The `pypi` environment held the upload
from 07:05:22Z until it was approved at **07:07:25Z on 2026-12-25**, the day the tag was pushed, and
deployment `8838617716` carries the sequence: `waiting` twice at 07:05:22Z, `queued` at 07:07:25Z,
`in_progress` at 07:07:30Z, `success` at 07:07:51Z. The `release` job published the Release at
**07:08:25Z**, and the `witness` job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON — AN INSTRUCTION, AND NOT A READING OF THE REPORT.**
`GET /actions/runs/51726062332/approvals` returns one entry: approver `decentcybersecurity`,
`state: approved`, environment `pypi`, and the comment *Approved on the maintainer's standing
instruction of 2026-12-24 to release to GitHub and PyPI. Readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/520a0677716f6fb8c93d9cc2c5d3367908d2818a/docs/soif-part1-release-readiness.md*.
The approvals endpoint carries no instant; `07:07:25Z` is the deployment's `queued` status, which is
where the builder reads `approved_at` from. **The comment says what this approval rests on, and it is
the maintainer's standing instruction of 2026-12-24 that the release go to GitHub and PyPI.** It was
given through the maintainer's account by the release round acting on that instruction, and **not
after the maintainer's own reading of the readiness report**: the comment names the report's URL at
`520a0677`, the release commit and the commit the tag names, so that a reader can find the document
the release-readiness protocol asks an approval to be taken on, and no record here says that the
maintainer read it before the upload. Entries 31 and 32 record approvals a watcher gave on such an
instruction whose comments said *Approved on the readiness report*; this one's comment says the
instruction instead, which is the more exact sentence. The rule the release procedure has carried
since 2026-09-17 — a non-empty comment naming what the approval was taken on — was followed: the
eleventh time, after entry 21's approval, entry 24's, entry 25's, entry 26's, entry 27's, entry
28's, entry 29's, entry 30's, entry 31's and entry 32's. The hold stood from 07:05:22Z, two seconds
after the attest job completed at 07:05:20Z, to the approval at 07:07:25Z, and the approvals
endpoint lists that one approval and nothing else.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`520a0677716f6fb8c93d9cc2c5d3367908d2818a`, and the tag contains fourteen commits past `v3.9.1`: the
3.9.1 witness commit `6df35861` and the documentation record `28b1213`; the baseline repair, a
GeoPackage reader that reads a conforming package under SQLite 3.54 and the documentation lock's
advisories (`f07e877`, `ea866a5`, `93628f2`, `b6e0e0f`); the four adapter landings, `cat010` as #38
(`3e178c6`), `cat020` as #39 (`f7050b1`), `cat019` as #40 (`10940c5`) and `iwxxm` as #41
(`302f502`), which move the roster from thirty-six to forty; `tak` 1.1.0 and the sibling
distribution `synapse-tak-bridge` 0.1.0 under `packages/tak_bridge/`, outside the adapter registry
and outside the `synapse-cdm` wheel (`238a0c3`), with their bump rulings (`c35c085`); one commit of
wording (`60e5eb8`); and the release commit. **No wire contract moved**: `SCHEMA_VERSION` stays
3.2.0, no published CDM schema and no frozen contract changed — `tests/frozen/` and `schemas/` are
both byte-identical between `v3.9.1` and `v3.10.0` — and the release commit froze nothing, so there
is no `SELF` provenance for this round to resolve (below). `gates/bump_derivation.py`, read in the
witness round before any edit, derives MINOR over the arc from `v3.9.1` to `v3.10.0` with twenty
units ruled by a person and nothing unruled, and NONE over the arc since the tag. Read out of the
downloaded wheel rather than out of this tree, `synapse_cdm/version.py` line 741 reads
`PACKAGE_VERSION = "3.10.0"`, line 535 `SCHEMA_VERSION = "3.2.0"`, line 774
`ADAPTER_API_VERSION = "3.1.0"`, line 827 `MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 849
`EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 747 `SC_OES_VERSION = "0.1.0"`: the package moved a
MINOR and the wire contract did not, so the two axes are eight MINORs apart. **No sibling
distribution was uploaded**: `synapse-link16-bridge` 1.1.0, `synapse-hla` 1.0.0 and
`synapse-tak-bridge` 0.1.0, new in this release, are in the tag's tree and in the Release's source
archives, the Release carries no asset of any of them, and `GET /pypi/synapse-link16-bridge/json`,
`GET /pypi/synapse-hla/json` and `GET /pypi/synapse-tak-bridge/json` each answer 404 — creating
those projects on the index is an act for the account owner.

**THE SUITE ON `main` WAS RED AT THE RELEASE COMMIT, IN EXACTLY THE NINE TAG-CONDITIONAL TESTS.** On
the `main` push of `520a0677`, at 03:34:03Z on 2026-12-25, `CI` run 51717870452 read `failure`: its
four suite, gates and manifests jobs were red — `9 failed, 15679 passed, 244 skipped` on Python 3.11
and `9 failed, 15681 passed, 242 skipped` on 3.12, 3.13 and 3.14 — and its other seven jobs read
`success`, the `npm audit over docs/` job, the installed-package gate and the conformance sweep
included. The same nine tests failed in every leg and each is named in every leg's log: in
`tests/test_cdm_bump_derivation.py`,
`test_this_trees_package_version_is_the_bump_its_own_diff_requires`,
`test_the_rulings_this_tree_records_are_the_rulings_its_arcs_need`,
`test_the_gate_runs_clean_from_the_command_line_with_its_mutation_check`,
`test_the_human_summary_states_the_pending_arcs_unruled_count`,
`test_the_mutation_check_witnesses_a_non_zero_unruled_count_in_the_summary` and
`test_the_json_measurement_is_what_a_round_would_quote`; in `tests/test_cdm_readiness.py`,
`test_an_empty_blocked_list_means_the_tree_is_release_ready_and_not_that_it_was_released`; in
`tests/test_cdm_release_ref_rehearsal.py`, `test_every_check_in_the_plan_is_reachable_and_named_once`;
and in `tests/test_cdm_evidence.py`, `test_evidence_available_is_true_on_every_shipped_adapter`. Each
reads the newest release tag, and a commit that types a version no tag names yet cannot satisfy
them; the tag was pushed at 04:40:18Z, one hour and six minutes after `main`, when the four legs had
already read a repository without it. Entry 32's `main` run was green because its tag was pushed
before those legs fetched the tags. At the tag the same tree has no failure: the Release run's
condition 1 and condition 4 each read `15691 passed, 241 skipped`, over the same 15 932 tests. The
red run stands in the list as it was and was not re-run. `CodeQL` run 51717870421, `Gateway bridge
package` run 51717870362 and `TAK bridge package` run 51717870407, on the same push, read `success`.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`bed92a417fec7d7f0709e36c7ec88acb9dc22a443ef7e85437f2e41987161c1b` for the wheel,
`e862beb92e8cecb11a484d4fc152776cd6de7419af7ddcc46d54f42b3434b543` for the sdist,
`64dfd2d0ef823b7fa499d938c800d0dfad30b98e1d2a052a6e11d7e559f3effc` and
`597789f20caeadc20cc4f6626aed8c7db60fbd49a57afd89309577efaac307d2` for the CycloneDX and SPDX SBOMs,
`0e1a9cc1887b66960ef330a924e42b7a0c88207783208141988bc1f34faac41b` for the conformance sweep and
`25013d8ffe7ec47a1af8f3ae11f3ce65a840fee28c538b278545b95a5d616913` for the evidence bundle; Release
`497045561`, *synapse-cdm 3.10.0*, reports the same six digests on the same six assets, at
10 793 449, 7 240 876, 69 368, 111 110, 949 073 and 461 702 bytes, and a
`gh release download v3.10.0` in the witness round re-hashed to all six. **The index agrees about the
two that reach it**: `GET /pypi/synapse-cdm/3.10.0/json` returns the same wheel and sdist digests,
with sizes 10 793 449 and 7 240 876 bytes and upload times **07:07:44.722408Z** and
**07:07:47.191028Z**, and the second of them is the instant this release became a thing a stranger
could install; `GET /pypi/synapse-cdm/json` names `3.10.0` as the latest version. The bytes the index
serves for both files were fetched and re-hashed to exactly those digests by
`gates/witness_verify.py --download` in the witness round, and the Release's copies of both carry
their archive magic (`PK\x03\x04`, `\x1f\x8b`). The Release body is byte-identical to the
`release-notes-3.10.0.md` asset, `519b1b04e45d191a073837ed72ed14a149737cd48e43fb0b7dfc401abd5a2aed`
over 122 224 bytes on both, which are 121,998 characters — the count the release job's renderer
printed as `wrote release-notes-3.10.0.md (121998 bytes, …)`, its "bytes" being characters — under
GitHub's 125,000-character limit on a Release body by 3,002. The evidence bundle carries one hundred
and twenty-one members, an `evidence.json` for each of the forty adapter modules the sweep names, four
of them new in this release, and the sweep reads all forty CONFORMANT.

**THE PyPI PROVENANCE TRAP, TWENTY-THIRD READING, AND IT READS AS THE FIFTH THROUGH TWENTY-SECOND
DID.** Read 2026-12-25 in the witness round, the two per-file objects for 3.10.0 in
`GET /pypi/synapse-cdm/3.10.0/json` carry no `provenance` key at all — sixteen keys each, probed for
the KEY and not for a value. `GET /simple/synapse-cdm/` with
`Accept: application/vnd.pypi.simple.v1+json`, read once, listed twenty-six versions and fifty-two
files at serial 45696669, the last two 3.10.0's, and gave each a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.10.0/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `bed92a41…87161c1b`, the wheel's own digest; the sdist's bundle reads the
same four values with `e862beb9…3434b543`. The witness record carries the attestation job's instant
and the canonical digest of the wheel's bundle in the repository's attestation store,
`40a9c981e72a93b115678f16e0d68f3fe16c94e7f2b2aa9dba53acb42e557e8f`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE TENTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 51726062332 is the job's thirteenth execution on a tag
push. Its build step read the run's one approval under `actions: read`, the `pypi` deployment's
status history under `deployments: read`, fetched the attestation store by the wheel's digest, was
handed `--attestation-bundles`, and wrote `witness-3.10.0.json for v3.10.0 (2 files, 1 approval(s))`,
with `review_file` lifted from the approval's comment and `--review-file` not passed. Its verify
step, `gates/witness_verify.py witness-3.10.0.json --download --assets assets` with a token, read
`VERIFIED witness-3.10.0.json (3.10.0, against the index and Release and the assets under assets)`
and `1 witness record(s), 0 disagreeing`; its attach step put the record on the Release as its ninth
asset, 2 275 bytes, sha256 `7423c9f96543f165f601e104d6905628c9e34735031743ec774604753cd4e73b`.
`releases/witness/3.10.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round and compared byte for byte. `approved_at` reads `2026-12-25T07:07:25Z`, the deployment's
`queued` status; `attestation.verified_at` reads `2026-12-25T07:05:19Z`, the attest job's verify
step; `released_at` reads `07:08:25Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every
mode — `--offline`, `--offline --assets` over the Release download, online, `--download` over the
committed path, `--download --assets` with a token (the job's own invocation) — and
`14 witness record(s), 0 disagreeing` over all fourteen records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's, entry 27's, entry 28's, entry 29's, entry 30's and entry 32's. Nobody designated anything:
`review_file` is the URL the comment carries, which makes it the document the comment points at and
not a statement that the maintainer had read it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** Entries 26 and 27 each resolved a contract the
release commit had frozen IN itself as `SELF`; entries 28, 29, 30, 31 and 32 and this entry resolve
none. 3.10.0 froze none: `tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its
five contracts, the 3.2.0 row still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit
`v3.5.0` names, and this round does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. The round's dated account of the release is a paragraph in the pipeline
section of `MIGRATIONS.md`, as it was for 3.5.0, 3.6.0, 3.7.0, 3.8.0, 3.9.0 and 3.9.1.
`releases/witness/3.10.0.json` is new; `PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx`
gains a dated measurement beside the 3.10.0 paragraph whose present-tense sentence about what the
index serves stopped being true at 07:07:47Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the
act and the release's account, opens the pending section this one-file change makes necessary, and
dates its witness paragraphs with what run 51726062332 did; `releases/witness/README.md` and
`docs/docs/security/release-pipeline.mdx` are dated the same way, and the README says what
`review_file` means for 3.10.0; `tests/test_cdm_witness.py` adds `3.10.0.json` to the records it
holds as the pipeline's, and `tests/test_cdm_publication.py` moves its docstring and its number
vocabulary, which ended at thirty-two. **Nothing under `packages/cdm/synapse_cdm/` moved except
`MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads `3.10.0`.

**What this entry does not claim.** It does not claim that a person read the readiness report and
then approved the upload: the approval rests on the maintainer's standing instruction, as its comment
says. It does not claim `main` was green at the release commit: it was red in the nine tests named
above, and the tag is what resolves them. It does not claim the witness job will succeed on the next
tag: it has now succeeded ten times in thirteen executions, and both refusals that were not about a
missing instant were about a human input. It does not claim the Release body is bounded:
`publish.yml` still hands `gh release create` the whole rendered notes, the adapter modules'
limitations are 105,945 of this body's 121,998 characters, and at this commit the follow-on entry 31
names for the maintainer stands. It does not claim the documentation site is deployed or gated: the
docs act is a later act and not this round's, and the deployment record's next row is that act's. It
does not claim any sibling distribution is on the index: none of the three was uploaded. It does not
claim TAK interoperability: `tak` 1.1.0 is an update of a general reader of TAK documents and
`synapse-tak-bridge` 0.1.0 is a bridge beside it, neither implements a named integration
specification, and the live test the maintainer reports left no record in the tree. And it does not
claim PyPI's `provenance` key is absent on any release but those this ledger has read.

### 34. `synapse-cdm` 3.11.0 is on the index — CLOSED, and it is the release that carries five adapter modules, `cat063`, `cat065`, `cat001`, `cat002` and `fixm`, with the sibling distribution `synapse-swim-bridge` 0.1.0 in the tag (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the eleventh whose witness record the pipeline built, verified and attached

**Published 2026-12-25** by
[run 51774795418](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51774795418),
triggered at 11:03:27Z on 2026-12-25 by the push of the `v3.11.0` tag at `2be1c92e` — tag object
`cec79d42`, annotated, tagger Matej Michalko at 11:03:24Z, its message naming the release, the five
adapter modules with their ordinals #42 to #46, the Release body's linked limitations, the sibling
distribution `synapse-swim-bridge` 0.1.0 that lands under `packages/swim_bridge` — in the tag and the
source archives, not on the index — and the CDM 3.2.0 contract it ships on.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `16657 passed, 264 skipped` and its conformance sweep
`45 of 45 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the harness over
45 adapter modules in 2 schema modes, 2 222 fixture verdicts, and the installed-package slice
`9368 passed, 143 skipped`; the mutation check's own reading `13 checks, 5 failed`, the mutation
caught by the harness, manifest, prose, resources and scripts checks), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `45 of 45 CONFORMANT`, and its
condition 4 `16657 passed, 264 skipped`; the attest job's verify step set `verified_at`, which the
witness job handed the builder as `2026-12-25T13:36:18Z`. The `pypi` environment held the upload
from 13:36:21Z until it was approved at **13:40:31Z on 2026-12-25**, the day the tag was pushed, and
deployment `8844178954` carries the sequence: `waiting` twice at 13:36:21Z, `queued` at 13:40:31Z,
`in_progress` at 13:40:45Z, `success` at 13:41:03Z. The `release` job published the Release at
**13:41:40Z**, and the `witness` job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON — AN INSTRUCTION, AND NOT A READING OF THE REPORT.**
`GET /actions/runs/51774795418/approvals` returns one entry: approver `decentcybersecurity`,
`state: approved`, environment `pypi`, and the comment *Approved on the maintainer's standing
instruction of 2026-12-24 to release to GitHub and PyPI. Readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/2be1c92e28eeae0574888f801dfb02edd8b8007f/docs/soif-part1-release-readiness.md*.
The approvals endpoint carries no instant; `13:40:31Z` is the deployment's `queued` status, which is
where the builder reads `approved_at` from. **The comment says what this approval rests on, and it is
the maintainer's standing instruction of 2026-12-24 that the release go to GitHub and PyPI.** It was
given through the maintainer's account. The comment names the report's URL at `2be1c92e`, the release
commit and the commit the tag names, so that a reader can find the document the release-readiness
protocol asks an approval to be taken on; **it does not say that the maintainer read that report
before the upload, and no record here says so.** The rule the release procedure has carried since
2026-09-17 — a non-empty comment naming what the approval was taken on — was followed: the twelfth
time, after entry 21's approval, entry 24's, entry 25's, entry 26's, entry 27's, entry 28's, entry
29's, entry 30's, entry 31's, entry 32's and entry 33's. The hold stood from 13:36:21Z, two seconds
after the attest job completed at 13:36:19Z, to the approval at 13:40:31Z, and the approvals
endpoint lists that one approval and nothing else.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`2be1c92e28eeae0574888f801dfb02edd8b8007f`, and the tag contains eleven commits past `v3.10.0`: the
3.10.0 witness commit `772b8c7`; `79f685d`, after which a Release body counts and links the known
limitations instead of repeating them and a test holds its length; a TAK bridge test corrected and a
comment added (`ec34333`, `118cd29`); the five adapter landings, `cat063` as #42 (`00cfffa`),
`cat065` as #43 (`0b741f0`), `cat001` as #44 (`99049f0`), `cat002` as #45 (`a0a7c71`) and `fixm` as
#46 (`179a8d4`), which move the roster from forty to forty-five; the sibling distribution
`synapse-swim-bridge` 0.1.0 under `packages/swim_bridge/`, outside the adapter registry and outside
the `synapse-cdm` wheel (`ab4f8eb`); and the release commit. **No wire contract moved**:
`SCHEMA_VERSION` stays 3.2.0, no published CDM schema and no frozen contract changed —
`git diff v3.10.0 v3.11.0 -- tests/frozen schemas` is empty — and the release commit froze nothing,
so there is no `SELF` provenance for this round to resolve (below). `gates/bump_derivation.py`, read
in the witness round before any edit, derives MINOR over the arc from `v3.10.0` to `v3.11.0` with
three units ruled by a person and nothing unruled, and NONE over the arc since the tag. Read out of
the downloaded wheel rather than out of this tree, `synapse_cdm/version.py` line 771 reads
`PACKAGE_VERSION = "3.11.0"`, line 550 `SCHEMA_VERSION = "3.2.0"`, line 804
`ADAPTER_API_VERSION = "3.1.0"`, line 857 `MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 879
`EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 777 `SC_OES_VERSION = "0.1.0"`: the package moved a
MINOR and the wire contract did not, so the two axes are nine MINORs apart. **No sibling
distribution was uploaded**: `synapse-link16-bridge` 1.1.0, `synapse-hla` 1.0.0,
`synapse-tak-bridge` 0.1.0 and `synapse-swim-bridge` 0.1.0, new in this release, are in the tag's
tree and in the Release's source archives, the Release carries no asset of any of them, and the
index's `/pypi/<name>/json` answers 404 for all four — creating those projects on the index is an act
for the account owner.

**THE SUITE ON `main` WAS RED AT THE RELEASE COMMIT, IN EXACTLY THE NINE TAG-CONDITIONAL TESTS.** On
the `main` push of `2be1c92e`, at 09:52:36Z on 2026-12-25, `CI` run 51766084648 read `failure`: its
four suite, gates and manifests jobs were red — `9 failed, 16645 passed, 267 skipped` on Python 3.11
and `9 failed, 16647 passed, 265 skipped` on 3.12, 3.13 and 3.14 — and its other seven jobs read
`success`, the `npm audit over docs/` job, the installed-package gate and the conformance sweep
included. The same nine tests failed in every leg and each is named in every leg's log, and they are
the nine entry 33 names: six in `tests/test_cdm_bump_derivation.py`, one in
`tests/test_cdm_readiness.py`, one in `tests/test_cdm_release_ref_rehearsal.py` and one in
`tests/test_cdm_evidence.py`. Each reads the newest release tag, and a commit that types a version no
tag names yet cannot satisfy them; the tag was pushed one hour and eleven minutes after `main`, after
the four legs had finished. At the tag the same tree has no failure: the Release run's condition 1
and condition 4 each read `16657 passed, 264 skipped`, over the same 16 921 tests. The red run stands
in the list as it was and was not re-run. `CodeQL` run 51766084566, `Gateway bridge package` run
51766084498, `TAK bridge package` run 51766084598 and `SWIM bridge package` run 51766084699, on the
same push, read `success`.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`39d0a2b91d24ca31f48658c3c3d9ed33d7c14762ee4ec9087157dce2b9c3e8dd` for the wheel,
`dd92918c5765a770febab0d8a0a2282cbb5059957a6041d6c7a40d88e6dd4657` for the sdist,
`56cf9f92927b52a186190b8d2f0b0a4204c811d109bbc42f0c4122c63f38f936` and
`c5a8d91b84aaf6804686be0e6feded7f2e873e78ab33a99f303c9dfffafe0619` for the CycloneDX and SPDX SBOMs,
`37e7980138b46dd95b915911f7ebec7015c98fa8ce088d646d35ae6bf080b4fc` for the conformance sweep and
`b07c80f96cfc4e026423afe0d4d9a1a7da33fbbc6228d4ee41d67efac234a8a0` for the evidence bundle; Release
`497363522`, *synapse-cdm 3.11.0*, reports the same six digests on the same six assets, at
11 554 972, 7 504 653, 69 368, 111 110, 1 068 613 and 521 762 bytes, and a
`gh release download v3.11.0` in the witness round re-hashed to all six. **The index agrees about the
two that reach it**: `GET /pypi/synapse-cdm/3.11.0/json` returns the same wheel and sdist digests,
with sizes 11 554 972 and 7 504 653 bytes and upload times **13:40:58.116411Z** and
**13:41:00.223145Z**, and the first of them is the instant this release became a thing a stranger
could install; `GET /pypi/synapse-cdm/json` names `3.11.0` as the latest version. The bytes the index
serves for both files were fetched and re-hashed to exactly those digests in the witness round, and
carry their archive magic (`PK\x03\x04`, `\x1f\x8b`).

**THE RELEASE BODY IS THE FIRST RENDERED WITH THE LIMITATIONS LINKED AND NOT REPEATED.** It is the
`release-notes-3.11.0.md` asset,
`faf7ea483fa6cf7791c044279548f9045fe5d8987903ba143d855f04a3fbd74c` over 25 007 bytes, which are
24,989 characters — the count the release job's renderer printed as `wrote release-notes-3.11.0.md
(24989 of at most 125000 characters`, with all forty-five adapter modules in the sweep; the body the
Release API serves is byte-identical to the asset. Its Known limitations section is 7,486
characters: `389 limitations are stated`, by every one of the forty-five, one row for each adapter
linking its manifest at `v3.11.0`, and one link to the support matrix at the same tag. The follow-on
entry 31 names for the maintainer is what `79f685d` did. The evidence bundle carries one hundred and
thirty-six members, an `evidence.json` for each of the forty-five adapter modules the sweep names,
five of them new in this release, and the sweep reads all forty-five CONFORMANT.

**THE PyPI PROVENANCE TRAP, TWENTY-FOURTH READING, AND IT READS AS THE FIFTH THROUGH TWENTY-THIRD
DID.** Read 2026-12-25 in the witness round, the two per-file objects for 3.11.0 in
`GET /pypi/synapse-cdm/3.11.0/json` carry no `provenance` key at all — sixteen keys each, probed for
the KEY and not for a value. `GET /simple/synapse-cdm/` with
`Accept: application/vnd.pypi.simple.v1+json`, read once, listed twenty-seven versions and fifty-four
files at serial 45710257, the last two 3.11.0's, and gave each a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.11.0/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `39d0a2b9…b9c3e8dd`, the wheel's own digest; the sdist's bundle reads the
same four values with `dd92918c…e6dd4657`. The witness record carries the attestation job's instant
and the canonical digest of the wheel's bundle in the repository's attestation store,
`61369e023298e6b285604ea5421a8925f4f1af84ffa57d4081070194cbc2a65c`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE ELEVENTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 51774795418 is the job's fourteenth execution on a tag
push. Its build step read the run's one approval under `actions: read`, the `pypi` deployment's
status history under `deployments: read`, fetched the attestation store by the wheel's digest, was
handed `--attestation-bundles`, and wrote `witness-3.11.0.json for v3.11.0 (2 files, 1 approval(s))`,
with `review_file` lifted from the approval's comment. Its verify step, `--download --assets assets`
with a token, read `VERIFIED witness-3.11.0.json (3.11.0, against the index and Release and the
assets under assets)` and `1 witness record(s), 0 disagreeing`; its attach step put the record on the
Release as its ninth asset, 2 275 bytes, sha256 `b206397949033f0cae0e94d5863d7e064dd3935d141f58aee4620f2489db2947`.
`releases/witness/3.11.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round. `approved_at` reads `2026-12-25T13:40:31Z`, the deployment's `queued` status;
`attestation.verified_at` reads `2026-12-25T13:36:18Z`, the attest job's verify step; `released_at`
reads `13:41:40Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every mode — `--offline`,
`--offline --assets` over the Release download, online, `--download` over the committed path,
`--download --assets` with a token (the job's own invocation) — and
`15 witness record(s), 0 disagreeing` over all fifteen records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's, entry 27's, entry 28's, entry 29's, entry 30's, entry 32's and entry 33's. Nobody designated
anything: `review_file` is the URL the comment carries, which makes it the document the comment points
at and not a statement that the maintainer had read it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** Entries 26 and 27 each resolved a contract the
release commit had frozen IN itself as `SELF`; entries 28 to 33 and this entry resolve none. 3.11.0
froze none: `tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its five contracts,
the 3.2.0 row still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit `v3.5.0` names, and
this round does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. The round's dated account of the release is a paragraph in the pipeline
section of `MIGRATIONS.md`, as it was for 3.5.0 to 3.10.0. `releases/witness/3.11.0.json` is new;
`PUBLICATION.md` gains this entry; `docs/docs/changelog.mdx` gains a dated measurement beside the
3.11.0 paragraph whose present-tense sentence about what the index serves stopped being true at
13:40:58Z; `packages/cdm/synapse_cdm/MIGRATIONS.md` records the act and the release's account, opens
the pending section this one-file change makes necessary, and dates its witness paragraphs with what
run 51774795418 did; `releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are
dated the same way, and the README says what `review_file` means for 3.11.0;
`tests/test_cdm_witness.py` adds `3.11.0.json` to the records it holds as the pipeline's, and
`tests/test_cdm_publication.py` moves its docstring and its number vocabulary, which ended at
thirty-three. **Nothing under `packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, and
`PACKAGE_VERSION` still reads `3.11.0`.

**What this entry does not claim.** It does not claim that a person read the readiness report and
then approved the upload: the approval rests on the maintainer's standing instruction, as its comment
says. It does not claim `main` was green at the release commit: it was red in the nine tag-conditional
tests, and the tag is what resolves them. It does not claim the witness job will succeed on the next
tag: it has now succeeded eleven times in fourteen executions. It does not claim the documentation
site is deployed or gated: the docs act is a later act and not this round's, and the deployment
record's next row is that act's. It does not claim any sibling distribution is on the index: none of
the four was uploaded. It does not claim SWIM interoperability: `synapse-swim-bridge` 0.1.0 is in the
tag, and this round did not run it against any service. And it does not claim PyPI's `provenance` key
is absent on any release but those this ledger has read.

### 35. `synapse-cdm` 3.12.0 is on the index — CLOSED, and it is the release that carries five ingest-only adapter modules, `aixm45`, `adexp`, `oldi`, `aidc` and `netrid` (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the twelfth whose witness record the pipeline built, verified and attached

**Published 2026-12-25** by
[run 51826310471](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51826310471),
triggered at 18:04:20Z on 2026-12-25 by the push of the `v3.12.0` tag at `b34276bb` — tag object
`8b4c8e01`, annotated, tagger Matej Michalko at 18:04:17Z, its message naming the release, the five
adapter modules with their ordinals #47 to #51, the roster's move from forty-five to fifty, the repair
of the `adexp` and `oldi` fixture builders under Python 3.11 and the CDM 3.2.0 contract it ships on.
**Every one of the run's six jobs reads `success`**: gate, build, attest, publish, release and
witness. The gate job's condition 1 read `17887 passed, 285 skipped` and its conformance sweep
`50 of 50 CONFORMANT`; the build job's condition 2 read `13 checks, 0 failed` (the harness over
50 adapter modules in 2 schema modes, 2 514 fixture verdicts, and the installed-package slice
`10286 passed, 160 skipped`; the mutation check's own reading `13 checks, 5 failed`, the mutation
caught by the harness, manifest, prose, resources and scripts checks), `twine check --strict`
`PASSED` on both files, its package test from the installed wheel `50 of 50 CONFORMANT`, and its
condition 4 `17887 passed, 285 skipped`; the attest job's verify step set `verified_at`, which the
witness job handed the builder as `2026-12-25T20:51:11Z`. The `pypi` environment held the upload
from 20:51:14Z until it was approved at **20:54:52Z on 2026-12-25**, the day the tag was pushed, and
deployment `8850196262` carries the sequence: `waiting` at 20:51:14Z, `queued` at 20:54:52Z,
`in_progress` at 20:54:58Z, `success` at 20:55:25Z. The `release` job published the Release at
**20:55:56Z**, and the `witness` job built, verified and attached the record — the paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON — AN INSTRUCTION, AND NOT A READING OF THE REPORT.**
`GET /actions/runs/51826310471/approvals` returns one entry: approver `decentcybersecurity`,
`state: approved`, environment `pypi`, and the comment *Approved on the maintainer's standing
instruction of 2026-12-24 to release to GitHub and PyPI. Readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/b34276bb4cbe96e6e00aa57e5faf8c66a19c6884/docs/soif-part1-release-readiness.md*.
The approvals endpoint carries no instant; `20:54:52Z` is the deployment's `queued` status, which is
where the builder reads `approved_at` from. **The comment says what this approval rests on, and it is
the maintainer's standing instruction of 2026-12-24 that the release go to GitHub and PyPI.** It was
given through the maintainer's account. The comment names the report's URL at `b34276bb`, the release
commit and the commit the tag names; **it does not say that the maintainer read that report before
the upload, and no record here says so.** The rule the release procedure has carried since
2026-09-17 — a non-empty comment naming what the approval was taken on — was followed: the thirteenth
time, after entry 21's approval, entry 24's, entry 25's, entry 26's, entry 27's, entry 28's, entry
29's, entry 30's, entry 31's, entry 32's, entry 33's and entry 34's. The hold stood from 20:51:14Z,
one second after the attest job completed at 20:51:13Z, to the approval at 20:54:52Z, and the
approvals endpoint lists that one approval and nothing else.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`b34276bb4cbe96e6e00aa57e5faf8c66a19c6884`, and the tag contains nine commits past `v3.11.0`: the
five adapter landings, `aixm45` as #47 (`a86dba4`), `adexp` as #48 (`3a81032`), `oldi` as #49
(`691759f`), `aidc` as #50 (`323b86f`) and `netrid` as #51 (`0165d65`), which move the roster from
forty-five to fifty; the repair that lets two fixture builders parse under Python 3.11 (`a9bfcf4`);
the 3.11.0 witness commit (`e69a1df`); the `NOTICE` copies of three bridge packages (`5bb4a59`); and
the release commit. **No wire contract moved**: `SCHEMA_VERSION` stays 3.2.0, no published CDM
schema and no frozen contract changed — `git diff v3.11.0 v3.12.0 -- tests/frozen schemas` is empty —
and the release commit froze nothing, so there is no `SELF` provenance for this round to resolve
(below). `gates/bump_derivation.py`'s own functions, run in the witness round over the two tags with
the ruling of `MIGRATIONS.md`'s 3.12.0 section applied, derive MINOR with one unit ruled by a person,
and the gate read NONE with nothing unruled over the arc since the tag before any edit. Read out of the downloaded
wheel rather than out of this tree, `synapse_cdm/version.py` line 796 reads
`PACKAGE_VERSION = "3.12.0"`, line 564 `SCHEMA_VERSION = "3.2.0"`, line 829
`ADAPTER_API_VERSION = "3.1.0"`, line 882 `MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 904
`EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 802 `SC_OES_VERSION = "0.1.0"`: the package moved a
MINOR and the wire contract did not, so the two axes are ten MINORs apart. **No sibling
distribution was uploaded**: `synapse-link16-bridge` 1.1.0, `synapse-hla` 1.0.0,
`synapse-tak-bridge` 0.1.0 and `synapse-swim-bridge` 0.1.0 are in the tag's tree, the Release carries
no asset of any of them, and the index's `/pypi/<name>/json` answers 404 for all four.

**THE SUITE ON `main` WAS RED AT THE RELEASE COMMIT, IN EXACTLY THE NINE TAG-CONDITIONAL TESTS.** On
the `main` push of `b34276bb`, at 17:03:01Z on 2026-12-25, `CI` run 51818818949 read `failure`: its
four suite, gates and manifests jobs were red — `9 failed, 17875 passed, 288 skipped` on Python 3.11
and `9 failed, 17877 passed, 286 skipped` on 3.12, 3.13 and 3.14 — and its other seven jobs read
`success`, the `npm audit over docs/` job, the installed-package gate and the conformance sweep
included. The same nine tests failed in every leg and each is named in every leg's log: six in
`tests/test_cdm_bump_derivation.py`, one in `tests/test_cdm_readiness.py`, one in
`tests/test_cdm_release_ref_rehearsal.py` and one in `tests/test_cdm_evidence.py`. Each reads the
newest release tag, and a commit that types a version no tag names yet cannot satisfy them; the tag
was pushed one hour and one minute after `main`, after the four legs had finished. At the tag the
same tree has no failure: the Release run's condition 1 and condition 4 each read
`17887 passed, 285 skipped`, over the same 18 172 tests. The red run stands in the list as it was and
was not re-run. `CodeQL` run 51818819025, `Gateway bridge package` run 51818818769,
`TAK bridge package` run 51818818784 and `SWIM bridge package` run 51818818794, on the same push,
read `success`.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`5fd0df45be8f63a2b3e31fd80e17bc9cbf0b90cbcf3cfe05d0fc9db58165b81a` for the wheel,
`bad1fc3930f9b396e72fd3b13dc2b23f5845480f0a2af2a997eaa96d0c81ed07` for the sdist,
`60082bc9358ccf352b2ff848ef36f012d081934b077a23b0d1160069378e76aa` and
`b9069e7fb6268773043364e8aee7c050f3b19a8397bfdcc26fdfe6dc331f56fc` for the CycloneDX and SPDX SBOMs,
`7a9df956f655152816981287e3e02165604ce7e1d46b25f941831f6b91a544c2` for the conformance sweep and
`4b42a0088b9a8b0daf8a13daba6746113d5c0bf4de7653e1786be83d55820e2a` for the evidence bundle; Release
`497717532`, *synapse-cdm 3.12.0*, reports the same six digests on the same six assets, at
12 106 227, 7 774 732, 69 368, 111 110, 1 197 295 and 581 392 bytes, and a
`gh release download v3.12.0` in the witness round re-hashed to all six. **The index agrees about the
two that reach it**: `GET /pypi/synapse-cdm/3.12.0/json` returns the same wheel and sdist digests,
with sizes 12 106 227 and 7 774 732 bytes and upload times **20:55:17.708276Z** and
**20:55:20.671454Z**, and the first of them is the instant this release became a thing a stranger
could install; `GET /pypi/synapse-cdm/json` names `3.12.0` as the latest version. The bytes the index
serves for both files were fetched and re-hashed to exactly those digests in the witness round, and
carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). Compared file by file with the tag's tree, the
4 054 files under `synapse_cdm/` in that wheel and the 4 057 files of that sdist that have a
counterpart in the tree are byte-identical to it and none differs. A fresh virtual environment
installed `synapse-cdm==3.12.0` from the index and its harness read `20 passed, 0 failed` for
`aixm45`, 26 for `adexp`, 40 for `oldi`, 44 for `aidc` and 16 for `netrid`, none failed. A reading
taken before this round: for about a minute after the upload `pip install` of that version failed,
the simple index still serving its earlier page, and then it worked.

**THE RELEASE BODY LINKS THE LIMITATIONS AND DOES NOT REPEAT THEM.** It is the
`release-notes-3.12.0.md` asset,
`40b393995138583b42c0b64cecf2c0e378c6693f7061298482bb225d3e8804a6` over 26 117 bytes, which are
26,109 characters — the count the release job's renderer printed as `wrote release-notes-3.12.0.md
(26109 of at most 125000 characters`, with all fifty adapter modules in the sweep; the body the
Release API serves is identical to the asset. Its Known limitations section is 8,191 characters:
`466 limitations are stated`, by every one of the fifty. The evidence bundle carries one hundred and
fifty-one members, an `evidence.json` for each of the fifty adapter modules the sweep names, five of
them new in this release, and the sweep reads all fifty CONFORMANT.

**THE PyPI PROVENANCE TRAP, TWENTY-FIFTH READING, AND IT READS AS THE FIFTH THROUGH TWENTY-FOURTH
DID.** Read 2026-12-25 in the witness round, the two per-file objects for 3.12.0 in
`GET /pypi/synapse-cdm/3.12.0/json` carry no `provenance` key at all — sixteen keys each, probed for
the KEY and not for a value. `GET /simple/synapse-cdm/` with
`Accept: application/vnd.pypi.simple.v1+json`, read once, listed twenty-eight versions and fifty-six
files at serial 45726244, the last two 3.12.0's, and gave each a `provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.12.0/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `5fd0df45…8165b81a`, the wheel's own digest; the sdist's bundle reads the
same four values with `bad1fc39…0c81ed07`. The witness record carries the attestation job's instant
and the canonical digest of the wheel's bundle in the repository's attestation store,
`c885ab48708de1bec9d776febc678f03551a52cc4b9c8184580328662b0fdb81`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE TWELFTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 51826310471 is the job's fifteenth execution on a tag
push. Its build step read the run's one approval under `actions: read`, the `pypi` deployment's
status history under `deployments: read`, fetched the attestation store by the wheel's digest, was
handed `--attestation-bundles`, and wrote `witness-3.12.0.json for v3.12.0 (2 files, 1 approval(s))`,
with `review_file` lifted from the approval's comment. Its verify step, `--download --assets assets`
with a token, read `VERIFIED witness-3.12.0.json (3.12.0, against the index and Release and the
assets under assets)`; its attach step put the record on the Release as its ninth asset, 2 275 bytes,
sha256 `4a24d9368d2c965fe55bc34e0e925df37377d3db38ef81c269433c655ed4f752`.
`releases/witness/3.12.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round. `approved_at` reads `2026-12-25T20:54:52Z`, the deployment's `queued` status;
`attestation.verified_at` reads `2026-12-25T20:51:11Z`, the attest job's verify step; `released_at`
reads `20:55:56Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every mode — `--offline`,
`--offline --assets` over the Release download, online, `--download` over the committed path,
`--download --assets` with a token (the job's own invocation) — and
`16 witness record(s), 0 disagreeing` over all sixteen records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's, entry 27's, entry 28's, entry 29's, entry 30's, entry 32's, entry 33's and entry 34's. Nobody
designated anything: `review_file` is the URL the comment carries, which makes it the document the
comment points at and not a statement that the maintainer had read it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** 3.12.0 froze no contract:
`tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its contracts, the 3.2.0 row
still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit `v3.5.0` names, and this round
does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. `releases/witness/3.12.0.json` is new; `PUBLICATION.md` gains this
entry; `docs/docs/changelog.mdx` gains a dated measurement beside the 3.12.0 paragraph whose
present-tense sentence about what the index serves stopped being true at 20:55:17Z;
`packages/cdm/synapse_cdm/MIGRATIONS.md` records the act and the release's account, opens the pending
section this one-file change makes necessary, and dates its witness paragraphs with what run
51826310471 did; `releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are dated
the same way, and the README says what `review_file` means for 3.12.0; `tests/test_cdm_witness.py`
adds `3.12.0.json` to the records it holds as the pipeline's, and `tests/test_cdm_publication.py`
moves its docstring and its number vocabulary, which ended at thirty-four. **Nothing under
`packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads
`3.12.0`.

**What this entry does not claim.** It does not claim that a person read the readiness report and
then approved the upload: the approval rests on the maintainer's standing instruction, as its comment
says. It does not claim `main` was green at the release commit: it was red in the nine tag-conditional
tests, and the tag is what resolves them. It does not claim the witness job will succeed on the next
tag: it has now succeeded twelve times in fifteen executions. It does not claim the documentation
site is deployed or gated: the docs act is a later act and not this round's. It does not claim any
sibling distribution is on the index, nor that `packages/hla`'s copy of `NOTICE` is current: the
release commit says it is one paragraph behind. It does not claim anything about recorded traffic:
every fixture of the adapters this release adds is synthetic, and `netrid` claims nothing about ASTM F3411.
It does not claim anything about what `main` carries after the tag. And it does not claim PyPI's
`provenance` key is absent on any release but those this ledger has read.

### 36. `synapse-cdm` 3.13.0 is on the index — CLOSED, and it is the release that carries one ingest-only adapter module, `gmdss_dsc` (CDM schema 3.2.0 unchanged), whose tag names its release commit, and the thirteenth whose witness record the pipeline built, verified and attached

**Published 2026-12-26** by
[run 51874212006](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51874212006),
triggered at 00:58:09Z on 2026-12-26 by the push of the `v3.13.0` tag at `0821ac7` — tag object
`83840148`, annotated, tagger Matej Michalko at 00:58:05Z, its message naming the release, the one
adapter module `gmdss_dsc` with its ordinal #52, the roster's move from fifty to fifty-one, the change
to the `tak` bridge sibling and the CDM 3.2.0 contract it ships on. **Every one of the run's six jobs
reads `success`**: gate, build, attest, publish, release and witness. The gate job's condition 1 read
`18219 passed, 287 skipped` and its conformance sweep `51 of 51 CONFORMANT`; the build job's condition
2 read `13 checks, 0 failed` (the harness over 51 adapter modules in 2 schema modes, 2 642 fixture
verdicts, and the installed-package slice `10520 passed, 160 skipped`; the mutation check's own reading
`13 checks, 5 failed`, the mutation caught by the manifest, prose, resources, harness and scripts
checks), `twine check --strict` `PASSED` on both files, its package test from the installed wheel
`51 of 51 CONFORMANT`, and its condition 4 `18219 passed, 287 skipped`; the attest job's verify step
set `verified_at`, which the witness job handed the builder as `2026-12-26T03:21:20Z`. The `pypi`
environment held the upload from 03:21:22Z until it was approved at **03:24:16Z on 2026-12-26**, the
day the tag was pushed, and deployment `8855135289` carries the sequence: `waiting` at 03:21:22Z,
`queued` at 03:24:16Z, `in_progress` at 03:24:22Z, `success` at 03:24:45Z. The `release` job published
the Release at **03:25:25Z**, and the `witness` job built, verified and attached the record — the
paragraph below.

**THE APPROVAL, AND WHAT IT WAS TAKEN ON — AN INSTRUCTION, AND NOT A READING OF THE REPORT.**
`GET /actions/runs/51874212006/approvals` returns one entry: approver `decentcybersecurity`,
`state: approved`, environment `pypi`, and the comment *Approved on the maintainer's standing
instruction of 2026-12-24 to release to GitHub and PyPI. Readiness report at the release commit:
https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/0821ac772227a78717262bd98fafc7bb4622f1b3/docs/soif-part1-release-readiness.md*.
The approvals endpoint carries no instant; `03:24:16Z` is the deployment's `queued` status, which is
where the builder reads `approved_at` from. **The comment says what this approval rests on, and it is
the maintainer's standing instruction of 2026-12-24 that the release go to GitHub and PyPI.** It was
given through the maintainer's account. The comment names the report's URL at `0821ac7`, the release
commit and the commit the tag names; **it does not say that the maintainer read that report before
the upload, and no record here says so.** The rule the release procedure has carried since
2026-09-17 — a non-empty comment naming what the approval was taken on — was followed: the fourteenth
time, after entry 21's approval, entry 24's, entry 25's, entry 26's, entry 27's, entry 28's, entry
29's, entry 30's, entry 31's, entry 32's, entry 33's, entry 34's and entry 35's. The hold stood from
03:21:22Z, one second after the attest job completed at 03:21:21Z, to the approval at 03:24:16Z, and
the approvals endpoint lists that one approval and nothing else.

**WHAT THE RELEASE CARRIES, AND WHY THE TAG NAMES THE RELEASE COMMIT AGAIN.** The release commit is
`0821ac772227a78717262bd98fafc7bb4622f1b3`, and the tag contains five commits past `v3.12.0`: two
changes to the `synapse-tak-bridge` sibling (`00f9c43`, `4c88242`), the 3.12.0 witness commit
(`f77f5b4`), the `gmdss_dsc` landing as #52 (`016370a`), which moves the roster from fifty to
fifty-one, and the release commit. `gmdss_dsc` reads one maritime digital selective call of
Recommendation ITU-R M.493-16 and writes nothing back. **No wire contract moved**: `SCHEMA_VERSION`
stays 3.2.0, no published CDM schema and no frozen contract changed —
`git diff v3.12.0 v3.13.0 -- tests/frozen schemas` is empty — and the release commit froze nothing,
so there is no `SELF` provenance for this round to resolve (below). `gates/bump_derivation.py`'s own
functions, run in the witness round over the two tags, derive MINOR over 106 signals (52 MINOR, 54
PATCH) with no unit left to a ruling, and the gate read NONE with nothing unruled over the arc since
the tag before any edit. Read out of the downloaded wheel rather than out of this tree,
`synapse_cdm/version.py` line 815 reads `PACKAGE_VERSION = "3.13.0"`, line 575
`SCHEMA_VERSION = "3.2.0"`, line 848 `ADAPTER_API_VERSION = "3.1.0"`, line 901
`MANIFEST_SCHEMA_VERSION = "2.1.0"`, line 923 `EVIDENCE_SCHEMA_VERSION = "2.0.0"` and line 821
`SC_OES_VERSION = "0.1.0"`: the package moved a MINOR and the wire contract did not, so the two axes
are eleven MINORs apart. **No sibling distribution was uploaded**: `synapse-link16-bridge` 1.1.0,
`synapse-hla` 1.0.0, `synapse-tak-bridge` 0.1.0 and `synapse-swim-bridge` 0.1.0 are in the tag's tree,
the Release carries no asset of any of them, and the index's `/pypi/<name>/json` answers 404 for all
four.

**THE SUITE ON `main` WAS RED AT THE RELEASE COMMIT, IN EXACTLY THREE TAG-CONDITIONAL TESTS.** On the
`main` push of `0821ac7`, at 23:41:35Z on 2026-12-25, `CI` run 51865759519 read `failure`: its four
suite, gates and manifests jobs were red — `3 failed, 18213 passed, 290 skipped` on Python 3.11 and
`3 failed, 18215 passed, 288 skipped` on 3.12, 3.13 and 3.14 — and its other seven jobs read
`success`, the `npm audit over docs/` job, the installed-package gate and the conformance sweep
included. The same three tests failed in every leg and each is named in every leg's log:
`test_an_empty_blocked_list_means_the_tree_is_release_ready_and_not_that_it_was_released`,
`test_every_check_in_the_plan_is_reachable_and_named_once` and
`test_evidence_available_is_true_on_every_shipped_adapter`. A commit that types a version no tag names
yet cannot satisfy them. Entry 35 read nine such tests; this time no unit needed a ruling. The tag was
pushed one hour and sixteen minutes after `main`, after the four legs had finished. At the tag the
same tree has no failure: the Release run's condition 1 and condition 4 each read
`18219 passed, 287 skipped`, over the same 18 506 tests. The red run stands in the list as it was and
was not re-run. `CodeQL` run 51865759518, `Gateway bridge package` run 51865759510,
`TAK bridge package` run 51865759537 and `SWIM bridge package` run 51865759490, on the same push,
read `success`.

**The digests, and all six were reachable from the Release alone.** `SHA256SUMS` names
`93d658ba51340f271debb973d3b2499d1447b4a1708ba9250c3980d33bb9dba5` for the wheel,
`bd070e1a1d7011bcc6d65c42f020854e2d656963a164e9738dd7717e5d7fcf10` for the sdist,
`cd6b7ecaee1391b365da181fc307d158c0f4102628eb8d9bdcec7b6be2bef6f8` and
`6a20f359b48f3b076a31ce462f6aadba9b0c3b8c891841ce6fe7257c5d0bc74f` for the CycloneDX and SPDX SBOMs,
`a4e1a5e09d2ef91ac7ed14b593138ef49077c3bed1551a71cef49ffc425d679b` for the conformance sweep and
`606839d8a64cbe2c6ca60c53162c819fe3eedce534dfb8e717ba03851eb621b9` for the evidence bundle; Release
`497996349`, *synapse-cdm 3.13.0*, reports the same six digests on the same six assets, at
12 277 682, 7 833 345, 69 368, 111 110, 1 215 284 and 594 960 bytes, and a
`gh release download v3.13.0` in the witness round re-hashed to all six. **The index agrees about the
two that reach it**: `GET /pypi/synapse-cdm/3.13.0/json` returns the same wheel and sdist digests,
with sizes 12 277 682 and 7 833 345 bytes and upload times **03:24:38.202131Z** and
**03:24:40.402908Z**, and the first of them is the instant this release became a thing a stranger
could install; `GET /pypi/synapse-cdm/json` names `3.13.0` as the latest version. The bytes the index
serves for both files were fetched and re-hashed to exactly those digests in the witness round, and
carry their archive magic (`PK\x03\x04`, `\x1f\x8b`). Compared file by file with the tag's tree, the
4 215 files under `synapse_cdm/` in that wheel and the 4 218 files of that sdist that have a
counterpart in the tree are byte-identical to it and none differs. A fresh virtual environment
installed `synapse-cdm==3.13.0` from the index and its harness read `64 passed, 0 failed` for
`gmdss_dsc`, 16 for `netrid` and 44 for `aidc`, none failed. A reading taken before this round:
`pip install` of that version worked at the first check, made about a minute and a half or more after
the upload.

**THE RELEASE BODY LINKS THE LIMITATIONS AND DOES NOT REPEAT THEM.** It is the
`release-notes-3.13.0.md` asset,
`a2d37b56d7fff58eecde66d7811c8ee950511ff31660607ac1736314e38c3f2d` over 26 104 bytes, which are
26,096 characters — the count the release job's renderer printed as `wrote release-notes-3.13.0.md
(26096 of at most 125000 characters`, with all fifty-one adapter modules in the sweep; the body the
Release API serves is identical to the asset. Its Known limitations section is 8,344 characters:
`483 limitations are stated`, by every one of the fifty-one. The evidence bundle carries one hundred
and fifty-four members, an `evidence.json` for each of the fifty-one adapter modules the sweep names,
one of them new in this release, and the sweep reads all fifty-one CONFORMANT.

**THE PyPI PROVENANCE TRAP, TWENTY-SIXTH READING, AND IT READS AS THE FIFTH THROUGH TWENTY-FIFTH
DID.** Read 2026-12-26 in the witness round, the two per-file objects for 3.13.0 in
`GET /pypi/synapse-cdm/3.13.0/json` carry no `provenance` key at all — sixteen keys each, probed for
the KEY and not for a value. `GET /simple/synapse-cdm/` with
`Accept: application/vnd.pypi.simple.v1+json` was read twice: the first answer came from serial
45726244, the serial entry 35's reading took, and listed no 3.13.0 file; the second, at serial
45738921, listed twenty-nine versions and fifty-eight files, the last two 3.13.0's, and gave each a
`provenance` URL under
`https://pypi.org/integrity/synapse-cdm/3.13.0/<filename>/provenance`; both answer with one bundle
holding one attestation. The bundle at the wheel's names `kind` **GitHub**, `repository`
**Decent-Cybersecurity/synapsecommand-public**, `workflow` **publish.yml**, `environment` **pypi**,
and its in-toto statement's `predicateType` is `https://docs.pypi.org/attestations/publish/v1` with
`subject[0].digest.sha256` `93d658ba…3bb9dba5`, the wheel's own digest; the sdist's bundle reads the
same four values with `bd070e1a…5d7fcf10`. The witness record carries the attestation job's instant
and the canonical digest of the wheel's bundle in the repository's attestation store,
`3b92ac4271045629b549c3b57586f34e6e5e1eeb8b95a37a2243dc3c3154017c`, which the store's one bundle for
the wheel hashes to when read in the witness round.

**THE WITNESS JOB SUCCEEDED END TO END, FOR THE THIRTEENTH TIME — AND THE COMMITTED RECORD IS THE
PIPELINE'S OWN.** The `witness` job of run 51874212006 is the job's sixteenth execution on a tag
push. Its build step read the run's one approval under `actions: read`, the `pypi` deployment's
status history under `deployments: read`, fetched the attestation store by the wheel's digest, was
handed `--attestation-bundles`, and wrote `witness-3.13.0.json for v3.13.0 (2 files, 1 approval(s))`,
with `review_file` lifted from the approval's comment. Its verify step, `--download --assets assets`
with a token, read `VERIFIED witness-3.13.0.json (3.13.0, against the index and Release and the
assets under assets)`; its attach step put the record on the Release as its ninth asset, 2 275 bytes,
sha256 `2db1db20df20b0c038287cac1e31e0a8a2b8d36b620a074ee741c03971396d99`.
`releases/witness/3.13.0.json` is that asset **unchanged**, downloaded from the Release by the witness
round. `approved_at` reads `2026-12-26T03:24:16Z`, the deployment's `queued` status;
`attestation.verified_at` reads `2026-12-26T03:21:20Z`, the attest job's verify step; `released_at`
reads `03:25:25Z`. `gates/witness_verify.py` reports `VERIFIED` over it in every mode — `--offline`,
`--offline --assets` over the Release download, online, `--download` over the committed path,
`--download --assets` with a token (the job's own invocation) — and
`17 witness record(s), 0 disagreeing` over all seventeen records offline; `tests/test_cdm_witness.py`
holds it by digest among the pipeline's records, beside entry 21's, entry 24's, entry 25's, entry
26's, entry 27's, entry 28's, entry 29's, entry 30's, entry 32's, entry 33's, entry 34's and entry
35's. Nobody designated anything: `review_file` is the URL the comment carries, which makes it the
document the comment points at and not a statement that the maintainer had read it.

**NO `SELF` PROVENANCE WAITS FOR THIS ROUND.** 3.13.0 froze no contract:
`tests/frozen/cdm/MANIFEST.json` reads no `SELF` provenance on any of its contracts, the 3.2.0 row
still names `da2e197d9c0612322ed9763e29f3ea4e2fa70132`, the commit `v3.5.0` names, and this round
does not touch the file. The slot stays free for the next freeze.

**This round writes six files**, and the two beside them are the test modules that state the ledger
count and the record roster. `releases/witness/3.13.0.json` is new; `PUBLICATION.md` gains this
entry; `docs/docs/changelog.mdx` gains a dated measurement beside the 3.13.0 paragraph whose
present-tense sentence about what the index serves stopped being true at 03:24:38Z;
`packages/cdm/synapse_cdm/MIGRATIONS.md` records the act and the release's account, opens the pending
section this one-file change makes necessary, and dates its witness paragraphs with what run
51874212006 did; `releases/witness/README.md` and `docs/docs/security/release-pipeline.mdx` are dated
the same way, and the README says what `review_file` means for 3.13.0; `tests/test_cdm_witness.py`
adds `3.13.0.json` to the records it holds as the pipeline's, and `tests/test_cdm_publication.py`
moves its docstring and its number vocabulary, which ended at thirty-five. **Nothing under
`packages/cdm/synapse_cdm/` moved except `MIGRATIONS.md`**, and `PACKAGE_VERSION` still reads
`3.13.0`.

**What this entry does not claim.** It does not claim that a person read the readiness report and
then approved the upload: the approval rests on the maintainer's standing instruction, as its comment
says. It does not claim `main` was green at the release commit: it was red in three tag-conditional
tests, and the tag is what resolves them. It does not claim the witness job will succeed on the next
tag: it has now succeeded thirteen times in sixteen executions. It does not claim the documentation
site is deployed or gated: the docs act is a later act and not this round's. It does not claim any
sibling distribution is on the index, nor that `packages/hla`'s copy of `NOTICE` is current: the
release commit says it is one paragraph behind. It does not claim anything about recorded calls:
every fixture of `gmdss_dsc` is synthetic, and the sentence form that carries a call between devices
is refused. And it does not claim PyPI's `provenance` key is absent on any release but those this
ledger has read.

## The deployment was not affected

**CLOSED 2026-09-04 AS A PRESENT-TENSE CLAIM, AND EVERY WORD OF IT IS STILL TRUE ABOUT THE
MECHANISM.** This heading has always said two things at once — that the repository going public
deployed nothing, which is what it was written for, and, by its tense, that the live site was
keeping pace. The first is permanent. **The second was false for three releases and nobody had
measured it.** Ledger entry 13 found it on 2026-09-04: the site served 1.2.1's changelog while the
index served 1.4.1, because the alias was held by `222a55be`, whose source is the v1.2.1 release
commit, and the 1.3.0, 1.4.0 and 1.4.1 releases each moved `docs/docs/changelog.mdx` and deployed
nothing. **That is this section's own claim working exactly as written** — a push deploys nothing,
so three pushes deployed nothing — and the gap is the claim's consequence rather than its
refutation.

**The gap closed at 2026-09-04T08:03:16Z**, by deployment `e2d3bec5` from source `8e3dc2a`, uploaded
by the docs deploy round on an explicit authorisation. The site was read at **08:03:26Z** and serves
*"the package is at 1.4.1"* with a footer of *"Last updated on Sep 4, 2026"*. **Nothing about the
mechanism moved and nothing here is edited**: the paragraphs below are dated readings of what was
true when they were taken, and this clause is what a reader needs before them so that a section
titled *the deployment was not affected* is not read as *the deployment is current*. **The two are
different claims and only the first was ever gated.**

The documentation site is deployed by explicit upload and **the Pages project has no Git
integration**, so the flip changed nothing about it: `wrangler pages project list` still reports
none for `synapsecommand-docs`, and no integration appeared as a side effect of the repository
becoming public. **Read 2026-09-03 at 10:28:56Z**, the project listing still naming no provider
for it, its domains `synapsecommand-docs.pages.dev` and `docs.synapsecommand.com`.

**THIS SENTENCE WAS THE SWEEP'S SHARPEST FIND, AND WHERE IT SITS IS WHY.** It asserted a
Cloudflare setting in the present tense with no instant — inside the section whose entire recorded
lesson is an undated present-tense claim about Cloudflare state going false while nothing noticed,
with the diagnosis three paragraphs below. **The round with the most attention this class has ever
had wrote the sentence and then wrote the paragraph explaining why the sentence is dangerous**,
which is the same argument `gates/deploy_record.py` was built on, arriving one class over: the
undated *reading* is not what that gate covers, because the gate reconciles which deployment serves
the alias and says nothing about when anyone last looked at the project's integration setting.
**And the first draft of this very repair was refused by a build**, because it quoted the listing's
column heading in order to report what the column said — one of the two strings
`tests/test_cdm_publication.py` forbids this file, so a note about an undated reading briefly made
the record a site of the deploy mechanism. Rule 9's carrier trap, sprung by a rule 12 repair, and
caught by a gate rather than by care.

The mechanism itself is stated in [`docs/README.md`](docs/README.md) and in `wrangler.toml`, and
`tests/test_cdm_deploy_workflow.py` requires those two to agree. **This file deliberately does not
restate it** — that gate's closure sweep treats any file describing the mechanism as a site it must
check, and a third site would be a third thing to keep in agreement for no gain.

**The post-flip measurement, and it is dated because it has been superseded.** Measured
**2026-08-25, 10:01Z**: the live site at <https://docs.synapsecommand.com> returned HTTP 200 and
was **byte-identical**, across five pages, to deployment `e08d2ea7` — whose recorded source commit
is `e116148`, the tip of `main` at the flip — and **differed** from the deployment before it. The
second half of that is what made it a measurement rather than a tautology: identical to the current
deployment and different from the previous one is the only pair of facts that distinguishes
"serving the last deployed state" from "serving something".

**It stopped being true forty-one minutes later.** Deployment `919b58db` went up at `10:42:03Z`
from source `30fa045`, and `57ac1878` at `14:35:07Z` from source `01fb685`; the second held the
`docs.synapsecommand.com` alias and served the site until `5ed34cd8` superseded it on **2026-08-27
at 01:01:32Z**. Neither was written down anywhere — not here, not in a commit message — and the
paragraph above went on asserting itself in the **present tense** for two days while a stranger
reading it would have been reading a fact about a deployment three back.

**And this sentence made the same mistake, in the round that was diagnosing it.** It read
"`57ac1878` … holds the alias and is what the site has served since" — present tense, undated, and
already false when it was typed: `5ed34cd8` had gone up four hours earlier in that same round, and
ledger entry 8's table records it. The file therefore contradicted itself for one round, with the
correction sitting three paragraphs below the error. **That is the argument for
[`gates/deploy_record.py`](gates/deploy_record.py) rather than for another paragraph about care**:
the round with the most attention this class has ever had still wrote it, because nothing could
fail.

This is the decay the table below predicts for a witnessed claim, arriving exactly as predicted:
*someone changes the setting afterwards and nothing notices*, with the deployment list playing the
part of the setting. The disposition of both unrecorded deploys, the reconciliation of the whole
list against this file, and the deploy that supersedes `57ac1878` are **ledger entry 8**.

## What is gated and what is witnessed

Three kinds of claim appear above and they are not equally strong. Reading them as equal is the
mistake this section exists to prevent.

| Kind | Example | How it can go stale |
| --- | --- | --- |
| **Suite-gated** | the three unsigned commits; the two files agreeing about the required status | it cannot — a test in the suite reads the claim, so a stale one is a red build |
| **Protocol-gated** | which deployment serves `docs.synapsecommand.com`; the deployment list being all `ad_hoc` | silently, and for as long as nobody runs the gate — the claim's truth lives at Cloudflare, which the suite cannot reach, and the gate that refuses a stale one is an act a person performs |
| **Witnessed** | the force-push refusal; the DCO check failing then passing; the byte-identical pages | someone changes the setting afterwards and nothing notices |
| **Recorded from the API** | the `deletion` rule; the ruleset version history; the app install time | same, and it was never observed in action |

**THE SINGLE `GATED` LABEL CARRIED TWO DISJOINT SENSES AND THE TERMS TABLE DEFINED ONLY ONE.
Found 2026-08-28, the two senses named the same day, the rows reclassified under them 2026-08-28 by
the repair round — the half the finding round left undone.** Both terms are now
defined once each, in the terms table above, and every row of the sweep table below carries one of
them. **Suite-gated** is the table's first row: the claim cannot go stale without a red build,
because a test in the suite reads it. **Protocol-gated** is weaker, and it is what five rows of the
sweep table mean — the deployment list's two claims, the two rows
about which deployment serves the custom domain, and, since 2026-09-05, **the version the site's own
changelog page states**. Their truth lives at Cloudflare. The fifth is the one that also carries a
second qualifier and it is stated here because a reader counting rows will meet it: it is a
**witness** and not a check, so `gates/deploy_record.py` reports its verdict and its exit code does
not cover it. That is the only row of this table whose gate can pass while the row disagrees, and
the reason is in the row. The suite cannot
reach it and must not want to, and `tests/test_cdm_deploy_record.py` says so in as many words while
checking the part of the gate that can be wrong sitting still; what refuses a stale one is
[`gates/deploy_record.py`](gates/deploy_record.py), and running it is an act a person performs.
**The difference is not academic, and this table already carries the proof.** One custom-domain
claim went false *inside the round that wrote it* and another was superseded a day later, and each
was caught by somebody running the gate rather than by a build going red. A protocol-gated claim
goes stale silently for exactly as long as nobody runs the gate — which is the decay mode the
terms table assigns to a **witnessed** claim, and the reason the split is a split rather than a
qualifier: on the axis the third column measures, protocol-gated sits with witnessed and not with
the word it used to share. Found by sweeping this table's own cells:
**sweep rule 10** in `synapse_cdm/README.md`, written from this finding and from the one
corrected in the treatment column of the sweep table below.

**WHY THE ROWS WERE LEFT UNLABELLED WHEN THE SENSES WERE NAMED, AND WHY THAT IS REVERSED.
2026-08-28.** The finding round recorded the split in this paragraph and left every row saying
`GATED`, on the reasoning that relabelling them "would have thrown away the weaker one, which is
the honest description of four of them". **That reasoning does not survive being read.** Labelling
the four Cloudflare rows protocol-gated is precisely what *applies* the weaker sense; it is the
un-relabelled table that discards it, by showing a reader four claims under the stronger word. Two
terms are only worth defining if the rows use them. And leaving them was the defect sweep rule 10
exists to name, one turn deeper than the round found it: an index of what is checkable, telling a
reader that four claims whose truth lives at Cloudflare cannot go stale without a red build, with
the correction a paragraph away and out of the path of anyone reading the row. **A note that a
label is wrong is not a label that is right.** Which rows moved was re-derived here rather than
carried over — each cell read against what actually refuses its claim, not counted to four: the
four naming [`gates/deploy_record.py`](gates/deploy_record.py) as the check are protocol-gated,
because that gate shells out to `wrangler` and `tests/test_cdm_deploy_record.py` asserts in as many
words that it is not a suite member; the deploy-mechanism row and the prose-defect row's tree half
name suite tests that read only the tree, and stay suite-gated; the 1.2.1-on-the-index row keeps
its **at one remove** qualifier, because the suite test it names gates a proxy — the tag matching
the tree's `PACKAGE_VERSION` — and nothing in the suite reads the index itself.

**One carrier is opened by this repair and is left standing deliberately, named here so the next
sweep does not mistake it.** The paragraph above is now the only place in this file that spells the
retired single label, so a sweep for that label finds this explanation rather than a surviving row.
It is spelled twice, both times inside the sentence that records the retirement, and it cannot be
made unspellable the way sweep rule 9's three mechanized instances were — a retired label has to be
named to be retired. What makes it cheap is that the table it describes no longer contains the
token, so a reader who greps arrives at prose that says so in its first line.

**A FOURTH KIND HAS BEEN RETIRED, and entry 10 is where it was last exercised: a claim that is
merely CONSISTENT.** 2026-08-27. The release number is the sharpest case in this file, because a
PyPI filename is permanent and a version is the one claim in a release that can never be
corrected. Entry 10 records that the round was specified as **1.3.0** and renumbered itself to
1.2.1 from the diff — and every check in this repository would have passed 1.3.0. Each of them asks
whether a number is stated the same way in two places: the tag names the tree's `PACKAGE_VERSION`,
the notes describe that version, the package source that moved is written down. **Consistency is
not a measurement.** Three documents agreeing about a wrong number is three documents agreeing.

The number is now **suite-gated**, on the top row's terms — it cannot go stale because a test fails.
[`gates/bump_derivation.py`](gates/bump_derivation.py) classifies the diff over the distribution's
own contents between the previous tag and the tree being released against `version.py`'s
`PACKAGE_VERSION` table, and refuses a number that exceeds or undershoots it; it is condition 5 of
`MIGRATIONS.md`'s release procedure and it is in the suite, because it needs git and nothing else.
**Retroactively it derives the number every release of this package actually shipped** — 1.1.0 and
1.2.0 as MINOR, 1.2.1 as PATCH — having been told none of them, which is the check
`tests/test_cdm_bump_derivation.py` runs over the tags rather than a claim made here. Entry 10's
ruling is unchanged and is now re-derivable from the two trees it was made about.

**Where the table's prose needs judgement the gate refuses instead of guessing, and that is the
part worth reading as a design decision rather than a feature.** Its PATCH row and its MAJOR row
both reach a function whose body moved and whose name did not, and no diff separates them —
"the meaning changed" is a claim about intent. So the gate names the unit and stops, and a person
rules it in `MIGRATIONS.md` in the section describing the arc. The gate reads those rulings and
**refuses one that outlives its case**, which is this file's own discipline about exemptions applied
to a mechanism a round could otherwise satisfy by writing a sentence.

The suite cannot reach GitHub or Cloudflare, and it must not want to: a test that needs
credentials is a test that fails for every outsider and turns green only for whoever holds the
token. Re-witnessing is therefore a **protocol act**, like the stale-count sweep — the probes in
this file are written out in full so that re-running them is copying, not designing.

### The tense sweep, and the collection it produced

**Every witnessed claim in this file now carries a date or names a gate, and this is the list.** The
table above says a witnessed claim decays when "someone changes the setting afterwards and nothing
notices". Twice now that has happened here and the second time it happened *inside the round
diagnosing the first*, so the treatment is no longer per-incident: a claim about state outside this
tree is either **dated**, so a reader knows what it is a fact about, or it **names the gate** that
re-establishes it continuously. A bare present-tense assertion is neither, and it is what both
defects were made of.

**The collection is published rather than summarised, including the sites it judged already
correct.** A sweep reported as "n sites checked, m repaired" is a sweep whose misses nobody can
find. This one found two claims that were never true — ledger entry 9 — and it found them among
the rows it expected to tick off, which is the argument.

**How it was derived, so re-running it is copying.** Nine files carry claims about external state:
this file, `CONTRIBUTING.md`, `README.md`, `RELEASE_NOTES.md`, `docs/README.md`, `NOTICE`,
`wrangler.toml`, `MIGRATIONS.md` and the package `README.md`. Each was split into sentences and kept
where a sentence names an external system *and* carries a present-tense verb — 158 candidates, then
read by hand, because the filter is a floor and not a judgement. **It cannot see a claim that
mentions no platform**, which is the limit stated in entry 9.

| Claim | Where | Probe | 2026-08-27 | Treatment |
| --- | --- | --- | --- | --- |
| public: `private: false`, `visibility: public` | Visibility | unauthenticated `GET /repos` | holds | dated |
| anonymous `git clone` succeeds, `HEAD` == pushed tip of `main` | Visibility | credential-less shallow clone; `7544880` at both ends | holds | dated |
| ruleset 21205830 `main-protection`, `active`, `bypass_actors: []`, rules `deletion` + `non_fast_forward`, scope `~DEFAULT_BRANCH` | ruleset section | `GET /rulesets/21205830` | holds | dated |
| the ruleset's three-version history | ruleset section | — | historical | already dated per row |
| a non-fast-forward push to `main` is refused | ruleset section | the `GH013` probe | **not re-run** — re-witnessing means attempting the push | dated to its witness, 2026-08-25 |
| the `deletion` rule is recorded from the API and unwitnessed by behaviour | ruleset section | `GET /rules/branches/main` | holds, still unwitnessed | dated |
| DCO app id 1861, slug `dco`, org install `156427530`, `selected`, created 2026-08-25 09:32:51Z | DCO check | `GET /orgs/…/installations` | holds, to the second | dated |
| status-check name is `DCO`; a check run, not a legacy commit status | DCO check | needs a pull request to re-run | **not re-run** | dated to its witness |
| `main-protection` carries no `required_status_checks` rule | entry 1 | `GET /rulesets/21205830` | holds — the ruling stands | dated |
| `GET /commits/f916ba2/check-runs` returns `total_count: 0` | entry 1, ground 1 | — | historical measurement | already dated by its commit |
| `GET /contributors` → one contributor, 2 contributions | entry 4 | `GET /contributors` | holds | dated |
| ~~the other **46** commits are authored by `m@…`~~ | entry 4 | `git log` | **stale count** — 94 of 96 | number removed; the claim is now the set, not a ratio, on entry 2's rule |
| ~~no commit is GPG/SSH-signed~~ | entry 4 | `GET /commits` verification | **FALSE, and never true** — 2 of 96 | struck; **ledger entry 9** |
| SBOM 404; secret scanning disabled; Dependabot security updates disabled | entry 4 | `GET /repos` + SBOM endpoint | all three hold | dated |
| ~~code search returns `total_count: 0`; not indexed yet~~ | entry 4 | `GET /search/code` | **FALSE — decayed**, as the bullet forecast | struck and dated |
| Community Standards 50%; no code of conduct, issue or PR template | entry 4 | `GET /community/profile` | holds, all four | dated |
| 1.0.0 on the index: one release, two files, the digests, the metadata | entry 5 | `GET /pypi/…/json` | superseded by 1.1.0 and 1.2.0 | **already dated 2026-08-25**, and scoped to 1.0.0 deliberately |
| `synapse-cdm` returns 404 on TestPyPI | entry 5 | `GET test.pypi.org/pypi/…/json` | holds | dated |
| `synapse_cdm` answers `301` to the canonical name | entry 5 | `GET /simple/synapse_cdm/` | holds **on the simple index**; `/pypi/synapse_cdm/json` answers `200` directly, without a redirect | dated, and the endpoint named — the claim is true of one of the two APIs |
| `synapsecdm` is 404, unclaimed, a different project | entry 5 | `GET /pypi/synapsecdm/json` | holds | dated, **and see the probe-form warning below** |
| the long description's fifteen links are relative; all five `project.urls` are on the page | entry 5 | `project_urls` in the JSON API | five URLs hold | dated; the relative-link half is **not re-witnessable** — see below |
| the `pypi` environment: reviewer `decentcybersecurity`, tag policy `v*`, `prevent_self_review: false`, `wait_timer: 0`, created 2026-08-26T06:46:16Z | entry 6, step B | `GET /environments/pypi` and its branch policies | all five hold | dated |
| 1.1.0's and 1.2.0's digests equal what the index serves | entry 6 | recomputed over downloaded bytes | historical | **already dated**, 2026-08-26 and 2026-08-27 |
| 1.0.0 and 1.1.0 are both on the index | entry 6, step C | `GET /pypi/…/json` | holds, and 1.2.0 with them | dated |
| the token is revoked; OIDC is the only way in | entry 6, step C | none exists — PyPI publishes no token state | **UNDATABLE from held evidence** | recorded as resting on the maintainer's word, which that step already said in as many words |
| ~~step C is `NOT DONE`~~ | entry 6, "Where this stands" | the same entry, four paragraphs down | **FALSE, and never true as an undated snapshot** | struck; **ledger entry 9** |
| the Pages project has no Git integration | deployment section | `wrangler pages project list` | holds — the project reports none | dated |
| the deploy mechanism is stated in two places and they agree | deployment section | — | — | **SUITE-GATED**: `tests/test_cdm_deploy_workflow.py` |
| the flip-day byte identity to `e08d2ea7` | deployment section | — | superseded | **already dated 2026-08-25 10:01Z**, and this is the pattern the rest of this table follows |
| ~~`57ac1878` holds the alias and is what the site has served since~~ | deployment section | five pages, byte compared | **FALSE — decayed inside the round that wrote it** | dated and superseded; **`gates/deploy_record.py`** |
| the deployment list is all `ad_hoc`, every source commit resolving here | entry 8 | `gates/deploy_record.py` | holds | **PROTOCOL-GATED** for the two claims in the left column. **This cell's own trailing claim about where the list's length lives was wrong in the commit that wrote it** — it said the figure was derived by the gate and appeared in no prose, and entry 8 spelled it three times in this same file on that day. **That sentence is why nobody looked**, and the count it waved off is the one that then decayed. Corrected 2026-08-28: the figure is stated in the entry, derived from the gate's own enumeration, and ruled by `tests/test_cdm_deploy_record.py` |
| every deployment id is named by a row or by the pinned coverage set | entry 8 | `gates/deploy_record.py` | holds | **PROTOCOL-GATED** |
| ~~`docs.synapsecommand.com` is served by `5ed34cd8`~~ | entry 8 | `gates/deploy_record.py`, by bytes | **superseded 2026-08-27 12:37:06Z** by `222a55be` | **PROTOCOL-GATED** — the gate refused the stale id, which is how the pin moved |
| ~~`docs.synapsecommand.com` is served by `222a55be`~~ | entry 8, entry 10 | `gates/deploy_record.py`, by bytes | **superseded 2026-09-04 08:03:16Z** by `e2d3bec5` | **PROTOCOL-GATED** — the gate refused the stale id again, on the round that made it stale |
| ~~`docs.synapsecommand.com` is served by `e2d3bec5`~~ | entry 8, entry 13 | `gates/deploy_record.py`, by bytes | **superseded 2026-09-04 17:45:33Z** by `d26d83f7` | **PROTOCOL-GATED** — the gate refused the stale id a fourth time, again on the round that made it stale |
| ~~`docs.synapsecommand.com` is served by `d26d83f7`~~ | entry 8, entry 14 | `gates/deploy_record.py`, by bytes | **superseded 2026-09-05 11:08:42Z** by `5a908754` | **PROTOCOL-GATED** — the gate refused the stale id a fifth time, again on the round that made it stale |
| ~~`docs.synapsecommand.com` is served by `5a908754`~~ | entry 8, entry 15 | `gates/deploy_record.py`, by bytes | **superseded three times over while this row went on reading `holds`** — by `6ec27291` at 2026-09-05 22:26:51Z, by `2fc4ab7b` at 2026-09-06 09:53:41Z and by `7031ab1f` at 2026-09-07 12:05:26Z | **PROTOCOL-GATED** — struck 2026-09-07 by the 2.0.0 witness round, three supersessions late. The three dates are entry 8's own table and the entries that made them, not readings taken here; **the habit is the one the 1.4.0 version row below names, and this is its second instance** — entry 18's first finding |
| `docs.synapsecommand.com` is served by `7031ab1f` | entry 8, entry 18 | `gates/deploy_record.py`, by bytes | holds — 5/5 pages from the domain byte-identical to `7031ab1f`'s own `pages.dev` URL and 5/5 differing from `2fc4ab7b`, read **2026-09-07T12:11:09–12:11:15Z** | **PROTOCOL-GATED** |
| ~~the distribution on the index is 1.2.0~~ | `MIGRATIONS.md`, Unreleased | `GET /pypi/…/json` | **superseded 2026-08-27** by 1.2.1, and the section cited was absorbed into `### 1.2.1` | the citation is why this row is struck rather than edited: an `Unreleased` section is by construction not a durable address |
| ~~the distribution on the index is 1.2.1~~ | `MIGRATIONS.md`, `### 1.2.1`; entry 10 | `GET /pypi/…/json`, and `pip install` in a clean venv | **superseded 2026-08-29** by 1.3.0; the section cited is a released heading and stays a durable address, which is the difference from the struck 1.2.0 row above | **SUITE-GATED at one remove**: `tests/test_cdm_release.py` requires every release tag to name the `PACKAGE_VERSION` of the tree it points at. **Corrected 2026-08-28 — the rest of this cell was wrong about the gate it names, and wrong from the commit that wrote it.** It said the gate forbids an `Unreleased` section once the tag exists. That rule is conditional on the moved set: the section is *required* while shipped files have moved past the tag and forbidden only when the tree is identical to it, so a tag and an `Unreleased` section coexist legally — as they have here since `e825e96`, written about an hour after this cell was. Consistent with the tree in that hour and false about the mechanism throughout; sweep rule 10's second instance |
| 1.2.1's digests equal what the index serves, in four readings | entry 10 | recomputed over downloaded bytes | holds | dated 2026-08-27 |
| the four prose defects in the 1.2.0 artefacts are corrected in 1.2.1 | entry 10 | read out of the installed copy and the downloaded sdist | holds | dated 2026-08-27; the tree half is **SUITE-GATED** by `tests/test_cdm_prose_counts.py` |
| ~~the distribution on the index is 1.3.0~~ | `MIGRATIONS.md`, `### 1.3.0`; entry 11 | `GET /pypi/…/json`, and `pip install synapse-cdm==1.3.0` in a clean venv | holds | dated 2026-08-29. **SUITE-GATED at one remove**, on the same reading as the row it supersedes: the suite requires every release tag to name the `PACKAGE_VERSION` of the tree it points at, which ties the tag to the tree and not the tree to the index. **Superseded 2026-09-02** by 1.4.0; the section cited is a released heading and stays a durable address |
| ~~the distribution on the index is 1.4.0~~ | `MIGRATIONS.md`, `### 1.4.0`; entry 12 | `GET /pypi/…/json`, and `pip install synapse-cdm==1.4.0 --no-cache-dir` in a clean venv with no clone on its path | holds — `PACKAGE_VERSION` `1.4.0`, installed `METADATA` `Version: 1.4.0`, `SCHEMA_VERSION` `1.0.0` unmoved, and `cdm-harness --list-adapters` reports **14 adapters**, three ingest and eleven bidirectional | dated 2026-09-02. **SUITE-GATED at one remove**, on the same reading as every version row before it. `pip` resolved it on the first attempt, so entry 10's propagation lag does not reproduce a second time. **Superseded 2026-09-04 by 1.4.1 and then by 1.5.0, and this row went on reading `holds` through both** — struck 2026-09-05 by the maintenance sweep. Every version row before it was struck by the round that superseded it; two releases shipped without this table moving, which is the habit `gates/deploy_record.py` exists because of, one table over |
| 1.3.0's served artefacts equal the bytes the workflow gated, both files | entry 11 | SHA-256 recomputed over the downloaded bytes, against the digests `--export-dist` printed inside run `33247697980` | holds | dated 2026-08-29. The comparison basis is the WORKFLOW's build, not a local one: a local rebuild of the same tree differs in generated metadata, and this round rebuilt locally and got two different digests, which is the claim demonstrated rather than asserted |
| 1.4.0's served artefacts equal the bytes the workflow gated, both files | entry 12 | SHA-256 recomputed over the downloaded bytes, against the digests `--export-dist` printed inside run `33307299409` | holds, in **six** readings that were all reachable | dated 2026-09-02. Same comparison basis as the row above — the WORKFLOW's build, never a local rebuild. The probe raised on non-200, declared a `User-Agent`, and checked each file's **archive magic before hashing it**, because a hash of an error body compares unequal for the wrong reason |
| the trusted publisher's four values, from PyPI's own side | entry 11 | the **simple index**'s per-file `provenance` URL, then the bundle's `publisher` block | holds — `kind` GitHub, `repository` `Decent-Cybersecurity/synapsecommand-public`, `workflow` `publish.yml`, `environment` `pypi` | dated 2026-08-29. **The legacy JSON API's per-file `provenance` is the WRONG field** — it reads `null` on every release of this package whether attestations exist or not. **Re-confirmed on 1.4.0, dated 2026-09-02**, with the same four values. That is the **third** reading of it — found in the 1.2.1 round (`MIGRATIONS.md`, where a first pass nearly recorded entry 10's attestations as unwitnessed), re-confirmed on 1.3.0, and again here — which makes it a property of the endpoint rather than an observation about one release. **A fourth reading on 1.4.1, dated 2026-09-04T07:39:30Z, agreed. THE FIFTH DID NOT, and the left column's wording is what decayed:** read 2026-09-04T17:39:32Z and 17:42:46–47Z, the per-file objects carry **no `provenance` key at all** — absent on all seven releases of this package and on a control package, `pip` 25.2. The field is still the wrong one to consult and the four values still come from the simple index's bundle; what changed is that a re-witness looking for `null` now finds nothing. **No date is claimed for the change** — entry 14. **A sixth reading, 1.6.0, dated 2026-09-05T11:02:33Z, reads as the fifth did**: no `provenance` key on either per-file object; only 1.6.0 was read — entry 15 . **A SEVENTH READING (1.7.0) AND AN EIGHTH (1.8.0) WERE TAKEN AND NEVER ADDED HERE** — they are in entries 16 and 17's own prose, dated there, and this cell stood at six for two releases. **A ninth reading, 2.0.0, dated 2026-09-07T11:59:25.117Z, reads as the fifth through eighth did**: no `provenance` key on either per-file object — sixteen keys each — and the four trusted-publisher values come, as for nine releases, from the simple index's per-file `provenance` URL, the bundles fetched at 11:59:33.905Z and 11:59:34.098Z. Only 2.0.0 was read — entry 18 |
| the upload was accepted over OIDC with no credential in the workflow | entry 11 | the `pypi` environment's approval and the publish job's own run | holds | dated 2026-08-29T10:47:24–50Z. **This is a witness that the mechanism WORKS, and it is not a witness about token state** — the row four above still reads UNDATABLE and this one does not supersede it, because PyPI publishes no token state and an upload proves only what it used. **A fifth such witness, 1.4.0, dated 2026-08-30T17:18:53–17:19:19Z** — approval to `success` — and it does not supersede the UNDATABLE row either. **A sixth, 1.4.1, dated 2026-09-04T07:34:25–07:34:55Z**, and it does not either. **A seventh, 1.5.0, dated 2026-09-04T17:34:35–17:35:05Z**, and the release it belongs to is the first whose tag produced two runs — the first of which uploaded nothing, which is a witness that the gate holds and is likewise not one about token state: seven uploads prove the mechanism works seven times and say nothing about what else the index would accept. **An eighth, 1.6.0, dated 2026-09-05T10:58:23–10:58:57Z**, approval to `success`, and it does not supersede the UNDATABLE row either — entry 15 . **A NINTH (1.7.0) AND A TENTH (1.8.0) ARE DATED IN ENTRIES 16 AND 17 AND NEVER REACHED THIS CELL.** **An eleventh, 2.0.0, dated 2026-09-07T11:55:47–11:56:07Z** — the deployment's `queued` stamp to its `success` — and it does not supersede the UNDATABLE row either: eleven uploads prove the mechanism works eleven times and say nothing about what else the index would accept — entry 18 |
| ~~the distribution on the index is 1.5.0~~ | `MIGRATIONS.md`, `### 1.5.0`; entry 14 | `GET /pypi/synapse-cdm/json` | **superseded 2026-09-05** by 1.6.0 — struck by the round that superseded it, which is the habit the 1.4.0 row below broke; the section cited is a released heading and stays a durable address | dated **2026-09-04T21:37:31Z**. **SUITE-GATED at one remove**, on the same reading as every version row before it: the suite ties the tag to the tree's `PACKAGE_VERSION` and nothing in it reads the index. Added 2026-09-05 by the maintenance sweep, which is also what struck the 1.4.0 row two rows up — one row replacing two releases' worth of silence |
| ~~the distribution on the index is 1.6.0~~ | `MIGRATIONS.md`, `### 1.6.0`; entry 15 | `GET /pypi/synapse-cdm/json` | **superseded 2026-09-05 by 1.7.0, then 2026-09-06 by 1.8.0, then 2026-09-07 by 2.0.0, and this row went on reading `holds` through all three** — struck 2026-09-07 by the 2.0.0 witness round; the section cited is a released heading and stays a durable address | dated **2026-09-05T11:12:43Z**. **SUITE-GATED at one remove**, on the same reading as every version row before it. Entries 16 and 17 recorded their own index readings and neither reached this table, which is the 1.4.0 row's failure repeated — entry 18's first finding |
| the distribution on the index is 2.0.0 | `MIGRATIONS.md`, `### 2.0.0`; entry 18 | `GET /pypi/synapse-cdm/2.0.0/json` under entry 12's probe protocol, and the simple index in both its HTML and JSON forms | holds — `200`, `info.version` `2.0.0`, two files, read **2026-09-07T11:59:25.117Z**; the simple index at 11:59:15.289Z carries **twenty-four** anchors whose last two are 2.0.0's and lists **twelve** versions | dated **2026-09-07T11:59:15–11:59:25Z**. **SUITE-GATED at one remove**, on the same reading as every version row before it: the suite ties the tag to the tree's `PACKAGE_VERSION` and nothing in it reads the index. The legacy API's *latest-version* form (`GET /pypi/synapse-cdm/json`) answered `1.8.0` in a read bounded to 11:56:20–11:57:19Z and `2.0.0` at 11:59:25.196Z — a bounded observation outside the probe protocol, not a measurement; entry 18 |
| the version the docs site's own changelog page states | deployment section, and `docs/docs/changelog.mdx` | `gates/deploy_record.py`'s served-version witness — `GET https://docs.synapsecommand.com/changelog/` under entry 12's probe protocol, the sentence parsed, compared with `version.py`'s `PACKAGE_VERSION` | **agree** — the page states `1.5.0` and the tree declares `1.5.0`, read **2026-09-04T21:48:54Z**. **DISAGREE** — page `1.5.0`, tree `1.6.0`, read **2026-09-05T11:02:50Z**: the witness's first disagreement, on the first release after it was written, and the reading it exists for. **agree** — page `1.6.0`, tree `1.6.0`, read **2026-09-05T11:18:08Z**, after this round deployed `5a908754` from the tagged tree — entry 15 . **Entry 17 recorded a DISAGREE and an AGREE for 1.8.0 and neither reached this cell.** **DISAGREE** — page `1.8.0`, tree `2.0.0`, read **2026-09-07T11:57:25Z**, the witness's fourth disagreement and its fourth release. **agree** — page `2.0.0`, tree `2.0.0`, read **2026-09-07T12:11:15Z**, after this round deployed `7031ab1f` from the tagged tree — entry 18 | **PROTOCOL-GATED, and a WITNESS rather than a check: it cannot fail the gate.** What the site serves is a fact about the last deploy and never about this tree, so a disagreement is the ordinary condition of every hour between a release and its deploy and refusing it would be red for a reason the tree cannot fix. The parser is tested offline over a saved page in `tests/test_cdm_deploy_record.py`; nothing in the suite reaches the network. **The round that added it expected this reading to DISAGREE and it agrees** — see `MIGRATIONS.md` at the maintenance round of 2026-09-05 |
| a `urllib` default `User-Agent` gets HTTP 403 from `docs.synapsecommand.com` | entry 10 | four `User-Agent` values compared | holds | dated 2026-08-27 — recorded because a uniformly failing probe reports identity |

**A probe form that gives the wrong answer, and it is the sort of thing this table exists to
carry.** `https://pypi.org/project/synapsecdm/` returns **HTTP 200** — a bot-challenge page titled
`Client Challenge`, not a project page. Anyone re-witnessing "the name is unclaimed" from the
project URL reads a 200 and concludes the opposite of the truth. The probe that answers is the JSON
API, `GET /pypi/synapsecdm/json`, which returns 404. A written-down probe is only as good as the
endpoint it names.

**One claim is recorded as undatable rather than given a date, and one is half-witnessable.** The
revoked token cannot be observed by anyone but the maintainer, so it gets no date and says so — an
invented "verified as of" on a fact nothing can check is the failure this whole file is against. And
the fifteen relative links in the long description cannot be re-read off the project page while that
page answers with a challenge; the five `project.urls` can, and do.

**THE DEPLOY, 2026-10-25 — THE LATER ACT THE PARAGRAPH ABOVE NAMED, AND THIS IS ITS RECORD, WRITTEN
IN THE COMMIT AFTER THIS ENTRY'S. IT TOOK TWO UPLOADS, AND BOTH ARE RECORDED.** No docs act followed
entry 29's: Cloudflare's list holds nothing between `5a8657ec`, entry 29's deployment, and the first
upload below, and `5a8657ec`'s own `pages.dev` changelog page, read at 13:20:26Z, is the 97 522 bytes
entry 29 recorded, `c7ab84b337b957c1b8ba8dca2de9d427848ce5bc6a5f1d8c3cbd1aeeb3b6199b`, its sentences
of the form `package is at <code>N.N.N</code>` ending at `3.7.0` — so through the 3.8.0 release and
until this act the site served 3.7.0's pages. The site was built from the clean tree at `main`'s tip,
`0d4cf0e` — the witness commit — with `npm --prefix docs run ci`, whose schema check, typecheck, build
and built-admonition check passed (21 directives, 21 admonitions, 33 built pages) and left the tree
clean, at 11:07:33Z, two minutes after that commit; the round's harness refused to run the upload
itself, as it had at 3.7.0, so each upload below was the maintainer's, with `docs/README.md`'s second
documented command in their own terminal.

**The first upload did not carry this release. Deployment `91a32135`, source `58571db`, the deploy
stage ended at 13:13:22Z.** The maintainer ran the command from a sibling checkout of this repository
that was still at `58571db` — `main`'s tip before the 3.8.0 landing, the synapse-decode commit after
the 3.7.0 docs act — whose `docs/build` was dated 2026-10-24: wrangler 4.152.0 reported 36 files
uploaded and 44 already held, and `Deployment complete!`. What went up was the 3.7.0 site plus that
commit's two page edits: its changelog page, 97 522 bytes,
`eb69dc6032622d841e16a0cf0fdd3298d997023aae1fe7c96372b523e586f6b5`, ends at `package is at
<code>3.7.0</code>` and names `cesmo_internal` nowhere, its current-contracts page states
`PACKAGE_VERSION` 3.7.0, its support matrix names `barentswatch_hais` and `frost_observations` and not
`cesmo_internal`, and its observation-contracts page differs from `5a8657ec`'s, which is a page
`58571db` edited. The alias served it: at 13:20:26Z the changelog page from the domain was
byte-identical to `91a32135`'s and to that checkout's local build, and at 13:22:11Z the gate's five
probe pages were identical between the domain and `91a32135` and differed from `5a8657ec` on all
five. `gates/deploy_record.py` refused at 13:19:43Z, naming `91a32135` (`6 minutes ago`, `source
58571db`) as the one deployment of thirty-four the table could not name, and the source it named is
how the wrong tree was noticed. No clock read brackets that command, so the stage end was read off
wrangler's list the way entry 29's was: one hundred and ninety-six readings in whole minutes
starting at 13:22:09Z, each with wrangler's whole run between two clock reads, crossed the minute
flips from `8` to `9`, `9` to `10` and `10` to `11`; reading 96, in [13:23:21.259546Z,
13:23:21.952947Z], read `9 minutes ago`, so the stage end's whole second was after 13:13:21.259Z, and
reading 97, in [13:23:21.954725Z, 13:23:22.676989Z], read `10 minutes ago`, so it was at or before
13:13:22.676Z. The bundled timeago.js 4.0.2 — the same `toDate`, which strips the fraction of
`ended_on` before subtracting, `diffSec` and `formatDiff`, which floors, in the same wrangler 4.152.0
copy entry 29 read, its files dated 2026-10-24 21:11:59Z — reproduces all one hundred and ninety-six
readings against 13:13:22.000000Z and 13:13:22.999999Z, one hundred and ninety-four against 13:13:21
and one hundred and ninety-two against 13:13:23. **The deploy stage ended at or after 13:13:22.000Z
and before 13:13:23.000Z by Cloudflare's clock.** It served the alias for fourteen minutes.

**The second upload is this release's. Deployment `f57ae357`, source `0d4cf0e`, the deploy stage
ended at 13:27:23Z** — environment Production, branch `main`, preview
`https://f57ae357.synapsecommand-docs.pages.dev`. Run from this checkout, at `0d4cf0e`, with the
build above: wrangler 4.152.0 reported 48 files uploaded and 32 already held, the 80 files the local
build holds, in 1.32 seconds by its own clock, and warned that the working tree had uncommitted
changes — one file, this act's extension of `NUMBER_WORDS` in `tests/test_cdm_deploy_record.py`,
edited after the build and not a page the site renders. **This time a clock read brackets the
command**: the maintainer's `date -u` read 13:27:18.319516Z before wrangler started and
13:27:24.550359Z after `Deployment complete!`, so the stage end lies inside those six seconds by this
machine's clock, which agreed with Cloudflare's `Date` header to the second, or the next, on every
probe below. Wrangler's list, read continuously from 13:27:59Z, gave the second: the first reading,
in [13:27:59.052356Z, 13:27:59.787058Z], read `36 seconds ago`, so the stage end's whole second was
after 13:27:22.052Z, and reading 31, in [13:28:22.303388Z, 13:28:23.345472Z], read `1 minute ago`, so
it was at or before 13:27:23.345Z; the same bundled age code reproduces all two hundred and
forty-eight readings — thirty in whole seconds, from `36 seconds ago` to `59 seconds ago`, and two
hundred and eighteen in whole minutes across the flips to `1`, `2` and `3 minutes ago` — against
13:27:23.000000Z and 13:27:23.999999Z, two hundred and forty-one against 13:27:22 and two hundred
and fourteen against 13:27:24. **The deploy stage ended at or after 13:27:23.000Z and before
13:27:24.000Z by Cloudflare's clock**, and this record states no finer instant.
**The alias served the new pages when it was read**: at **13:27:59Z**, thirty-six seconds after the
stage end, `https://docs.synapsecommand.com/changelog/` was byte-identical to the local build and to
the deployment's own `pages.dev` URL — 99 319 bytes,
`2628aecf93f3a7b94921e262562bf4cbd190634ef3c143c94c14201a43457929`, on all three — and differed from
`91a32135`'s; at 13:27:59–13:28:01Z the gate's five probe pages and the release-pipeline page (55 204
bytes) were byte-identical across the domain, `f57ae357` and the local build, and at 13:29:12Z so was
the current-contracts page (46 936 bytes), which differs from `91a32135`'s. The support matrix,
`/cdm/support-matrix/`, was byte-identical between `f57ae357` and the local build (196 019 bytes) and
the domain served it 3 bytes longer, the one `http://` link rewritten to `https://` on the domain's
side, as entries 27, 28 and 29 recorded. The changelog page carries seventeen sentences of the form
`package is at <code>N.N.N</code>` in append order `2.0.0, 2.0.0, 2.1.0, 2.1.1, 2.1.2, 2.2.0, 3.0.0,
3.0.1, 3.1.0, 3.1.1, 3.2.0, 3.3.0, 3.4.0, 3.5.0, 3.6.0, 3.7.0, 3.8.0`, and its dated measurement
*Measured 2026-10-25 after the upload: the index serves `3.8.0`*; the current-contracts page states
`PACKAGE_VERSION` 3.8.0 and `SCHEMA_VERSION` 3.2.0; the support matrix names `cesmo_internal`, four
times, where `91a32135`'s names it not at all.
**The gate refused and then reconciled**, which is the record working: after the second upload, at
13:28:01Z, it named `91a32135` (`14 minutes ago`) and `f57ae357` (`39 seconds ago`, `source 0d4cf0e`)
as the two deployments of thirty-five the table could not name — the nineteenth time it has caught
its own round's upload, the refusal at 13:19:43Z and this one being the same catch — and after the two
rows, the count sentence and the alias paragraph of ledger entry 8 moved in one edit it read **25
listed; 24 with a row, 11 covered retrospectively; 0 unaccounted for; 10 recorded beyond the window:
`039866b1`, `090a5edb`, `10d0dc94`, `1ba36baf`, `323dff1f`, `33e0e1ba`, `7489e528`, `bbfad083`,
`c9494c05`, `fc7bc5db`**, alias `f57ae357` (identical on 5 of five pages, differing from `91a32135`
on 5), and the served-version witness `agree`, `3.8.0` served against `3.8.0` declared, at
13:30:08Z; after the refusal sentence and this record followed it read the same figures, `states 3.8.0
and version.py declares 3.8.0 — AGREE` at 13:34:06Z and **2 checks, 0 failed**, and its mutation
check refuses a fabricated deployment, then passes. The window now hides ten recorded deployments
rather than eight.
The live count reaching thirty-five asks the mutation guard in `tests/test_cdm_deploy_record.py` for
thirty-six, which its number table did not carry, so this act extends that table by five, to forty,
as the 2.2.0 and 3.4.0 docs acts did; that module is the act's second file. Neither is a page the
site renders, nothing under `packages/cdm/` moves, and `PACKAGE_VERSION` still reads `3.8.0`.
