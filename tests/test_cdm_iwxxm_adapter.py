"""`iwxxm`: METAR, SPECI and TAF of IWXXM 2025-2 -> Events and aerodrome Entities.

One test per claim in the module's docstring, refusals included. Every expectation is a literal
written from the fixture's own document (`spec/build_fixtures.py`) and never read back from the
adapter. Every payload is synthetic.

Package-only: it reads the adapter, the packaged fixtures under `fixtures/iwxxm/` and runs the
packaged builder's `--check`, all through `synapse_cdm.__file__`. The tests marked `normative` need
the pinned schema closure, which is outside this repository, and are BLOCKED without it.
"""

from __future__ import annotations

import copy
import datetime as _dt
import json
import pathlib
import pickle
import re

import pytest

import synapse_cdm
from synapse_cdm import harness, ids, suite, times
from synapse_cdm import normative_validation as nv
from synapse_cdm.adapter import InputTooDeep, InputTooLarge, discover
from synapse_cdm.adapters import iwxxm
from synapse_cdm.adapters.iwxxm import IwxxmAdapter, IwxxmRefused, twin_of
from synapse_cdm.manifest import ClaimStatus, LicenseClass, LimitKind, UnknownFields
from synapse_cdm.normative_binding import BLOCKED_STATUS
from synapse_cdm.observation_contracts import contract_of
from synapse_cdm.secure_xml import XmlRefused
from tests import normative_support
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "iwxxm"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
FROZEN = times.frozen_clock()
CASES = sorted(p.stem for p in FIXTURES.glob("*.xml"))
NIL = "http://codes.wmo.int/common/nil/"

try:
    import lxml.etree  # noqa: F401
except ImportError:
    HAVE_LXML = False
else:
    HAVE_LXML = True

#: The wheel gate's bare environment has no validator. That is a BLOCKED reading, never a pass.
needs_validator = pytest.mark.skipif(
    not HAVE_LXML,
    reason=f"{BLOCKED_STATUS} at step 'validator': lxml is not installed "
    "(pip install 'synapse-cdm[validate]')",
)


def octets(name: str) -> bytes:
    return (FIXTURES / f"{name}.xml").read_bytes()


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.parsed.json").read_text(encoding="utf-8"))


def translate(document):
    return IwxxmAdapter(clock=FROZEN).to_cdm(document)


def events(objects):
    return [o for o in objects if o.object_kind == "event"]


def entities(objects):
    return [o for o in objects if o.object_kind == "entity"]


def dumped(objects):
    return [o.model_dump(mode="json") for o in objects]


def report_of(event) -> dict:
    return event.payload["iwxxm"]


def readings(event) -> dict[str, object]:
    """Reading name -> (value, unit), or the sentinel of an Absence."""
    found = {}
    for reading in contract_of(event).readings:
        if reading.measurement is not None:
            found[reading.name] = (reading.measurement.value, reading.measurement.unit)
        else:
            found[reading.name] = reading.absence.sentinel
    return found


def flags(event) -> dict[str, tuple[str, str]]:
    return {f.name: (f.value, f.applies_to) for f in contract_of(event).quality_flags or []}


def refused(document, code: str) -> IwxxmRefused:
    with pytest.raises(IwxxmRefused) as caught:
        translate(document)
    assert caught.value.code == code, str(caught.value)
    return caught.value


def edited(name: str, old: str, new: str) -> bytes:
    """A fixture's octets with one edit, which has to match exactly once."""
    text = octets(name).decode("utf-8")
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new).encode("utf-8")


# -- the gate ------------------------------------------------------------------------------------


def test_the_adapter_is_registered_and_claims_its_ordinal():
    cls = discover()["iwxxm"]
    assert cls is IwxxmAdapter
    assert (cls.name, cls.version, cls.direction, cls.system) == (
        "iwxxm", "1.0.0", "ingest", "IWXXM",
    )
    assert iwxxm.__doc__.splitlines()[0] == (
        "`iwxxm`, #41 in the ordinal table: IWXXM 2025-2 METAR, SPECI and TAF -> CDM, ingest only."
    )


def test_the_harness_passes_every_fixture_on_every_column():
    report = harness.run(IwxxmAdapter(clock=FROZEN), FIXTURES)
    assert report["failed"] == 0 and report["passed"] == 16
    for result in report["results"]:
        checks = result["checks"]
        for column in ("translate", "schema", "provenance", "golden"):
            assert checks[column] == "PASS", (result["fixture"], column, result["problems"])
        assert checks["roundtrip"] == "SKIP"  # ingest-only: inapplicable, never passed
        if result["fixture"].endswith(".parsed.json"):
            assert checks["lossless"] == "PASS", (result["fixture"], result["problems"])
            assert result["preservation"]["basis"] == "ledger"
            assert result["preservation"]["counts"]["LOST"] == 0
        else:
            assert checks["lossless"] == "SKIP"  # octets: the twin carries the column


def test_the_fixture_set_is_listed_synthetic_and_paired_with_its_twins():
    assert support.provenance_problems(FIXTURES) == []
    assert support.twin_problems(FIXTURES) == []
    assert len(CASES) == 8


