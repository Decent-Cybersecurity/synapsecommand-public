# ASTERIX Category 019 / Multilateration System Status Messages fixtures

Adapter `cat019`: `adapters/asterix_cat019.py` on the item catalogue in `adapters/cat019_codec.py`
and the block, FSPEC and round-trip rules in `adapters/asterix_frame.py`. The row set is the
"ASTERIX Category 019" section of `../../FORMAT_COVERAGE.md`, read against
SUR.ET1.ST05.2000-STD-18-02 Edition 1.3, whose identity is in `spec/cat019_pin.json`.

```bash
python -m synapse_cdm.harness --adapter cat019
```

**Everything here is synthetic.** No recorded traffic and no real system.
`spec/build_fixtures.py` writes every payload from field values. Edit it, never the octets and never
the twins: a record's FSPEC and its block's `LEN` are functions of the contents.

Each fixture ships twice, as `<name>.cat019` for the octets and as `<name>.parsed.json` for what the
codec reads from them. The twin is what the lossless check can compare leaf by leaf.

| Fixture | What it shows |
|---|---|
| `periodic_status` | the ordinary status: the system, its parts and its reference point |
| `every_item_in_one_record` | all ten items with RE and SP, so every length rule is walked once |
| `start_of_update_cycle`, `event_triggered_degraded` | the other two message types |
| `nogo_and_every_status_bit`, `release_status_undefined` | I019/550 at its ends: every bit named, none raised, and the value the document leaves undefined |
| `processor_not_used_in_the_system` | the four states of two bits, one of which the document reads as absence |
| `five_reference_transponders` | the FX series, with a last half that names no transponder |
| `reference_point_without_height`, `height_without_undulation`, `undulation_with_bit_8_set` | three ways `alt_m` stays null |
| `height_and_no_reference_point` | a height with no `Position` to hold it |
| `southern_and_western_limits` | -90 and -180 degrees, the lowest height and the highest readable undulation |
| `reference_point_in_an_event_message` | three items Table 2 says are never present there, carried and named |
| `undefined_message_type` | type 009: translated, `ADVISORY`, no Table 2 column applied |
| `no_time_of_day`, `stamped_before_midnight` | the injected clock's instant, and its date with a rollover |
| `two_systems_one_block`, `two_messages_at_one_instant` | two Entities, and one Entity with two Events |
| `zero_items_an_encoder_should_omit` | items of zeros, which bind the encoder and not the reader |
| `spare_bits_nonzero`, `fspec_longer_than_necessary`, `reserved_and_special_fields_carried` | octets with no reading that still come back unchanged |

`refusals/` holds blocks the adapter must reject, named for the defect. The harness does not replay
them; `tests/test_cdm_asterix_cat019_adapter.py` does, and checks that each message names what was
wrong. `malformed/` is the Conformance Suite's check H and has its own README.

## Identifiers

| Value | Why it is safe to publish |
|---|---|
| SAC `0x25` | listed with an empty country cell in the tables pinned at `../cat021/spec/sac_pin.json`; `../cat048/README.md` holds the evidence |
| SIC `0x25`, `0x26` | assigned inside a SAC, so its safety is the SAC's |
| 57.5 N, 22.5 E | open water in the Gulf of Riga |

## The document

`spec/eurocontrol-asterix-cat019-pt18-ed13.pdf` is read from the working tree and never committed.
