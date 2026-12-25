"""The `gmdss_dsc` adapter (#52): one digital selective call in, one Event out.

The documents are Recommendations ITU-R M.493-16 and M.821-1
(`fixtures/gmdss_dsc/spec/gmdss_dsc_pin.json`). A call can be a distress alert, so these tests hold
first what must never happen: a test read as an alert, a position or a time the call does not state, a
damaged call that passes. Decisions D104 to D107 of docs/adapter-expansion-implementation.md.
"""
from __future__ import annotations

import itertools
import json
import pathlib
import pickle
import random
import re

import pytest

import synapse_cdm
from synapse_cdm import harness, ids, suite, times
from synapse_cdm.adapter import InputTooDeep, InputTooLarge, discover
from synapse_cdm.adapters import gmdss_dsc as dsc
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.adapters.gmdss_dsc import GmdssDscAdapter, GmdssDscRefused, twin_of
from synapse_cdm.manifest import ClaimStatus, LicenseClass, LimitKind, UnknownFields
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "gmdss_dsc"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
FROZEN = times.frozen_clock()
CASES = sorted(p.stem for p in FIXTURES.glob("*.dsc"))
AS_OF = AsOf("2026-12-28T08:20:00.000Z", "the reception time of the test")

SHIP, OTHER, COAST = "29 90 00 10 10", "29 90 00 10 20", "00 29 90 00 10"
GULF, NOWHERE = "05 71 20 22 45", "99 99 99 99 99"
NOTHING = "126 126 126 126 126 126"


def octets(name: str) -> bytes:
    return (FIXTURES / f"{name}.dsc").read_bytes()


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.parsed.json").read_text(encoding="utf-8"))


def call(specifier, body: str, eos: int = 127, expansion: str = "") -> str:
    """A call with its check: per information bit, whether an odd number of characters holds it."""

    def closed(symbols: list[int]) -> list[int]:
        check = sum((sum(s >> bit & 1 for s in symbols) % 2) << bit for bit in range(7))
        return [*symbols, check, eos, eos]

    symbols = [specifier, *closed([specifier, *map(int, body.split()), eos])]
    if expansion:
        symbols += closed([*map(int, expansion.split()), eos])
    return " ".join(f"{s:02d}" for s in symbols)


def alert(position: str = GULF, time: str = "08 15", nature: int = 105, **more) -> str:
    return call(112, f"{SHIP} {nature} {position} {time} 100", **more)


def translate(document, as_of=AS_OF):
    (event,) = GmdssDscAdapter(clock=FROZEN, as_of=as_of).to_cdm(document)
    return event


def packaged(document):
    (event,) = GmdssDscAdapter.fixture_instance(clock=FROZEN).to_cdm(document)
    return event


def block_of(document) -> dict:
    return translate(document).payload["gmdss_dsc"]


def refused(document, code: str, **options) -> GmdssDscRefused:
    with pytest.raises(GmdssDscRefused) as caught:
        translate(document, **options)
    assert caught.value.code == code, str(caught.value)
    return caught.value


# -- one call by hand, before any codec ----------------------------------------------------------

#: A distress alert laid out by Table A1-4.1 and written with the ten elements Table A1-1 prints for
#: each symbol. Read from the document's tables and typed here; nothing below comes from the adapter.
BY_HAND = [
    ("112", "BBBBYYYYBB", "format specifier: distress"),
    ("112", "BBBBYYYYBB", "format specifier: distress, the second time"),
    ("29", "YBYYYBBBYY", "self-identification, 299000101 and a zero"),
    ("90", "BYBYYBYBYY", ""),
    ("00", "BBBBBBBYYY", ""),
    ("10", "BYBYBBBYBY", ""),
    ("10", "BYBYBBBYBY", ""),
    ("105", "YBBYBYYBYY", "nature of distress: sinking"),
    ("05", "YBYBBBBYBY", "0 north-east, 57 degrees 12 minutes, 022 degrees 45 minutes"),
    ("71", "YYYBBBYBYY", ""),
    ("20", "BBYBYBBYBY", ""),
    ("22", "BYYBYBBYBB", ""),
    ("45", "YBYYBYBBYY", ""),
    ("08", "BBBYBBBYYB", "08 hours"),
    ("15", "YYYYBBBBYY", "15 minutes"),
    ("100", "BBYBBYYYBB", "subsequent communications: F3E/G3E all modes telephony"),
    ("127", "YYYYYYYBBB", "end of sequence"),
]
CHECK = ("47", "YYYYBYBBYB", "error-check character")


def test_a_distress_alert_worked_out_by_hand_from_the_tables():
    # Section 1.1.1: seven elements, the least significant first, then how many of them are B.
    for number, elements, _ in [*BY_HAND, CHECK]:
        assert sum(1 << i for i in range(7) if elements[i] == "Y") == int(number)
        assert elements[7:].replace("Y", "1").replace("B", "0") == f"{elements[:7].count('B'):03b}"
    # Section 10.2: one format specifier, the call and one end of sequence, and even parity per column.
    checked = [elements for _, elements, _ in BY_HAND[1:]]
    parity = "".join("Y" if [e[i] for e in checked].count("Y") % 2 else "B" for i in range(7))
    assert parity == CHECK[1][:7]
    text = " ".join([number for number, _, _ in BY_HAND] + [CHECK[0], "127", "127"])
    assert text + "\n" == octets("distress_alert_vhf").decode("ascii")

    event = translate(text)
    assert (event.event_type, event.severity) == ("ALERT", "CRITICAL")
    assert (event.geometry.type, event.geometry.coordinates) == ("Point", [22.75, 57.2])
    block = event.payload["gmdss_dsc"]
    assert (block["kind"], block["table"]) == ("distress-alert", "A1-4.1")
    assert block["caller"] == {"status": "stated", "mmsi": "299000101"}
    assert block["distress"] == {
        "station": {"status": "stated", "mmsi": "299000101"},
        "nature": {"symbol": 105, "status": "assigned", "meaning": "sinking"},
        "position": {
            "status": "stated", "digits": "0571202245", "lat": 57.2, "lon": 22.75,
            "resolution_minutes": 1.0, "datum": "not-stated",
        },
        "position_time": {"status": "stated", "digits": "0815", "utc": "08:15"},
        "subsequent_communications": {
            "symbol": 100, "status": "assigned", "meaning": "F3E/G3E all modes telephony",
        },
    }  # fmt: skip