def test_the_builder_check_is_current_and_writes_nothing(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


@pytest.mark.parametrize("name", CASES)
def test_every_aerodrome_and_position_follows_the_identifier_convention(name):
    objects = translate(octets(name))
    for entity in entities(objects):
        stated = entity.source_ids[0].external_id
        assert re.fullmatch(r"XZZ[A-Z]|designator:EX0\d\d", stated), stated
    assert support.positions_outside_the_rectangle(dumped(objects)) == []


@pytest.mark.parametrize("name", CASES)
def test_the_parse_of_each_payload_is_its_twin_and_both_translate_to_one_result(name):
    assert twin_of(octets(name)) == load(name)
    assert dumped(translate(octets(name))) == dumped(translate(load(name)))
    assert json.loads((GOLDEN / f"{name}.cdm.json").read_text()) == json.loads(
        (GOLDEN / f"{name}.parsed.cdm.json").read_text()
    )


def test_the_pin_record_names_every_fixture_by_its_digest():
    from synapse_cdm.evidence import digest

    pin = json.loads((SPEC / "iwxxm_pin.json").read_text(encoding="utf-8"))
    on_disk = {
        p.relative_to(FIXTURES).as_posix()
        for directory in (FIXTURES, MALFORMED, REFUSALS)
        for p in directory.iterdir()
        if p.is_file() and p.name != "README.md"
    }
    assert set(pin["files"]) == on_disk and pin["file_count"] == len(on_disk)
    for name, record in pin["files"].items():
        assert digest(FIXTURES / name) == (record["sha256"], record["bytes"]), name
    assert pin["release"]["version"] == iwxxm.RELEASE
    assert pin["release"]["namespace"] == iwxxm.IWXXM_NAMESPACE
    assert pin["schema_file_count"] == len(pin["schema_files"]) > 100
    assert [p["release"] for p in pin["candidate_profiles"]] == ["IWXXM 3.0"]


def test_no_schema_or_published_document_is_in_the_fixture_set():
    assert sorted(p.name for p in SPEC.iterdir() if p.is_file()) == [
        "build_fixtures.py", "iwxxm_pin.json", "iwxxm_terms.json",
    ]
    assert not [p for p in FIXTURES.rglob("*") if p.suffix in (".xsd", ".sch", ".pdf")]


# -- what one report becomes ---------------------------------------------------------------------


def test_a_metar_is_one_observation_then_its_trends_then_the_aerodrome():
    objects = translate(octets("metar_with_trends"))
    assert [o.object_kind for o in objects] == ["event", "event", "event", "entity"]
    assert [report_of(e)["group"] for e in events(objects)] == [
        "observation", "trendForecast", "trendForecast",
    ]
    aerodrome = entities(objects)[0]
    assert aerodrome.entity_type.value == "FACILITY"
    assert aerodrome.entity_id == ids.derive("IWXXM", "XZZA")
    assert all(e.related_entities == [aerodrome.entity_id] for e in events(objects))
    assert all(e.event_type.value == "ENVIRONMENTAL_OBSERVATION" for e in events(objects))


def test_every_observed_number_is_a_reading_with_its_unit_as_stated():
    main = events(translate(octets("metar_with_trends")))[0]
    assert readings(main) == {
        "airTemperature": (0.0, "Cel"),
        "dewpointTemperature": (-1.0, "Cel"),
        "qnh": (1009.0, "hPa"),
        "surfaceWind/meanWindDirection": (240.0, "deg"),
        "surfaceWind/meanWindSpeed": (18.0, "[kn_i]"),
        "surfaceWind/windGustSpeed": (31.0, "[kn_i]"),
        "surfaceWind/extremeClockwiseWindDirection": (290.0, "deg"),
        "surfaceWind/extremeCounterClockwiseWindDirection": (200.0, "deg"),
        "visibility/prevailingVisibility": (1200.0, "m"),
        "visibility/minimumVisibility": (600.0, "m"),
        "visibility/minimumVisibilityDirection": (180.0, "deg"),
        "rvr[0]/meanRVR": (550.0, "m"),
        "rvr[1]/meanRVR": (2000.0, "m"),
        "cloud/layer[0]/base": (400.0, "[ft_i]"),
        "cloud/layer[1]/base": (1000.0, "[ft_i]"),
        "seaCondition/seaSurfaceTemperature": (4.0, "Cel"),
    }


def test_the_observation_is_placed_at_its_observation_time_and_not_its_issue_time():
    main = events(translate(octets("metar_with_trends")))[0]
    observed = _dt.datetime(2026, 3, 10, 9, 50, tzinfo=_dt.timezone.utc)
    assert main.observed_at == observed and main.source.observed_at == observed
    assert (main.validity.effective.start, main.validity.effective.end) == (observed, observed)
    assert contract_of(main).product_class == "observation"
    assert contract_of(main).time.reference_time is None
    assert report_of(main)["issue_time"] == "2026-03-10T09:52:00.000Z"


def test_codes_runways_and_cloud_are_typed_in_the_report_block():
    block = report_of(events(translate(octets("metar_with_trends")))[0])
    assert block["contract"] == "iwxxm-report/1" and block["report"] == "METAR"
    assert [w["code"] for w in block["weather"]] == ["-SN", "BR"]
    assert block["weather"][0]["href"] == "http://codes.wmo.int/306/4678/-SN"
    assert [w["code"] for w in block["recent_weather"]] == ["SN"]
    assert [(c["amount"]["code"], c.get("cloud_type", {}).get("code"), c["base_reading"])
            for c in block["cloud_layers"]] == [
        ("SCT", None, "cloud/layer[0]/base"), ("BKN", "CB", "cloud/layer[1]/base"),
    ]
    assert [(r["runway"], r["past_tendency"], r["mean_reading"])
            for r in block["runway_visual_ranges"]] == [
        ("08", "UPWARD", "rvr[0]/meanRVR"), ("26", "NO_CHANGE", "rvr[1]/meanRVR"),
    ]
    assert block["wind_shear"]["runways"] == ["08"]
    assert block["sea_state"]["code"] == "4"


def test_an_operator_qualifies_its_own_reading():
    main = events(translate(octets("metar_with_trends")))[0]
    value, applies_to = flags(main)["rvr[1]/meanRVROperator"]
    index = int(re.fullmatch(r"readings\[(\d+)\]", applies_to).group(1))
    assert value == "ABOVE"
    assert contract_of(main).readings[index].name == "rvr[1]/meanRVR"


def test_a_trend_group_is_a_forecast_with_its_own_period():
    trend = events(translate(octets("metar_with_trends")))[1]
    issued = _dt.datetime(2026, 3, 10, 9, 52, tzinfo=_dt.timezone.utc)
    assert contract_of(trend).product_class == "forecast"
    assert trend.observed_at == issued and contract_of(trend).time.reference_time == issued
    assert trend.validity.effective.start == _dt.datetime(2026, 3, 10, 10, 30, tzinfo=_dt.timezone.utc)
    assert trend.validity.effective.end == _dt.datetime(2026, 3, 10, 11, 30, tzinfo=_dt.timezone.utc)
    assert flags(trend)["changeIndicator"] == ("BECOMING", "record")
    assert report_of(trend)["time_indicator"] == "FROM_UNTIL"
    assert readings(trend) == {"prevailingVisibility": (3000.0, "m")}


def test_a_group_of_codes_only_states_no_reading_and_is_carried_in_the_report_block():
    group = events(translate(octets("metar_with_trends")))[2]
    assert "observation" not in group.payload
    assert report_of(group)["change_indicator"] == "TEMPORARY_FLUCTUATIONS"
    assert [w["code"] for w in report_of(group)["weather"]] == ["SHSN"]
    assert group.validity.effective.end == _dt.datetime(2026, 3, 10, 11, 50, tzinfo=_dt.timezone.utc)


def test_a_taf_is_a_base_forecast_and_one_event_per_change_group():
    found = events(translate(octets("taf_with_changes")))
    assert [(report_of(e)["group"], report_of(e).get("change_indicator")) for e in found] == [
        ("baseForecast", None),
        ("changeForecast", "BECOMING"),
        ("changeForecast", "TEMPORARY_FLUCTUATIONS"),
        ("changeForecast", "PROBABILITY_30"),
        ("changeForecast", "FROM"),
    ]
    issued = _dt.datetime(2026, 3, 10, 11, 0, tzinfo=_dt.timezone.utc)
    assert {e.observed_at for e in found} == {issued}
    assert [(e.validity.effective.start.strftime("%d%H"), e.validity.effective.end.strftime("%d%H"))
            for e in found] == [
        ("1012", "1112"), ("1015", "1017"), ("1018", "1022"), ("1100", "1104"), ("1106", "1112"),
    ]
    assert {contract_of(e).product_class for e in found if "observation" in e.payload} == {"forecast"}
    assert len({e.event_id for e in found}) == 5


def test_a_forecast_minimum_of_zero_is_a_number_with_its_time():
    base = events(translate(octets("taf_with_changes")))[0]
    assert readings(base)["temperature[0]/minimumAirTemperature"] == (0.0, "Cel")
    assert readings(base)["temperature[0]/maximumAirTemperature"] == (3.0, "Cel")
    pair = report_of(base)["temperatures"][0]
    assert pair["minimum_time"] == "2026-03-11T04:00:00.000Z"
    assert pair["maximum_time"] == "2026-03-10T13:00:00.000Z"
    assert flags(base)["prevailingVisibilityOperator"] == ("ABOVE", "readings[0]")


def test_a_bulletin_gives_every_report_and_one_entity_per_aerodrome():
    objects = translate(octets("metar_bulletin"))
    found = events(objects)
    assert [(report_of(e)["report_gml_id"], report_of(e)["report_status"]) for e in found] == [
        ("b1.r0", "NORMAL"), ("b1.r1", "NORMAL"), ("b1.r2", "CORRECTION"),
    ]
    assert {report_of(e)["bulletin_identifier"] for e in found} == {
        "A_LAXX31XZZA021320_C_XZZA_20260602132000.xml"
    }
    assert [e.source.record_index for e in found] == [0, 1, 2]
    alpha, charlie = entities(objects)
    assert [alpha.source_ids[0].external_id, charlie.source_ids[0].external_id] == ["XZZA", "XZZC"]
    # The correction states its aerodrome as a reference to the first report's.
    assert found[2].related_entities == [alpha.entity_id]
    assert [r["report_gml_id"] for r in alpha.attributes["reports"]] == ["b1.r0", "b1.r2"]


# -- how the report may be used ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "usage", "reason"),
    [
        ("metar_test_message", "NON-OPERATIONAL", "TEST"),
        ("speci_exercise_nils", "NON-OPERATIONAL", "EXERCISE"),
        ("taf_test_without_forecast", "NON-OPERATIONAL", "TEST"),
        ("metar_with_trends", "OPERATIONAL", None),
        ("taf_with_changes", "OPERATIONAL", None),
    ],
)
def test_permissible_usage_is_on_every_event_and_on_the_aerodrome(name, usage, reason):
    objects = translate(octets(name))
    for event in events(objects):
        block = report_of(event)
        assert (block["permissible_usage"], block.get("permissible_usage_reason")) == (usage, reason)
        if "observation" in event.payload:
            assert flags(event)["permissibleUsage"] == (usage, "record")
            assert flags(event).get("permissibleUsageReason", (None,))[0] == reason
    (entity,) = entities(objects)
    (listed,) = entity.attributes["reports"]
    assert (listed["permissible_usage"], listed.get("permissible_usage_reason")) == (usage, reason)


