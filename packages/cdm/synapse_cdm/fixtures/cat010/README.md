# ASTERIX Category 010 fixtures: monosensor surface movement data

Everything here is synthetic. `spec/build_fixtures.py` writes the octets, the parsed twins and the
provenance records from field values; edit that file and never the outputs.

```bash
python spec/build_fixtures.py --check
python -m synapse_cdm.harness --adapter cat010
```

The document is EUROCONTROL SUR.ET1.ST05.2000-STD-07-01, Part 7, Edition 1.1. `spec/cat010_pin.json`
states its hash, where it was fetched, and the register of what it leaves unclear. The document
itself is not in the repository.

Each block ships twice: `<name>.cat010` is the octets, and `<name>.parsed.json` is what the parser
makes of them. The harness compares the octets byte for byte on the way back, and checks the twin for
lost values, which it cannot do from octets.

| Fixture | What it exercises |
|---|---|
| `start_of_update_cycle` | message type 002 with its three mandatory items |
| `periodic_status_operational` | message type 003, every status bit zero |
| `event_triggered_status_nogo_with_every_fault` | message type 004, NOGO and the four fault bits |
| `undefined_message_type_without_a_time` | message type 005, and the clock standing in for the time |
| `aircraft_by_multilateration` | address, callsign, Mode 3/A, track, polar velocity, WGS-84 |
| `ads_b_target_in_the_southern_and_western_hemispheres` | a GNSS position with two negative angles |
| `ground_vehicle_in_trouble` | TOT = ground vehicle, and TRB raising an alert |
| `vehicle_known_only_by_its_fleet` | no TOT; I010/300 says what the target is; MSG 4 is not an alert |
| `helicopter_above_the_surface` | TOT = helicopter, measured height |
| `field_monitor` | RAB: a fixed transponder is a facility |
| `addresses_that_name_no_target` | addresses 000000 and FFFFFF merge nothing |
| `primary_plot_polar_only` | I010/040 alone: no position without a site; I010/280 with REP = 0 |
| `magnetic_loop_start` | I010/042 with no track status: the plane is unknown |
| `track_in_the_ground_plane` | I010/042 with TCC = 1; I010/202 as speed and course |
| `track_in_the_sensor_plane` | I010/042 with TCC = 0 and a flight level; zero speed has no course |
| `extrapolated_track_then_its_last_report` | CST = 3 makes the position an estimate; TRE |
| `every_item_a_target_report_may_carry` | 24 data items, all three parts of three of them, SP and RE |
| `an_item_table_2_marks_never_present` | I010/550 in a target report: kept and listed |
| `spare_bits_set` | every spare bit group non-zero |
| `values_the_edition_does_not_define` | codes with no meaning, each in `unresolved_raw` |
| `fspec_longer_than_it_needs_to_be` | three FSPEC octets where one is enough |
| `reported_before_midnight_and_received_after` | a time of day that belongs to the day before |
| `one_update_cycle_of_two_sensors` | four records of three message types in one block |

`refusals/` holds one block for each reason the adapter refuses one, and `malformed/` the two payloads
the conformance suite's check H reads. The harness replays neither: a refusal is the expected
output, and `tests/test_cdm_asterix_cat010_adapter.py` holds each one to its reason.

## The numbers used

The SAC is 0, which §4.5.3 fixes for a local data flow, and the SICs are arbitrary. Target addresses
are in the `0029xx` block that the ADS-B and CAT021 sets use. `0029AB` is the same address in all of
them, and it derives the same entity id. Positions are at sea.