def test_the_worked_example_of_the_expansion_document():
    """M.821-1, section 3.1: 27 54.0572 N 082 42.5933 W is `10005725933` after the call's own digits."""
    position = block_of(alert("12 75 40 82 42", expansion="100 05 72 59 33"))["distress"]["position"]
    assert position["digits"] == "1275408242" and position["resolution_minutes"] == 0.0001
    assert position["lat"] == pytest.approx(27 + 54.0572 / 60, abs=1e-12)
    assert position["lon"] == pytest.approx(-(82 + 42.5933 / 60), abs=1e-12)


# -- the gate ------------------------------------------------------------------------------------


def test_the_adapter_is_registered_and_claims_its_ordinal():
    cls = discover()["gmdss_dsc"]
    assert cls is GmdssDscAdapter
    assert (cls.name, cls.version, cls.direction, cls.system) == (
        "gmdss_dsc", "1.0.0", "ingest", "GMDSS_DSC",
    )  # fmt: skip
    assert dsc.__doc__.splitlines()[0].startswith("`gmdss_dsc`, #52 in the ordinal table: ")


def test_the_harness_passes_every_fixture_on_every_column():
    report = harness.run(GmdssDscAdapter.fixture_instance(clock=FROZEN), FIXTURES)
    assert report["failed"] == 0 and report["passed"] == 2 * len(CASES)
    for result in report["results"]:
        checks = result["checks"]
        for column in ("translate", "schema", "provenance", "golden"):
            assert checks[column] == "PASS", (result["fixture"], column, result["problems"])
        assert checks["roundtrip"] == "SKIP"  # ingest-only: inapplicable, never passed
        if result["fixture"].endswith(".parsed.json"):
            assert checks["lossless"] == "PASS", (result["fixture"], result["problems"])
            assert result["preservation"]["basis"] == "ledger"
            assert result["preservation"]["counts"]["LOST"] == 0


def test_the_fixture_set_is_listed_synthetic_and_paired_with_its_twins():
    assert support.provenance_problems(FIXTURES) == []
    assert support.twin_problems(FIXTURES) == []
    assert len(CASES) == 32


