"""`gates/bump_derivation.py` held to its contract, in all three directions, on real arcs.

WHAT WAS MISSING, BECAUSE THE GUARD IS ONLY WORTH ITS LINES IF THE GAP IS ON THE RECORD
---------------------------------------------------------------------------------------
The 1.2.1 release round was specified as **1.3.0**, and nothing in this repository could have
said so. `tests/test_cdm_release.py` requires a tag to NAME its tree's `PACKAGE_VERSION`, requires
the notes to describe that version, and requires package source that moved past its tag to be
written down — every one of which is satisfied by any number typed consistently. The renumbering
to 1.2.1 was a person reading a diff and applying `version.py`'s table by hand, and `PUBLICATION.md`
entry 10 records the reasoning. **A version number is the one claim in a release that can never be
corrected** — a PyPI filename is permanent — and it was the one claim with no machine behind it.

WHAT IS ASSERTED HERE, AND WHY THE HISTORY IS THE MAIN WITNESS
--------------------------------------------------------------
The gate's own `--mutation-check` runs five synthetic fixtures, and this module runs them too. But
a synthetic fixture proves the classifier does what its author expected, which is the weaker
half. **The strong witness is that the gate, run over this repository's four releases, derives the
number each one actually shipped** — 1.1.0 and 1.2.0 as MINOR, 1.2.1 as PATCH — without being told
any of them. Three arcs, ruled by three different rounds, none of which had this gate.

`test_every_released_arc_derives_the_number_it_shipped` is that check. It also NAMES the
historical arcs the gate cannot rule on its own, rather than counting them: `v1.0.0 → v1.1.0`
changed `adapter.py`'s `load_adapter` on functional lines while adding a roster elsewhere in the
same file, and a body change with no roster of its own is the unruled case by construction. The
arc's number is not in doubt — two adapters and two fixture sets landed in it and the MINOR floor
is proved several times over — but the gate refuses to report a floor while any unit is unruled,
so the arc is listed. **1.4.1 added the second entry and it is a different kind of thing**: that
arc WAS ruled, by two `**Bump ruling.**` paragraphs, and it is listed because this check derives
raw and never applies them — the ambiguity the rulings resolve is still a true fact about the diff.
An entry for an arc that is NOT ambiguous fails the build; so does dropping one
while it is still ambiguous, which is `tests/test_cdm_prose_counts.py`'s treatment of an
exhibit whose repair was reverted.

WHY THE UNRULED DIRECTION GETS AS MUCH ATTENTION AS THE OTHER TWO
-----------------------------------------------------------------
A gate that guesses is worse than no gate, because its green is load-bearing. `version.py`'s PATCH
row ("a translation fix, a message, a docstring. No surface change") and its MAJOR row ("an
importable name is removed or its MEANING changes") both reach a function whose body moved and
whose name did not, and no diff separates them. So the gate refuses and names the unit — and it
must then be SATISFIABLE, which is the failure mode `tests/test_cdm_release.py`'s
`_package_tree_moved_since` docstring records from the other side: its two halves once read
different trees, so it demanded a section and refused the tree that had one. Both halves of the
ruling mechanism are asserted here: a recorded ruling resolves an ambiguity, and a ruling that
outlives its case is refused as stale.
"""
import json
import pathlib
import re
import subprocess
import sys
import types

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
GATE_PATH = REPO / "gates" / "bump_derivation.py"

