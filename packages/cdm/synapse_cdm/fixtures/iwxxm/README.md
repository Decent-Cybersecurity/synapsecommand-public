# iwxxm fixtures

These are the fixtures of `iwxxm` (#41 in the ordinal table, `adapters/iwxxm.py`): METAR, SPECI and
TAF documents of IWXXM 2025-2. **Every one is synthetic**, written by `spec/build_fixtures.py` from the templates in that script
to the pinned IWXXM 2025-2 schema. `--check` prints `CURRENT` when the files match it and writes
nothing. Do not edit a fixture by hand. No published example is copied, and no schema file is in
this repository.

- **Aerodromes:** `XZZA`, `XZZB` and `XZZC`, and `EX001` for one that has a designator and no
  location indicator (CONTRIBUTING.md, "Identifiers and places in observation fixtures").
- **Positions:** 57.10 N 21.40 E and 58.20 N 22.35 E, inside that section's Baltic rectangle.
- **Everything else** (values, times, the untranslated text, the translation centre) was made up.

Each harness fixture is one document written twice: `<name>.xml`, its octets, and
`<name>.parsed.json`, the parsed twin `adapters/iwxxm.py`'s `twin_of` builds, which is what the
harness's `lossless` column reads. The adapter takes either form, and
`tests/test_cdm_iwxxm_adapter.py` holds the two translations of every pair equal.

## The set

| Fixture | What it exercises |
|---|---|
| `metar_with_trends` | A METAR with every observed property. The air temperature is 0 Cel, a measured zero. Gusts, a variable sector, two runway visual ranges (one ABOVE its number), coded weather, cloud with CB, wind shear and sea state. Two trend groups: one with a nil weather, one that states a weather code and no number. |
| `metar_test_message` | `permissibleUsage="NON-OPERATIONAL"`, reason TEST, with its supplementary text. Calm wind (0 deg, 0 kt), CAVOK, and a trend that is nil because no significant change is expected. A position with no elevation. |
| `speci_exercise_nils` | NON-OPERATIONAL, reason EXERCISE, an automated station. Nil temperature with a reason, nil dew point with none, nil gust, nil visibility, nil cloud, a variable wind with no mean direction. No location indicator and no position. |
| `metar_translation_failed` | `translationFailedTAC`, the five attributes of its translation, and no observation. |
| `metar_bulletin` | A WMO Collect bulletin of three METARs: a report, a NIL report of a second aerodrome, and a CORRECTION that points at the first report's aerodrome by `xlink:href`. |
| `taf_with_changes` | A base forecast with a maximum of 3 Cel and a minimum of 0 Cel, and four change groups: BECOMING, TEMPORARY_FLUCTUATIONS with a vertical visibility, PROBABILITY_30 with only a weather code, FROM with CAVOK. |
| `taf_cancelled` | An AMENDMENT with `isCancelReport="true"` and the cancelled report's valid period. |
| `taf_test_without_forecast` | A TEST TAF that states its frame and no forecast, which the schema allows a non-operational report. |

All eight validate against the pinned schema closure. That check runs only where the `validate`
extra is installed and `SYNAPSE_CDM_IWXXM_XSD_DIR` names the closure; elsewhere it reports
`BLOCKED_EXTERNAL_EVIDENCE` and never a pass (`spec/iwxxm_pin.json`, `schema_binding`).

`malformed/` holds documents the adapter must refuse (the conformance suite's check H and the test
module read it). Several of them are valid under the XML Schema and wrong all the same: content
beside a failed translation, a forecast beside a cancellation, CAVOK beside a visibility, a TEST
reason on an operational report, a latitude of 97.

`refusals/` holds documents that are not wrong and that this adapter does not read: a SIGMET, a
bulletin holding one, a METAR in the namespace of release 3.0 and a METAR in its text form.

`golden/` was written with `python -m synapse_cdm.harness --adapter iwxxm --update-golden` and read
before it was kept. `spec/iwxxm_pin.json` records the release, the digest of every schema file and
every fixture, and the open readings; `spec/iwxxm_terms.json` records WMO's terms.
