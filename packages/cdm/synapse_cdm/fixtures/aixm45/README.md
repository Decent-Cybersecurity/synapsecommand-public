# aixm45 fixtures

These are the fixtures of `aixm45` (#47 in the ordinal table, `adapters/aixm45.py`): snapshot and
update documents of AIXM 4.5, schema release 4.5-r2. **Every one is synthetic**, written by
`spec/build_fixtures.py` from the literals in that script to the pinned schema. `--check` prints
`CURRENT` when the files match it and writes nothing. Do not edit a fixture by hand. No published
example is copied, and no schema file is in this repository.

The identifiers follow CONTRIBUTING.md, "Identifiers and places in observation fixtures":

- **Aerodromes** `XZZA` and `XZZB`, **airspaces** `XZZA1` to `XZZA9` and the airway `X901`, the
  **named point** `XZZAA`, **navigation aids** `XZA` to `XZF`, the authority
  `XZZ EXERCISE AUTHORITY`. Every free text says that it is an exercise.
- **Positions:** all inside that section's Baltic rectangle, also the ones in another datum.

Each harness fixture is one document written twice: `<name>.xml`, its octets, and
`<name>.parsed.json`, the parsed twin `adapters/aixm45.py`'s `twin_of` builds, which is what the
harness's `lossless` column reads. The adapter takes either form, and
`tests/test_cdm_aixm45_adapter.py` holds the two translations of every pair equal.

## The set

| Fixture | What it exercises |
|---|---|
| `snapshot_airspace` | Two airspaces and their borders, both drawn: one closed by the reader and one that repeats its first vertex, four spellings of a coordinate, a rhumb line, ground and flight level limits, an unlimited ceiling, an activation timetable. |
| `snapshot_borders_not_drawn` | A circle, an arc, a stretch of a geographical border, an unstated path and a border in ED 50: typed, not drawn, each with its reason. Limits in standard metres and against QNH. |
| `snapshot_derived_and_corridor` | An airspace with the extent of another one, one made of a base, a union and a subtraction, and a corridor. |
| `snapshot_aerodromes` | An aerodrome with elevation, magnetic variation and working hours, a closed runway, its directions (which have no datum), and a heliport that states none. |
| `snapshot_navaids` | A VOR, a DME, two NDBs, a TACAN and a marker. The second NDB is in ED 50 and has no CDM position. |
| `snapshot_landing_systems` | An ILS and an MLS, with a point for each of their sites and no position of their own. |
| `snapshot_obstacles` | An obstacle with its elevation and its height, and one in an unknown datum. |
| `snapshot_other_features` | An organisation, a designated point and a geographical border: identity only. |
| `update_of_features` | Two groups: a new obstacle, a runway whose state changed, a VOR whose key changed, and three withdrawals. The effective time states an offset. |
| `update_of_airspaces` | A changed airspace with its border, and a new border whose airspace the document does not state. |

All ten validate against the pinned schema closures. That check runs only where the `validate`
extra is installed and `SYNAPSE_CDM_AIXM45_XSD_DIR` names the directory; elsewhere it reports
`BLOCKED_EXTERNAL_EVIDENCE` and never a pass (`spec/aixm45_pin.json`, `schema_binding`).

`malformed/` holds documents the adapter must refuse (the conformance suite's check H and the test
module read it). Two of them are valid under the XML Schema and refused all the same: a document
with an entity declaration, and one whose effective time states no zone when the caller states none.

`refusals/` holds documents that are not wrong as documents of their own kind and that this adapter
does not read: an AIXM 5.1.1 message, a document of release 4.0, and an update whose root is spelled
as the primer spells it.

`golden/` was written with `python -m synapse_cdm.harness --adapter aixm45 --update-golden` and read
before it was kept. `spec/aixm45_pin.json` records the release, the digest of every schema file and
every fixture, and the open readings; `spec/aixm45_terms.json` records the publisher's licence.