#: The historical arcs whose floor the gate cannot report without a person's ruling. NAMED, never
#: counted — a ratio goes stale on the next release and a set does not. See the module docstring
#: for why `v1.0.0 → v1.1.0` is here and why its NUMBER was never in doubt.
#:
#: `v1.4.0 → v1.4.1` is the second entry and it arrived by a different route from the first. The
#: first is an arc nobody ruled, because the gate did not exist when it shipped. This one WAS ruled,
#: in `MIGRATIONS.md`'s 1.4.1 section, by two `**Bump ruling.**` paragraphs the release round wrote
#: — and it belongs here anyway, because this test derives the arc RAW: it calls `derive()` and
#: never `apply_rulings()`, deliberately, so that what it witnesses is the classifier's own reading
#: of history rather than the classifier plus a document. The rulings are what make the arc
#: reportable; the ambiguity they resolve is still a true fact about the diff, and this set records
#: the diffs the table cannot decide rather than the ones nobody has decided.
UNRULED_HISTORICAL_ARCS = {
    ("v1.0.0", "v1.1.0"): {"synapse_cdm/adapter.py:load_adapter"},
    ("v1.4.0", "v1.4.1"): {"synapse_cdm/adapters/klv_codec.py:decode_ber_length",
                           "synapse_cdm/adapters/klv_codec.py:_CEILING_RESIDUE"},
    # `v1.4.1 → v1.5.0` is the third entry and it arrives by the second entry's route, not the
    # first's: it WAS ruled, in `MIGRATIONS.md`'s 1.5.0 section, by eight `**Bump ruling.**`
    # paragraphs the park 2 round wrote and the release round carried across the roll. It belongs
    # here for the reason the note above gives — this test derives the arc RAW — and it is the
    # largest entry the set will hold for a while, at eight units.
    #
    # SIX OF THE EIGHT ARE ONE CAUSE READ SIX WAYS, AND THE SET RECORDS UNITS RATHER THAN CAUSES.
    # `<statement 6>` through `<statement 9>` are four `from ... import ...` statements that DID
    # NOT CHANGE: one import was inserted above them and the gate names an unnamed top-level
    # statement by its position, so four imports were renamed and read as modified. One addition,
    # four refusals. That is a property of positional unit naming and the cost of a scheme that
    # cannot be fooled into silence, and it is left in the set at full width deliberately —
    # collapsing the four would make this set a summary of causes, which is exactly the
    # file-of-exemptions the ruling mechanism refuses to become.
    ("v1.4.1", "v1.5.0"): {"synapse_cdm/adapters/klv_uas_codec.py:DecodedPacket",
                           "synapse_cdm/adapters/klv_uas_codec.py:decode_packet",
                           "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
                           "synapse_cdm/adapters/stanag4609.py:_parsed_packet",
                           "synapse_cdm/adapters/stanag4609.py:<statement 6>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 7>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 8>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 9>"},
    # `v1.5.0 → v1.6.0` is the fourth entry and the largest the set holds, at FIFTEEN units. It
    # arrives by the second entry's route: every one of the fifteen WAS ruled, in `MIGRATIONS.md`'s
    # 1.6.0 section, by the rulings round of 2026-09-05 — a round that exists because the release
    # round's first issue stopped on these fifteen after its brief had called them zero, reading
    # the gate's clean exit code (which judges the RELEASED arc) as a statement about the pending
    # one. This test derives the arc RAW and never calls `apply_rulings()`, so the fifteen belong
    # here whatever the section says about them.
    #
    # EIGHT OF THE FIFTEEN ARE ONE CAUSE READ EIGHT WAYS, and they stay at full width for the
    # reason the entry above gives. `<statement 2>` and `<statement 3>` of `klv_uas_codec.py` and
    # `<statement 5>` through `<statement 10>` of `stanag4609.py` are `import` lines that DID NOT
    # CHANGE: `imapb_codec` was inserted above the first pair and `imapb_codec` and
    # `klv_pack_codec` above the six, and the gate names an unnamed top-level statement by its
    # position. Two insertions, eight refusals. The other seven are real modifications in place:
    # `__all__` grew, `DecodedPacket` gained a trailing field, `decode_packet` and
    # `check_against_the_documents_own_examples` decode and check more than they did, the adapter
    # class emits more, and `_measured` / `_rendered` are private helpers whose bodies moved.
    ("v1.5.0", "v1.6.0"): {"synapse_cdm/adapters/imapb_codec.py:__all__",
                           "synapse_cdm/adapters/klv_uas_codec.py:DecodedPacket",
                           "synapse_cdm/adapters/klv_uas_codec.py:decode_packet",
                           "synapse_cdm/adapters/klv_uas_codec.py:check_against_the_documents_own_examples",
                           "synapse_cdm/adapters/klv_uas_codec.py:<statement 2>",
                           "synapse_cdm/adapters/klv_uas_codec.py:<statement 3>",
                           "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
                           "synapse_cdm/adapters/stanag4609.py:_measured",
                           "synapse_cdm/adapters/stanag4609.py:_rendered",
                           "synapse_cdm/adapters/stanag4609.py:<statement 5>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 6>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 7>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 8>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 9>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 10>"},
    # `v1.6.0 → v1.7.0` is the fifth entry, at TWELVE units, and it arrives by the second entry's
    # route like the two above it: every one of the twelve WAS ruled, in `MIGRATIONS.md`'s 1.7.0
    # section — one (`stanag4609.py:Stanag4609Adapter`) by the park 11 round, which also named the
    # ten it left, and eleven by the park 6 round's second part, which ruled those ten plus the
    # one its own diff made. This test derives the arc RAW and never calls `apply_rulings()`, so
    # the twelve belong here whatever the section says about them.
    #
    # EIGHT OF THE TWELVE ARE POSITIONAL AND THEY STAY AT FULL WIDTH for the reason the two entries
    # above give. `<statement 4>` and `<statement 5>` of `klv_uas_codec.py` and `<statement 7>`
    # through `<statement 10>` of `stanag4609.py` are `import` lines that DID NOT CHANGE:
    # `klv_vmti_codec` was inserted above them and the gate names an unnamed top-level statement by
    # its position. `<statement 11>` and `<statement 12>` of `stanag4609.py` are module-level
    # statements modified in place with no name added or removed. The other four are real
    # modifications: `DecodedPacket` gained two trailing fields, `decode_packet` decodes item 74,
    # the adapter class emits detections and tracks, and `_parsed_packet`'s twin gains a
    # conditional `vmti` key.
    #
    # AND THE ROW WAS ADDED AFTER THE TAG EXISTED, WHICH IS WHY THE 1.7.0 ROUND RE-TAGGED ONCE.
    # The key is a pair of tags, so no entry for an arc can be written before its head tag is
    # created — the release round tags, reads this test red, writes the row and moves the tag onto
    # the commit carrying it. That is the one local re-tag a release round is allowed, and it
    # happens before anything is pushed.
    ("v1.6.0", "v1.7.0"): {"synapse_cdm/adapters/klv_uas_codec.py:DecodedPacket",
                           "synapse_cdm/adapters/klv_uas_codec.py:decode_packet",
                           "synapse_cdm/adapters/klv_uas_codec.py:<statement 4>",
                           "synapse_cdm/adapters/klv_uas_codec.py:<statement 5>",
                           "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
                           "synapse_cdm/adapters/stanag4609.py:_parsed_packet",
                           "synapse_cdm/adapters/stanag4609.py:<statement 7>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 8>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 9>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 10>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 11>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 12>"},
    # `v1.7.0 → v1.8.0` is the sixth entry, at TWELVE units, and it arrives by the second entry's
    # route like the three above it: every one of the twelve WAS ruled, in `MIGRATIONS.md`'s 1.8.0
    # section, by the park 7 round's second half on M's ruling-by-shape of 2026-09-06 — the first
    # half derived them and left them, because a runner may not write a ruling nobody gave it.
    # This test derives the arc RAW and never calls `apply_rulings()`, so the twelve belong here
    # whatever the section says about them.
    #
    # EIGHT OF THE TWELVE ARE POSITIONAL AND THEY STAY AT FULL WIDTH for the reason the entries
    # above give, and this arc's cause is the same shape as the last one's with a different module
    # inserted: `<statement 6>` and `<statement 7>` of `klv_uas_codec.py` and `<statement 10>`
    # through `<statement 13>` of `stanag4609.py` are `import` lines that DID NOT CHANGE —
    # `klv_rvt_codec` was inserted above them and the gate names an unnamed top-level statement by
    # its position. `<statement 14>` and `<statement 15>` of `stanag4609.py` are module-level
    # statements modified in place with no name added or removed. The other four are real
    # modifications: `DecodedPacket` gained two trailing fields, `decode_packet` decodes item 73,
    # the adapter class emits `attributes.rvt_local_set`, and `_parsed_packet`'s twin gains a
    # conditional `rvt` key.
    #
    # THE STATEMENT NUMBERS MOVED FOUR PLACES BETWEEN THIS ENTRY AND THE ONE ABOVE IT, and the two
    # entries are kept side by side without collapsing them for exactly that reason: `<statement 7>`
    # names a `klv_vmti_codec` import line in the 1.7.0 arc and a `klv_uas_codec` import line here.
    # A set keyed by position is only readable next to the arc that produced it.
    #
    # AND THIS ROW TOO WAS ADDED AFTER THE TAG EXISTED, by the one local re-tag a release round is
    # allowed. The key is a pair of tags, so no entry for an arc can be written before its head tag
    # is created; the 1.8.0 round tagged, read this test red, wrote the row and moved the tag onto
    # the commit carrying it, all before anything was pushed.
    ("v1.7.0", "v1.8.0"): {"synapse_cdm/adapters/klv_uas_codec.py:DecodedPacket",
                           "synapse_cdm/adapters/klv_uas_codec.py:decode_packet",
                           "synapse_cdm/adapters/klv_uas_codec.py:<statement 6>",
                           "synapse_cdm/adapters/klv_uas_codec.py:<statement 7>",
                           "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
                           "synapse_cdm/adapters/stanag4609.py:_parsed_packet",
                           "synapse_cdm/adapters/stanag4609.py:<statement 10>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 11>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 12>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 13>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 14>",
                           "synapse_cdm/adapters/stanag4609.py:<statement 15>"},
    # `v1.8.0 → v2.0.0` is the seventh entry, at TEN units, and it arrives by the second entry's
    # route like the four above it: every one of the ten WAS ruled, in `MIGRATIONS.md`'s 2.0.0
    # section, by the SC-OES rounds that made them — the model round ruled `Event`, `Entity` and
    # the two `__init__.py` statements, the ontology and registry rounds ruled the three shipped
    # registries (a new shipped data file under the package is a MINOR by M's shape ruling of
    # 2026-09-06), and the producer round ruled the adapter and its import line. This test derives
    # the arc RAW and never calls `apply_rulings()`, so the ten belong here whatever the section
    # says about them.
    #
    # IT IS THE FIRST ENTRY IN THIS SET WITH NO KLV MODULE IN IT, and the first whose members are
    # not mostly positional. Three of the ten are `import` lines the gate names by position —
    # `<statement 2>` and `<statement 3>` of `__init__.py` and `<statement 7>` of `pntmap.py` —
    # and in all three cases a `from synapse_cdm.oes import …` line took the position and pushed
    # the ones below it down, which is the same cause the four entries above record with a
    # different module inserted. The other SEVEN are real modifications: `Event` gained an
    # optional `oes` block and `Entity` an optional `ontology_types` list, `__all__` grew by
    # seventeen names and later by eleven more, the adapter emits a key it did not emit before,
    # and the three registry JSON files are shipped data the table has no row for at all — which
    # is why they refuse rather than classify, and why the shape ruling exists.
    #
    # THE ARC'S NUMBER IS NOT DERIVED FROM ITS DIFF, AND THIS SET DOES NOT RECORD THAT. The
    # `found_unruled` branch below skips the floor comparison whenever an arc has unruled units, so
    # this entry never asks whether `v1.8.0 → v2.0.0` derives a MAJOR — it does not; the gate
    # derives MINOR and calls it a floor, and the MAJOR is a person's ruling over it, argued in
    # `docs/adr/0005-cdm-schema-version-impact.md`. The distinction lives in `version_ruling()` and
    # in the section, not here.
    #
    # AND THIS ROW TOO WAS ADDED AFTER THE TAG EXISTED, by the one local re-tag a release round is
    # allowed. The key is a pair of tags, so no entry for an arc can be written before its head tag
    # is created; the 2.0.0 round tagged, read this test red, wrote the row and moved the tag onto
    # the commit carrying it, all before anything was pushed.
    ("v1.8.0", "v2.0.0"): {"synapse_cdm/models.py:Event",
                           "synapse_cdm/models.py:Entity",
                           "synapse_cdm/__init__.py:__all__",
                           "synapse_cdm/__init__.py:<statement 2>",
                           "synapse_cdm/__init__.py:<statement 3>",
                           "synapse_cdm/registry/sc_oes/ontology_terms.json",
                           "synapse_cdm/registry/sc_oes/event_types.json",
                           "synapse_cdm/registry/sc_oes/profiles.json",
                           "synapse_cdm/adapters/pntmap.py:PntmapAdapter",
                           "synapse_cdm/adapters/pntmap.py:<statement 7>"},
    # `v2.0.0 → v2.1.0` is the eighth entry and by a long way the largest the set has ever held,
    # at FORTY-TWO units. It arrives by the second entry's route like the five before it: every
    # one of the forty-two WAS ruled, in `MIGRATIONS.md`'s 2.1.0 section, by the SOIF Part 1
    # rounds that made them. The ruled set and this set are the same forty-two names, which is
    # derived rather than asserted — the gate's own `--json` reports `ruled` at 42 and
    # `pending.unruled` as the empty list on the tagged tree, and the two sets compare equal. This
    # test derives the arc RAW and never calls `apply_rulings()`, so the forty-two belong here
    # whatever the section says about them.
    #
    # WHY IT IS SO MUCH LARGER THAN EVERY ENTRY ABOVE, and the answer is the arc's subject rather
    # than any change in the gate. Adapter API v2 gave every adapter four new members, so all
    # FOURTEEN adapter classes are modified in place with no name added or removed — the shape the
    # table reaches twice and decides nothing about. Nine more are the `Adapter` base class and
    # eight module-level statements of `adapter.py`, which v2 rewrote. Six are `models.py` —
    # `CDMBase`, `PlanObject`, `Position`, `SourceRef` and two module-level statements — where the
    # CDM 2.1.0 primitives landed on existing models; four are `schemas.py`, which generates two
    # more schema files than it did; two are `harness.py`; and one each are `geo.py:Geometry` and
    # `lossless.py:<statement 1>`.
    #
    # FIVE OF THE FORTY-TWO ARE POSITIONAL AND THEY STAY AT FULL WIDTH for the reason every entry
    # above gives. `<statement 42>` through `<statement 46>` of `ais.py` are module-level
    # statements that DID NOT CHANGE: a `from synapse_cdm.manifest import …` line was inserted
    # into that module's import block and the gate names an unnamed top-level statement by its
    # position, so one insertion is five refusals. Collapsing them would make this set a summary
    # of causes rather than a record of units.
    #
    # AND THIS ROW TOO WAS ADDED AFTER THE TAG EXISTED, by the one local re-tag a release round is
    # allowed. The key is a pair of tags, so no entry for an arc can be written before its head
    # tag is created; the 2.1.0 round tagged, read this test red, wrote the row and moved the tag
    # onto the commit carrying it, all before anything was pushed. That is now five releases
    # running, and the release template says so in advance rather than discovering it again.
    ("v2.0.0", "v2.1.0"): {"synapse_cdm/adapter.py:<statement 1>",
                           "synapse_cdm/adapter.py:<statement 2>",
                           "synapse_cdm/adapter.py:<statement 3>",
                           "synapse_cdm/adapter.py:<statement 4>",
                           "synapse_cdm/adapter.py:<statement 5>",
                           "synapse_cdm/adapter.py:<statement 6>",
                           "synapse_cdm/adapter.py:<statement 7>",
                           "synapse_cdm/adapter.py:<statement 8>",
                           "synapse_cdm/adapter.py:Adapter",
                           "synapse_cdm/adapters/adsb.py:AdsbAdapter",
                           "synapse_cdm/adapters/ais.py:AisAdapter",
                           "synapse_cdm/adapters/ais.py:<statement 42>",
                           "synapse_cdm/adapters/ais.py:<statement 43>",
                           "synapse_cdm/adapters/ais.py:<statement 44>",
                           "synapse_cdm/adapters/ais.py:<statement 45>",
                           "synapse_cdm/adapters/ais.py:<statement 46>",
                           "synapse_cdm/adapters/asterix_cat021.py:AsterixCat021Adapter",
                           "synapse_cdm/adapters/asterix_cat023.py:AsterixCat023Adapter",
                           "synapse_cdm/adapters/asterix_cat034.py:AsterixCat034Adapter",
                           "synapse_cdm/adapters/asterix_cat048.py:AsterixCat048Adapter",
                           "synapse_cdm/adapters/asterix_cat062.py:AsterixCat062Adapter",
                           "synapse_cdm/adapters/gmtif.py:GmtifAdapter",
                           "synapse_cdm/adapters/legion.py:LegionAdapter",
                           "synapse_cdm/adapters/pntmap.py:PntmapAdapter",
                           "synapse_cdm/adapters/stanag4586.py:Stanag4586Adapter",
                           "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
                           "synapse_cdm/adapters/stanag4676.py:Stanag4676Adapter",
                           "synapse_cdm/adapters/tak.py:TakAdapter",
                           "synapse_cdm/geo.py:Geometry",
                           "synapse_cdm/harness.py:FIXTURE_PATTERN",
                           "synapse_cdm/harness.py:run",
                           "synapse_cdm/lossless.py:<statement 1>",
                           "synapse_cdm/models.py:CDMBase",
                           "synapse_cdm/models.py:PlanObject",
                           "synapse_cdm/models.py:Position",
                           "synapse_cdm/models.py:SourceRef",
                           "synapse_cdm/models.py:<statement 6>",
                           "synapse_cdm/models.py:<statement 7>",
                           "synapse_cdm/schemas.py:generate",
                           "synapse_cdm/schemas.py:write",
                           "synapse_cdm/schemas.py:<statement 6>",
                           "synapse_cdm/schemas.py:<statement 7>"},
    # `v2.1.2 → v2.2.0` is the ninth entry and the largest the set holds, at EIGHTY-THREE units,
    # and it arrives by the second entry's route: every one of the eighty-three WAS ruled, in
    # `MIGRATIONS.md`'s 2.2.0 section, by the audit records of 2026-09-16 and 17 that made them
    # — the parser-safety record and its second reading, the harness-evidence record, the
    # citations record and the helpers record, and round PE's fourteen adapter classes before
    # them. The ruled set and this set are the same eighty-three names, derived rather than
    # asserted: the gate's `--json` reports `pending.unruled` as the empty list on the tree the
    # transition was cut from, and this test derives the arc RAW and never calls
    # `apply_rulings()`, so the eighty-three belong here whatever the section says about them.
    #
    # WHY IT IS LARGER THAN THE ENTRY ABOVE, and it is the arc's subject again. Fourteen adapter
    # classes moved in place for `evidence.available` (round PE) and six of them again for a
    # depth bound; the helpers record made seven bodies call `canonical.serialise` or
    # `harness.select_fixtures` instead of restating them and removed twenty-nine unused imports,
    # which the gate keys by position, so twenty-five `<statement N>` units are import lines that
    # gained or lost a name or moved down by one; and the evidence, harness and suite bodies
    # moved for the portable fixture label and the computed round-trip. `version.py`'s
    # `ADAPTER_API_VERSION` is here because a constant's value moved and the table decides
    # nothing about a value.
    #
    # THIS ROW WAS WRITTEN BEFORE THE TAG EXISTED, which the entry above says cannot be done.
    # It can: the set is the raw derivation from `v2.1.2` to the working tree, and the transition
    # commit itself adds no unit — its `version.py` edit is the assignment the gate excludes plus
    # docstring and comment lines the functional AST does not see, and `MIGRATIONS.md` is the
    # shipped-document PATCH row. The release round tagged and read this test green on the first
    # tag, so the local re-tag the 2.1.0 round needed did not happen here.
    ("v2.1.2", "v2.2.0"): {
        "synapse_cdm/adapter.py:<statement 10>",
        "synapse_cdm/adapter.py:<statement 4>",
        "synapse_cdm/adapter.py:<statement 5>",
        "synapse_cdm/adapter.py:<statement 6>",
        "synapse_cdm/adapter.py:<statement 7>",
        "synapse_cdm/adapter.py:<statement 8>",
        "synapse_cdm/adapter.py:<statement 9>",
        "synapse_cdm/adapter.py:Adapter",
        "synapse_cdm/adapter.py:_bind_input_bound",
        "synapse_cdm/adapters/adsb.py:AdsbAdapter",
        "synapse_cdm/adapters/ais.py:<statement 43>",
        "synapse_cdm/adapters/ais.py:<statement 44>",
        "synapse_cdm/adapters/ais.py:<statement 45>",
        "synapse_cdm/adapters/ais.py:<statement 46>",
        "synapse_cdm/adapters/ais.py:<statement 47>",
        "synapse_cdm/adapters/ais.py:AisAdapter",
        "synapse_cdm/adapters/asterix_cat021.py:AsterixCat021Adapter",
        "synapse_cdm/adapters/asterix_cat023.py:AsterixCat023Adapter",
        "synapse_cdm/adapters/asterix_cat034.py:AsterixCat034Adapter",
        "synapse_cdm/adapters/asterix_cat048.py:AsterixCat048Adapter",
        "synapse_cdm/adapters/asterix_cat062.py:AsterixCat062Adapter",
        "synapse_cdm/adapters/gmtif.py:<statement 2>",
        "synapse_cdm/adapters/gmtif.py:GmtifAdapter",
        "synapse_cdm/adapters/legion.py:<statement 4>",
        "synapse_cdm/adapters/legion.py:LegionAdapter",
        "synapse_cdm/adapters/pntmap.py:PntmapAdapter",
        "synapse_cdm/adapters/stanag4586.py:Stanag4586Adapter",
        "synapse_cdm/adapters/stanag4609.py:<statement 3>",
        "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
        "synapse_cdm/adapters/stanag4609.py:VMTI_IDENTITY_RULING",
        "synapse_cdm/adapters/stanag4676.py:<statement 5>",
        "synapse_cdm/adapters/stanag4676.py:<statement 6>",
        "synapse_cdm/adapters/stanag4676.py:Stanag4676Adapter",
        "synapse_cdm/adapters/stanag4676.py:parse_document",
        "synapse_cdm/adapters/tak.py:TakAdapter",
        "synapse_cdm/adapters/tak.py:_parse_cot",
        "synapse_cdm/evidence.py:<statement 13>",
        "synapse_cdm/evidence.py:<statement 14>",
        "synapse_cdm/evidence.py:compare",
        "synapse_cdm/evidence.py:generate",
        "synapse_cdm/evidence.py:harness_selects",
        "synapse_cdm/evidence.py:main",
        "synapse_cdm/evidence.py:serialise",
        "synapse_cdm/evidence.py:verify",
        "synapse_cdm/evidence.py:write_badges",
        "synapse_cdm/harness.py:<statement 10>",
        "synapse_cdm/harness.py:<statement 9>",
        "synapse_cdm/harness.py:_check_roundtrip",
        "synapse_cdm/harness.py:main",
        "synapse_cdm/harness.py:render_report",
        "synapse_cdm/harness.py:run",
        "synapse_cdm/manifest.py:<statement 2>",
        "synapse_cdm/manifest.py:<statement 3>",
        "synapse_cdm/manifest.py:AdapterMetadata",
        "synapse_cdm/manifests.py:<statement 2>",
        "synapse_cdm/manifests.py:<statement 3>",
        "synapse_cdm/manifests.py:<statement 4>",
        "synapse_cdm/manifests.py:<statement 5>",
        "synapse_cdm/manifests.py:_serialise",
        "synapse_cdm/manifests.py:shipped",
        "synapse_cdm/models.py:<statement 8>",
        "synapse_cdm/models.py:CDMBase",
        "synapse_cdm/models.py:SourceRef",
        "synapse_cdm/oes.py:<statement 7>",
        "synapse_cdm/oes.py:EntityRelation",
        "synapse_cdm/oes.py:SEMVER_RE",
        "synapse_cdm/schemas.py:<statement 2>",
        "synapse_cdm/schemas.py:<statement 3>",
        "synapse_cdm/schemas.py:<statement 4>",
        "synapse_cdm/schemas.py:<statement 5>",
        "synapse_cdm/schemas.py:_serialise",
        "synapse_cdm/suite.py:<statement 11>",
        "synapse_cdm/suite.py:<statement 12>",
        "synapse_cdm/suite.py:<statement 13>",
        "synapse_cdm/suite.py:<statement 14>",
        "synapse_cdm/suite.py:_dump",
        "synapse_cdm/suite.py:_fixtures",
        "synapse_cdm/suite.py:_sweep",
        "synapse_cdm/suite.py:canonical",
        "synapse_cdm/suite.py:loss_report",
        "synapse_cdm/suite.py:main",
        "synapse_cdm/suite.py:shipped_adapters",
        "synapse_cdm/version.py:ADAPTER_API_VERSION"},
    # The tenth row, written IN the 3.0.0 release commit (2026-09-20) from the gate's own
    # `derive(snapshot_at("v2.2.0"), snapshot_at(None))` on that tree, so that the tag needs no
    # re-tag for it. The 145 are the audit remediation arc's (F01–F09, S10) plus the two the
    # release commit itself moved into the set: `manifest.py:ClaimStatus` (ruling B) and the
    # eleven adapter classes' metadata (ruling A, inside units S10 had already ruled). Every one
    # is ruled in MIGRATIONS.md's `### 3.0.0` section.
    ("v2.2.0", "v3.0.0"): {
        "pyproject.toml:optional-dependencies",
        "synapse_cdm/adapter.py:Adapter",
        "synapse_cdm/adapters/adsb.py:<statement 9>",
        "synapse_cdm/adapters/adsb.py:AdsbAdapter",
        "synapse_cdm/adapters/ais.py:<statement 9>",
        "synapse_cdm/adapters/ais.py:AisAdapter",
        "synapse_cdm/adapters/asterix_cat021.py:<statement 8>",
        "synapse_cdm/adapters/asterix_cat021.py:AsterixCat021Adapter",
        "synapse_cdm/adapters/asterix_cat023.py:<statement 8>",
        "synapse_cdm/adapters/asterix_cat023.py:AsterixCat023Adapter",
        "synapse_cdm/adapters/asterix_cat034.py:<statement 8>",
        "synapse_cdm/adapters/asterix_cat034.py:AsterixCat034Adapter",
        "synapse_cdm/adapters/asterix_cat048.py:<statement 8>",
        "synapse_cdm/adapters/asterix_cat048.py:AsterixCat048Adapter",
        "synapse_cdm/adapters/asterix_cat062.py:<statement 9>",
        "synapse_cdm/adapters/asterix_cat062.py:AsterixCat062Adapter",
        "synapse_cdm/adapters/gmtif.py:<statement 9>",
        "synapse_cdm/adapters/gmtif.py:GmtifAdapter",
        "synapse_cdm/adapters/legion.py:<statement 10>",
        "synapse_cdm/adapters/legion.py:LegionAdapter",
        "synapse_cdm/adapters/pntmap.py:<statement 10>",
        "synapse_cdm/adapters/pntmap.py:PntmapAdapter",
        "synapse_cdm/adapters/stanag4586.py:<statement 9>",
        "synapse_cdm/adapters/stanag4586.py:Stanag4586Adapter",
        "synapse_cdm/adapters/stanag4609.py:<statement 17>",
        "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
        "synapse_cdm/adapters/stanag4676.py:<statement 10>",
        "synapse_cdm/adapters/stanag4676.py:<statement 11>",
        "synapse_cdm/adapters/stanag4676.py:<statement 12>",
        "synapse_cdm/adapters/stanag4676.py:<statement 1>",
        "synapse_cdm/adapters/stanag4676.py:<statement 2>",
        "synapse_cdm/adapters/stanag4676.py:<statement 3>",
        "synapse_cdm/adapters/stanag4676.py:<statement 4>",
        "synapse_cdm/adapters/stanag4676.py:<statement 5>",
        "synapse_cdm/adapters/stanag4676.py:<statement 6>",
        "synapse_cdm/adapters/stanag4676.py:<statement 7>",
        "synapse_cdm/adapters/stanag4676.py:<statement 8>",
        "synapse_cdm/adapters/stanag4676.py:<statement 9>",
        "synapse_cdm/adapters/stanag4676.py:Stanag4676Adapter",
        "synapse_cdm/adapters/stanag4676.py:_serialise",
        "synapse_cdm/adapters/stanag4676.py:parse_document",
        "synapse_cdm/adapters/tak.py:<statement 9>",
        "synapse_cdm/adapters/tak.py:TakAdapter",
        "synapse_cdm/conformance.py:<statement 12>",
        "synapse_cdm/conformance.py:<statement 13>",
        "synapse_cdm/conformance.py:<statement 14>",
        "synapse_cdm/conformance.py:<statement 4>",
        "synapse_cdm/conformance.py:<statement 5>",
        "synapse_cdm/conformance.py:<statement 6>",
        "synapse_cdm/conformance.py:<statement 7>",
        "synapse_cdm/conformance.py:_validator",
        "synapse_cdm/conformance.py:assess",
        "synapse_cdm/conformance.py:assess_a",
        "synapse_cdm/evidence.py:<statement 10>",
        "synapse_cdm/evidence.py:<statement 11>",
        "synapse_cdm/evidence.py:<statement 12>",
        "synapse_cdm/evidence.py:<statement 13>",
        "synapse_cdm/evidence.py:<statement 14>",
        "synapse_cdm/evidence.py:<statement 15>",
        "synapse_cdm/evidence.py:<statement 16>",
        "synapse_cdm/evidence.py:<statement 17>",
        "synapse_cdm/evidence.py:<statement 18>",
        "synapse_cdm/evidence.py:<statement 4>",
        "synapse_cdm/evidence.py:<statement 5>",
        "synapse_cdm/evidence.py:<statement 6>",
        "synapse_cdm/evidence.py:<statement 7>",
        "synapse_cdm/evidence.py:<statement 8>",
        "synapse_cdm/evidence.py:<statement 9>",
        "synapse_cdm/evidence.py:EvidenceRecord",
        "synapse_cdm/evidence.py:badges",
        "synapse_cdm/evidence.py:build_parser",
        "synapse_cdm/evidence.py:generate",
        "synapse_cdm/evidence.py:main",
        "synapse_cdm/evidence.py:reproduce",
        "synapse_cdm/evidence.py:source_commit",
        "synapse_cdm/geo.py:MultiLineString",
        "synapse_cdm/geo.py:MultiPolygon",
        "synapse_cdm/geo.py:Polygon",
        "synapse_cdm/geo.py:_check_lonlat",
        "synapse_cdm/harness.py:<statement 10>",
        "synapse_cdm/harness.py:<statement 8>",
        "synapse_cdm/harness.py:<statement 9>",
        "synapse_cdm/harness.py:_check_roundtrip",
        "synapse_cdm/harness.py:_compare_emitted",
        "synapse_cdm/harness.py:load_raw",
        "synapse_cdm/harness.py:main",
        "synapse_cdm/harness.py:render_report",
        "synapse_cdm/harness.py:render_roster",
        "synapse_cdm/harness.py:run",
        "synapse_cdm/lossless.py:<statement 1>",
        "synapse_cdm/lossless.py:<statement 2>",
        "synapse_cdm/lossless.py:<statement 3>",
        "synapse_cdm/manifest.py:AdapterMetadata",
        "synapse_cdm/manifest.py:ClaimStatus",
        "synapse_cdm/models.py:<statement 4>",
        "synapse_cdm/models.py:<statement 8>",
        "synapse_cdm/models.py:CDMBase",
        "synapse_cdm/models.py:Entity",
        "synapse_cdm/models.py:Event",
        "synapse_cdm/models.py:Period",
        "synapse_cdm/models.py:PlanObject",
        "synapse_cdm/models.py:Position",
        "synapse_cdm/models.py:Route",
        "synapse_cdm/models.py:RouteLeg",
        "synapse_cdm/models.py:SourceRef",
        "synapse_cdm/models.py:TemporalValidity",
        "synapse_cdm/models.py:Timestamp",
        "synapse_cdm/models.py:Track",
        "synapse_cdm/schemas.py:<statement 3>",
        "synapse_cdm/schemas.py:<statement 4>",
        "synapse_cdm/schemas.py:<statement 5>",
        "synapse_cdm/schemas.py:<statement 6>",
        "synapse_cdm/schemas.py:<statement 7>",
        "synapse_cdm/schemas.py:<statement 8>",
        "synapse_cdm/schemas.py:_schema",
        "synapse_cdm/schemas.py:evidence_schema",
        "synapse_cdm/schemas.py:generate",
        "synapse_cdm/schemas.py:manifest_schema",
        "synapse_cdm/suite.py:<statement 10>",
        "synapse_cdm/suite.py:<statement 11>",
        "synapse_cdm/suite.py:<statement 12>",
        "synapse_cdm/suite.py:<statement 13>",
        "synapse_cdm/suite.py:<statement 14>",
        "synapse_cdm/suite.py:<statement 15>",
        "synapse_cdm/suite.py:<statement 16>",
        "synapse_cdm/suite.py:<statement 6>",
        "synapse_cdm/suite.py:<statement 7>",
        "synapse_cdm/suite.py:<statement 8>",
        "synapse_cdm/suite.py:<statement 9>",
        "synapse_cdm/suite.py:_sweep",
        "synapse_cdm/suite.py:build_parser",
        "synapse_cdm/suite.py:check_malformed",
        "synapse_cdm/suite.py:check_parser_robustness",
        "synapse_cdm/suite.py:check_streaming",
        "synapse_cdm/suite.py:check_version",
        "synapse_cdm/suite.py:loss_report",
        "synapse_cdm/suite.py:main",
        "synapse_cdm/suite.py:render_report",
        "synapse_cdm/suite.py:run",
        "synapse_cdm/version.py:<statement 0>",
        "synapse_cdm/version.py:ADAPTER_API_VERSION",
        "synapse_cdm/version.py:EVIDENCE_SCHEMA_VERSION",
        "synapse_cdm/version.py:MANIFEST_SCHEMA_VERSION",
        "synapse_cdm/version.py:compatible",
        "synapse_cdm/version.py:parse"},
    # The eleventh row, written IN the 3.1.0 release commit (2026-09-21) from the gate's own
    # `derive(snapshot_at("v3.0.1"), snapshot_at(None))` on that tree — the 2.2.0 and 3.0.0 route,
    # so that the tag needs no re-tag for it. The nine are the adapter expansion's (phases 1 and 3
    # of `docs/adapter-expansion-implementation.md`, D9, D17 and D36): eight bodies of
    # `lossless.py` that moved for the ledger grammar's additive `#[*]`, `[_]` and `numeric_text`,
    # and `suite.check_temporal`, which reads a declared `no-source-time` inapplicability. Every
    # one is ruled MINOR in MIGRATIONS.md's `### 3.1.0` section, and the release commit adds no
    # unit: its `version.py` edit is the assignment the gate excludes plus docstring and comment
    # lines, and `MIGRATIONS.md` is the shipped-document row. The arc's 581 signals across 26
    # distribution files (348 MINOR, 233 PATCH; `version.py` left the signal set when its
    # constant moved, the 1.6.0 shape, and the moved set stays at 351) — five `Adapter` subclasses, three shared modules,
    # five fixture sets and the `validate` extra — are what derive the MINOR the number types.
    ("v3.0.1", "v3.1.0"): {
        "synapse_cdm/lossless.py:Mapping",
        "synapse_cdm/lossless.py:RULES",
        "synapse_cdm/lossless.py:_check_field",
        "synapse_cdm/lossless.py:_match_pattern",
        "synapse_cdm/lossless.py:_targets",
        "synapse_cdm/lossless.py:ledger",
        "synapse_cdm/lossless.py:parse_path",
        "synapse_cdm/lossless.py:render_path",
        "synapse_cdm/suite.py:check_temporal"},
    # The twelfth row, written IN the 3.2.0 release commit (2026-10-06) from the gate's own
    # `derive(snapshot_at("v3.1.1"), snapshot_at(None))` on that tree — the 2.2.0, 3.0.0 and 3.1.0
    # route, so that the tag needs no re-tag for it. The eleven are the DIS 7 arc's
    # (`docs/dis7-implementation.md`): `Adapter` gaining `fixture_instance`, the callers in
    # `evidence.py`, `harness.py` and `suite.py` that now build through it (check O's own step
    # among them, final review F-39), `times.render`'s four-digit year and the
    # `ADAPTER_API_VERSION` constant. Every one is ruled in MIGRATIONS.md's `### 3.2.0` section,
    # and the release commit adds no unit: its `version.py` edit is the assignment the gate
    # excludes plus docstring and comment lines, `MIGRATIONS.md` is the shipped-document row, and
    # the `dis7` class body whose `evidence.available` flips is a unit the arc added. The arc's 212
    # signals (62 MINOR, 150 PATCH) — the `Dis7Adapter` subclass, its codec, the host module and
    # its console script, the `dis7` fixture set and the new public names — derive the MINOR the
    # number types.
    ("v3.1.1", "v3.2.0"): {
        "synapse_cdm/adapter.py:Adapter",
        "synapse_cdm/evidence.py:generate",
        "synapse_cdm/evidence.py:main",
        "synapse_cdm/harness.py:main",
        "synapse_cdm/suite.py:_fresh",
        "synapse_cdm/suite.py:_sweep",
        "synapse_cdm/suite.py:_worker_main",
        "synapse_cdm/suite.py:check_resource_limits",
        "synapse_cdm/suite.py:main",
        "synapse_cdm/times.py:render",
        "synapse_cdm/version.py:ADAPTER_API_VERSION"},
    # The thirteenth row, written IN the 3.3.0 release commit (2026-10-07) from the gate's own
    # `derive(snapshot_at("v3.2.0"), snapshot_at(None))` on that tree — the 2.2.0, 3.0.0 and 3.2.0
    # route, so that the tag needs no re-tag for it. The one unit is the dependency unit's: the
    # `[lint]` extra's ruff pin moved in place, 0.16.7 -> 0.16.9, which the table cannot decide,
    # ruled PATCH in MIGRATIONS.md's `### 3.3.0` section. The TacticalAPI arc adds none: the
    # adapter, its codec and its fixture set are units it ADDED, and its roster edits to existing
    # modules are docstring and comment lines. The release commit adds no unit either: its
    # `version.py` edit is the assignment the gate excludes plus docstring and comment lines,
    # `MIGRATIONS.md` and the package's `README.md` are shipped documents, and the `tacticalapi`
    # class body whose `evidence.available` flips is a unit the arc added. The arc's 186 signals
    # (102 MINOR, 84 PATCH) — the `TacticalapiAdapter` subclass, its codec and the `tacticalapi`
    # fixture set among them — derive the MINOR the number types.
    ("v3.2.0", "v3.3.0"): {
        "pyproject.toml:optional-dependencies"},
    # The fourteenth row, written IN the 3.4.0 release commit (2026-10-11) from the gate's own
    # `derive(snapshot_at("v3.3.0"), snapshot_at(None))` on that tree — the 2.2.0, 3.0.0, 3.2.0 and
    # 3.3.0 route, so that the tag needs no re-tag for it. Eight units, each ruled in
    # MIGRATIONS.md's `### 3.4.0` section: the CDM 3.1.0 landing's `PositionSource` (two members
    # added, MINOR) and the three basis strings it dated (cat048, stanag4609, tacticalapi, PATCH);
    # the `link16_gateway` landing's binding legend in `support_matrix.render` and the repaired
    # rendering of structured limitations in `release_notes.known_limitations` (both PATCH); and
    # the release commit's own two, `version.KNOWN_CONTRACTS` (3.1.0 joined, MINOR) and the wording
    # of `version.assess` (PATCH). The adapter, its `ExportContext` and its fixture set are units
    # the arc ADDED, and the class body whose `evidence.available` flips is one of them; the
    # schema move itself is the `SCHEMA_VERSION` signal, not an ambiguity. The arc's 725 signals
    # (35 MINOR, 690 PATCH, the re-stamped goldens among the PATCH) derive the MINOR the number
    # types, and the schema MINOR is at least a package MINOR on its own account.
    ("v3.3.0", "v3.4.0"): {
        "synapse_cdm/adapters/asterix_cat048.py:AsterixCat048Adapter",
        "synapse_cdm/adapters/stanag4609.py:Stanag4609Adapter",
        "synapse_cdm/adapters/tacticalapi.py:_position",
        "synapse_cdm/enums.py:PositionSource",
        "synapse_cdm/release_notes.py:known_limitations",
        "synapse_cdm/support_matrix.py:render",
        "synapse_cdm/version.py:KNOWN_CONTRACTS",
        "synapse_cdm/version.py:assess"},
    # The fifteenth row, written IN the 3.5.0 release commit (2026-10-16) from the gate's own
    # `derive(snapshot_at("v3.4.0"), snapshot_at(None))` on that tree — the 3.4.0 route, so that the
    # tag needs no re-tag for it. Five units, each ruled in MIGRATIONS.md's `### 3.5.0` section: the
    # CDM 3.2.0 landing's three (`EventType` gained a member, `Event` and `Track` an optional field
    # each, all MINOR), the readsb landing's `models._timestamp_in` guard (PATCH), and the release
    # commit's own `version.KNOWN_CONTRACTS` (3.2.0 joined, MINOR); `version.assess` did not move.
    # The five adapter modules, their fixture sets, `observation_contracts`, `decode_host`,
    # `projection` and the `synapse-decode` entry point are units the arc ADDED, and the class
    # bodies whose `evidence.available` flips are among them; the schema move itself is the
    # `SCHEMA_VERSION` signal, not an ambiguity. The arc's 1218 signals (272 MINOR, 946 PATCH, the
    # re-stamped goldens among the PATCH) derive the MINOR the number types, and the schema MINOR
    # is at least a package MINOR on its own account.
    ("v3.4.0", "v3.5.0"): {
        "synapse_cdm/enums.py:EventType",
        "synapse_cdm/models.py:Event",
        "synapse_cdm/models.py:Track",
        "synapse_cdm/models.py:_timestamp_in",
        "synapse_cdm/version.py:KNOWN_CONTRACTS"},
    # The sixteenth row, written IN the 3.6.0 release commit (2026-10-18) from the gate's own
    # `derive(snapshot_at("v3.5.0"), snapshot_at(None))` on that tree — the 3.4.0 and 3.5.0 route,
    # so that the tag needs no re-tag for it. Four units, each ruled MINOR in MIGRATIONS.md's
    # `### 3.6.0` section and each `decode_host.py`'s: `Hosted` gained a field with a default,
    # `HOSTED` gained the `grib2`, `cog` and `iem_n0q` entries, and `decode` and `listing` serve a
    # framed entry. The three adapter modules, their fixture sets and `raster_codec` are units the
    # arc ADDED — the release's evidence flips, the ancillary-chunk bounds and `read_png`'s two
    # optional arguments among them — and `version.py` moves by its assignment, which the gate
    # excludes, and by comment and docstring lines. The arc's 379 signals (172 MINOR, 207 PATCH)
    # derive the MINOR the number types; the schema did not move.
    ("v3.5.0", "v3.6.0"): {
        "synapse_cdm/decode_host.py:HOSTED",
        "synapse_cdm/decode_host.py:Hosted",
        "synapse_cdm/decode_host.py:decode",
        "synapse_cdm/decode_host.py:listing"},
    # The arc ("v3.6.0", "v3.7.0") has no row, and that is the reading: on the 3.7.0 release tree
    # (2026-10-24) `derive(snapshot_at("v3.6.0"), snapshot_at(None))` reported no ambiguity — the
    # HIGH NORTH landing added two adapter modules and two fixture sets, units the table decides
    # as MINOR on its own, and moved nothing it cannot decide — so `.get(..., set())` below is the
    # empty set this table would otherwise have to spell.
    # The seventeenth row, written IN the 3.8.0 release commit (2026-10-25) from the gate's own
    # `derive(snapshot_at("v3.7.0"), snapshot_at(None))` on that tree — the 3.4.0, 3.5.0 and 3.6.0
    # route, so that the tag needs no re-tag for it. Eight units, each ruled in MIGRATIONS.md's
    # `### 3.8.0` section: seven of `decode_host.py`'s, which the HIGH NORTH rows of
    # `synapse-decode` wrote — `HOSTED` gained the `barentswatch_hais` and `frost_observations`
    # entries and then, at the `cesmo_internal` landing, a third; `Context` a field with a default;
    # `_parser`, `_FLAGS`, `_given` and `_context` the `--element-table` flag (all MINOR); and
    # `BOUNDS_BASIS` a source text naming the element table (PATCH) — and `suite.py`'s `PARKED`,
    # which gained `residual` at the `cesmo_internal` landing (MINOR). The adapter module, its
    # contract module, its fixture set and `decode_host.load_element_table` are units the arc
    # ADDED — the release's evidence flip among them — and `version.py` moves by its assignment,
    # which the gate excludes, and by comment and docstring lines. The arc's 110 signals (43
    # MINOR, 67 PATCH) derive the MINOR the number types; the schema did not move.
    ("v3.7.0", "v3.8.0"): {
        "synapse_cdm/decode_host.py:BOUNDS_BASIS",
        "synapse_cdm/decode_host.py:Context",
        "synapse_cdm/decode_host.py:HOSTED",
        "synapse_cdm/decode_host.py:_FLAGS",
        "synapse_cdm/decode_host.py:_context",
        "synapse_cdm/decode_host.py:_given",
        "synapse_cdm/decode_host.py:_parser",
        "synapse_cdm/suite.py:PARKED"},
    # The eighteenth row, written IN the 3.9.0 release commit (2026-10-25) from the gate's own
    # `derive(snapshot_at("v3.8.0"), snapshot_at(None))` on that tree — the 3.4.0 to 3.8.0 route,
    # so that the tag needs no re-tag for it. One unit, ruled MINOR in MIGRATIONS.md's `### 3.9.0`
    # section by the STANAG 4559 landing: the packaged record contract
    # `registry/isr/isr-record.schema.json`, a shipped file kind the table has no class for. The
    # three adapter modules, their shared module `adapters/stanag4559_common.py`, the record
    # module `isr_record` and the three fixture sets are units the arc ADDED — the release's
    # evidence flip among them — and `version.py` moves by its assignment, which the gate
    # excludes, and by comment and docstring lines. The arc's 114 signals (36 MINOR, 78 PATCH)
    # derive the MINOR the number types; the schema did not move.
    ("v3.8.0", "v3.9.0"): {
        "synapse_cdm/registry/isr/isr-record.schema.json"},
    # The arc ("v3.9.0", "v3.9.1") has no row, and that is the reading: in the 3.9.1 release
    # commit (2026-10-26) `derive(snapshot_at("v3.9.0"), snapshot_at(None))` reported no
    # ambiguity — the arc moved one shipped document, `MIGRATIONS.md`, which the table decides as
    # PATCH on its own, and `version.py` by its assignment, which the gate excludes, and by comment
    # and docstring lines; the sibling distribution `synapse-hla` that landed under `packages/hla/`
    # is outside the distribution the gate reads — so `.get(..., set())` below is the empty set
    # this table would otherwise have to spell. The arc's one signal (PATCH) derives the PATCH the
    # number types; the schema did not move.
    # The nineteenth row, written IN the 3.10.0 release commit (2026-12-25) from the gate's own
    # `derive(snapshot_at("v3.9.1"), snapshot_at(None))` on that tree — the 3.4.0 to 3.9.0 route, so
    # that the tag needs no re-tag for it. Twenty units, each ruled in MIGRATIONS.md's `### 3.10.0`
    # section: the four of `adapters/geopackage.py` that the SQLite 3.54 correction changed (PATCH,
    # ruled by the release); `normative_validation.py`'s `BINDINGS`, which gained `iwxxm` (MINOR,
    # ruled by that landing); and the fifteen of the TAK 1.1.0 update, thirteen of `adapters/tak.py`
    # and two of `lossless.py` (four MINOR and eleven PATCH, ruled by its landing). The four adapter modules, their codec modules, `asterix_frame.py` and
    # the four fixture sets are units the arc ADDED — the release's evidence flips among them — and
    # `version.py` moves by its assignment, which the gate excludes, and by comment and docstring
    # lines. The arc's 379 signals (182 MINOR, 197 PATCH) derive the MINOR the number types; the
    # schema did not move.
    ("v3.9.1", "v3.10.0"): {
        "synapse_cdm/adapters/geopackage.py:_Snapshot",
        "synapse_cdm/adapters/geopackage.py:_core_rows",
        "synapse_cdm/adapters/geopackage.py:_describe_layer",
        "synapse_cdm/adapters/geopackage.py:_rows",
        "synapse_cdm/adapters/tak.py:<statement 2>",
        "synapse_cdm/adapters/tak.py:<statement 3>",
        "synapse_cdm/adapters/tak.py:<statement 4>",
        "synapse_cdm/adapters/tak.py:<statement 5>",
        "synapse_cdm/adapters/tak.py:<statement 6>",
        "synapse_cdm/adapters/tak.py:<statement 7>",
        "synapse_cdm/adapters/tak.py:<statement 8>",
        "synapse_cdm/adapters/tak.py:<statement 9>",
        "synapse_cdm/adapters/tak.py:TakAdapter",
        "synapse_cdm/adapters/tak.py:_element_to_dict",
        "synapse_cdm/adapters/tak.py:_graft_extras",
        "synapse_cdm/adapters/tak.py:_parse_cot",
        "synapse_cdm/adapters/tak.py:_render_number",
        "synapse_cdm/lossless.py:_rule_absent_if",
        "synapse_cdm/lossless.py:_rule_numeric_text",
        "synapse_cdm/normative_validation.py:BINDINGS"},
    # The twentieth row, written IN the 3.11.0 release commit (2026-12-25) from the gate's own
    # `derive(snapshot_at("v3.10.0"), snapshot_at(None))` on that tree, the 3.10.0 row's route.
    # Three units, each ruled in MIGRATIONS.md's `### 3.11.0` section by the commit that moved it:
    # `normative_validation.py`'s `BINDINGS`, which gained `fixm` (MINOR), and `release_notes.py`'s
    # `render` (MINOR) and `main` (PATCH), which the bounded Release body changed. The five adapter
    # modules, their codec modules, `asterix_monoradar.py` and the five fixture sets are units the
    # arc ADDED, the release's evidence flips among them. The arc's 324 signals (151 MINOR,
    # 173 PATCH) derive the MINOR the number types; the schema did not move.
    ("v3.10.0", "v3.11.0"): {
        "synapse_cdm/normative_validation.py:BINDINGS",
        "synapse_cdm/release_notes.py:main",
        "synapse_cdm/release_notes.py:render"},
    # The twenty-first row, written IN the 3.12.0 release commit (2026-12-25) from the gate's own
    # `derive(snapshot_at("v3.11.0"), snapshot_at(None))` on that tree, the 3.11.0 row's route. One
    # unit, ruled in MIGRATIONS.md's `### 3.12.0` section by the commit that moved it:
    # `normative_validation.py`'s `BINDINGS`, which gained `aixm45` and `aixm45-update` (MINOR). The
    # five adapter modules, `adexp_codec.py` and the five fixture sets are units the arc ADDED, the
    # release's evidence flips among them. The arc's 451 signals (238 MINOR, 213 PATCH) derive the
    # MINOR the number types; the schema did not move.
    ("v3.11.0", "v3.12.0"): {
        "synapse_cdm/normative_validation.py:BINDINGS"},
}


