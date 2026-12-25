# gmdss_dsc fixtures

These are the fixtures of `gmdss_dsc` (#52 in the ordinal table, `adapters/gmdss_dsc.py`): digital
selective calls of Recommendation ITU-R M.493-16, as their symbol numbers. **Every one is
synthetic**, written by `spec/build_fixtures.py` from the literals in that script to the pinned
documents, neither of which is in this repository. `--check` prints `CURRENT` when the files match it
and writes nothing. Do not edit a fixture by hand. No call here was ever on the air.

The identifiers follow CONTRIBUTING.md, "Identifiers and places in observation fixtures":

- **Identities**, all on the maritime identification digits 299: ships `299000101` to `299000103`, the
  coast station `002990001`, the group `029900010` and the man overboard device `972299001`.
- **Positions and areas:** all inside that section's Baltic rectangle. One alert states digits that
  name no place, on purpose.

Each harness fixture is one call written twice: `<name>.dsc`, its symbol numbers, and
`<name>.parsed.json`, the parsed twin of `gmdss_dsc.twin_of`, which is what the harness's `lossless`
column reads. `tests/test_cdm_gmdss_dsc_adapter.py` holds the two translations of every pair equal. A
call states no time of its own, so all are read at the instant `gmdss_dsc.FIXTURE_AS_OF` names.

## The set

| Fixture | Table | What it exercises |
|---|---|---|
| `distress_alert_vhf` | A1-4.1 | A ship is sinking, with its position and its time. The tests work this call out by hand. |
| `distress_alert_position_not_included` | A1-4.1 | Ten nines and 8888: no position and no time, and neither is zero. |
| `distress_alert_expanded` | A1-4.1 | An expansion sequence with ten thousandths of a minute, the source and the datum WGS-84. |
| `distress_alert_expansion_failed_check` | A1-4.1 | The same alert, with one symbol of the expansion sequence wrong: read as if it stood alone, in whole minutes. |
| `distress_alert_expansion_without_its_end` | A1-4.1 | The same, with the sequence cut before its end. |
| `distress_alert_expansion_without_a_specifier` | A1-4.1 | The same, with a sequence that passes its check and opens with data. |
| `distress_alert_expansion_half_a_position` | A1-4.1 | The same, with half a position behind a whole datum field, and neither is read. |
| `distress_alert_man_overboard` | A1-4.1 | A man overboard device, with no telecommand for what follows. |
| `distress_alert_unassigned_nature` | A1-4.1 | A nature the table gives no meaning: carried by its number, and still an alert. |
| `distress_alert_undefined_position` | A1-4.1 | A quadrant of 4 and an hour of 25: carried, not drawn, and still an alert. |
| `distress_acknowledgement` | A1-4.2 | The coast station answers an alert. |
| `distress_acknowledgement_radio_beacon` | A1-4.2 | The same for the alert of a radio beacon. |
| `distress_self_cancel` | A1-4.2 | A ship acknowledges its own alert, which cancels it. |
| `distress_relay_individual` | A1-4.3 | An alert relayed to one station, which has to answer. |
| `distress_relay_area_unknown_ship` | A1-4.3 | An alert relayed to an area for a ship whose identity is not known. |
| `distress_relay_all_ships` | A1-4.3 | An alert relayed to all ships. |
| `distress_relay_acknowledgement` | A1-4.4 | The answer to a relay. |
| `urgency_all_ships` | A1-4.5 | Urgency on VHF channel 16. |
| `urgency_medical_transport` | A1-4.6 | Urgency for a medical transport, to an area, with two frequencies. |
| `safety_area_ten_hertz` | A1-4.6 | Safety to an area, with a frequency in multiples of 10 Hz. |
| `safety_individual` | A1-4.7 | Safety to one ship, on a channel used in simplex. |
| `safety_unable_to_comply` | A1-4.7 | The answer that the called station is busy. |
| `test_call`, `test_acknowledgement` | A1-4.7 | A test and its answer. Neither is ever an alert. |
| `position_request` | A1-4.7 | A ship is asked for its position. |
| `position_acknowledgement` | A1-4.7 | The answer, with a position on another datum, which is not drawn. |
| `position_not_agreed` | A1-4.7 | The answer of a ship that does not give its position. |
| `safety_group_departs_from_its_table` | none | Safety to a group, which no table lists: read, and named a departure. |
| `routine_group` | A1-4.8 | A routine call to a group of ships. |
| `routine_with_position` | A1-4.9.1 | A routine call that states the position of the caller. |
| `polling_call` | A1-4.9.1 | A poll. |
| `automatic_connection_call` | A1-4.9.2 | The automatic connection system, with two transmissions left. |

`malformed/` holds calls that are themselves damaged or cut, and two calls in one payload, each refused
for its own reason. Damage behind a whole call refuses nothing. `refusals/` holds calls this adapter
does not read: the automatic telephone service, two format specifiers that other documents lay out, a
category distress with a telecommand no table gives it, the sentence form and the ten-element
characters.

`golden/` was written with `python -m synapse_cdm.harness --adapter gmdss_dsc --update-golden` and
read before it was kept. `spec/gmdss_dsc_pin.json` records the two documents, the digest of every
fixture and the open readings; `spec/gmdss_dsc_terms.json` records the publisher's terms.
