# adexp fixtures

These are the fixtures of `adexp` (#48 in the ordinal table, `adapters/adexp.py` on
`adapters/adexp_codec.py`): messages in the text format of EUROCONTROL-SPEC-107, Edition 4.0.
**Every one is synthetic**, written by `spec/build_fixtures.py` from the literals in that script to
the pinned document. `--check` prints `CURRENT` when the files match it and writes nothing. Do not
edit a fixture by hand. No published example is copied, and the document is not in this repository.

The identifiers follow CONTRIBUTING.md, "Identifiers and places in observation fixtures":

- **Aerodromes** `XZZA` to `XZZD`, **named points** `XZZAA` to `XZZAF`, the **ATS route** `X901`, the
  **operator** `XZZ`, unit addresses and flight plan identifiers that open with `XZ`.
- **Flights:** call signs `EXRCS01` to `EXRCS12` (`EXRCS90` in the refusal sets), registrations of
  seven digits, the aircraft address `002905`.
- **Positions:** all inside that section's Baltic rectangle.

Each harness fixture is one message written twice: `<name>.adexp`, its text, and
`<name>.parsed.json`, the parsed twin of `adexp_codec.twin_of`, which is what the harness's
`lossless` column reads. `tests/test_cdm_adexp_adapter.py` holds the two translations of every pair
equal. A fixture that states no time of its own is read at the hour `adexp.FIXTURE_AS_OF` names.

## The set

| Fixture | What it exercises |
|---|---|
| `ifpl_plan` | A flight plan whose three route points all have coordinates: one Event and one PlanObject. A national field, a list of addresses that is not typed, and no time of its own. |
| `ifpl_plan_by_names` | A flight plan by names, with an aerodrome, a level block, a bearing and distance and a vector in its route: nothing is drawn. Line breaks fall anywhere. |
| `ichg_change` | A change that states only what changed, and the message it refers to. |
| `sam_slot` | A slot with its day, two regulations, their cause and two comments. |
| `fls_suspension` | A suspension timed by its transmission sequence, with times that have no day. |
| `fsa_activation` | An activation with an estimate and a drawn route. |
| `fum_update` | A progress update: flight state, landing time, IFPS flags. |
| `dpi_planning` | Departure planning, with a target take-off time. |
| `apr_position` | An operator's position report without a flight plan identifier, keyed on its reference. |
| `idla_delay` | A delay with supplementary items that are not typed. |
| `icnl_cancellation` | A cancellation. |
| `iarr_arrival` | An arrival at an aerodrome that is not the filed destination. |
| `rej_answer` | A rejection with two errors, an unknown list, and the rejected message inside it. |

`malformed/` holds texts that break the grammar, a value's syntax or a rule of this adapter, each
refused for its own reason. `refusals/` holds messages that are not wrong and that this adapter does
not read, each refused by its title.

`golden/` was written with `python -m synapse_cdm.harness --adapter adexp --update-golden` and read
before it was kept. `spec/adexp_pin.json` records the document, the digest of every fixture and the
open readings; `spec/adexp_terms.json` records the publisher's terms.