@pytest.fixture(scope="module")
def gate():
    """The gate from its SOURCE, never from bytecode — `tests/test_cdm_gate_rosters.py`'s reason.

    `exec(compile(...))` rather than `spec.loader.exec_module`: the ordinary source loader writes
    and consults `__pycache__`, and a `.pyc` is revalidated on the source's mtime in whole seconds
    plus its size, so a same-length edit reverted inside one second validates against a file it was
    not compiled from. Mutating this gate and reverting is exactly how the assertions below get
    checked, which is the edit pattern that defeats.
    """
    module = types.ModuleType("_bump_derivation_gate")
    module.__file__ = str(GATE_PATH)
    # REGISTERED IN `sys.modules` FOR THE DURATION, AND THAT IS NOT OPTIONAL HERE.
    # `tests/test_cdm_gate_rosters.py` loads its gate without this and is fine, because that gate
    # holds no dataclass. This one holds five, and a `@dataclass` under `from __future__ import
    # annotations` resolves its own field annotations through `sys.modules[cls.__module__]` — which
    # is `None` for a module that was exec'd into a bare namespace. Every test in this file errored
    # with `'NoneType' object has no attribute '__dict__'` from inside `dataclasses` until the
    # registration was added. Removed again afterwards, so the suite's module table is unchanged by
    # having run this file.
    sys.modules[module.__name__] = module
    try:
        exec(compile(GATE_PATH.read_text(), str(GATE_PATH), "exec"), module.__dict__)
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