def test_the_builder_check_is_current_and_writes_nothing(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


#: CONTRIBUTING.md, "Identifiers and places in observation fixtures": the two forms no AIS fixture has,
#: a group of ships and a man overboard device.
GROUP_OR_DEVICE = re.compile(r"0299[0-9]{5}|972299[0-9]{3}")


@pytest.mark.parametrize("name", CASES)
def test_every_identity_and_position_follows_the_convention(name):
    event = packaged(octets(name))
    block = event.payload["gmdss_dsc"]
    identities = [block["caller"], block.get("addressee"), block.get("distress", {}).get("station")]
    stated = [i["mmsi"] for i in identities if i and i["status"] == "stated"]
    others = [mmsi for mmsi in stated if not GROUP_OR_DEVICE.fullmatch(mmsi)]
    assert stated and [p for mmsi in others for p in support.mmsi_problems(mmsi)] == []
    assert support.positions_outside_the_rectangle(event.model_dump(mode="json")) == []


@pytest.mark.parametrize("name", CASES)
def test_the_parse_of_each_text_is_its_twin_and_both_translate_to_one_result(name):
    assert twin_of(octets(name)) == load(name)
    assert packaged(octets(name)).model_dump() == packaged(load(name)).model_dump()
    assert (GOLDEN / f"{name}.cdm.json").read_bytes() == (
        GOLDEN / f"{name}.parsed.cdm.json"
    ).read_bytes()


def pinned() -> dict:
    return json.loads((SPEC / "gmdss_dsc_pin.json").read_text(encoding="utf-8"))


def test_the_pin_record_names_every_fixture_and_the_symbols_read():
    from synapse_cdm.evidence import digest

    pin = pinned()
    on_disk = {
        p.relative_to(FIXTURES).as_posix()
        for directory in (FIXTURES, MALFORMED, REFUSALS)
        for p in directory.iterdir()
        if p.is_file() and p.name != "README.md"
    }
    assert set(pin["files"]) == on_disk and pin["file_count"] == len(on_disk)
    for name, record in pin["files"].items():
        assert digest(FIXTURES / name) == (record["sha256"], record["bytes"]), name


def test_no_published_document_is_in_the_fixture_set():
    assert sorted(p.name for p in SPEC.iterdir() if p.suffix != ".pdf" and p.is_file()) == [
        "build_fixtures.py", "gmdss_dsc_pin.json", "gmdss_dsc_terms.json",
    ]  # fmt: skip


# -- which call it is, and what it becomes -------------------------------------------------------

#: name -> (kind, table, departures, event type, severity, drawn)
READ = {
    "automatic_connection_call": ("automatic-connection-call", "A1-4.9.2", None, "INFO", False),
    "distress_acknowledgement": ("distress-acknowledgement", "A1-4.2", None, "CRITICAL", True),
    "distress_acknowledgement_radio_beacon": (
        "distress-acknowledgement", "A1-4.2", None, "CRITICAL", True,
    ),
    "distress_alert_expanded": ("distress-alert", "A1-4.1", None, "CRITICAL", True),
    "distress_alert_expansion_failed_check": ("distress-alert", "A1-4.1", None, "CRITICAL", True),
    "distress_alert_expansion_half_a_position": ("distress-alert", "A1-4.1", None, "CRITICAL", True),
    "distress_alert_expansion_without_a_specifier": ("distress-alert", "A1-4.1", None, "CRITICAL", True),
    "distress_alert_expansion_without_its_end": ("distress-alert", "A1-4.1", None, "CRITICAL", True),
    "distress_alert_man_overboard": ("distress-alert", "A1-4.1", None, "CRITICAL", False),
    "distress_alert_position_not_included": ("distress-alert", "A1-4.1", None, "CRITICAL", False),
    "distress_alert_unassigned_nature": ("distress-alert", "A1-4.1", None, "CRITICAL", True),
    "distress_alert_undefined_position": ("distress-alert", "A1-4.1", None, "CRITICAL", False),
    "distress_alert_vhf": ("distress-alert", "A1-4.1", None, "CRITICAL", True),
    "distress_relay_acknowledgement": (
        "distress-alert-relay-acknowledgement", "A1-4.4", None, "CRITICAL", True,
    ),
    "distress_relay_all_ships": ("distress-alert-relay", "A1-4.3", None, "CRITICAL", True),
    "distress_relay_area_unknown_ship": ("distress-alert-relay", "A1-4.3", None, "CRITICAL", True),
    "distress_relay_individual": ("distress-alert-relay", "A1-4.3", None, "CRITICAL", True),
    "distress_self_cancel": ("distress-self-cancel", "A1-4.2", None, "INFO", True),
    "polling_call": ("polling-call", "A1-4.9.1", None, "INFO", False),
    "position_acknowledgement": ("position-acknowledgement", "A1-4.7", None, "INFO", False),
    "position_not_agreed": ("position-acknowledgement", "A1-4.7", None, "INFO", False),
    "position_request": ("position-request", "A1-4.7", None, "INFO", False),
    "routine_group": ("routine-call", "A1-4.8", None, "INFO", False),
    "routine_with_position": ("routine-call", "A1-4.9.1", None, "INFO", True),
    "safety_area_ten_hertz": ("safety-call", "A1-4.6", None, "ADVISORY", False),
    "safety_group_departs_from_its_table": (
        "safety-call", None, ["format-and-category"], "ADVISORY", False,
    ),
    "safety_individual": ("safety-call", "A1-4.7", None, "ADVISORY", False),
    "safety_unable_to_comply": ("safety-acknowledgement", "A1-4.7", None, "ADVISORY", False),
    "test_acknowledgement": ("test-acknowledgement", "A1-4.7", None, "INFO", False),
    "test_call": ("test-call", "A1-4.7", None, "INFO", False),
    "urgency_all_ships": ("urgency-call", "A1-4.5", None, "WARNING", False),
    "urgency_medical_transport": ("urgency-call", "A1-4.6", None, "WARNING", False),
}  # fmt: skip


def test_every_call_is_one_event_of_its_own_kind():
    assert sorted(READ) == CASES
    for name, (kind, table, departures, severity, drawn) in READ.items():
        event = packaged(octets(name))
        block = event.payload["gmdss_dsc"]
        assert (block["kind"], block.get("table"), block.get("departures")) == (
            kind, table, departures,
        ), name  # fmt: skip
        alerts = kind in ("distress-alert", "distress-alert-relay")
        assert event.event_type == ("ALERT" if alerts else "STATUS_CHANGE"), name
        assert (event.severity, event.geometry is not None) == (severity, drawn), name
        assert (block.get("no_geometry") is None) == drawn, name


RANK = {"INFO": 0, "ADVISORY": 1, "WARNING": 2, "CRITICAL": 3}
STATES = {100: 0, 106: 0, 108: 1, 110: 2, 112: 3}


def test_no_call_is_an_alert_or_more_severe_than_it_states():
    """Every address, category, first telecommand and end of sequence that a layout exists for."""
    ends, seen = (117, 122, 127), set()
    distress = f"126 126 126 126 126 105 {GULF} 08 15 100"
    for specifier, category, first, eos in itertools.product(
        (102, 114, 116, 120), (100, 103, 106, 108, 110, 111, 112), range(100, 128), ends
    ):
        address = "" if specifier == 116 else (GULF if specifier == 102 else COAST)
        relayed = category == 112 and first in (110, 112)
        answers = (category, first, eos) == (108, 121, 122)
        rest = distress if relayed else f"126 {NOTHING}" + " 88 88" * answers
        text = call(specifier, f"{address} {category} {SHIP} {first} {rest}", eos)
        if category == 112 and not relayed:
            refused(text, "undefined-distress-call")
            continue
        event = translate(text)
        kind = event.payload["gmdss_dsc"]["kind"]
        seen.add(kind)
        assert RANK[event.severity] <= STATES.get(category, 0), (kind, category)
        is_alert = (category, first) == (112, 112) and eos != 122
        assert event.event_type == ("ALERT" if is_alert else "STATUS_CHANGE"), (kind, first)
        if first in (103, 118) and category != 112:
            assert event.severity == "INFO" and kind.split("-")[0] in ("test", "polling")
    # A distress alert opens with 112, and nobody cancels another station's distress.
    assert seen == set(dsc.Kind.__args__) - {"distress-alert", "distress-self-cancel"}


def test_a_self_cancel_is_the_acknowledgement_of_the_callers_own_distress():
    def acknowledgement(who: str, whose: str) -> str:
        return block_of(call(116, f"112 {who} 110 {whose} 105 {GULF} 08 15 100"))["kind"]

    assert acknowledgement(SHIP, SHIP) == "distress-self-cancel"
    assert acknowledgement(COAST, SHIP) == "distress-acknowledgement"
    # Two identities that are not known are not one identity.
    unknown = "126 126 126 126 126"
    assert acknowledgement(unknown, unknown) == "distress-acknowledgement"


# -- position ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("digits", "lat", "lon"),
    [
        ("00 00 00 00 00", 0.0, 0.0),
        ("10 00 00 00 00", 0.0, 0.0),
        ("30 00 00 00 00", 0.0, 0.0),
        (GULF, 57.2, 22.75),
        ("15 71 20 22 45", 57.2, -22.75),
        ("25 71 20 22 45", -57.2, 22.75),
        ("35 71 20 22 45", -57.2, -22.75),
        ("09 00 01 80 00", 90.0, 180.0),
    ],
)
def test_a_stated_position_is_drawn_and_zero_is_one(digits, lat, lon):
    event = translate(alert(digits))
    assert event.geometry.coordinates == [lon, lat]
    assert "-0.0" not in event.model_dump_json()
    assert dsc.T_DATUM in event.source.transformations


