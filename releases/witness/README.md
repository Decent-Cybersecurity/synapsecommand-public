# Witness records

One JSON document per milestone release, named `<version>.json`. SOIF Part 1 §53 requires the
record; it fixes one property rather than a schema — the record **MUST be deterministic and
verifiable** — and this directory's whole design follows from taking that literally.

**Deterministic** means the same release produces the same bytes. Nothing in a record is a
measurement of the machine that wrote it: every digest is over an artefact, every instant comes
from an API rather than from a local clock, and the record is written with sorted keys.

**Verifiable** means there is a command that disagrees when the record is wrong:

```bash
python gates/witness_verify.py releases/witness/2.1.2.json            # index + Release, and its SHA256SUMS
python gates/witness_verify.py releases/witness/2.1.2.json --offline  # no network
python gates/witness_verify.py releases/witness/2.1.2.json --download # also re-hash the bytes, index and Release
python gates/witness_verify.py releases/witness/2.1.2.json --offline --assets <dir>  # re-hash a `gh release download`
python gates/witness_verify.py releases/witness/2.1.2.json releases/witness/2.2.0.json releases/witness/3.0.1.json releases/witness/3.1.1.json releases/witness/3.2.0.json releases/witness/3.3.0.json releases/witness/3.4.0.json releases/witness/3.5.0.json releases/witness/3.6.0.json releases/witness/3.7.0.json releases/witness/3.8.0.json releases/witness/3.9.0.json releases/witness/3.9.1.json releases/witness/3.10.0.json releases/witness/3.11.0.json releases/witness/3.12.0.json releases/witness/3.13.0.json --offline  # every record here
```

What each mode re-derives is stated in the verifier's own header, mode by mode, and on the
release-pipeline page. (Until 2026-09-16 the example paths above named `2.1.0.json`, a record
that never existed — `v2.1.0` was refused by its own gates — and the verifier compared no asset
digest at all; `tests/test_cdm_witness.py` now requires every path quoted here to be a file.)

A record that asserts its own correctness is not evidence of anything. `PUBLICATION.md` ledger
entry 5 is what that costs once it reaches an index: a step everybody believed had run, discovered
missing afterwards from a 404.

## Who writes one, and who commits it

The release pipeline's `witness` job produces the record **after** the upload, from readings of
PyPI's JSON API and the Release API — the two sources that can only be read once the release
exists. It uploads it as the Release asset `witness-<version>.json`.

**As of 2026-09-17 that job had never produced a committed record, and it had executed twice; on
2026-09-20 its third execution produced this directory's first pipeline-built record, `3.0.1.json`,
and the paragraph after this history says how.**
On the `v2.1.2` run it failed at its own verification step because the builder read an instant
off a key the approvals endpoint does not carry; the repair (round PW) was not an ancestor of
that tag, and `2.1.2.json` in this directory was built by hand with the repaired builder over
that run's inputs, under a ruling `PUBLICATION.md` entry 19 records. On the `v2.2.0` run
([35200069387](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35200069387),
2026-09-17) the repaired job ran for the first time, and its build step succeeded: the read
grants (`actions: read`, `deployments: read`), the attestation fetch by the wheel's digest and
the builder's `--attestation-bundles` — all added on 2026-09-16 and, until that run, never
executed on a tag — read the approvals, the deployment's status history and the attestation
store and wrote `witness-2.2.0.json for v2.2.0 (2 files, 1 approval(s))`. Its verify step,
`--download --assets assets` with a token, then refused that record with *an approval entry has
neither a `review_file` nor a `comment`, so nothing says what it was taken on*, because the
`pypi` approval was given with an empty comment; the attach step was skipped, and the Release
carries no `witness-2.2.0.json`. `2.2.0.json` here was built by hand with the same builder over
that run's own inputs, plus the one argument the next section describes, and `PUBLICATION.md`
entry 20 records the ruling. The release procedure in `MIGRATIONS.md` says to confirm the job
succeeded before the witness round commits anything, and since 2026-09-17 also says what the
approval comment must carry so that it can — and on `v3.0.1` it did. `tests/test_cdm_witness.py`
holds this paragraph to the directory: it went red the day the third record landed, was rewritten
to say what that run did, and goes red again on a fourth.