def _require_git() -> None:
    """SKIP, never PASS, where there is no history to read.

    `tests/test_cdm_packaging.py`'s treatment: an sdist or an unpacked wheel has the package and no
    `.git`, and failing there would report a broken repository when what was found is a legitimate
    distribution form. Every check below reads revisions.
    """
    if not (REPO / ".git").exists():
        pytest.skip("no .git in this tree (an sdist or an unpacked wheel is the normal case), so "
                    "no arc can be read and NOTHING here is asserted")


def test_the_gate_imports_with_no_side_effects(gate):
    """Only `main()` acts. Reading the file with a tool that imports it must cost nothing."""
    assert callable(gate.derive)
    assert callable(gate.measure)
    assert gate.KINDS == ("NONE", "PATCH", "MINOR", "MAJOR")


# ------------------------------------------------------------------- the tree, judged for real


def test_this_trees_package_version_is_the_bump_its_own_diff_requires(gate):
    """The whole gate, on the real arc. This is the check 1.3.0 would have failed.

    Not a re-implementation of the derivation: it calls `measure()`, which is the same code path
    the command runs, so a release round and the suite cannot disagree about one tree.
    """
    _require_git()
    verdict = gate.measure()
    if verdict.version_ruling is None:
        assert verdict.declared_kind == verdict.derived_kind, (
            f"{verdict.declared} is a {verdict.declared_kind} over {verdict.base_tag} and the "
            f"diff derives {verdict.derived_kind}"
        )
    else:
        # The floor is a floor (§10, 2026-09-07). A number deliberately stronger than it is
        # allowed only where a person ruled it, for THIS arc, in MIGRATIONS.md — so what is
        # asserted here is that the ruling names this arc and this kind, and that it is a
        # raise and never a drop.
        base, to, kind = verdict.version_ruling
        assert (base, to) == (verdict.base_tag[1:], verdict.declared), verdict.version_ruling
        assert kind == verdict.declared_kind
        assert gate.KINDS.index(verdict.declared_kind) > gate.KINDS.index(verdict.derived_kind), (
            f"a version ruling records a number STRONGER than the derived floor; "
            f"{verdict.declared_kind} is not stronger than {verdict.derived_kind}"
        )
    assert not verdict.ambiguities