def test_the_supplementary_text_of_a_test_message_is_carried():
    main = events(translate(octets("metar_test_message")))[0]
    text = "Synthetic test message, not a weather report"
    assert report_of(main)["permissible_usage_supplementary"] == text
    assert flags(main)["permissibleUsageSupplementary"] == (text, "record")
    report = main.residual.data["report"]
    assert report["@permissibleUsage"] == "NON-OPERATIONAL"
    assert report["@permissibleUsageReason"] == "TEST"


def test_a_report_that_does_not_state_its_usage_is_refused_and_no_default_is_supplied():
    refused((MALFORMED / "no_permissible_usage.xml").read_bytes(), "no-permissible-usage")
    refused(edited("metar_test_message", '"NON-OPERATIONAL"', '"TEST"'), "bad-enumeration")
    refused(edited("metar_test_message", '"NON-OPERATIONAL"', '"non-operational"'), "bad-enumeration")


def test_a_test_reason_on_an_operational_report_is_refused():
    refused(
        (MALFORMED / "operational_with_test_reason.xml").read_bytes(), "usage-contradicted"
    )


def test_a_failed_translation_states_no_content_and_keeps_its_text():
    (main,) = events(translate(octets("metar_translation_failed")))
    text = "METAR XZZA 100950Z 24018G31KT SYNTHETIC UNREADABLE GROUP"
    assert readings(main) == {"observation": text}
    assert flags(main)["translationFailedTAC"] == (text, "record")
    assert report_of(main)["translation"] == {
        "failed_tac": text,
        "bulletin_id": "SAXX31XZZA100950",
        "bulletin_reception_time": "2026-03-10T09:53:00Z",
        "centre_designator": "XZZZ",
        "centre_name": "Synthetic translation centre",
        "time": "2026-03-10T09:54:00Z",
    }