**`3.0.1.json` is the pipeline's own record, 2026-09-20.** On the `v3.0.1` run
([35514833652](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35514833652))
the `witness` job succeeded end to end, its third execution on a tag push. Its build step read the
run's one approval — given at 14:43:10Z with a comment naming the readiness report at the release
commit, so `review_file` is derived from the comment and designated by nobody — and the `pypi`
deployment's status history (`waiting` 14:19:09Z, `queued` 14:43:10Z, `in_progress` 14:43:12Z,
`success` 14:43:39Z), under the `actions: read` and `deployments: read` grants; fetched the
attestation store by the wheel's digest and handed the builder `--attestation-bundles`; and wrote
`witness-3.0.1.json for v3.0.1 (2 files, 1 approval(s))`. Its verify step, `--download --assets
assets` with a token, read `VERIFIED witness-3.0.1.json (3.0.1, against the index and Release and
the assets under assets)`. Its attach step uploaded the file to the Release, where it is the ninth
asset, 2 188 bytes, sha256 `32cd277e2f68157de29188a0d59ef136ebe19dc63b3b37788934ea5049292acd`.
`3.0.1.json` here is that asset byte for byte — the same digest, which `tests/test_cdm_witness.py`
holds — downloaded by the witness round and verified again, offline against the Release download
and online with `--download`, before it was committed. `PUBLICATION.md` entry 21 is the ledger's
account, and the run before it, 35200069387, is the refusal this success is measured against.
This is the first release whose committed record is the pipeline's own; the two before it say in
the paragraph above why theirs are not.

**`3.1.1.json` is hand-built again, 2026-09-22 — the fourth execution, refused for the 2.2.0 reason.**
On the `v3.1.1` run
([35695633330](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/35695633330))
five of the six jobs succeeded and the `witness` job failed. Its build step read the run's one
approval — given at 09:06:01Z with an EMPTY comment — and the `pypi` deployment's status history
(`waiting` 07:46:54Z, `queued` 09:06:01Z, `in_progress` 09:06:04Z, `success` 09:06:29Z), fetched the
attestation store by the wheel's digest, and wrote `witness-3.1.1.json for v3.1.1 (2 files, 1
approval(s))`. Its verify step refused that record with *an approval entry has neither a
`review_file` nor a `comment`, so nothing says what it was taken on*, exactly as run 35200069387's
did; the attach step was skipped, and the Release carries no `witness-3.1.1.json`. `3.1.1.json` here
was built by hand with the same builder over that run's own inputs, re-fetched from the APIs, plus
the `--review-file` argument the 2.2.0 paragraph below describes — 1 988 bytes, sha256
`932fdf8f2e51e47a520cabbf25887d1ecd6a8e57ad0dca41f22a9a30725fb2aa`, one line different from the
refused shape (`c5f2b2d1…`, 1 844 bytes) — and verified offline against a `gh release download`,
online with `--download`, and over all four records before it was committed. `PUBLICATION.md` entry
23 records the ruling, the empty comment and the designation. The directory holds four records:
three built by hand and the pipeline's one.

**`3.2.0.json` is the pipeline's own record again, 2026-10-06 — the fifth execution, and the rule
followed.** On the `v3.2.0` run
([37459980438](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/37459980438))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 13:19:10Z by `decentcybersecurity` with a comment naming the readiness report at the tagged
commit, so `review_file` is derived from the comment and designated by nobody — and the `pypi`
deployment's status history (`waiting` 13:17:47Z, `queued` 13:19:10Z, `in_progress` 13:19:14Z,
`success` 13:19:41Z), fetched the attestation store by the wheel's digest, and wrote
`witness-3.2.0.json for v3.2.0 (2 files, 1 approval(s))`. Its verify step, `--download --assets
assets` with a token, read `VERIFIED witness-3.2.0.json (3.2.0, against the index and Release and
the assets under assets)`. Its attach step uploaded the file to the Release, where it is the ninth
asset, 2 188 bytes, sha256 `b0bf6661ab519ff7bdcc87cdf34daa0d2c3d0af77c5b92e387d6c65f9f7277d8`.
`3.2.0.json` here is that asset byte for byte — the same digest, which `tests/test_cdm_witness.py`
holds — downloaded by the witness round and verified again in every mode before it was committed:
offline against the Release download, online with `--download`, with `--download --assets` and a
token, and offline over all five records. `PUBLICATION.md` entry 24 is the ledger's account. Its
approval is the second to follow the rule about the approval comment the release procedure has
carried since 2026-09-17 — `v3.0.1`'s was the first — and the first since the `v3.1.1` approval did
not. The directory
holds five records: three built by hand and two the pipeline's.

**`3.3.0.json` is the pipeline's own record for the third time, 2026-10-08 — the sixth execution,
and the rule followed again.** On the `v3.3.0` run
([37618296352](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/37618296352))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 07:53:54Z on 2026-10-08, the day after the tag was pushed, by `decentcybersecurity` with a
comment naming the readiness report at the tagged commit, so `review_file` is derived from the
comment and designated by nobody — and the `pypi` deployment's status history (`waiting` 13:35:40Z
on 2026-10-07, `queued` 07:53:54Z, `in_progress` 07:53:57Z, `success` 07:54:25Z), fetched the
attestation store by the wheel's digest, and wrote `witness-3.3.0.json for v3.3.0 (2 files, 1
approval(s))`. Its verify step, `--download --assets assets` with a token, read `VERIFIED
witness-3.3.0.json (3.3.0, against the index and Release and the assets under assets)`. Its attach
step uploaded the file to the Release, where it is the ninth asset, 2 188 bytes, sha256
`55c8c01ac0b1601b8cbb58e8f234cb09f2578d4b471d7f2653cf9ce68736303b`. `3.3.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all six
records. `PUBLICATION.md` entry 25 is the ledger's account. Its approval is the third to follow the
rule about the approval comment the release procedure has carried since 2026-09-17, after
`v3.0.1`'s and `v3.2.0`'s. The directory holds six records: three built by hand and three the
pipeline's.