def test_every_released_arc_derives_the_number_it_shipped(gate):
    """Four releases, three arcs, and the gate was told none of the numbers.

    The strong witness. Each arc is classified from the two trees alone and compared against the
    bump the tags themselves record, so a classifier that quietly floored everything to PATCH
    would fail on 1.1.0 and 1.2.0, and one that inflated everything to MINOR would fail on 1.2.1.
    """
    _require_git()
    tags = gate.release_tags()
    ordered = sorted(tags)
    assert len(ordered) >= 2, "fewer than two releases; there is no arc to classify"

    for base, head in zip(ordered, ordered[1:]):
        base_tag, head_tag = tags[base], tags[head]
        derived = gate.derive(gate.snapshot_at(base_tag), gate.snapshot_at(head_tag))
        expected_unruled = UNRULED_HISTORICAL_ARCS.get((base_tag, head_tag), set())
        found_unruled = {a.unit for a in derived.ambiguities}
        assert found_unruled == expected_unruled, (
            f"the unruled units on {base_tag} → {head_tag} are {sorted(found_unruled)}; "
            f"UNRULED_HISTORICAL_ARCS names {sorted(expected_unruled)}. History does not change, "
            "so a difference here means the gate's reading of it did — either it learned to "
            "classify a unit, which is a repair and the set shrinks with it, or it stopped being "
            "able to, which is a regression"
        )
        if found_unruled:
            continue
        assert derived.floor == gate.single_step(base, head), (
            f"{base_tag} → {head_tag} shipped as a {gate.single_step(base, head)} and its own "
            f"diff derives {derived.floor}. Either that release was misnumbered — and it is on "
            "PyPI, so that is a finding and not a fix — or this gate's classification of the arc "
            "is wrong. The strongest evidence it found: "
            f"{[(s.kind, s.unit) for s in derived.strongest()[:4]]}"
        )