@pytest.mark.parametrize(
    ("position", "status"),
    [
        (NOWHERE, "not-included"),
        ("126 126 126 126 126", "no-information"),
        ("45 71 20 22 45", "undefined"),  # a quadrant of 4
        ("05 76 00 22 45", "undefined"),  # 60 minutes
        ("05 71 20 22 60", "undefined"),
        ("09 00 10 22 45", "undefined"),  # past the pole
        ("05 71 21 80 01", "undefined"),
        ("99 99 99 99 98", "undefined"),
    ],
)
def test_no_position_is_never_zero_and_never_drawn(position, status):
    event = translate(alert(position))
    stated = event.payload["gmdss_dsc"]["distress"]["position"]
    assert stated["status"] == status and "lat" not in stated and "lon" not in stated
    if "126" not in position:
        assert stated["digits"] == position.replace(" ", "")
    assert event.geometry is None
    assert event.payload["gmdss_dsc"]["no_geometry"] == "position-not-stated"
    assert (event.event_type, event.severity) == ("ALERT", "CRITICAL")


@pytest.mark.parametrize(
    ("expansion", "datum", "source", "reason"),
    [
        ("101 01 12 00", "WGS-84", "differential GPS", None),
        ("101 03 25 01", "WGS-72", "differential LORAN-C", "other-datum"),
        ("101 08 25 02", "other", "other source", "other-datum"),
        ("101 77 25 44", "undefined", "undefined", "other-datum"),
        ("101 00 99 00", "WGS-84", "current position data invalid", "position-stated-invalid"),
        ("101 126", "not-stated", None, None),
        ("101 110", "not-stated", None, None),
    ],
)
def test_the_datum_and_the_source_an_expansion_states(expansion, datum, source, reason):
    event = translate(alert(expansion=expansion))
    block = event.payload["gmdss_dsc"]
    position = block["distress"]["position"]
    assert (position["datum"], position.get("source")) == (datum, source)
    assert block.get("no_geometry") == reason and (event.geometry is None) == (reason is not None)
    assert (dsc.T_DATUM in event.source.transformations) == (reason is None and datum != "WGS-84")


def test_the_fields_of_an_expansion_that_are_not_read_are_carried():
    block = block_of(alert(expansion="102 01 25 103 110 109 07 07 106 00 12"))
    assert block["expansion"].pop("status") == "read"
    assert block["expansion"].pop("fields") == [
        {"specifier": 102, "status": "assigned", "name": "current speed of the vessel", "data": [1, 25]},
        {
            "specifier": 103, "status": "assigned", "name": "current course of the vessel",
            "data": [110], "command": "data request",
        },
        {"specifier": 109, "status": "unassigned", "data": [7, 7]},
        {"specifier": 106, "status": "assigned", "name": "number of persons on board", "data": [0, 12]},
    ]  # fmt: skip
    assert block["expansion"] == {}


def test_an_area_is_its_corner_and_its_sides_and_never_a_position():
    event = packaged(octets("urgency_medical_transport"))
    assert event.geometry is None
    assert event.payload["gmdss_dsc"]["addressed_area"] == {
        "status": "stated", "digits": "0580210102", "north_west_lat": 58, "north_west_lon": 21,
        "degrees_to_the_south": 1, "degrees_to_the_east": 2,
    }  # fmt: skip
    odd = block_of(call(102, f"75 80 21 01 02 108 {COAST} 109 126 {NOTHING}"))["addressed_area"]
    assert odd == {"status": "undefined", "digits": "7580210102"}


# -- time ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("symbols", "expected"),
    [
        ("00 00", {"status": "stated", "digits": "0000", "utc": "00:00"}),
        ("23 59", {"status": "stated", "digits": "2359", "utc": "23:59"}),
        ("88 88", {"status": "not-included", "digits": "8888"}),
        ("24 00", {"status": "undefined", "digits": "2400"}),
        ("08 60", {"status": "undefined", "digits": "0860"}),
        ("126 126", {"status": "no-information"}),
    ],
)
def test_the_time_of_a_position_keeps_its_five_answers_and_gets_no_date(symbols, expected):
    event = translate(alert(time=symbols))
    assert event.payload["gmdss_dsc"]["distress"]["position_time"] == expected
    assert event.observed_at == times.parse(AS_OF.instant)
    assert "2026" not in json.dumps(event.payload)


def test_a_call_without_an_as_of_context_is_refused_and_the_basis_is_recorded():
    refused(alert(), "no-call-time", as_of=None)
    event = translate(alert())
    assert any(step.endswith(AS_OF.basis) for step in event.source.transformations)
    with pytest.raises(TypeError):
        GmdssDscAdapter(as_of="2026-12-28T08:20:00.000Z")