def test_content_beside_a_failed_translation_is_refused():
    refused(
        (MALFORMED / "content_beside_failed_translation.xml").read_bytes(), "partial-translation"
    )


def test_a_translated_report_that_did_not_fail_names_its_translation():
    translated = edited(
        "metar_test_message", 'automatedStation="false"',
        'automatedStation="false" translationCentreDesignator="XZZZ"',
    )
    main = events(translate(translated))[0]
    assert report_of(main)["translation"] == {"centre_designator": "XZZZ"}
    assert readings(main)["airTemperature"] == (14.0, "Cel")


# -- nil, absent and zero ------------------------------------------------------------------------


def test_nil_is_an_absence_with_its_reason_and_is_neither_zero_nor_missing():
    main = events(translate(octets("speci_exercise_nils")))[0]
    found = readings(main)
    assert found["airTemperature"] == NIL + "notObservable"
    assert found["dewpointTemperature"] == "nil, with no nilReason stated"
    assert found["surfaceWind/windGustSpeed"] == NIL + "notObservable"
    assert found["visibility"] == NIL + "notObservable"
    assert found["cloud"] == NIL + "notDetectedByAutoSystem"
    assert found["qnh"] == (998.0, "hPa")
    assert report_of(main)["nil_properties"] == [
        {"path": "airTemperature", "nil_reason": NIL + "notObservable"},
        {"path": "dewpointTemperature"},
        {"path": "surfaceWind/windGustSpeed", "nil_reason": NIL + "notObservable"},
        {"path": "visibility", "nil_reason": NIL + "notObservable"},
        {"path": "presentWeather[0]", "nil_reason": NIL + "notObservable"},
        {"path": "cloud", "nil_reason": NIL + "notDetectedByAutoSystem"},
    ]