def test_the_declaration_is_not_evidence_for_itself(gate):
    """`PACKAGE_VERSION`'s own assignment is excluded, so no bump can justify itself.

    Without the exclusion every arc would carry a functional change to `version.py` — the version
    string — and the gate would find a PATCH floor in the act of declaring a version. It would
    then agree with any PATCH anybody typed, over an arc that changed nothing else.
    """
    before = {"synapse_cdm/version.py": b'PACKAGE_VERSION = "1.2.0"\nSCHEMA_VERSION = "1.0.0"\n'}
    after = {"synapse_cdm/version.py": b'PACKAGE_VERSION = "1.2.1"\nSCHEMA_VERSION = "1.0.0"\n'}
    derived = gate.derive(before, after)
    assert derived.floor == "NONE", (
        f"an arc whose only change is the version string derives {derived.floor}. The declaration "
        f"is evidence for itself: {[(s.kind, s.unit) for s in derived.signals]}"
    )
    assert not derived.ambiguities


def test_a_schema_version_bump_is_at_least_a_package_minor(gate):
    """`version.py` states the consequence itself; the gate reads it off the assignment."""
    before = {"synapse_cdm/version.py": b'PACKAGE_VERSION = "1.2.1"\nSCHEMA_VERSION = "1.0.0"\n'}
    after = {"synapse_cdm/version.py": b'PACKAGE_VERSION = "1.2.1"\nSCHEMA_VERSION = "1.1.0"\n'}
    derived = gate.derive(before, after)
    assert derived.floor == "MINOR", (
        f"a SCHEMA_VERSION move derives {derived.floor}. `version.py`: 'A SCHEMA_VERSION bump is "
        "ALWAYS at least a package MINOR, because the objects this package emits change shape'"
    )


def test_a_comment_only_edit_is_patch_and_is_derived_from_the_parse(gate):
    """The PATCH row's 'a docstring', as a property of the AST rather than of a line filter.

    Both files that moved on non-document lines in the real 1.2.1 arc are comment-only, and this
    is the property that establishes it. A regex over `#` would have to be right about strings
    containing a hash, about a docstring's own hashes, and about continuation lines; a parse is
    right about all three because comments are not in an AST at all.
    """
    before = {"synapse_cdm/adapter.py":
              b'"""The SDK."""\n\n\n# a comment, and a hash # inside it\n'
              b'def discover():\n    return "# not a comment"\n'}
    after = {"synapse_cdm/adapter.py":
             b'"""The SDK, restated at length."""\n\n\n# the same comment, reworded\ndef discover():\n'
             b'    return "# not a comment"\n'}
    derived = gate.derive(before, after)
    assert derived.floor == "PATCH", f"derived {derived.floor}"
    assert not derived.ambiguities
    assert any("functional AST is unchanged" in s.reason for s in derived.signals)


# ------------------------------------------------------------------------ the three refusals


@pytest.mark.parametrize("index", range(5))
def test_each_fixture_behaves_as_its_own_specification_says(gate, index):
    """The gate's fixtures, run by the suite as well as by `--mutation-check`.

    Parametrized per fixture rather than looped so that a failure names WHICH direction stopped
    working. A gate that only refused would pass every refusal case and fail the two that must
    pass; a gate that only passed would fail the three refusals.
    """
    name, before, after, base, declared, expected, ruling = gate.FIXTURES[index]
    got = gate.run_fixture(before, after, base, declared, ruling)
    assert got == expected, (
        f"fixture {name!r} expected {expected or 'PASS'} and got {got or 'PASS'}"
    )


def test_the_fixture_set_covers_every_refusal_and_both_passing_directions(gate):
    """The roster of outcomes, derived from the fixtures rather than trusted.

    A parametrized check over five fixtures still passes if all five test the same thing, so the
    coverage is asserted separately: all three refusals must be witnessed, and both a PATCH and a
    MINOR arc must be witnessed passing.
    """
    outcomes = {expected for *_, expected, _ in gate.FIXTURES}
    assert {"UNDERSHOOT", "EXCEED", "UNRULED", None} <= outcomes, (
        f"the fixtures witness {outcomes}. All three refusal directions and at least one passing "
        "arc have to be there — a refusal nobody has seen is a refusal nobody has"
    )
    # The version-ruling mechanism (§10, 2026-09-07) has to be witnessed in all three of its
    # states, for the same reason: one that only ever let numbers through would pass a fixture
    # set in which it was never asked to refuse anything.
    ruled = [(exp, ruling) for *_, exp, ruling in gate.FIXTURES if ruling is not None]
    assert len(ruled) >= 3, ruled
    assert {exp for exp, _ in ruled} == {None, "MIGRATIONS.md's", "UNDERSHOOT"}, (
        f"the version-ruling fixtures witness {sorted(str(e) for e, _ in ruled)}. A ruling must "
        "be seen honouring its own arc, refused as stale on another, and failing to rescue an "
        "UNDERSHOOT")
    passing = [(base, declared) for _, _, _, base, declared, exp, _ in gate.FIXTURES
               if exp is None]
    kinds = {gate.single_step(base, gate.parse_version(declared)) for base, declared in passing}
    assert {"PATCH", "MINOR"} <= kinds, (
        f"the passing fixtures only witness {kinds}. A gate that refused every MINOR would pass a "
        "fixture set whose only passing arc is a PATCH"
    )


