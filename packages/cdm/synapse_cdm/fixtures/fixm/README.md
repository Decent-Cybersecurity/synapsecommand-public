# fixm fixtures

These are the fixtures of `fixm` (#46 in the ordinal table, `adapters/fixm.py`): FF-ICE messages of
FIXM, FF-ICE Message 1.1.0 over FIXM Core 4.3.0. **Every one is synthetic**, written by
`spec/build_fixtures.py` from the literals in that script to the pinned schema. `--check` prints
`CURRENT` when the files match it and writes nothing. Do not edit a fixture by hand. No published
example is copied, and no schema file is in this repository.

The identifiers follow CONTRIBUTING.md, "Identifiers and places in observation fixtures":

- **Aerodromes** `XZZA` to `XZZD`, **named points** `XZZAA` to `XZZAF`, the **navaid** `XZN`, the
  **airway** `X901`, the procedures `XZA1A` and `XZB1B`, the **operator** `XZZ`.
- **Flights:** call signs `EXRCS01` to `EXRCS04`, registrations `0000001` and `0000002`, the
  aircraft address `002901`, and version 4 UUIDs that are zeros but for their last digits.
- **Positions:** all inside that section's Baltic rectangle.

Each harness fixture is one message written twice: `<name>.xml`, its octets, and
`<name>.parsed.json`, the parsed twin `adapters/fixm.py`'s `twin_of` builds, which is what the
harness's `lossless` column reads. The adapter takes either form, and
`tests/test_cdm_fixm_adapter.py` holds the two translations of every pair equal.

## The set

| Fixture | What it exercises |
|---|---|
| `filed_flight_plan` | A filed plan whose five route elements all state coordinates: one only in its start point, one only in its `point4D`. A SID, an airway, a STAR, an altitude and flight levels, a level constraint, supplementary information. One Event and one PlanObject. |
| `filed_flight_plan_by_names` | A filed plan by names: a point, an airway, a bearing and distance from a navaid, a change to VFR, a truncated route. No element states coordinates, so nothing is drawn. |
| `preliminary_flight_plan` | A plan filed from the air under a legacy GUFI. `seqNum` 0, 10 and 20, relative times, a flight level in tens of metres. |
| `flight_plan_update` | The first flight, one version later: a new off-block time beside the previous one, and three nilled items, which an update deletes. |
| `filing_status_agreed_route` | A provider's answer: an agreed route, which is drawn, and a negotiating one, which is not. One element refers to a filed one through the bug-fix extension. |
| `planning_status_negotiate` | A planning status NEGOTIATE with a route by names and a speed in Mach. |
| `submission_response_without_flight` | A rejection that names no flight, keyed on its own message identifier. |
| `flight_departure` | An actual time of departure beside the estimated one. |
| `flight_arrival` | An arrival at an aerodrome that is not the filed destination. |
| `flight_cancellation` | A cancellation. |
| `flight_data_response_emergency` | An ALERFA phase, a radio communication failure, a nilled aircraft (not available to the requestor), the rules category from the bug-fix extension, a route text, and a current route. |

All eleven validate against the pinned schema closure. That check runs only where the `validate`
extra is installed and `SYNAPSE_CDM_FIXM_XSD_DIR` names the closure; elsewhere it reports
`BLOCKED_EXTERNAL_EVIDENCE` and never a pass (`spec/fixm_pin.json`, `schema_binding`).

`malformed/` holds documents the adapter must refuse (the conformance suite's check H and the test
module read it). Three of them are valid under the XML Schema and refused all the same: a message
without a timestamp when the caller states none, a response that has no identifier of any kind, and
a latitude of 97.

`refusals/` holds documents that are not wrong and that this adapter does not read: a trial request,
a trial response, a flight data request, a Basic Message, a bare `fx:Flight` and a message in the
namespace of the FF-ICE Message 1.0.

`golden/` was written with `python -m synapse_cdm.harness --adapter fixm --update-golden` and read
before it was kept. `spec/fixm_pin.json` records the releases, the digest of every schema file and
every fixture, and the open readings; `spec/fixm_terms.json` records the publisher's licence.