def test_an_element_that_is_not_stated_has_no_reading_and_no_entry():
    main = events(translate(octets("speci_exercise_nils")))[0]
    # The wind varies, so no mean direction is stated: nothing stands in for it.
    assert "surfaceWind/meanWindDirection" not in readings(main)
    assert report_of(main)["variable_wind_direction"] is True
    assert "seaCondition/seaSurfaceTemperature" not in readings(main)
    assert "wind_shear" not in report_of(main) and "sea_state" not in report_of(main)


def test_a_calm_wind_is_two_zeros():
    found = readings(events(translate(octets("metar_test_message")))[0])
    assert found["surfaceWind/meanWindDirection"] == (0.0, "deg")
    assert found["surfaceWind/meanWindSpeed"] == (0.0, "[kn_i]")


def test_cavok_is_the_marker_of_what_it_replaces_and_never_a_number():
    main = events(translate(octets("metar_test_message")))[0]
    assert readings(main)["visibility"] == 'cloudAndVisibilityOK="true"'
    assert readings(main)["cloud"] == 'cloudAndVisibilityOK="true"'
    assert report_of(main)["cloud_and_visibility_ok"] is True
    since = events(translate(octets("taf_with_changes")))[4]
    assert readings(since)["prevailingVisibility"] == 'cloudAndVisibilityOK="true"'
    refused((MALFORMED / "cavok_beside_visibility.xml").read_bytes(), "cavok-contradicted")


def test_no_significant_change_is_listed_and_makes_no_forecast():
    (main,) = events(translate(octets("metar_test_message")))
    assert report_of(main)["nil_properties"] == [
        {"path": "trendForecast[0]", "nil_reason": NIL + "noSignificantChange"}
    ]


def test_a_nil_report_says_so():
    nil_report = events(translate(octets("metar_bulletin")))[1]
    assert readings(nil_report) == {"observation": NIL + "missing"}


def test_a_cancellation_is_an_absence_and_names_the_period_it_cancels():
    (main,) = events(translate(octets("taf_cancelled")))
    assert readings(main) == {"baseForecast": 'isCancelReport="true"'}
    assert main.validity is None
    assert report_of(main)["is_cancel_report"] is True
    assert report_of(main)["cancelled_report_valid_period"] == {
        "form": "period", "begin": "2026-03-10T12:00:00.000Z", "end": "2026-03-11T12:00:00.000Z",
    }
    refused((MALFORMED / "forecast_beside_cancellation.xml").read_bytes(), "cancellation-with-forecast")


def test_a_non_operational_taf_may_state_no_forecast_and_an_operational_one_may_not():
    (main,) = events(translate(octets("taf_test_without_forecast")))
    assert "observation" not in main.payload
    assert main.validity.effective.end == _dt.datetime(2026, 6, 3, 12, tzinfo=_dt.timezone.utc)
    document = load("taf_test_without_forecast")
    document["iwxxm:TAF"]["@permissibleUsage"] = "OPERATIONAL"
    del document["iwxxm:TAF"]["@permissibleUsageReason"]
    refused(document, "no-content")


@pytest.mark.parametrize("uom", ["N/A", ""])
def test_a_number_with_no_usable_unit_is_an_absence_and_stays_in_the_residual(uom):
    main = events(translate(edited(
        "metar_test_message", '<iwxxm:qnh uom="hPa">', f'<iwxxm:qnh uom="{uom}">'
    )))[0]
    (qnh,) = [r for r in contract_of(main).readings if r.name == "qnh"]
    assert qnh.measurement is None and qnh.absence.cause == "unit_unknown"
    stated = main.residual.data["report"]["iwxxm:observation"]["iwxxm:qnh"]
    assert stated == {"@uom": uom, "#text": "1021"}


# -- the position --------------------------------------------------------------------------------


def test_the_position_is_the_stated_reference_point_latitude_first():
    objects = translate(octets("metar_with_trends"))
    (entity,) = entities(objects)
    assert (entity.position.lat, entity.position.lon) == (57.10, 21.40)
    assert entity.position.alt_m is None
    vertical = entity.position.vertical
    assert (vertical.value, vertical.unit.value, vertical.reference.value) == (12.0, "m", "MSL")
    assert events(objects)[0].geometry.coordinates == [21.40, 57.10]


def test_crs84_is_read_longitude_first_to_the_same_position():
    text = octets("metar_test_message").decode("utf-8")
    text = text.replace("http://www.opengis.net/def/crs/EPSG/0/4326",
                        "http://www.opengis.net/def/crs/OGC/1.3/CRS84")
    text = text.replace("<gml:pos>58.20 22.35<", "<gml:pos>22.35 58.20<")
    (entity,) = entities(translate(text.encode()))
    assert (entity.position.lat, entity.position.lon) == (58.20, 22.35)
    assert "longitude first" in entity.attributes["position_basis"]