def test_received_at_comes_from_the_injected_clock_and_identity_is_stable():
    first, second = translate(alert()), translate(alert())
    assert first.model_dump() == second.model_dump() and first.received_at == FROZEN()
    external = first.source_ids[0].external_id
    assert external.startswith("299000101@2026-12-28T08:20:00.000Z#112-112-29-")
    assert first.event_id == ids.derive("GMDSS_DSC", external, kind="event")
    later = translate(alert(), AsOf("2026-12-28T08:24:00.000Z", "the repeated call"))
    others = {later.event_id, translate(alert(nature=104)).event_id}
    others.add(translate(alert(expansion="100 34 56 67 89")).event_id)
    assert first.event_id not in others and len(others) == 3


# -- identities, symbols and frequencies ---------------------------------------------------------


def test_an_identity_is_nine_digits_a_tenth_that_is_not_zero_or_no_information():
    block = block_of(call(120, f"29 90 00 10 27 100 126 126 126 126 126 100 126 {NOTHING}", 117))
    assert block["addressee"] == {"status": "stated", "mmsi": "299000102", "tenth_digit": "7"}
    assert block["caller"] == {"status": "no-information"}
    unknown = packaged(octets("distress_relay_area_unknown_ship")).payload["gmdss_dsc"]["distress"]
    assert unknown["station"] == {"status": "no-information"}
    refused(call(112, f"29 90 126 126 126 105 {GULF} 08 15 100"), "not-decimal")


def test_every_symbol_of_table_a1_3_is_read_as_the_pin_record_has_it():
    """The pin record holds the table as it was read from the document, apart from the adapter."""
    table = pinned()["what_the_document_defines"]["symbols"]
    columns = {
        "category": lambda n: block_of(call(120, f"{COAST} {n} {SHIP} 100 126 {NOTHING}", 117))["category"],
        "nature_of_distress": lambda n: block_of(alert(nature=n))["distress"]["nature"],
        "first_telecommand": lambda n: block_of(
            alert().replace(" 100 127 47 ", f" {n} 127 {47 ^ 100 ^ n:02d} ")
        )["distress"]["subsequent_communications"],
        "second_telecommand": lambda n: block_of(
            call(120, f"{COAST} 100 {SHIP} 100 {n} {NOTHING}", 117)
        )["second_telecommand"],
        "second_telecommand_after_104": lambda n: block_of(
            call(120, f"{COAST} 100 {SHIP} 104 {n} {NOTHING}", 122)
        )["second_telecommand"],
    }
    assert set(table["columns"]) == set(columns)
    for column, read in columns.items():
        meanings = {int(n): text for n, text in table["columns"][column]["meanings"].items()}
        reserved = set(table["columns"][column]["reserved"])
        assert not reserved & set(meanings)
        for symbol in range(100, 128):
            if column == "category" and symbol == 112:
                continue  # a distress call has another layout; tested above
            status = "assigned" if symbol in meanings else "unassigned"
            status = "reserved" if symbol in reserved else status
            expected = {"symbol": symbol, "status": status}
            expected |= {"meaning": meanings[symbol]} if symbol in meanings else {}
            assert read(symbol) == expected, (column, symbol)


@pytest.mark.parametrize(
    ("element", "expected"),
    [
        ("02 18 20", {"kind": "frequency", "digits": "021820", "frequency_hz": 2_182_000}),
        ("29 99 99", {"kind": "frequency", "digits": "299999", "frequency_hz": 29_999_900}),
        ("30 12 01", {"kind": "mf-hf-channel", "digits": "301201", "channel": 1201}),
        (
            "90 00 16",
            {
                "kind": "vhf-channel", "digits": "900016", "channel": 16,
                "channel_use": "Radio Regulations Appendix 18",
            },
        ),
        (
            "90 10 60",
            {
                "kind": "vhf-channel", "digits": "901060", "channel": 1060,
                "channel_use": "ship frequency, simplex",
            },
        ),
        (
            "90 20 60",
            {
                "kind": "vhf-channel", "digits": "902060", "channel": 2060,
                "channel_use": "coast frequency, simplex",
            },
        ),
        ("90 30 60", {"kind": "undefined", "digits": "903060"}),
        ("91 00 16", {"kind": "undefined", "digits": "910016"}),
        ("40 21 82", {"kind": "undefined", "digits": "402182"}),
        ("80 00 12", {"kind": "automatic-service-channel", "digits": "800012"}),
        ("40 21 82 05", {"kind": "frequency", "digits": "40218205", "frequency_hz": 2_182_050}),
        ("50 21 82 05", {"kind": "undefined", "digits": "50218205"}),
    ],
)
def test_a_channel_or_frequency_is_read_by_table_a1_5(element, expected):
    nothing = " 126" * len(element.split())
    block = block_of(call(120, f"{COAST} 100 {SHIP} 109 126 {element}{nothing}", 117))
    assert block["called_station_receives"] == expected and "called_station_transmits" not in block
    block = block_of(call(120, f"{COAST} 100 {SHIP} 109 126{nothing} {element}", 117))
    assert block["called_station_transmits"] == expected and "called_station_receives" not in block


def test_a_position_that_is_not_given_is_a_refusal_of_the_other_station():
    stated = packaged(octets("position_not_agreed")).payload["gmdss_dsc"]
    assert stated["ship_position"] == {"status": "not-agreed"}
    assert stated["ship_position_time"]["status"] == "not-included"


# -- what is kept --------------------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_the_event_holds_every_symbol_of_the_call(name):
    event = packaged(octets(name))
    assert event.residual.data == load(name)
    written = octets(name).decode("ascii").split()
    assert event.source_ids[0].external_id.split("#")[1].split("-") == written


