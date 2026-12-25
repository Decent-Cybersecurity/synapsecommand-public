# ASTERIX Category 002 / Monoradar Service Messages fixtures

Adapter `cat002`: `adapters/asterix_cat002.py` on the item catalogue and the encoding rules in
`adapters/cat002_codec.py`, the random field sequence in `adapters/asterix_monoradar.py`, and the
block, FSPEC and round-trip rules in `adapters/asterix_frame.py`. The row set is the
"ASTERIX Category 002" section of `../../FORMAT_COVERAGE.md`, read against
EUROCONTROL-SPEC-0149-2b Edition 1.2, whose identity is in `spec/cat002_pin.json`.

```bash
python -m synapse_cdm.harness --adapter cat002
```

**Everything here is synthetic.** No recorded traffic and no real radar. `spec/build_fixtures.py`
writes every payload from field values. Edit it, never the octets and never the twins: a record's
FSPEC and its block's `LEN` are functions of the contents.

Each fixture ships twice, as `<name>.cat002` for the octets and as `<name>.parsed.json` for what the
codec reads from them. The twin is what the lossless check can compare leaf by leaf.

| Fixture | What it shows |
|---|---|
| `north_marker`, `south_marker`, `sector_crossing` | the three antenna messages, each saying what its time is the time of |
| `sector_zero_with_every_count` | the message that may carry nearly everything: rotation period, plot counts, collimation error, station words, a warning |
| `one_antenna_turn` | six records of one station in one block, each an Event with its own index |
| `blind_zone_filtering_on`, `blind_zone_filtering_off` | a window in NM and degrees with no geometry, and a stop without one |
| `marker_without_a_time`, `stamped_before_midnight` | the receipt time in place of a missing one, and the injected clock's date with a rollover |
| `message_type_not_defined`, `plot_category_not_defined` | values the edition leaves out, kept raw; the message type is `ADVISORY` |
| `warnings_none_reserved_and_application` | warning values, which the document gives no text: carried, and raising nothing |
| `items_in_the_wrong_message` | each restricted item where §5.3.2 does not allow it: carried and named |
| `items_in_a_random_sequence` | items out of their order, the compulsory source and sector included |
| `every_item_in_one_record`, `values_at_the_field_limits` | all eleven items with SP and RFS, so every length rule is walked once, and the extremes |
| `two_radars_one_block` | two Entities |
| `fspec_longer_than_necessary` | an octet with no reading that still comes back unchanged |

`refusals/` holds blocks the adapter must reject, named for the defect. The harness does not replay
them; `tests/test_cdm_asterix_cat002_adapter.py` does, and checks that each message names what was
wrong. `malformed/` is the Conformance Suite's check H and has its own README.

## Identifiers

| Value | Why it is safe to publish |
|---|---|
| SAC `0x25` | listed with an empty country cell in the tables pinned at `../cat021/spec/sac_pin.json`; `../cat048/README.md` holds the evidence |
| SIC `0x01` and `0x02` | assigned inside a SAC, so its safety is the SAC's |

## The document

`spec/eurocontrol-asterix-cat002-pt2b-ed12.pdf` is read from the working tree and never committed.
