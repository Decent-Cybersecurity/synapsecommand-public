# aidc fixtures

These are the fixtures of `aidc` (#50 in the ordinal table, `adapters/aidc.py`): messages of the Pan
Regional (NAT and APAC) Interface Control Document for AIDC, Version 1.0. **Every one is synthetic**,
written by `spec/build_fixtures.py` from the literals in that script to the pinned document. `--check`
prints `CURRENT` when the files match it and writes nothing. Do not edit a fixture by hand. No
published example is copied, and the document is not in this repository.

The identifiers follow CONTRIBUTING.md, "Identifiers and places in observation fixtures":

- **Units** `XZZUZQZX`, `XZZVZQZX` and `XZZWZQZX`, **aerodromes** `XZZA` to `XZZC`, **named points**
  `XZZAA` to `XZZAD`, the **ATS route** `X901`.
- **Flights:** call signs `EXRCS51` to `EXRCS56` (`EXRCS72` in the refusal sets), registrations of
  seven digits, one of them with the hyphen a FAN and an ADS message keep, and the aircraft address
  `002951`.
- **Positions:** all inside that section's Baltic rectangle.

Each harness fixture is one message written twice: `<name>.aidc`, its header and text, and
`<name>.parsed.json`, the parsed twin of `aidc.twin_of`, which is what the harness's `lossless` column
reads. `tests/test_cdm_aidc_adapter.py` holds the two translations of every pair equal.

## The set

| Fixture | What it exercises |
|---|---|
| `abi_notification` | Notification with every optional field, a truncated route, a priority and two addressees. |
| `abi_block_level` | An estimate at a latitude and longitude, climbing into a block, with a Mach number and a weather deviation. |
| `cpl_current_flight_plan` | The current flight plan, on six lines. |
| `est_estimate` | An estimate to the second, descending through the boundary, on an offset. |
| `pac_preliminary_activate` | Activation before departure, with two of the optional fields. |
| `mac_diverted` | A cancellation with its remark. |
| `cdn_new_level` | A proposal: a cruise climb and an exact Mach number. |
| `cdn_new_destination` | The counter-proposal, with a route and a destination given as a position. |
| `acp_acceptance` | The answer to that proposal: it names a message and restates nothing. |
| `rej_rejection` | A rejection. |
| `pcm_profile` | A profile confirmation at a place, a bearing and a distance. |
| `tru_track_update` | Every element of a track update. |
| `tru_cancelled` | The zeros that cancel a speed and a deviation. |
| `toc_transfer` | The transfer of control. |
| `emg_emergency` | An emergency message, with a hyphen in its remark: a WARNING. |
| `mis_to_a_function` | Free text to a functional address: no flight at all. |
| `lam_acknowledgement` | An acknowledgement: a text without a field. |
| `lrm_error` | An error report with its code, its field and its text. |
| `fan_logon` | The data link logon of an aircraft, passed on. |
| `fcn_connected` | The state of a data link connection, with a frequency. |
| `ads_report` | An encoded surveillance report: carried, not decoded. |
| `ads_no_more` | The zero that ends those reports. |

`malformed/` holds messages with a wrong checksum, header, composition or value, each refused for its
own reason. `refusals/` holds a text without its header, the envelope of a fixed network, optional
data field 1, a message number inside the text, and a message of ICAO Doc 4444 only.

`golden/` was written with `python -m synapse_cdm.harness --adapter aidc --update-golden` and read
before it was kept. `spec/aidc_pin.json` records the document, the digest of every fixture and the
open readings; `spec/aidc_terms.json` records the publisher's terms.