def test_a_key_that_is_not_known_is_kept_and_never_read():
    twin = load("distress_alert_expanded")
    twin["note"] = {"nature_of_distress": 110}
    twin["call"]["note"] = "beside the call"
    twin["expansion"]["fields"][0]["note"] = 7
    event = packaged(twin)
    assert event.payload == packaged(octets("distress_alert_expanded")).payload
    assert event.residual.data == twin


def test_the_conformance_suite_finds_every_unknown_field_it_injects():
    adapter = GmdssDscAdapter.fixture_instance(clock=FROZEN)
    verdict = suite.check_unknown_fields(adapter, FIXTURES, clock=FROZEN)
    assert (verdict["verdict"], verdict["details"]["documents_probed"]) == ("PASS", len(CASES)), verdict


# -- a damaged expansion sequence ----------------------------------------------------------------


def reads_as_if_it_stood_alone(alone: str, behind: list[str]) -> str:
    """The damage named, after everything else has been compared with the call without its expansion."""
    text = f"{alone} {' '.join(behind)}"
    without, event = translate(alone), translate(text)
    assert (event.event_type, event.severity) == (without.event_type, without.severity)
    assert event.geometry == without.geometry
    said, block = event.payload["gmdss_dsc"].pop("expansion"), event.payload["gmdss_dsc"]
    assert without.payload["gmdss_dsc"].pop("expansion") == {"status": "none"}
    assert block == without.payload["gmdss_dsc"]
    assert said == {"status": "damaged", "damage": said["damage"]}
    assert event.source.transformations == [
        *without.source.transformations, dsc.T_DAMAGED.format(damage=said["damage"]),
    ]  # fmt: skip
    call_twin = without.residual.data["call"]
    assert event.residual.data == {"call": call_twin, "damaged_expansion": [int(s) for s in behind]}
    assert translate(event.residual.data).model_dump() == event.model_copy(
        update={"payload": {"gmdss_dsc": {**block, "expansion": said}}}
    ).model_dump()
    return said["damage"]


@pytest.mark.parametrize("name", ["distress_alert_expanded", "position_acknowledgement"])
def test_no_single_change_or_cut_of_an_expansion_costs_the_call_or_is_read(name):
    """M.493 section 11.4 sends one right behind a distress alert, so this is the normal case."""
    alone, behind = octets(name).decode("ascii").splitlines()
    symbols, damages = behind.split(), set()
    changed = [
        [*symbols[:at], f"{wrong:02d}", *symbols[at + 1 :]]
        for at, right in enumerate(symbols)
        for wrong in range(128)
        if wrong != int(right)
    ]
    cuts = [symbols[:length] for length in range(1, len(symbols))]
    assert (len(changed), len(cuts)) == (127 * len(symbols), len(symbols) - 1)
    for damaged in changed + cuts:
        damages.add(reads_as_if_it_stood_alone(alone, damaged))
    assert damages == {"failed-check", "no-proper-end"}
    if name == "distress_alert_expanded":
        assert (len(changed), len(cuts)) == (1651, 12)
        event = translate(f"{alone} {' '.join(changed[0])}")
        assert (event.event_type, event.geometry.coordinates) == ("ALERT", [22.75, 57.2])
        assert event.payload["gmdss_dsc"]["distress"]["position"]["resolution_minutes"] == 1.0


@pytest.mark.parametrize(
    ("expansion", "damage"),
    [
        ("34 56 67 89", "opens-with-no-specifier"),
        ("110", "opens-with-no-specifier"),
        ("100 34 56", "bad-position-data"),
        ("101 01 12 00 100 34 56", "bad-position-data"),
        ("100 34 56 67 126", "bad-position-data"),
        ("100 34 56 67 89 100 34 56 67 89", "bad-position-data"),
        ("101 01 12 00 101 126", "bad-position-data"),
        ("100", "bad-position-data"),
    ],
)
def test_a_sequence_that_passes_its_check_and_is_no_expansion_is_damaged_as_a_whole(expansion, damage):
    alone, whole = alert(), alert(expansion=expansion)
    behind = whole.split()[len(alone.split()) :]
    assert reads_as_if_it_stood_alone(alone, behind) == damage


def test_no_expansion_an_expansion_and_a_damaged_one_are_three_answers():
    assert block_of(alert())["expansion"] == {"status": "none"}
    read = block_of(octets("distress_alert_expanded"))
    assert read["expansion"]["status"] == "read" and len(read["expansion"]["fields"]) == 2
    assert read["distress"]["position"]["resolution_minutes"] == 0.0001
    damaged = block_of(octets("distress_alert_expansion_failed_check"))
    assert damaged["expansion"] == {"status": "damaged", "damage": "failed-check"}


def test_a_changed_speed_is_not_a_second_call_and_a_second_call_is_no_expansion():
    """102 opens both a call to an area and the speed of the vessel."""
    alone = alert()
    behind = alert(expansion="102 00 25").split()[len(alone.split()) :]
    for wrong in range(128):
        if wrong != 0:
            reads_as_if_it_stood_alone(alone, ["102", f"{wrong:02d}", *behind[2:]])
    assert reads_as_if_it_stood_alone(alone, ["100", "100", *behind[2:]]) == "failed-check"
    for name in CASES:
        second = octets(name).decode("ascii")
        refused(f"{alone} {second}", "more-than-one-call")
        refused(f"{alone} {' '.join(behind)} {second}", "more-than-one-call")
        refused(f"{alone} {' '.join(behind[:-1])} {second}", "more-than-one-call")
        refused(f"{alone} {' '.join(second.split()[:20])}", "more-than-one-call")


