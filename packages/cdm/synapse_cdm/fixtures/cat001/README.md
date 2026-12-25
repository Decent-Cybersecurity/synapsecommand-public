# ASTERIX Category 001 / Monoradar Target Reports fixtures

Adapter `cat001`: `adapters/asterix_cat001.py` on the item catalogue and the two profiles in
`adapters/cat001_codec.py`, the random field sequence in `adapters/asterix_monoradar.py`, and the
block, FSPEC and round-trip rules in `adapters/asterix_frame.py`. The row set is the
"ASTERIX Category 001" section of `../../FORMAT_COVERAGE.md`, read against
EUROCONTROL-SPEC-0149-2a Edition 1.4, whose identity is in `spec/cat001_pin.json`.

```bash
python -m synapse_cdm.harness --adapter cat001
```

**Everything here is synthetic.** No recorded traffic, no real radar and no real flight.
`spec/build_fixtures.py` writes every payload from field values. Edit it, never the octets and never
the twins: a record's FSPEC and its block's `LEN` are functions of the contents.

Each fixture ships twice, as `<name>.cat001` for the octets and as `<name>.parsed.json` for what the
codec reads from them. The twin is what the lossless check can compare leaf by leaf.

The harness builds the adapter with no `sensor_position`, so no golden holds a position. The tests
build it with one.

| Fixture | What it shows |
|---|---|
| `ssr_plot`, `primary_plot`, `combined_plot` | the plot profile by what detected the target: a platform when a transponder answered, `UNKNOWN` for an echo alone |
| `plot_without_a_time`, `plot_with_a_code_not_validated` | the receipt time in place of a missing one, and a height that places nothing |
| `simulated_test_target`, `fixed_transponder` | what is not an aircraft in flight, said beside the event |
| `every_emergency_statement` | the four statements of I001/020 that raise severity, one per record |
| `warnings_defined_and_not` | warning values with a text and without one, kept raw |
| `track_confirmed`, `track_with_smoothed_codes`, `track_in_every_doubt` | the track profile: a speed with no course, codes with no validity, every doubtful status bit |
| `track_not_detected_in_the_last_scan`, `track_cancelled` | a polar position that is a calculated one, and the one track report that needs no position |
| `every_plot_item`, `every_track_item`, `track_values_at_the_field_limits` | all twenty items across the two profiles, so every length rule is walked once |
| `plot_and_track_in_one_block` | two profiles behind one CAT octet |
| `source_stated_once_for_a_sequence` | records that belong to the station named before them |
| `items_in_a_random_sequence`, `every_item_that_can_be_sequenced`, `random_sequence_of_no_fields` | items out of their order, compulsory ones included, and an empty field |
| `spare_bits_nonzero`, `fspec_longer_than_necessary` | octets with no reading that still come back unchanged |

`refusals/` holds blocks the adapter must reject, named for the defect. The harness does not replay
them; `tests/test_cdm_asterix_cat001_adapter.py` does, and checks that each message names what was
wrong. `malformed/` is the Conformance Suite's check H and has its own README.

## Identifiers

| Value | Why it is safe to publish |
|---|---|
| SAC `0x25` | listed with an empty country cell in the tables pinned at `../cat021/spec/sac_pin.json`; `../cat048/README.md` holds the evidence |
| SIC `0x01` and `0x02` | assigned inside a SAC, so its safety is the SAC's |
| Track number 417, Mode 3/A code 2354 | made up, and neither identifies an aircraft |

## The document

`spec/eurocontrol-asterix-cat001-pt2a-ed14.pdf` is read from the working tree and never committed.
