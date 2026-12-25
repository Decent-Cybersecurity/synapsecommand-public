# ASTERIX Category 063 / Sensor Status Reports fixtures

Adapter `cat063`: `adapters/asterix_cat063.py` on the item catalogue in `adapters/cat063_codec.py`
and the block, FSPEC and round-trip rules in `adapters/asterix_frame.py`. The row set is the
"ASTERIX Category 063" section of `../../FORMAT_COVERAGE.md`, read against
EUROCONTROL-SPEC-0149-10 Edition 1.7, whose identity is in `spec/cat063_pin.json`.

```bash
python -m synapse_cdm.harness --adapter cat063
```

**Everything here is synthetic.** No recorded traffic, no real processing system and no real sensor.
`spec/build_fixtures.py` writes every payload from field values. Edit it, never the octets and never
the twins: a record's FSPEC and its block's `LEN` are functions of the contents.

Each fixture ships twice, as `<name>.cat063` for the octets and as `<name>.parsed.json` for what the
codec reads from them. The twin is what the lossless check can compare leaf by leaf.

| Fixture | What it shows |
|---|---|
| `sensor_in_service` | the ordinary report: three status octets, all clear, and every bias |
| `every_item_in_one_record` | all eleven items with RE and SP, so every length rule is walked once |
| `mandatory_items_only`, `status_of_one_octet` | the shortest record, and a status without its extensions |
| `degraded_with_ssr_nogo`, `initialization`, `not_currently_connected` | the other three connection states: the GO bits beside them are carried and marked as not relevant |
| `every_status_bit` | every bit named and none raised |
| `spoofing_from_an_operational_sensor`, `spoofing_while_degraded` | the one statement that raises severity, and the same bit where the document calls it not relevant |
| `values_that_are_not_populated` | TTF and SPO value bits beside a clear populated bit |
| `biases_at_the_field_limits` | the two's complement ends of all eight biases |
| `two_sensors_one_block`, `one_sensor_reported_by_two_systems` | two Entities, and one Entity with two Events |
| `stamped_before_midnight` | the injected clock's date with a rollover |
| `spare_bits_nonzero`, `fspec_longer_than_necessary`, `reserved_and_special_fields_carried` | octets with no reading that still come back unchanged |

`refusals/` holds blocks the adapter must reject, named for the defect. The harness does not replay
them; `tests/test_cdm_asterix_cat063_adapter.py` does, and checks that each message names what was
wrong. `malformed/` is the Conformance Suite's check H and has its own README.

## Identifiers

| Value | Why it is safe to publish |
|---|---|
| SAC `0x25` | listed with an empty country cell in the tables pinned at `../cat021/spec/sac_pin.json`; `../cat048/README.md` holds the evidence |
| SIC `0x25` to `0x27` and `0x35` | assigned inside a SAC, so its safety is the SAC's |

## The document

`spec/eurocontrol-asterix-cat063-pt10-ed17.pdf` is read from the working tree and never committed.
