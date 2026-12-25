# ASTERIX Category 065 / SDPS Service Status Reports fixtures

Adapter `cat065`: `adapters/asterix_cat065.py` on the item catalogue in `adapters/cat065_codec.py`
and the block, FSPEC and round-trip rules in `adapters/asterix_frame.py`. The row set is the
"ASTERIX Category 065" section of `../../FORMAT_COVERAGE.md`, read against
EUROCONTROL-SPEC-0149-15 Edition 1.6, whose identity is in `spec/cat065_pin.json`.

```bash
python -m synapse_cdm.harness --adapter cat065
```

**Everything here is synthetic.** No recorded traffic and no real processing system.
`spec/build_fixtures.py` writes every payload from field values. Edit it, never the octets and never
the twins: a record's FSPEC and its block's `LEN` are functions of the contents.

Each fixture ships twice, as `<name>.cat065` for the octets and as `<name>.parsed.json` for what the
codec reads from them. The twin is what the lossless check can compare leaf by leaf.

| Fixture | What it shows |
|---|---|
| `system_operational`, `system_degraded_and_overloaded`, `system_not_currently_connected`, `system_status_unknown_with_an_invalid_clock` | message type 001 in its four states: each carried and none raised, an invalid time source named beside the time it stamped |
| `track_renumbering_bit_set` | the toggle bit, carried with no claim that anything was renumbered |
| `end_of_batch`, `three_batches_one_block` | message type 002, and three records with their own index and batch |
| `service_degradation`, `service_interrupted_by_contingency`, `main_and_backup_radar_failed` | message type 003 at `WARNING` and at `CRITICAL` |
| `every_defined_report` | all sixteen report values in one block, so the severity table is read whole in one golden |
| `report_not_defined`, `message_type_not_defined` | values the edition leaves out: `ADVISORY`, kept raw |
| `item_the_table_says_is_never_present` | carried and named, not refused |
| `every_item_in_one_record` | all seven items with RE and SP, so every length rule is walked once |
| `two_systems_one_block`, `stamped_before_midnight` | two Entities, and the injected clock's date with a rollover |
| `spare_bit_nonzero`, `fspec_longer_than_necessary` | octets with no reading that still come back unchanged |

`refusals/` holds blocks the adapter must reject, named for the defect. The harness does not replay
them; `tests/test_cdm_asterix_cat065_adapter.py` does, and checks that each message names what was
wrong. `malformed/` is the Conformance Suite's check H and has its own README.

## Identifiers

| Value | Why it is safe to publish |
|---|---|
| SAC `0x25` | listed with an empty country cell in the tables pinned at `../cat021/spec/sac_pin.json`; `../cat048/README.md` holds the evidence |
| SIC `0x25` and `0x35` | assigned inside a SAC, so its safety is the SAC's |

## The document

`spec/eurocontrol-asterix-cat065-pt15-ed16.pdf` is read from the working tree and never committed.