def test_a_position_that_is_not_stated_or_not_readable_is_null_with_its_reason():
    objects = translate(octets("speci_exercise_nils"))
    (entity,) = entities(objects)
    assert entity.position is None and events(objects)[0].geometry is None
    assert entity.attributes["position_basis"] == "no position: the aerodrome states no aixm:ARP"
    other = edited("metar_test_message", "def/crs/EPSG/0/4326", "def/crs/EPSG/0/25834")
    (entity,) = entities(translate(other))
    assert entity.position is None
    assert entity.attributes["position_basis"].startswith("no position: aixm:ARP is outside")


def test_an_aerodrome_is_identified_by_what_it_states_and_never_looked_up():
    (entity,) = entities(translate(octets("speci_exercise_nils")))
    assert entity.entity_id == ids.derive("IWXXM", "designator:EX001")
    assert "location_indicator_icao" not in entity.attributes
    contract = contract_of(events(translate(octets("speci_exercise_nils")))[0])
    assert contract.station_id == "EX001" and "aixm:designator" in contract.station_namespace
    # The indicator of a real-looking form alone never gives a position.
    (cancelled,) = entities(translate(octets("taf_cancelled")))
    assert cancelled.position is None


def test_two_positions_for_one_aerodrome_in_one_document_are_refused():
    document = load("metar_bulletin")
    members = document["collect:MeteorologicalBulletin"]["collect:meteorologicalInformation"]
    place = copy.deepcopy(members[0]["iwxxm:aerodrome"])
    text = json.dumps(place).replace("b1.r0.ad", "b1.r2.ad").replace("57.10 21.40", "57.20 21.40")
    members[2]["iwxxm:aerodrome"] = json.loads(text)
    refused(document, "aerodrome-contradicted")


# -- what is kept verbatim -----------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_the_first_event_of_each_report_holds_the_whole_report(name):
    document = load(name)
    ((root, content),) = document.items()
    mains = [e for e in events(translate(document)) if "group_index" not in report_of(e)]
    if root == iwxxm.BULLETIN:
        assert [e.residual.data["report"] for e in mains] == content[iwxxm.MEMBER]
        rest = {k: v for k, v in content.items() if k != iwxxm.MEMBER}
        assert all(e.residual.data["bulletin"] == rest for e in mains)
    else:
        assert [e.residual.data["report"] for e in mains] == [content]


@pytest.mark.parametrize("name", CASES)
def test_the_entity_holds_the_aerodrome_as_each_report_states_it(name):
    ((root, content),) = load(name).items()
    reports = content[iwxxm.MEMBER] if root == iwxxm.BULLETIN else [content]
    stated = [entry for e in entities(translate(load(name))) for entry in e.residual.data["aerodromes"]]
    key = lambda entry: entry["report_gml_id"]  # noqa: E731
    assert sorted(stated, key=key) == sorted(
        ({"report_gml_id": r["@gml:id"], "aerodrome": r["iwxxm:aerodrome"]} for r in reports), key=key)


@pytest.mark.parametrize("name", CASES)
def test_a_key_beside_the_root_of_a_twin_is_kept_and_never_read(name):
    document = load(name)
    plain = translate(load(name))
    document["note"] = {"@gml:id": "beside", "$": "gml:TimeInstant"}
    found = translate(document)
    assert IwxxmAdapter().detect(document) is True
    mains = [e for e in events(found) if "group_index" not in report_of(e)]
    assert mains
    for event in mains:
        assert event.residual.data.pop("beside_root") == {"note": document["note"]}
    assert [o.model_dump(mode="json") for o in found] == [o.model_dump(mode="json") for o in plain]


def test_a_second_element_beside_the_root_is_refused_and_not_kept_as_a_note():
    document = load("metar_with_trends")
    document["iwxxm:SPECI"] = copy.deepcopy(document["iwxxm:METAR"])
    refused(document, "bad-twin")
    assert IwxxmAdapter().detect(document) is False


def test_the_conformance_suite_finds_every_unknown_field_it_injects():
    verdict = suite.check_unknown_fields(
        IwxxmAdapter(clock=FROZEN), FIXTURES, clock=FROZEN)
    assert (verdict["verdict"], verdict["details"]["documents_probed"]) == ("PASS", len(CASES)), verdict


def test_an_extension_is_flagged_and_kept():
    document = load("metar_test_message")
    extension = [{"$": "x:Local", "x:note": "synthetic"}]
    observation = document["iwxxm:METAR"]["iwxxm:observation"]
    observation["iwxxm:extension"] = extension
    main = events(translate(document))[0]
    assert report_of(main)["has_extension"] is True
    assert main.residual.data["report"]["iwxxm:observation"]["iwxxm:extension"] == extension


def test_an_extension_of_the_report_itself_is_flagged_and_kept():
    document = load("metar_test_message")
    extension = [{"$": "x:Local", "x:note": "synthetic"}]
    document["iwxxm:METAR"]["iwxxm:extension"] = extension
    main = events(translate(document))[0]
    assert report_of(main)["has_extension"] is True
    assert main.residual.data["report"]["iwxxm:extension"] == extension


