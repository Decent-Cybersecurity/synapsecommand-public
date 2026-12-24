# ASTERIX Category 020 / Multilateration Target Reports fixtures

Adapter `cat020`: `adapters/asterix_cat020.py` on the item catalogue in `adapters/cat020_codec.py`
and the block, FSPEC and round-trip rules in `adapters/asterix_frame.py`. The row set is the
"ASTERIX Category 020" section of `../../FORMAT_COVERAGE.md`, read against EUROCONTROL-SPEC-0149-14
Edition 1.11, whose identity is in `spec/cat020_pin.json`.

```bash
python -m synapse_cdm.harness --adapter cat020
```

**Everything here is synthetic.** No recorded traffic, no real sensor and no real aircraft.
`spec/build_fixtures.py` writes every payload from field values. Edit it, never the octets and never
the twins: a record's FSPEC and its block's `LEN` are functions of the contents.

Each fixture ships twice, as `<name>.cat020` for the octets and as `<name>.parsed.json` for what the
codec reads from them. The twin is what the lossless check can compare leaf by leaf.

| Fixture | What it shows |
|---|---|
| `airborne_mode_s_target` | the ordinary report: WGS-84 position, height, speed, address and callsign |
| `every_item_in_one_record` | all 28 FRNs, so every length rule is walked once |
| `surface_vehicle_in_trouble` | a non-ICAO address, a fleet code and a vehicle message whose TRB bit raises no severity |
| `cartesian_position_only` | metres from a point no category 020 record states: no `Position` |
| `no_target_address` | an identity scoped to the report, never to the reused track number |
| `non_ads_b_message_address`, `address_kind_not_available` | I020/020 CF = 2 and CF = 3 beside the same address, filed under two systems |
| `coasted_track`, `last_report_of_a_track`, `smoothed_ghost_track` | I020/170's states, two of which change the event type or the position source |
| `standard_deviation_only` | I020/500 with one of its three subfields |
| `contributing_devices_of_the_note` | the document's own worked example: devices 1, 7 and 14 |
| `registers_and_resolution_advisory` | BDS registers and an advisory, carried undecoded |
| `warning_series_with_an_undefined_code` | a series in wire order, code 16 on a shared address and a code with no meaning |
| `undecodable_mode_c`, `mode_1_and_mode_2_codes` | a Gray-coded reply left raw, and the two octal codes |
| `alert_and_ident_are_not_severity` | an alert and an ident pulse, both named and both declined |
| `every_report_flag_set`, `no_technology_bit` | the descriptor at both ends |
| `values_the_tables_leave_undefined` | five vocabularies outside their tables, kept raw |
| `mode_s_multilateration_without_item_230`, `flight_status_not_extracted` | two ways the record says a value is missing |
| `southern_and_western_limits` | -90 and -180 degrees, negative heights and full-scale fields |
| `no_time_of_day`, `stamped_before_midnight` | the injected clock's instant, and its date with a rollover |
| `two_targets_one_block` | two sensors and two targets, not associated |
| `spare_bits_nonzero`, `fspec_longer_than_necessary`, `reserved_and_special_fields_carried` | octets with no reading that still come back unchanged |

`refusals/` holds blocks the adapter must reject, named for the defect. The harness does not replay
them; `tests/test_cdm_asterix_cat020_adapter.py` does, and checks that each message names what was
wrong. `malformed/` is the Conformance Suite's check H and has its own README.

## Identifiers

| Value | Why it is safe to publish |
|---|---|
| SAC `0x25` | listed with an empty country cell in the tables pinned at `../cat021/spec/sac_pin.json`; `../cat048/README.md` holds the evidence |
| SIC `0x25`, `0x26` | assigned inside a SAC, so its safety is the SAC's |
| addresses `0029AB`, `0029AC`, `0029F1` | the unallocated block the ADS-B, CAT021 and CAT048 sets use |
| `EXRDR01`, `EXFLW16` | exercise strings |
| Mode 3/A, 2 and 1 codes | assigned per flight and reused, so they name nobody |

## The document

`spec/eurocontrol-asterix-cat020-pt14-ed111.pdf` is read from the working tree and never committed.