def test_a_twin_with_a_damaged_expansion_is_read_as_its_text_and_kept_as_it_came():
    def edited(change) -> dict:
        twin = load("distress_alert_expanded")
        change(twin["expansion"])
        return twin

    for change, damage in (
        (lambda x: x["fields"][0]["data"].__setitem__(1, 57), "failed-check"),
        (lambda x: x["fields"][0]["data"].append(1), "failed-check"),
        (lambda x: x["fields"][1].update(specifier=1), "failed-check"),
        (lambda x: x["fields"][1].pop("data"), "failed-check"),
        # The parity of these four is zero, so the check passes without them, and the length does not.
        (lambda x: x["fields"][0].pop("data"), "bad-position-data"),
        (lambda x: x.update(error_check_character=0), "failed-check"),
        (lambda x: x.update(closing_end_of_sequence=[127]), "no-proper-end"),
        (lambda x: x.pop("closing_end_of_sequence"), "no-proper-end"),
        (lambda x: x.pop("fields"), "failed-check"),
    ):
        twin = edited(change)
        event = translate(twin)
        block = event.payload["gmdss_dsc"]
        assert block["expansion"] == {"status": "damaged", "damage": damage}
        assert block["distress"]["position"]["resolution_minutes"] == 1.0
        assert (event.event_type, event.geometry.coordinates) == ("ALERT", [22.75, 57.2])
        assert event.residual.data == twin
    # The same symbols are the same Event, as text and as either twin.
    text = octets("distress_alert_expansion_failed_check")
    twin = edited(lambda x: x["fields"][0]["data"].__setitem__(1, 57))
    assert translate(twin).event_id == translate(text).event_id == translate(twin_of(text)).event_id


# -- refusals and damage -------------------------------------------------------------------------

REFUSAL_CODES = {
    "automatic_service": "automatic-service",
    "distress_category_with_telephony": "undefined-distress-call",
    "national_format_specifier": "undefined-format-specifier",
    "sentence_form": "sentence-form",
    "ten_element_characters": "bad-symbol",
    "vessel_traffic_area": "undefined-format-specifier",
}
MALFORMED_CODES = {
    "call_changed_before_a_whole_expansion": "ecc-mismatch",
    "caller_with_a_command_symbol": "not-decimal",
    "check_character_changed": "ecc-mismatch",
    "cut_after_the_position": "no-end-of-sequence",
    "ends_before_its_telecommand": "bad-length",
    "format_specifier_once": "format-specifier-not-twice",
    "format_specifiers_that_differ": "format-specifier-not-twice",
    "no_closing_end_of_sequence": "no-end-of-sequence",
    "one_character_missing": "bad-length",
    "one_character_too_many": "bad-length",
    "one_symbol_changed": "ecc-mismatch",
    "position_request_with_a_time": "bad-length",
    "position_with_a_command_symbol": "not-decimal",
    "position_without_its_last_symbol": "undefined-message-2",
    "symbol_number_128": "bad-symbol",
    "symbol_number_of_one_digit": "bad-symbol",
    "symbols_without_spaces": "bad-symbol",
    "two_calls": "more-than-one-call",
    "two_calls_and_an_expansion_between": "more-than-one-call",
}


@pytest.mark.parametrize(("directory", "codes"), [(MALFORMED, MALFORMED_CODES), (REFUSALS, REFUSAL_CODES)])
def test_every_text_of_the_refusal_sets_is_refused_for_its_own_reason(directory, codes):
    names = [p.name for p in harness.select_fixtures(directory)]
    assert names == sorted(f"{name}.dsc" for name in codes)
    for name in names:
        refused((directory / name).read_bytes(), codes[name.removesuffix(".dsc")])


@pytest.mark.parametrize("name", CASES)
def test_one_wrong_symbol_of_a_call_is_always_refused(name):
    """The error check: no single character of a call can change and the call still be read, whatever
    follows it."""
    symbols = octets(name).decode("ascii").split()
    for at in range(len(octets(name).decode("ascii").splitlines()[0].split())):
        for wrong in range(128):
            if wrong != int(symbols[at]):
                with pytest.raises(GmdssDscRefused):
                    twin_of(" ".join([*symbols[:at], f"{wrong:02d}", *symbols[at + 1 :]]))


#: What a mutation may end in. A new code is a decision, not an accident.
CODES = {
    "automatic-service", "bad-length", "bad-symbol", "ecc-mismatch",
    "format-specifier-not-twice", "more-than-one-call", "no-end-of-sequence",
    "not-decimal", "sentence-form", "undefined-distress-call", "undefined-format-specifier",
    "undefined-message-2",
}  # fmt: skip


def _damaged(rng: random.Random, name: str) -> bytes:
    """One damaged call. Half of them get a check that is right again, so that the reading behind the
    check meets the damage too."""
    symbols = octets(name).decode("ascii").split()
    kind = rng.randrange(8)
    at = rng.randrange(len(symbols))
    if kind == 0:
        del symbols[at : at + rng.randint(1, 4)]
    elif kind == 1:
        symbols[at:at] = [f"{rng.randrange(128):02d}" for _ in range(rng.randint(1, 9))]
    elif kind == 2:
        other = rng.randrange(len(symbols))
        symbols[at], symbols[other] = symbols[other], symbols[at]
    elif kind == 3:
        symbols = symbols[:at]
    elif kind == 7:
        symbols += octets(rng.choice(CASES)).decode("ascii").split()[at:]
        return " ".join(symbols).encode("ascii")
    elif kind == 4:
        raw = bytearray(" ".join(symbols).encode("ascii"))
        raw[rng.randrange(len(raw))] = rng.randrange(256)
        return bytes(raw)
    else:
        for _ in range(rng.randint(1, 5)):
            symbols[rng.randrange(len(symbols))] = f"{rng.randrange(128):02d}"
    if rng.random() < 0.5 and len(symbols) > 6:
        eos = int(symbols[-1]) if symbols[-1].isdigit() else 127
        body = " ".join(symbols[2:-4])
        return call(int(symbols[0]), body, eos if eos in (117, 122) else 127).encode("ascii")
    return " ".join(symbols).encode("ascii")