# -- refusals ------------------------------------------------------------------------------------

MALFORMED_CODES = {
    "cavok_beside_visibility.xml": "cavok-contradicted",
    "content_beside_failed_translation.xml": "partial-translation",
    "entity_declaration.xml": "dtd",
    "forecast_beside_cancellation.xml": "cancellation-with-forecast",
    "latitude_out_of_range.xml": "bad-position",
    "no_permissible_usage.xml": "no-permissible-usage",
    "operational_with_test_reason.xml": "usage-contradicted",
    "operator_without_value.xml": "bad-structure",
    "period_reversed.xml": "bad-time",
    "repeated_gml_id.xml": "repeated-id",
    "time_without_zone.xml": "bad-time",
    "trend_without_indicator.xml": "no-change-indicator",
    "truncated.xml": "malformed",
    "value_and_nil.xml": "value-and-nil",
}

REFUSAL_CODES = {
    "bulletin_with_sigmet.xml": "out-of-scope-report",
    "metar_release_3_0.xml": "unsupported-version",
    "metar_text_form.tac": "malformed",
    "sigmet_report.xml": "out-of-scope-report",
}


@pytest.mark.parametrize(
    ("directory", "codes"), [(MALFORMED, MALFORMED_CODES), (REFUSALS, REFUSAL_CODES)]
)
def test_every_document_of_the_refusal_sets_is_refused_for_its_own_reason(directory, codes):
    assert [p.name for p in harness.select_fixtures(directory)] == sorted(codes)
    for name, code in codes.items():
        with pytest.raises((IwxxmRefused, XmlRefused)) as caught:
            translate((directory / name).read_bytes())
        found = caught.value
        assert (found.code if isinstance(found, IwxxmRefused) else found.kind) == code, name


@pytest.mark.parametrize("report", iwxxm.OUT_OF_SCOPE)
def test_every_other_report_of_the_release_is_refused_by_name(report):
    text = (REFUSALS / "sigmet_report.xml").read_text(encoding="utf-8")
    refusal = refused(text.replace("iwxxm:SIGMET", f"iwxxm:{report}").encode(), "out-of-scope-report")
    assert f"iwxxm:{report}" in str(refusal)


def test_a_document_of_another_format_is_refused_and_not_detected():
    adapter = IwxxmAdapter(clock=FROZEN)
    refused(b"<root xmlns='urn:x-synthetic'/>", "not-a-report")
    assert adapter.detect(b"<root/>") is False
    assert adapter.detect(b"METAR XZZA 100950Z") is False
    assert adapter.detect((REFUSALS / "metar_release_3_0.xml").read_bytes()) is False
    for name in CASES:
        assert adapter.detect(octets(name)) is True and adapter.detect(load(name)) is True


@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (lambda r: r.pop("@gml:id"), "no-report-id"),
        (lambda r: r.pop("@reportStatus"), "no-report-status"),
        (lambda r: r.pop("iwxxm:issueTime"), "no-issue-time"),
        (lambda r: r.pop("iwxxm:observationTime"), "no-observation-time"),
        (lambda r: r.pop("iwxxm:aerodrome"), "no-aerodrome"),
        (lambda r: r.pop("iwxxm:observation"), "no-content"),
        (lambda r: r.update({"@automatedStation": "yes"}), "bad-boolean"),
        (lambda r: r["iwxxm:observation"].update({"iwxxm:qnh": {"@uom": "hPa", "#text": "NaN"}}),
         "bad-value"),
        (lambda r: r["iwxxm:observation"].update({"iwxxm:qnh": 1009}), "bad-twin"),
        (lambda r: r.update({"iwxxm:aerodrome": {"@xlink:href": "#nowhere"}}),
         "unresolved-reference"),
        (lambda r: r.update({"iwxxm:aerodrome": {"@xlink:href": "https://example.invalid/a"}}),
         "unresolved-reference"),
    ],
)
def test_a_report_that_does_not_state_what_it_must_is_refused(mutate, code):
    document = load("metar_with_trends")
    mutate(document["iwxxm:METAR"])
    refused(document, code)


def test_a_refusal_never_quotes_the_payload_and_survives_pickling():
    document = load("metar_with_trends")
    document["iwxxm:METAR"]["iwxxm:observation"]["iwxxm:qnh"]["#text"] = "secret-value"
    refusal = refused(document, "bad-value")
    assert "secret-value" not in str(refusal)
    again = pickle.loads(pickle.dumps(refusal))
    assert (again.code, str(again)) == (refusal.code, str(refusal))


def test_input_that_is_not_a_document_or_a_twin_is_refused():
    refused(42, "unsupported-input")
    refused({}, "bad-twin")
    refused({"iwxxm:METAR": "text"}, "bad-structure")


# -- bounds and the declaration ------------------------------------------------------------------


def test_octets_past_the_input_bound_are_refused_before_a_parser_exists():
    with pytest.raises(InputTooLarge):
        translate(b" " * (iwxxm.MAX_INPUT_BYTES + 1))


