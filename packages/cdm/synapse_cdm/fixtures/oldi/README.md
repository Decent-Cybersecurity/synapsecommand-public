# oldi fixtures

These are the fixtures of `oldi` (#49 in the ordinal table, `adapters/oldi.py` on
`adapters/adexp_codec.py`): co-ordination messages of EUROCONTROL-SPEC-106, Edition 6.0, in ADEXP.
**Every one is synthetic**, written by `spec/build_fixtures.py` from the literals in that script to
the pinned document. `--check` prints `CURRENT` when the files match it and writes nothing. Do not
edit a fixture by hand. No published example is copied, and the document is not in this repository.

The identifiers follow CONTRIBUTING.md, "Identifiers and places in observation fixtures":

- **Units** `XZZU1` to `XZZU3`, **sectors** that open with `XZ`, **aerodromes** `XZZA` to `XZZD`,
  **named points** `XZZAA` to `XZZAE`, the **ATS route** `X901`.
- **Flights:** call signs `EXRCS21` to `EXRCS33` (`EXRCS41` in the refusal sets), the aircraft address
  `002921`, and data link addresses that are zeros but for their last digits.
- **Positions:** all inside that section's Baltic rectangle.

Each harness fixture is one message written twice: `<name>.oldi`, its text, and
`<name>.parsed.json`, the parsed twin of `oldi.twin_of`, which is what the harness's `lossless` column
reads. `tests/test_cdm_oldi_adapter.py` holds the two translations of every pair equal. A message
states no day, so all but one are read at the hour `oldi.FIXTURE_AS_OF` names.

## The set

| Fixture | What it exercises |
|---|---|
| `abi_notification` | Advance boundary information with every mandatory item. |
| `act_activation_at_a_gate` | An activation at a gate, for a flight still climbing there. |
| `act_items_missing` | An activation that omits three mandatory items, with a field of a bilateral agreement. |
| `rev_revision` | A revision of the time, the level and the code, and the message it revises. |
| `mac_abrogation` | An abrogation, with its status and reason. |
| `pac_before_departure` | A preliminary activation that asks the next unit for an SSR code. |
| `lam_acknowledgement` | An acknowledgement: it names a message and no flight. |
| `bfd_trajectory` | Trajectory points with coordinates: carried, and drawn as no plan. |
| `tfd_termination` | A landing with its day, and a timestamp of the message itself. |
| `cof_change_of_frequency` | The transfer, with the release, level, heading, speed, rate and direct route. |
| `lof_logon` | The logon parameters of both data link generations. |
| `pnt_point` | A flight pointed out to another sector at a point. |
| `sfp_sector_plan` | Two sectors, their elementary sectors and frequencies: no flight at all. |
| `ama_time_to_lose` | Arrival management: the metering fix, its time and the time to lose. |
| `crp_clearance` | A departure clearance that answers a request. |
| `rap_proposal` | Transfer conditions proposed to the other controller. |
| `acp_acceptance` | The answer to that proposal. |
| `rls_release` | A release for descent, down to a limit. |
| `ocm_oceanic` | Oceanic conditions: times not before and not after, and a separation in time. |
| `skn_skip` | A skip of the unit in the middle, with its frequency and sector. |

`malformed/` holds texts that break the grammar, a value's syntax or a rule of the edition, each
refused for its own reason. `refusals/` holds a message the edition does not define, a flight plan
message and a message in the ICAO format of earlier editions.

`golden/` was written with `python -m synapse_cdm.harness --adapter oldi --update-golden` and read
before it was kept. `spec/oldi_pin.json` records the document, the digest of every fixture and the
open readings; `spec/oldi_terms.json` records the publisher's terms.