def test_a_two_step_jump_is_refused_rather_than_approximated(gate):
    """`1.2.0 → 1.4.0` is not a bump kind, and calling it MINOR would let a release skip a number.

    Nothing in this repository's history does this. The check is here because the reason it has not
    happened is that four numbers were typed carefully, which is the same reason 1.3.0 nearly
    shipped.
    """
    with pytest.raises(gate.Finding) as refusal:
        gate.single_step((1, 2, 0), (1, 4, 0))
    assert "not one semver step" in str(refusal.value)
    for legal, kind in (((1, 2, 1), "PATCH"), ((1, 3, 0), "MINOR"), ((2, 0, 0), "MAJOR")):
        assert gate.single_step((1, 2, 0), legal) == kind


# --------------------------------------------------------- the ruling mechanism, both directions


def _migrations(gate, tmp_path, body: str) -> None:
    """Point the gate's ruling reader at a written section instead of the real MIGRATIONS.md."""
    path = tmp_path / "MIGRATIONS.md"
    path.write_text(body)
    gate.MIGRATIONS = path


def test_a_recorded_ruling_resolves_an_ambiguity_and_the_gate_becomes_satisfiable(gate, tmp_path,
                                                                                 monkeypatch):
    """The exit. A gate whose only exit is 'guess' is a gate that will be made to guess.

    `tests/test_cdm_release.py::_package_tree_moved_since` carries this repository's scar from an
    unsatisfiable gate: its halves read different trees, so it demanded a section, refused the tree
    that had one, and its message invited deleting the section — the one wrong move.
    """
    monkeypatch.setattr(gate, "MIGRATIONS", gate.MIGRATIONS)
    _migrations(gate, tmp_path, "## History\n\n### Unreleased\n\n"
                "**Bump ruling.** `synapse_cdm/adapter.py:translate` — PATCH: the wording of a "
                "refusal message, and no caller's behaviour moves.\n")
    before = {"synapse_cdm/adapter.py": b'def translate(value):\n    return value + 1\n'}
    after = {"synapse_cdm/adapter.py": b'def translate(value):\n    return value + 2\n'}
    raw = gate.derive(before, after)
    assert {a.unit for a in raw.ambiguities} == {"synapse_cdm/adapter.py:translate"}

    ruled, recorded = gate.apply_rulings(raw, "Unreleased")
    assert not ruled.ambiguities, "the recorded ruling did not resolve the ambiguity it names"
    assert ruled.floor == "PATCH"
    assert recorded == {"synapse_cdm/adapter.py:translate": "PATCH"}
    assert any("ruled PATCH by a person" in s.reason for s in ruled.signals), (
        "the resolved signal does not say that a person ruled it. A derivation that absorbs a "
        "human judgment silently is a derivation that claims to have derived it"
    )


def test_a_ruling_that_outlives_its_case_is_refused_as_stale(gate, tmp_path, monkeypatch):
    """The second direction, which is the one that keeps the mechanism from becoming a list.

    An exemption nobody re-derives is the habit this gate replaced. `PUBLICATION.md` entry 8 exists
    because a deploy record was a habit; the ruling paragraph would go the same way if a ruling
    could sit in the file after the unit it names stopped changing.
    """
    monkeypatch.setattr(gate, "MIGRATIONS", gate.MIGRATIONS)
    _migrations(gate, tmp_path, "## History\n\n### Unreleased\n\n"
                "**Bump ruling.** `synapse_cdm/adapter.py:gone` — PATCH: a unit that no longer "
                "moves.\n")
    clean = gate.derive(
        {"synapse_cdm/MIGRATIONS.md": b"a shipped document, before\n"},
        {"synapse_cdm/MIGRATIONS.md": b"a shipped document, after\n"})
    with pytest.raises(gate.Finding) as refusal:
        gate.apply_rulings(clean, "Unreleased")
    assert "does not find ambiguous" in str(refusal.value)
    assert "synapse_cdm/adapter.py:gone" in str(refusal.value)


def test_the_rulings_this_tree_records_are_the_rulings_its_arcs_need(gate):
    """No ruling in the real MIGRATIONS.md may be stale, and that is asserted by `measure()`.

    Stated as its own check because the assertion is easy to lose: `measure()` calls
    `apply_rulings` for both arcs, so a stale ruling in either section is already a failure. This
    test names the property so that a future refactor which stops consulting the rulings fails
    something whose name says what went.
    """
    _require_git()
    verdict = gate.measure()
    for unit in verdict.ruled:
        assert ":" in unit or "/" in unit, (
            f"the ruling for {unit!r} names no file. A ruling has to say WHICH unit it is about"
        )


# ---------------------------------------------------------------------- the command, as a command