def test_a_document_past_the_depth_bound_is_refused():
    nested = "<a>" * iwxxm.MAX_DEPTH + "</a>" * iwxxm.MAX_DEPTH
    with pytest.raises(XmlRefused):
        translate(edited("taf_cancelled", "</iwxxm:TAF>", f"{nested}</iwxxm:TAF>"))
    document = load("taf_cancelled")
    deep: object = "x"
    for _ in range(iwxxm.MAX_DEPTH + 1):
        deep = {"a": deep}
    document["iwxxm:TAF"]["iwxxm:extension"] = [deep]
    with pytest.raises(InputTooDeep):
        translate(document)


def test_the_deepest_fixture_is_as_deep_as_the_declaration_says():
    import xml.etree.ElementTree as ET

    def depth(element) -> int:
        return 1 + max((depth(child) for child in element), default=0)

    # Standing alone; two more elements enclose a report in a bulletin.
    assert depth(ET.fromstring(octets("metar_with_trends"))) + 2 == 12
    source = IwxxmAdapter.metadata.capabilities.limits.declared_because["max_depth"].source
    assert "sits 12 elements deep" in source


def test_a_document_past_the_object_bound_is_refused(monkeypatch):
    document = load("taf_with_changes")  # one base and four change groups, one aerodrome
    monkeypatch.setattr(iwxxm, "MAX_OBJECTS", 5)
    refused(document, "too-many-objects")
    monkeypatch.setattr(iwxxm, "MAX_OBJECTS", 6)
    assert len(translate(document)) == 6


def test_the_declaration_states_its_caps_its_class_and_an_honest_claim():
    metadata = IwxxmAdapter.metadata
    limits = metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth, limits.max_objects) == (
        16 * 1024 * 1024, 128, 20_000,
    )
    here = pathlib.Path(__file__).resolve().parent
    for name in ("max_input_bytes", "max_depth", "max_objects"):
        assert limits.declared_because[name].kind is LimitKind.IMPLEMENTATION_CAP
        module, function = limits.declared_because[name].test.split("::")
        assert f"def {function}(" in (here / pathlib.Path(module).name).read_text()
    assert metadata.license_class is LicenseClass.PUBLIC_GOVERNMENT
    # The 3.10.0 release commit (2026-12-25) flips the evidence declaration it landed with.
    assert metadata.evidence.available is True
    assert metadata.claim_status is ClaimStatus.VERIFIED
    assert metadata.capabilities.unknown_fields is UnknownFields.PRESERVED
    assert {
        "reports-in-scope", "text-forms-not-read", "one-release", "coded-only-group",
        "change-group-semantics", "position-as-stated", "codes-not-resolved", "schematron-not-run",
        "synthetic-fixtures-only", "evidence-availability",
    } <= {limitation.id for limitation in metadata.limitations}


def test_every_report_out_of_scope_is_named_in_the_limitation():
    (scope,) = [li for li in IwxxmAdapter.metadata.limitations if li.id == "reports-in-scope"]
    for words in ("SIGMET", "AIRMET", "volcanic ash", "tropical cyclone", "space weather"):
        assert words in scope.summary


def test_received_at_comes_from_the_injected_clock_and_identity_is_stable():
    later = _dt.datetime(2026, 12, 25, tzinfo=_dt.timezone.utc)
    first = translate(octets("taf_with_changes"))
    second = IwxxmAdapter(clock=times.frozen_clock(later)).to_cdm(octets("taf_with_changes"))
    assert {e.received_at for e in events(second)} == {later}
    assert [e.event_id for e in events(first)] == [e.event_id for e in events(second)]


# -- against the pinned schema -------------------------------------------------------------------


@pytest.mark.normative
@needs_validator
@pytest.mark.parametrize("name", CASES)
def test_every_harness_fixture_is_valid_against_the_pinned_schema(name):
    result = normative_support.verdict("iwxxm", octets(name))
    assert result.outcome is nv.Outcome.VALID, result.describe()


@pytest.mark.normative
@needs_validator
def test_the_documents_of_the_release_that_are_not_read_are_valid():
    for name in ("sigmet_report.xml", "bulletin_with_sigmet.xml"):
        result = normative_support.verdict("iwxxm", (REFUSALS / name).read_bytes())
        assert result.outcome is nv.Outcome.VALID, (name, result.describe())


@pytest.mark.normative
@needs_validator
def test_the_schema_refuses_what_it_can_and_the_adapter_refuses_the_rest():
    """Both halves are stated, so neither the schema nor this module is credited with the other's
    refusal."""
    schema_refuses = {
        "no_permissible_usage.xml", "operator_without_value.xml", "repeated_gml_id.xml",
        "trend_without_indicator.xml", "truncated.xml",
    }
    for name in MALFORMED_CODES:
        if name == "entity_declaration.xml":
            continue  # a DTD is refused before either reads the document
        result = normative_support.verdict("iwxxm", (MALFORMED / name).read_bytes())
        expected = nv.Outcome.INVALID if name in schema_refuses else nv.Outcome.VALID
        assert result.outcome is expected, (name, result.describe())