def test_thousands_of_damaged_calls_are_read_or_refused_by_name():
    rng, read, codes, said = random.Random(20261225), 0, set(), set()
    for round_ in range(6000):
        document = _damaged(rng, CASES[round_ % len(CASES)])
        try:
            event = translate(document)
        except GmdssDscRefused as refusal:
            codes.add(refusal.code)
            continue
        read += 1
        block = event.payload["gmdss_dsc"]
        assert (event.event_type == "ALERT") == (
            block["kind"] in ("distress-alert", "distress-alert-relay")
        )
        assert twin_of(document) == event.residual.data
        said.add(block["expansion"].get("damage", block["expansion"]["status"]))
    assert codes <= CODES and len(codes) >= 10
    assert said == {"none", "read", *dsc.Damage.__args__}
    assert 500 < read < 5000


def test_a_refusal_never_quotes_the_text_and_survives_pickling():
    refusal = refused(alert().replace(" 105 ", " SECRET "), "bad-symbol")
    assert "SECRET" not in str(refusal)
    again = pickle.loads(pickle.dumps(refusal))
    assert (again.code, str(again)) == (refusal.code, str(refusal))


def test_detect_wants_a_call_that_passes_its_own_check():
    adapter = GmdssDscAdapter()
    assert adapter.detect(octets("test_call")) and adapter.detect(load("test_call"))
    assert not adapter.detect((MALFORMED / "one_symbol_changed.dsc").read_bytes())
    for other in (b"", b"{}", b"\xff\xfe", {}, {"call": 3}, {"call": {}}, None):
        assert adapter.detect(other) is False


def _twin(change) -> dict:
    twin = load("distress_alert_expanded")
    change(twin)
    return twin


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (lambda t: t.pop("call"), "bad-twin"),
        (lambda t: t["call"].pop("time"), "ecc-mismatch"),
        (lambda t: t["call"].update(nature_of_distress=[100]), "bad-twin"),
        (lambda t: t["call"].update(nature_of_distress=True), "bad-twin"),
        (lambda t: t["call"].update(nature_of_distress="100"), "bad-twin"),
        (lambda t: t["call"].update(nature_of_distress=128), "bad-twin"),
        (lambda t: t["call"].update(nature_of_distress=101), "ecc-mismatch"),
        (lambda t: t.update(expansion=[]), "bad-twin"),
        (lambda t: t.update(expansion={}), "bad-twin"),
        (lambda t: t["expansion"].update(fields={}), "bad-twin"),
        (lambda t: t["expansion"]["fields"][0].update(data=["34"]), "bad-twin"),
        # Whole symbols under the wrong names, and a sequence that is both or not damaged.
        (lambda t: t["expansion"].update(
            fields=[{"specifier": 100, "data": [34, 56, 67, 89, 101, 1, 12, 0]}]), "bad-twin"),
        (lambda t: t.update(damaged_expansion=[100, 34]), "bad-twin"),
        (lambda t: t.update(damaged_expansion=dsc._symbols(
            octets("distress_alert_expanded"))[20:], expansion=None), "bad-twin"),
        (lambda t: t.update(damaged_expansion=["34"], expansion=None), "bad-twin"),
    ],
)
def test_a_twin_that_its_own_symbols_do_not_give_is_refused(change, code):
    refused(_twin(change), code)


# -- bounds and the declaration ------------------------------------------------------------------


def test_a_twin_past_the_depth_bound_is_refused():
    deep: object = "x"
    for _ in range(dsc.MAX_DEPTH + 1):
        deep = {"a": deep}
    with pytest.raises(InputTooDeep):
        translate(_twin(lambda t: t.update(deep=deep)))


def test_input_past_the_bounds_is_refused():
    for blank in (b" ", " "):
        with pytest.raises(InputTooLarge):
            translate(blank * (dsc.MAX_INPUT_BYTES + 1))
        with pytest.raises(GmdssDscRefused, match="too-large"):  # the reader, without the base class
            twin_of(blank * (dsc.MAX_INPUT_BYTES + 1))
    refused(b"", "bad-symbol")
    refused(b"\xb2\xb3", "bad-symbol")
    refused("\u0661\u0661 112", "bad-symbol")  # digits, and not the ASCII ones
    refused(42, "unsupported-input")
    refused({}, "bad-twin")


def test_the_declaration_states_its_caps_its_class_and_an_honest_claim():
    metadata = GmdssDscAdapter.metadata
    limits = metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth, limits.max_objects) == (4096, 8, 1)
    here = pathlib.Path(__file__).resolve().parent
    for name in ("max_input_bytes", "max_depth", "max_objects"):
        assert limits.declared_because[name].kind is LimitKind.IMPLEMENTATION_CAP
        module, function = limits.declared_because[name].test.split("::")
        assert f"def {function}(" in (here / pathlib.Path(module).name).read_text()
    assert metadata.license_class is LicenseClass.PUBLIC_GOVERNMENT
    # The 3.13.0 release commit (2026-12-25) flips the evidence declaration it landed with.
    assert metadata.evidence.available is True
    assert metadata.claim_status is ClaimStatus.VERIFIED
    assert metadata.capabilities.unknown_fields is UnknownFields.PRESERVED
    assert metadata.format.version == "Recommendation " + pinned()["source"]["document_identifier"]