**`3.4.0.json` is the pipeline's own record for the fourth time, 2026-10-16 — the seventh
execution, and the rule followed again.** On the `v3.4.0` run
([38840201037](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/38840201037))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 03:42:44Z on 2026-10-16, the day the tag was pushed, by `decentcybersecurity` with a
comment naming the readiness report at the tagged commit, so `review_file` is derived from the
comment and designated by nobody — and the `pypi` deployment's status history (`waiting` 03:42:02Z,
`queued` 03:42:44Z, `in_progress` 03:42:47Z, `success` 03:43:05Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.4.0.json for v3.4.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.4.0.json (3.4.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 188 bytes, sha256
`05b93eacc299bc0a82d54753c926a7d37e4a94aa13df176c9ba1ce98d75cdd10`. `3.4.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
seven records. `PUBLICATION.md` entry 26 is the ledger's account. Its approval is the fourth to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s and `v3.3.0`'s. The directory holds seven records: three built by hand
and four the pipeline's.

**`3.5.0.json` is the pipeline's own record for the fifth time, 2026-10-17 — the eighth
execution, and the rule followed again.** On the `v3.5.0` run
([38993508970](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/38993508970))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 04:03:38Z on 2026-10-17, the day the tag was pushed, by `decentcybersecurity` with a
comment naming the readiness report at the tagged commit, so `review_file` is derived from the
comment and designated by nobody — and the `pypi` deployment's status history (`waiting` 04:03:10Z,
`queued` 04:03:38Z, `in_progress` 04:03:40Z, `success` 04:04:14Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.5.0.json for v3.5.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.5.0.json (3.5.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 188 bytes, sha256
`6fbb8a01271816d6657d7138c8b94630fbaa3055d40184175ba22a260eb569be`. `3.5.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
eight records. `PUBLICATION.md` entry 27 is the ledger's account. Its approval is the fifth to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s and `v3.4.0`'s. The directory holds eight records: three
built by hand and five the pipeline's.

**`3.6.0.json` is the pipeline's own record for the sixth time, 2026-10-19 — the ninth
execution, and the rule followed again.** On the `v3.6.0` run
([39190348178](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/39190348178))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 07:09:48Z on 2026-10-19, the day the tag was pushed, by `decentcybersecurity` with a
comment naming the readiness report at the tagged commit, so `review_file` is derived from the
comment and designated by nobody — and the `pypi` deployment's status history (`waiting` 04:19:50Z,
`queued` 07:09:48Z, `in_progress` 07:09:51Z, `success` 07:10:17Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.6.0.json for v3.6.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.6.0.json (3.6.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 188 bytes, sha256
`c29fda09f22c8647abb59795df5bbaa842dfcec8f9ca066e1406163880914e09`. `3.6.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
nine records. `PUBLICATION.md` entry 28 is the ledger's account. Its approval is the sixth to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s and `v3.5.0`'s. The directory holds nine
records: three built by hand and six the pipeline's.

**`3.7.0.json` is the pipeline's own record for the seventh time, 2026-10-24 — the tenth
execution, and the rule followed again.** On the `v3.7.0` run
([40119805634](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40119805634))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 20:58:36Z on 2026-10-24, the day the tag was pushed, by `decentcybersecurity` with a
comment naming the readiness report at the tagged commit, so `review_file` is derived from the
comment and designated by nobody — and the `pypi` deployment's status history (`waiting` 20:05:28Z,
`queued` 20:58:36Z, `in_progress` 20:58:39Z, `success` 20:58:59Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.7.0.json for v3.7.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.7.0.json (3.7.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 188 bytes, sha256
`448c436b03f65d9f650a371b15e7927c0266e52b19b36e685eedb16aa4bf0a78`. `3.7.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
ten records. `PUBLICATION.md` entry 29 is the ledger's account. Its approval is the seventh to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s and `v3.6.0`'s. The directory holds
ten records: three built by hand and seven the pipeline's.

**`3.8.0.json` is the pipeline's own record for the eighth time, 2026-10-25 — the eleventh
execution, and the rule followed again.** On the `v3.8.0` run
([40178105604](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40178105604))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 10:19:01Z on 2026-10-25, the day the tag was pushed, by `decentcybersecurity` with a
comment naming the readiness report at the tagged commit, so `review_file` is derived from the
comment and designated by nobody — and the `pypi` deployment's status history (`waiting` 10:17:52Z,
`queued` 10:19:01Z, `in_progress` 10:19:04Z, `success` 10:19:39Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.8.0.json for v3.8.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.8.0.json (3.8.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 188 bytes, sha256
`e9acaf1f29e8e2be066b3ff7219c0650368c29ccb5f8e37d73ecefb6e4b3c6ba`. `3.8.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
eleven records. `PUBLICATION.md` entry 30 is the ledger's account. Its approval is the eighth to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s, `v3.6.0`'s and `v3.7.0`'s. The
directory holds eleven records: three built by hand and eight the pipeline's.

**`3.9.0.json` is hand-built, 2026-10-25 — the `witness` job never started, because the Release
step was refused.** On the `v3.9.0` run
([40231960322](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40231960322))
four of the six jobs succeeded — gate, build, attest and publish, so the wheel and sdist reached the
index at 22:59:53Z and 22:59:55Z — and the `release` job failed: the step running `gh release
create … --notes-file release-notes-3.9.0.md` was refused with `HTTP 422: Validation Failed` and
*body is too long (maximum is 125000 characters)*, the notes the renderer wrote being 133,865
characters. The `witness` job needs `release`, so it was skipped, and there was no Release for it
to read. The Release (id 423717635) was then created by hand from the run's own `dist` and
`assets` artifacts and published at 23:06:44Z; its body is the notes with a one-line pointer to the
asset under the title and their Known limitations section replaced by a notice, and the complete
notes are its `release-notes-3.9.0.md` asset — `PUBLICATION.md` entry 31 measures the difference.
`3.9.0.json` here was built by hand with the same
builder over that run's own inputs, re-fetched from the APIs — the Release payload, the run's one
approval, the `pypi` deployment's status history (`waiting` 22:59:04Z, `queued` 22:59:30Z,
`in_progress` 22:59:33Z, `success` 22:59:59Z), the attestation store's bundle for the wheel and the
run's `assets` artifact — with the job's own arguments, `--attestation-verified-at` being
`2026-10-25T22:59:01Z`, the end of the attest job's verify step; it wrote `witness-3.9.0.json for
v3.9.0 (2 files, 1 approval(s))`, read `VERIFIED` with `--download --assets`, and was attached to
the Release as its ninth asset, 2 188 bytes, sha256
`a8fe3ca981f5a7c4ff8c79313c271c3507817be45adb700db6c5bd66496d8e7a`. `3.9.0.json` here is that asset
byte for byte; the witness round rebuilt it from the same inputs with the same command to the same
bytes, and verified it again offline against a `gh release download`, online with `--download`,
with `--download --assets` and a token, and offline over all twelve records before it was
committed. No `--review-file` was passed: the approval's comment named the readiness report at the
tagged commit, the ninth approval to follow the rule about the approval comment, after `v3.0.1`'s,
`v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s, `v3.6.0`'s, `v3.7.0`'s and `v3.8.0`'s.
`PUBLICATION.md` entry 31 is the ledger's account. The directory holds twelve records: four built
by hand and eight the pipeline's.

**`3.9.1.json` is the pipeline's own record for the ninth time, 2026-10-26 — the twelfth
execution, and the rule followed again.** On the `v3.9.1` run
([40338462124](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/40338462124))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 16:21:38Z on 2026-10-26, the day the tag was pushed, by `decentcybersecurity` with a
comment naming the readiness report at the tagged commit, so `review_file` is derived from the
comment and designated by nobody — and the `pypi` deployment's status history (`waiting` 16:21:20Z,
`queued` 16:21:38Z, `in_progress` 16:21:41Z, `success` 16:22:27Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.9.1.json for v3.9.1 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.9.1.json (3.9.1, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 188 bytes, sha256
`b8985f6d0caac271858055eaf3061dace4324e382ec910a709c12c0390e246d5`. `3.9.1.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
thirteen records. `PUBLICATION.md` entry 32 is the ledger's account. Its approval is the tenth to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s, `v3.6.0`'s, `v3.7.0`'s,
`v3.8.0`'s and `v3.9.0`'s. The directory holds thirteen records: four built by hand and nine the
pipeline's.

**`3.10.0.json` is the pipeline's own record for the tenth time, 2026-12-25 — the thirteenth
execution, and the rule followed again.** On the `v3.10.0` run
([51726062332](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51726062332))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 07:07:25Z on 2026-12-25, the day the tag was pushed, by `decentcybersecurity` with a comment
that states what it rests on, the maintainer's standing instruction of 2026-12-24, and that carries
the readiness report's URL at the tagged commit, so `review_file` is derived from the comment and
designated by nobody — and the `pypi` deployment's status history (`waiting` twice at 07:05:22Z,
`queued` 07:07:25Z, `in_progress` 07:07:30Z, `success` 07:07:51Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.10.0.json for v3.10.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.10.0.json (3.10.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 275 bytes, sha256
`7423c9f96543f165f601e104d6905628c9e34735031743ec774604753cd4e73b`. `3.10.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
fourteen records. `PUBLICATION.md` entry 33 is the ledger's account. Its approval is the eleventh to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s, `v3.6.0`'s, `v3.7.0`'s,
`v3.8.0`'s, `v3.9.0`'s and `v3.9.1`'s. The directory holds fourteen records: four built by hand and
ten the pipeline's.

**`3.11.0.json` is the pipeline's own record for the eleventh time, 2026-12-25 — the fourteenth
execution, and the rule followed again.** On the `v3.11.0` run
([51774795418](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51774795418))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 13:40:31Z on 2026-12-25, the day the tag was pushed, by `decentcybersecurity` with a comment
that states what it rests on, the maintainer's standing instruction of 2026-12-24, and that carries
the readiness report's URL at the tagged commit, so `review_file` is derived from the comment and
designated by nobody — and the `pypi` deployment's status history (`waiting` twice at 13:36:21Z,
`queued` 13:40:31Z, `in_progress` 13:40:45Z, `success` 13:41:03Z), fetched the attestation store by
the wheel's digest, and wrote `witness-3.11.0.json for v3.11.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.11.0.json (3.11.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 275 bytes, sha256
`b206397949033f0cae0e94d5863d7e064dd3935d141f58aee4620f2489db2947`. `3.11.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
fifteen records. `PUBLICATION.md` entry 34 is the ledger's account. Its approval is the twelfth to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s, `v3.6.0`'s, `v3.7.0`'s,
`v3.8.0`'s, `v3.9.0`'s, `v3.9.1`'s and `v3.10.0`'s. The directory holds fifteen records: four built
by hand and eleven the pipeline's.

**`3.12.0.json` is the pipeline's own record for the twelfth time, 2026-12-25 — the fifteenth
execution, and the rule followed again.** On the `v3.12.0` run
([51826310471](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51826310471))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 20:54:52Z on 2026-12-25, the day the tag was pushed, by `decentcybersecurity` with a comment
that states what it rests on, the maintainer's standing instruction of 2026-12-24, and that carries
the readiness report's URL at the tagged commit, so `review_file` is derived from the comment and
designated by nobody — and the `pypi` deployment's status history (`waiting` 20:51:14Z, `queued`
20:54:52Z, `in_progress` 20:54:58Z, `success` 20:55:25Z), fetched the attestation store by the
wheel's digest, and wrote `witness-3.12.0.json for v3.12.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.12.0.json (3.12.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 275 bytes, sha256
`4a24d9368d2c965fe55bc34e0e925df37377d3db38ef81c269433c655ed4f752`. `3.12.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
sixteen records. `PUBLICATION.md` entry 35 is the ledger's account. Its approval is the thirteenth to
follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s, `v3.6.0`'s, `v3.7.0`'s,
`v3.8.0`'s, `v3.9.0`'s, `v3.9.1`'s, `v3.10.0`'s and `v3.11.0`'s. The directory holds sixteen
records: four built by hand and twelve the pipeline's.

**`3.13.0.json` is the pipeline's own record for the thirteenth time, 2026-12-26 — the sixteenth
execution, and the rule followed again.** On the `v3.13.0` run
([51874212006](https://github.com/Decent-Cybersecurity/synapsecommand-public/actions/runs/51874212006))
all six jobs succeeded, the `witness` job included. Its build step read the run's one approval —
given at 03:24:16Z on 2026-12-26, the day the tag was pushed, by `decentcybersecurity` with a comment
that states what it rests on, the maintainer's standing instruction of 2026-12-24, and that carries
the readiness report's URL at the tagged commit, so `review_file` is derived from the comment and
designated by nobody — and the `pypi` deployment's status history (`waiting` 03:21:22Z, `queued`
03:24:16Z, `in_progress` 03:24:22Z, `success` 03:24:45Z), fetched the attestation store by the
wheel's digest, and wrote `witness-3.13.0.json for v3.13.0 (2 files, 1 approval(s))`. Its verify
step, `--download --assets assets` with a token, read `VERIFIED witness-3.13.0.json (3.13.0, against
the index and Release and the assets under assets)`. Its attach step uploaded the file to the
Release, where it is the ninth asset, 2 275 bytes, sha256
`2db1db20df20b0c038287cac1e31e0a8a2b8d36b620a074ee741c03971396d99`. `3.13.0.json` here is that
asset byte for byte — the same digest, which `tests/test_cdm_witness.py` holds — downloaded by the
witness round and verified again in every mode before it was committed: offline against the Release
download, online with `--download`, with `--download --assets` and a token, and offline over all
seventeen records. `PUBLICATION.md` entry 36 is the ledger's account. Its approval is the fourteenth
to follow the rule about the approval comment the release procedure has carried since 2026-09-17,
after `v3.0.1`'s, `v3.2.0`'s, `v3.3.0`'s, `v3.4.0`'s, `v3.5.0`'s, `v3.6.0`'s, `v3.7.0`'s,
`v3.8.0`'s, `v3.9.0`'s, `v3.9.1`'s, `v3.10.0`'s, `v3.11.0`'s and `v3.12.0`'s. The directory holds
seventeen records: four built by hand and thirteen the pipeline's.

**A workflow does not commit to `main`.** The file lands in this directory in the witness round
that follows the release, by the runner, alongside `PUBLICATION.md`'s human-readable ledger entry.
The two are the same facts for two different readers and neither replaces the other: the ledger
entry is prose a person reads once, and the record is what a machine re-checks forever.

## The fields

`gates/witness_verify.py`'s `REQUIRED` tuple is the contract, and
`tests/test_cdm_witness.py::test_the_required_field_list_is_exactly_what_section_53_and_this_repository_name`
holds this list and that tuple together.

| field | what it is |
| --- | --- |
| `release` | the version, without a leading `v` |
| `commit` | the commit the tag points at, 40 hex |
| `tag` | the annotated tag, `v<release>` |
| `tag_object` | the **tag object's** own SHA, which is not the commit's. A lightweight tag has none, and `MIGRATIONS.md` refuses one |
| `github_release` | `{id, url, published_at}` from the Release API |
| `pypi` | `{version, files: [{filename, sha256, upload_time}]}` from the index's JSON API |
| `artifact_sha256` | what the build job hashed, filename → sha256 |
| `sbom_sha256` | `{spdx, cyclonedx}` |
| `evidence_sha256` | the evidence bundle attached to the Release |
| `conformance_sha256` | the sweep `synapse conformance run --all --format json` produced |
| `attestation` | `{bundle_sha256, verified, verified_at}` — the pipeline's own `gh attestation verify` result |
| `released_at` | when the Release was published |
| `approvals` | `[{environment, approved_at, approver, comment, review_file}]` — the `pypi` hold: who released it, the approval comment verbatim, and the public reference the comment names — or, for 2.2.0 and 3.1.1, the reference the ledger's entries 20 and 23 designate — or the empty string |

Four of these are beyond §53's example, and each is here because `PUBLICATION.md` entry 18 had to
state it in prose for want of a field: the tag object, the conformance digest, the attestation
block, and the approval — including what it was taken on, because under the runner protocol (a
private document, not in this repository; `PUBLICATION.md` entry 16 summarises it) an upload can
be approved on a reviewer's verdict, and which verdict is part of what happened.

**What `review_file` meant for 2.1.2, and what it means since 2026-09-16.** `2.1.2.json` records
`review_file: rounds/reports/PR.review.md`. That value is a path in the runner's private, untracked
round apparatus — the reviewer's verdict the approval comment named — and it names what was read,
not a file this repository keeps: `rounds/` has no tracked file, and the record is left as written
because its bytes are the Release asset `witness-2.1.2.json` (`PUBLICATION.md` entry 19 records
the digest). A record the builder writes from this date on carries the approval `comment`
verbatim and puts in `review_file` only a reference a reader of this repository can open — the
first `https://` URL the comment names — or the empty string when it names none; a private path
in the comment stays there and is never lifted into `review_file`. The verifier refuses an
approval with neither field filled, which is what keeps both shapes traceable and the 2.1.2
record valid.

**What `review_file` means for 2.2.0 — designated, not derived (2026-09-17).** The `pypi`
approval of the `v2.2.0` run carried an EMPTY comment: the API's `comment` is `""`, `2.2.0.json`
carries it as such, and the builder wrote `""` into `review_file` too, which is what the
pipeline's verify step refused. The value `2.2.0.json` carries instead —
`https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/5c53e756b9aa31c2881bd4497b2e0b30b7730944/docs/soif-part1-release-readiness.md`,
the release-readiness report at the release commit, the document the release-readiness protocol
says an approval is taken on — was designated by the maintainer in the witness round, and not
named by the approval. It reached the record through the builder's `--review-file URL` flag,
added the same day so the designation is a command rather than an edit: the flag is accepted only
as an `https://` URL, applied only to an approval whose comment names no URL, refused when the
comment names a different one, and never passed by `publish.yml` — the pipeline's record is the
approval's own words or nothing. `PUBLICATION.md` entry 20 states the designation, states that
the comment was empty, and gives both digests: the refused shape's and the committed one's, which
differ in that one line.

**What `review_file` means for 3.0.1 — derived, as the design intends (2026-09-20).** The `pypi`
approval of the `v3.0.1` run carried the comment *Approved on the readiness report at the release
commit:* followed by the report's URL at `89d2c707`, so the builder lifted that URL into
`review_file` from the approval's own words; `--review-file` was not passed, `publish.yml` never
passes it, and the record's `comment` and `review_file` name the same document. It is the first
record in this directory whose `review_file` was derived rather than designated or private.

**What `review_file` means for 3.1.1 — designated, not derived, a second time (2026-09-22).** The
`pypi` approval of the `v3.1.1` run carried an EMPTY comment: the API's `comment` is `""`,
`3.1.1.json` carries it as such, and the builder wrote `""` into `review_file` too, which is what the
pipeline's verify step refused. The value `3.1.1.json` carries instead —
`https://github.com/Decent-Cybersecurity/synapsecommand-public/blob/184a1e3448a097e4a683fb3c70d87ff0c7770b0b/docs/soif-part1-release-readiness.md`,
the release-readiness report at the release commit — was designated by the maintainer after the
fact, in the witness round, and not named by the approval; it reached the record through
`--review-file`, the 2.2.0 route, and `PUBLICATION.md` entry 23 states the designation, states that
the comment was empty, and gives both digests. The weaker form, twice: a designation says what the
maintainer holds the approval to have been taken on, where a derived reference says what the
approver typed.

**What `review_file` means for 3.2.0 — derived, as for 3.0.1 (2026-10-06).** The `pypi` approval of
the `v3.2.0` run carried the comment *Approved on the readiness report at the release commit:*
followed by the report's URL at `298ed9b1`, the commit the tag names, so the builder lifted that URL
into `review_file` from the approval's own words; `--review-file` was not passed, and the record's
`comment` and `review_file` name the same document. It is the second record in this directory whose
`review_file` was derived rather than designated.

**What `review_file` means for 3.3.0 — derived, as for 3.0.1 and 3.2.0 (2026-10-08).** The `pypi`
approval of the `v3.3.0` run carried the comment *Approved on the readiness report at the release
commit:* followed by the report's URL at `e3acf780`, the release commit and the commit the tag
names, so the builder lifted that URL into `review_file` from the approval's own words;
`--review-file` was not passed, and the record's `comment` and `review_file` name the same
document. It is the third record in this directory whose `review_file` was derived rather than
designated.

**What `review_file` means for 3.4.0 — derived, as for 3.0.1, 3.2.0 and 3.3.0 (2026-10-16).** The
`pypi` approval of the `v3.4.0` run carried the comment *Approved on the readiness report at the
release commit:* followed by the report's URL at `af4c21a4`, the release commit and the commit the
tag names, so the builder lifted that URL into `review_file` from the approval's own words;
`--review-file` was not passed, and the record's `comment` and `review_file` name the same
document. It is the fourth record in this directory whose `review_file` was derived rather than
designated.

**What `review_file` means for 3.5.0 — derived, as for 3.0.1, 3.2.0, 3.3.0 and 3.4.0 (2026-10-17).**
The `pypi` approval of the `v3.5.0` run carried the comment *Approved on the readiness report at the
release commit:* followed by the report's URL at `da2e197d`, the release commit and the commit the
tag names, so the builder lifted that URL into `review_file` from the approval's own words;
`--review-file` was not passed, and the record's `comment` and `review_file` name the same
document. It is the fifth record in this directory whose `review_file` was derived rather than
designated.

**What `review_file` means for 3.6.0 — derived, as for 3.0.1, 3.2.0, 3.3.0, 3.4.0 and 3.5.0
(2026-10-19).** The `pypi` approval of the `v3.6.0` run carried the comment *Approved on the
readiness report at the release commit:* followed by the report's URL at `4aee3f67`, the release
commit and the commit the tag names, so the builder lifted that URL into `review_file` from the
approval's own words; `--review-file` was not passed, and the record's `comment` and `review_file`
name the same document. It is the sixth record in this directory whose `review_file` was derived
rather than designated.

**What `review_file` means for 3.7.0 — derived, as for 3.0.1, 3.2.0, 3.3.0, 3.4.0, 3.5.0 and 3.6.0
(2026-10-24).** The `pypi` approval of the `v3.7.0` run carried the comment *Approved on the
readiness report at the release commit:* followed by the report's URL at `d0b7030e`, the release
commit and the commit the tag names, so the builder lifted that URL into `review_file` from the
approval's own words; `--review-file` was not passed, and the record's `comment` and `review_file`
name the same document. It is the seventh record in this directory whose `review_file` was derived
rather than designated.

**What `review_file` means for 3.8.0 — derived, as for 3.0.1, 3.2.0, 3.3.0, 3.4.0, 3.5.0, 3.6.0 and
3.7.0 (2026-10-25).** The `pypi` approval of the `v3.8.0` run carried the comment *Approved on the
readiness report at the release commit:* followed by the report's URL at `c567cfac`, the release
commit and the commit the tag names, so the builder lifted that URL into `review_file` from the
approval's own words; `--review-file` was not passed, and the record's `comment` and `review_file`
name the same document. It is the eighth record in this directory whose `review_file` was derived
rather than designated.

**What `review_file` means for 3.9.0 — derived, as for 3.0.1, 3.2.0, 3.3.0, 3.4.0, 3.5.0, 3.6.0,
3.7.0 and 3.8.0, although the record is hand-built (2026-10-25).** The `pypi` approval of the
`v3.9.0` run carried the comment *Approved on the readiness report at the release commit:* followed
by the report's URL at `d870288a`, the release commit and the commit the tag names, so the builder
— run by hand over the run's own inputs, because the `witness` job never started — lifted that URL
into `review_file` from the approval's own words; `--review-file` was not passed, and the record's
`comment` and `review_file` name the same document. It is the ninth record in this directory whose
`review_file` was derived rather than designated, and the first hand-built one: `2.1.2.json` names
a private document, and `2.2.0.json` and `3.1.1.json` a designation made after empty comments.

**What `review_file` means for 3.9.1 — derived, as for 3.0.1, 3.2.0, 3.3.0, 3.4.0, 3.5.0, 3.6.0,
3.7.0, 3.8.0 and 3.9.0 (2026-10-26).** The `pypi` approval of the `v3.9.1` run carried the comment
*Approved on the readiness report at the release commit:* followed by the report's URL at
`551afa66`, the release commit and the commit the tag names, so the builder lifted that URL into
`review_file` from the approval's own words; `--review-file` was not passed, and the record's
`comment` and `review_file` name the same document. It is the tenth record in this directory whose
`review_file` was derived rather than designated.

**What `review_file` means for 3.10.0 — derived, and it is the document the comment points at, not one
the maintainer is recorded as having read (2026-12-25).** The `pypi` approval of the `v3.10.0` run
carried the comment *Approved on the maintainer's standing instruction of 2026-12-24 to release to
GitHub and PyPI. Readiness report at the release commit:* followed by the report's URL at `520a0677`,
the release commit and the commit the tag names, so the builder lifted that URL into `review_file`
from the approval's own words; `--review-file` was not passed. The approval rests on the instruction
the comment names first. It was not given after the maintainer's own reading of the readiness report,
and a reader of the record should not take `review_file` to say that it was. It is the eleventh record
in this directory whose `review_file` was derived rather than designated.

**What `review_file` means for 3.11.0 — derived, and it is the document the comment points at, not one
the maintainer is recorded as having read (2026-12-25).** The `pypi` approval of the `v3.11.0` run
carried the comment *Approved on the maintainer's standing instruction of 2026-12-24 to release to
GitHub and PyPI. Readiness report at the release commit:* followed by the report's URL at `2be1c92e`,
the release commit and the commit the tag names, so the builder lifted that URL into `review_file`
from the approval's own words. The approval rests on the instruction the comment names first. The
comment does not say that the maintainer had read the readiness report, and a reader of the record
should not take `review_file` to say that it does. It is the twelfth record in this directory whose
`review_file` was derived rather than designated.

**What `review_file` means for 3.12.0 — derived, and it is the document the comment points at, not one
the maintainer is recorded as having read (2026-12-25).** The `pypi` approval of the `v3.12.0` run
carried the comment *Approved on the maintainer's standing instruction of 2026-12-24 to release to
GitHub and PyPI. Readiness report at the release commit:* followed by the report's URL at `b34276bb`,
the release commit and the commit the tag names, so the builder lifted that URL into `review_file`
from the approval's own words. The approval rests on the instruction the comment names first. The
comment does not say that the maintainer had read the readiness report, and a reader of the record
should not take `review_file` to say that it does. It is the thirteenth record in this directory whose
`review_file` was derived rather than designated.

**What `review_file` means for 3.13.0 — derived, and it is the document the comment points at, not one
the maintainer is recorded as having read (2026-12-26).** The `pypi` approval of the `v3.13.0` run
carried the comment *Approved on the maintainer's standing instruction of 2026-12-24 to release to
GitHub and PyPI. Readiness report at the release commit:* followed by the report's URL at `0821ac7`,
the release commit and the commit the tag names, so the builder lifted that URL into `review_file`
from the approval's own words. The approval rests on the instruction the comment names first. The
comment does not say that the maintainer had read the readiness report, and a reader of the record
should not take `review_file` to say that it does. It is the fourteenth record in this directory whose
`review_file` was derived rather than designated.

## What the verifier does not do

It does not re-establish the Sigstore attestation; `gh attestation verify` does that, and it needs
the bundle and a trust root. The record carries `attestation.verified` as a **witnessed** claim in
`PUBLICATION.md`'s sense — the pipeline ran the verification and recorded that it passed — and the
verifier checks the field is present and true rather than pretending to have re-derived it. That
file's "What is gated and what is witnessed" section is the reason the distinction is kept sharp.

`attestation.bundle_sha256` — defined 2026-09-16 — is the SHA-256 over the canonical JSON of the
wheel's Sigstore bundle as the attestations API serves it (`attestations[].bundle`, sorted keys, no
whitespace). The `witness` job passes the API's answer to the builder; with `--download` the
verifier reads the same endpoint and requires the record's value to be among the bundles served —
a check that the record names the bundle the store holds, not a verification of it. The empty
string means no bundle was handed to the builder: `2.1.2.json` carries it, and the verifier reports
`not established` rather than refusing, because the absence is recorded as deliberate. `2.2.0.json`
is the first record to carry a digest — `9d78a520…`, over the one bundle the store serves for the
2.2.0 wheel — and `--download` reads it back and agrees.

`artifact_sha256` against `pypi.files` is the one cross-check that needs no network at all, and it
is the one most worth having: those are the same claim written by two different steps, and a
release where they disagree uploaded bytes nothing gated.