def test_the_gate_runs_clean_from_the_command_line_with_its_mutation_check():
    """The whole thing, as a release round would run it, including that it can still fail.

    `--mutation-check` before the verdict, in one process, because that is the invocation
    `MIGRATIONS.md`'s release procedure names and a documented command that nothing runs is the
    class this repository keeps finding.
    """
    _require_git()
    out = subprocess.run([sys.executable, str(GATE_PATH), "--mutation-check"],
                         cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 0, f"stdout:\n{out.stdout}\nstderr:\n{out.stderr}"
    assert "0 failed" in out.stdout
    for direction in ("UNDERSHOOT", "EXCEED", "UNRULED"):
        assert direction in out.stdout, (
            f"the mutation check did not witness a {direction}. Its output is what a release round "
            f"reads to know the gate can still fail:\n{out.stdout}"
        )


def test_the_human_summary_states_the_pending_arcs_unruled_count():
    """THE CONSOLE AND THE JSON READ THE SAME, and until 2026-09-05 they did not.

    The gate's exit code judges the RELEASED arc, so a pending ambiguity leaves it at `0` — that is
    correct and is not the defect. The defect was that the human summary named the pending KIND and
    not how many units the table had refused to decide, while `--json` carried every one of them
    under `pending.unruled`. The 1.6.0 release round's first issue stopped on fifteen of them after
    a brief read the clean exit code as a statement about the units; the units were on the console
    all along, indented, and the line above them said nothing about their number.

    Both halves are asserted against each other rather than against a literal: the line must state
    the count, and the count it states must be the length of the list the JSON route reports for the
    same tree. A test that pinned today's number would pass on a line that prints a constant, which
    is exactly the failure `summary_check()`'s two fixtures exist to refuse.
    """
    _require_git()
    console = subprocess.run([sys.executable, str(GATE_PATH)],
                             cwd=REPO, capture_output=True, text=True)
    assert console.returncode == 0, console.stderr
    measured = subprocess.run([sys.executable, str(GATE_PATH), "--json"],
                              cwd=REPO, capture_output=True, text=True)
    assert measured.returncode == 0, measured.stderr
    report = json.loads(measured.stdout)
    unruled = report["pending"]["unruled"]

    if report["pending"]["kind"] is None:
        # `PACKAGE_VERSION` is ahead of every tag, so the JUDGED arc already ends at the working
        # tree and there is no pending arc behind it. The console must not print a pending line
        # it has nothing to fill — a `pending 0 unruled` here would be a report about an arc
        # that does not exist.
        assert report["arc"]["to"] == "the working tree"
        assert unruled == []
        assert not [line for line in console.stdout.splitlines()
                    if line.startswith("pending")], console.stdout
        return

    pending = [line for line in console.stdout.splitlines() if line.startswith("pending")]
    assert len(pending) == 1, (
        "the human summary has no single `pending` line to read. Either the pending arc stopped "
        f"being reported or the line was renamed:\n{console.stdout}"
    )
    assert f"{len(unruled)} unruled" in pending[0], (
        f"the pending line does not state the unruled count the JSON route derives for this same "
        f"tree. The line reads {pending[0]!r} and `pending.unruled` holds {len(unruled)} unit(s). "
        "A console that reports the kind and not the number is what let a release round read a "
        "clean exit code as a statement about the units"
    )


def test_the_mutation_check_witnesses_a_non_zero_unruled_count_in_the_summary(gate):
    """The renderer, proven to be reading rather than printing a constant.

    `0 unruled` is what every clean tree shows, so a line that hard-codes it is green here and on
    the arc that matters. `summary_check()` therefore renders both a settled arc and one the table
    refuses, and this asserts the second appears in the invocation the release procedure names —
    the same reason the three refusal directions are asserted in the test above rather than trusted.
    """
    _require_git()
    out = subprocess.run([sys.executable, str(GATE_PATH), "--mutation-check"],
                         cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 0, f"stdout:\n{out.stdout}\nstderr:\n{out.stderr}"
    rendered = [line for line in out.stdout.splitlines() if line.startswith("summary")]
    assert len(rendered) == len(gate.SUMMARY_FIXTURES), (
        f"the mutation check rendered {len(rendered)} summary fixture(s) and the gate declares "
        f"{len(gate.SUMMARY_FIXTURES)}:\n{out.stdout}"
    )
    assert any("with 0 unruled" in line for line in rendered), (
        f"no settled pending arc was rendered, which is the case every release round meets:"
        f"\n{out.stdout}"
    )
    assert not all("with 0 unruled" in line for line in rendered), (
        f"every rendered summary states a count of zero, so the renderer could be printing a "
        f"constant and this check would not know:\n{out.stdout}"
    )


def test_the_json_measurement_is_what_a_round_would_quote():
    """`--json`, because a round that has to quote a verdict should not re-derive it by hand."""
    _require_git()
    out = subprocess.run([sys.executable, str(GATE_PATH), "--json"],
                         cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    measured = json.loads(out.stdout)
    if measured["version_ruling"] is None:
        assert measured["declared_kind"] == measured["derived_kind"]
    else:
        assert measured["version_ruling"]["kind"] == measured["declared_kind"]
        assert measured["version_ruling"]["to"] == measured["declared"]
    assert measured["arc"]["from"].startswith("v")
    # `null` while `PACKAGE_VERSION` is ahead of every tag: the judged arc then ENDS at the
    # working tree, so there is no second arc left to report. That is the release-candidate
    # state the gate's own docstring describes, and it is not a pending arc of zero.
    if measured["arc"]["to"] == "the working tree":
        assert measured["pending"]["kind"] is None
    else:
        assert measured["pending"]["kind"] in gate_kinds()


def gate_kinds() -> tuple[str, ...]:
    return ("NONE", "PATCH", "MINOR", "MAJOR")


# ---------------------------------------------------------------- the rosters, against the package
#
# `tests/test_cdm_gate_rosters.py`'s discipline, applied to this gate's rosters for its reason: a
# gate holding a roster that nothing compares is the arrangement in which `gates/wheel_install.py`
# replayed a SUBSET of the adapter roster and printed the subset's own count as a pass. This gate
# reads its rosters out of the source by AST — stated as no number here, on rule 7 of the sweep
# protocol — because the other end of every arc is a git revision and not an importable tree — and an AST reading of the tree it is standing in can be compared with what the
# tree actually does. Two of the five were SUBSETS when first written and both were found by the
# round's own roster sweep rather than by a failing test:
#
#   * the check roster read the `_check_*` FUNCTION NAMES and got three. The harness runs six;
#     `translate`, `lossless` and `golden` are inline in `run()`. It now reads `_COLUMNS`, which is
#     the roster the report renders and which `tests/test_cdm_harness.py` holds to `run()`'s output.
#   * the exit-code roster tested `isinstance(return.value, ast.Constant)` and so read `return 0`
#     and missed `return 1 if report["failed"] else 0` — exit code 1, the one a caller checks, was
#     absent from the roster and removing it would have moved nothing.
#
# Both are now derived from the shape rather than from a name, and both are closed here.


def test_the_gates_adapter_roster_is_the_registry(gate):
    """Read by AST from the source; compared against what the package actually registers."""
    from synapse_cdm import adapter
    derived = gate.read_surface(gate.snapshot_at(None)).adapters
    # Scoped to the SHIPPED adapters, exactly as `tests/test_cdm_gate_rosters.py` scopes its own
    # comparison: `roster()` is a live registry and other test modules register synthetic adapters
    # into it, so an unscoped comparison passes alone and fails inside the suite — which it did.
    registered = {name for name, cls in adapter.roster().items()
                  if cls.__module__.startswith("synapse_cdm.adapters.")}
    assert derived == registered, (
        f"only in the gate {sorted(derived - registered)}, only in the registry "
        f"{sorted(registered - derived)}. The gate finds an adapter by the `name = \"…\"` literal "
        "on a class subclassing `Adapter`; if that stops being the shape, an adapter can be added "
        "with nothing in this gate seeing a MINOR"
    )


def test_an_adapter_on_an_intermediate_base_is_seen_and_an_unrelated_class_is_not(gate):
    """THE SHAPE THAT CHANGED ON 2026-09-21, both ways, on a synthetic snapshot.

    `aixm52.Aixm52Adapter` subclasses `aixm511.AixmAdapterBase`, which subclasses `Adapter` in
    another module; the gate's per-module reading saw neither `aixm511` nor `aixm52` and
    `test_the_gates_adapter_roster_is_the_registry` reported it. The reading is now a fixed point
    across the snapshot's modules. Proved on a snapshot the real tree does not contain, so the
    proof cannot go green on the roster by coincidence: a base one module away, a base two away,
    a class with `name` on an unrelated base, and a class whose base is merely CALLED something
    similar.
    """
    snapshot = {
        "synapse_cdm/adapter.py": b"class Adapter:\n    name = 'not-an-adapter'\n",
        "synapse_cdm/adapters/base.py": (
            b"from ..adapter import Adapter\n"
            b"class ReaderBase(Adapter):\n    pass\n"
            b"class Other:\n    name = 'unrelated'\n"
            b"class AdapterLike:\n    name = 'named-like-it'\n"),
        "synapse_cdm/adapters/one.py": (
            b"from .base import ReaderBase\n"
            b"class OneAdapter(ReaderBase):\n    name = 'one'\n"
            b"class Profiled(OneAdapter):\n    name = 'two'\n"),
        "synapse_cdm/adapters/direct.py": (
            b"from ..adapter import Adapter\n"
            b"class DirectAdapter(Adapter):\n    name = 'direct'\n"
            b"class Wrong(AdapterLike):\n    name = 'wrong'\n"),
    }
    seen = gate.read_surface(snapshot).adapters
    assert seen == {"one", "two", "direct"}, seen


# ------------------------------------------- a roster move is attributed to its own module only
#
# ADDED 2026-10-10. `_module_roster_moves` read the adapter sets across ALL modules, so a new
# adapter module "explained" a functional edit in every other changed module under `adapters/`.
# On the Link 16 gateway arc that turned three PATCH rulings for edits in three existing adapter
# modules into stale rulings the gate refused, once the new module was staged. The repair credits
# each adapter name to the module whose class declares it; these four arcs hold it both ways, on
# synthetic snapshots so that no ruling in the real `MIGRATIONS.md` can decide them.

_TAK = "synapse_cdm/adapters/tak.py"
_NEWFMT = "synapse_cdm/adapters/newfmt.py"


def _tak(gate, step: int) -> bytes:
    """An existing adapter module with one private function whose body the arc may change."""
    return (gate._adapter("TakAdapter", "tak")
            + f"\n\ndef _position(value):\n    return value + {step}\n".encode())


def _roster_arc(gate, *, edit: bool, add: bool) -> tuple[dict[str, bytes], dict[str, bytes]]:
    before = {_TAK: _tak(gate, 1)}
    after = {_TAK: _tak(gate, 2 if edit else 1)}
    if add:
        after[_NEWFMT] = gate._adapter("NewfmtAdapter", "newfmt")
    return before, after


def test_a_new_adapter_module_does_not_explain_an_edit_in_another_and_its_ruling_is_read(
        gate, tmp_path, monkeypatch):
    """(a) A new adapter module beside a ruled functional edit in an existing one: read, not stale."""
    monkeypatch.setattr(gate, "MIGRATIONS", gate.MIGRATIONS)
    _migrations(gate, tmp_path, "## History\n\n### Unreleased\n\n"
                f"**Bump ruling.** `{_TAK}:_position` — PATCH: a translation fix, and no "
                "caller's behaviour moves.\n")
    raw = gate.derive(*_roster_arc(gate, edit=True, add=True))
    assert {a.unit for a in raw.ambiguities} == {f"{_TAK}:_position"}, (
        "the edit in tak.py was explained by the adapter added in newfmt.py — the cross-module "
        f"attribution repaired on 2026-10-10: {[(s.kind, s.unit) for s in raw.signals]}")
    ruled, recorded = gate.apply_rulings(raw, "Unreleased")
    assert recorded == {f"{_TAK}:_position": "PATCH"}
    assert ruled.ambiguities == []
    assert ruled.floor == "MINOR"
    assert ("MINOR", f"{_NEWFMT}:NewfmtAdapter") in {(s.kind, s.unit) for s in ruled.signals}


def test_a_roster_only_move_still_derives_minor_with_no_unit_left_unruled(gate):
    """(b) A new adapter module and no other edit: MINOR from the new module, nothing ambiguous."""
    derived = gate.derive(*_roster_arc(gate, edit=False, add=True))
    assert derived.ambiguities == []
    assert derived.floor == "MINOR"
    assert {s.unit for s in derived.signals if s.kind == "MINOR"} == {f"{_NEWFMT}:NewfmtAdapter"}
    assert not [s for s in derived.signals if s.unit.startswith(_TAK)]


def test_the_same_edit_without_a_ruling_is_reported_unruled(gate):
    """(c) The functional edit of (a) with no ruling anywhere: the gate refuses it as UNRULED."""
    before, after = _roster_arc(gate, edit=True, add=True)
    derived = gate.derive(before, after)
    assert [a.unit for a in derived.ambiguities] == [f"{_TAK}:_position"]
    assert gate.run_fixture(before, after, (1, 2, 0), "1.3.0") == "UNRULED"


def test_a_roster_move_in_the_same_module_still_explains_its_edit(gate):
    """What per-module attribution keeps: an adapter added IN tak.py explains tak.py's edit."""
    before = {_TAK: _tak(gate, 1)}
    after = {_TAK: _tak(gate, 2) + b'\n\nclass TakTwoAdapter(Adapter):\n    name = "tak2"\n'}
    derived = gate.derive(before, after)
    assert derived.ambiguities == []
    explained = {s.unit: s for s in derived.signals}[f"{_TAK}:_position"]
    assert explained.kind == "MINOR"
    assert "roster move in the same module" in explained.reason
    assert "['tak2']" in explained.reason


def test_the_gates_check_roster_is_the_harnesss_own(gate):
    """`_COLUMNS`, not the `_check_*` names — see the note above for the subset this replaced."""
    from synapse_cdm import harness
    derived = gate.read_surface(gate.snapshot_at(None)).checks
    assert derived == set(harness._COLUMNS), (
        f"the gate reads {sorted(derived)} and the harness renders {sorted(harness._COLUMNS)}. "
        "`version.py`'s MINOR row names 'a harness flag or check is added', so a roster short of "
        "the real one is a MINOR this gate cannot see"
    )
    assert len(derived) > 3, (
        "the roster is back down to the `_check_*` functions, which are three of the six checks. "
        "That subset is the defect this test was written for"
    )


def test_the_gates_flag_and_exit_code_rosters_are_what_the_harness_declares(gate):
    """Both compared against the real parser and the real returns, not against a written list."""
    from synapse_cdm import harness
    surface = gate.read_surface(gate.snapshot_at(None))
    parser_flags = _declared_flags(harness)
    assert surface.flags == parser_flags, (
        f"only in the gate {sorted(surface.flags - parser_flags)}, only in the parser "
        f"{sorted(parser_flags - surface.flags)}"
    )
    assert "return 1" in surface.exit_codes, (
        "exit code 1 is missing from the roster. It is returned by "
        "`return 1 if report['failed'] else 0` — inside a ternary, which is why the first version "
        "of this reader could not see it. The MAJOR row names a harness exit code being removed, "
        "and a code the gate never held cannot be seen to go"
    )
    assert f"EXIT_NO_FIXTURES={harness.EXIT_NO_FIXTURES}" in surface.exit_codes


def _declared_flags(harness) -> set[str]:
    """Every option string the harness's own parser declares, asked of argparse rather than read.

    The independent second derivation: this one builds the real parser and inspects its actions,
    where the gate reads `add_argument`'s first literal out of the AST. Two methods, one answer, or
    one of them is wrong.
    """
    import contextlib
    import io
    # The parser is built inside `main()`, so it is reconstructed the only way that does not run a
    # harness: ask for `--help` and read the option strings argparse prints for itself.
    with contextlib.redirect_stdout(io.StringIO()) as out:
        with contextlib.suppress(SystemExit):
            harness.main(["--help"])
    found = set(re.findall(r"(?<![\w-])(--[a-z][a-z0-9-]*)", out.getvalue()))
    # `--help` is argparse's own and no `add_argument` in `harness.py` declares it, so the gate
    # cannot see it and should not: it is not a flag this package chose, and its removal would be
    # argparse's decision rather than a release's. Dropped from the comparison rather than added to
    # the gate, so the two derivations stay derivations of the same thing.
    return found - {"--help"}


# ------------------------------------------------------------------- the spec, stated and checked


def test_the_gate_states_the_claim_it_makes_true(gate):
    """The docstring is the specification, and it has to still contain one.

    The repository's gates carry their reasoning in the file that does the work, so that a reader
    who opens the check meets the incident rather than a pointer to it. A gate whose docstring lost
    the claim is a gate whose scope nobody can bound.
    """
    # Whitespace-flattened before the search, because every fragment below is a phrase and the
    # docstring is hard-wrapped: "no larger and no smaller" spans a line break in the file. A check
    # that failed on the wrap would be a check about the column the text happens to reach.
    doc = " ".join((gate.__doc__ or "").split())
    for fragment, why in (
            ("no larger and no smaller", "the claim: the bump kind is exact, not a floor to beat"),
            ("UNDERSHOOT", "the first refusal direction"),
            ("EXCEED", "the second, which is what happened"),
            ("UNRULED", "the third, which keeps the other two honest"),
            ("1.3.0", "the number that nearly shipped"),
            ("rule of shape", "how the table's non-exhaustive lists are extended, deliberately"),
            ("does not claim", "what the gate cannot prove, stated by the gate itself")):
        assert fragment.lower() in doc.lower(), (
            f"the gate's docstring no longer states {why} (looked for {fragment!r})"
        )
