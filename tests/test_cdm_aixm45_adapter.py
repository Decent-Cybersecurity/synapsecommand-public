"""`aixm45`: AIXM 4.5 snapshot and update documents -> Entities and drawn airspace borders.

One test per claim in the module's docstring, refusals included. Every expectation is a literal
written from the fixture's own document (`spec/build_fixtures.py`) and never read back from the
adapter. Every payload is synthetic.

Package-only: it reads the adapter, the packaged fixtures under `fixtures/aixm45/` and runs the
packaged builder's `--check`, all through `synapse_cdm.__file__`. The tests marked `normative` need
the pinned schema closures, which are outside this repository, and are BLOCKED without them.
"""

from __future__ import annotations

import copy
import json
import pathlib
import pickle
import re
import xml.etree.ElementTree as ET

import pytest

import synapse_cdm
from synapse_cdm import harness, ids, suite, times
from synapse_cdm import normative_validation as nv
from synapse_cdm.adapter import InputTooDeep, InputTooLarge, discover
from synapse_cdm.adapters import aixm45
from synapse_cdm.adapters.aixm45 import Aixm45Adapter, Aixm45Refused, ZoneBasis, twin_of
from synapse_cdm.manifest import ClaimStatus, LicenseClass, LimitKind, UnknownFields
from synapse_cdm.normative_binding import BLOCKED_STATUS
from synapse_cdm.secure_xml import XmlRefused
from tests import normative_support
from tests import observation_support as support

PKG = pathlib.Path(synapse_cdm.__file__).resolve().parent
FIXTURES = PKG / "fixtures" / "aixm45"
MALFORMED = FIXTURES / "malformed"
REFUSALS = FIXTURES / "refusals"
GOLDEN = FIXTURES / "golden"
SPEC = FIXTURES / "spec"
FROZEN = times.frozen_clock()
CASES = sorted(p.stem for p in FIXTURES.glob("*.xml"))
XSD = "{http://www.w3.org/2001/XMLSchema}"
EFFECTIVE = "2026-03-19T00:00:00.000Z"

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


def translate(document, **options):
    return Aixm45Adapter(clock=FROZEN, **options).to_cdm(document)


def dumped(objects):
    return [o.model_dump(mode="json") for o in objects]


def entities_of(document, **options):
    return [o for o in translate(document, **options) if o.object_kind == "entity"]


def plans_of(document, **options):
    return [o for o in translate(document, **options) if o.object_kind == "plan_object"]


def blocks_of(document, element: str, **options) -> list[dict]:
    blocks = [e.attributes["aixm45"] for e in entities_of(document, **options)]
    return [block for block in blocks if block["element"] == element]


def refused(document, code: str, **options) -> Aixm45Refused:
    with pytest.raises(Aixm45Refused) as caught:
        translate(document, **options)
    assert caught.value.code == code, str(caught.value)
    return caught.value


def edited(name: str, old: str, new: str, times_: int = 1) -> bytes:
    """A fixture's octets with one edit, which has to match exactly as often as stated."""
    text = octets(name).decode("utf-8")
    assert text.count(old) == times_, (old, text.count(old))
    return text.replace(old, new).encode("utf-8")


def snapshot_of(*features: str, **attributes: str) -> bytes:
    stated = {"version": "4.5", "origin": "XZZ", "created": "2026-02-20T08:30:00Z",
              "effective": "2026-03-19T00:00:00Z", **attributes}
    text = "".join(f' {name}="{value}"' for name, value in stated.items())
    return f"<AIXM-Snapshot{text}>{''.join(features)}</AIXM-Snapshot>".encode()


def border_of(*vertices: tuple[str, str], datum: str = "WGE", path: str = "GRC", extra: str = "",
              code_id: str = "XZZA1") -> str:
    points = "".join(
        f"<Avx><codeType>{path}</codeType><geoLat>{lat}</geoLat><geoLong>{long}</geoLong>"
        f"<codeDatum>{datum}</codeDatum>{extra}</Avx>"
        for lat, long in vertices
    )
    uid = f"<AseUid><codeType>D</codeType><codeId>{code_id}</codeId></AseUid>"
    return f"<Abd><AbdUid>{uid}</AbdUid>{points}</Abd>"


SQUARE = (("57N", "021E"), ("57N", "022E"), ("58N", "022E"), ("58N", "021E"))


# -- the gate ------------------------------------------------------------------------------------


def test_the_adapter_is_registered_and_claims_its_ordinal():
    cls = discover()["aixm45"]
    assert cls is Aixm45Adapter
    assert (cls.name, cls.version, cls.direction, cls.system) == (
        "aixm45", "1.0.0", "ingest", "AIXM-4.5",
    )
    assert aixm45.__doc__.splitlines()[0].startswith("`aixm45`, #47 in the ordinal table: ")


def test_the_harness_passes_every_fixture_on_every_column():
    report = harness.run(Aixm45Adapter(clock=FROZEN), FIXTURES)
    assert report["failed"] == 0 and report["passed"] == 20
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
    assert len(CASES) == 10


def test_the_builder_check_is_current_and_writes_nothing(tmp_path):
    assert support.builder_problems(FIXTURES, tmp_path) == []


#: CONTRIBUTING.md, "Identifiers and places in observation fixtures": what each element may state.
IDENTIFIERS = {
    "AhpUid": {"codeId": r"XZZ[A-Z]"},
    "AseUid": {"codeId": r"XZZA\d|X9\d\d"},
    "VorUid": {"codeId": r"XZ[A-Z]"},
    "DmeUid": {"codeId": r"XZ[A-Z]"},
    "NdbUid": {"codeId": r"XZ[A-Z]"},
    "TcnUid": {"codeId": r"XZ[A-Z]"},
    "DpnUid": {"codeId": r"XZZ[A-Z]{2}"},
    "OrgUid": {"txtName": r"XZZ [A-Z ]+AUTHORITY"},
    "GbrUid": {"txtName": r"EXERCISE [A-Z]+"},
}


@pytest.mark.parametrize("name", CASES)
def test_every_identifier_and_position_follows_the_convention(name):
    root = ET.fromstring(octets(name))
    seen = 0
    for element in root.iter():
        for item, pattern in IDENTIFIERS.get(element.tag[:6], {}).items():
            text = element.findtext(item)
            assert text and re.fullmatch(pattern, text), (element.tag, item, text)
            seen += 1
        if element.tag == "txtName" and element.text:
            assert re.search(r"EXERCISE|XZZ", element.text), element.text
    assert seen or name == "snapshot_obstacles"
    assert support.positions_outside_the_rectangle(dumped(translate(octets(name)))) == []
    for member in blocks_and_points(translate(octets(name))):
        assert 56.0 <= member[0] <= 58.5 and 20.0 <= member[1] <= 24.5, member


def blocks_and_points(objects) -> list[tuple[float, float]]:
    """Every coordinate pair of the typed blocks, in whichever datum it is stated."""
    found, pending = [], [o.attributes["aixm45"] for o in objects if o.object_kind == "entity"]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            if "latitude" in node:
                found.append((node["latitude"], node["longitude"]))
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
    return found


@pytest.mark.parametrize("name", CASES)
def test_the_parse_of_each_payload_is_its_twin_and_both_translate_to_one_result(name):
    assert twin_of(octets(name)) == load(name)
    assert dumped(translate(octets(name))) == dumped(translate(load(name)))
    assert json.loads((GOLDEN / f"{name}.cdm.json").read_text()) == json.loads(
        (GOLDEN / f"{name}.parsed.cdm.json").read_text()
    )


def test_the_pin_record_names_every_fixture_by_its_digest():
    from synapse_cdm.evidence import digest

    pin = json.loads((SPEC / "aixm45_pin.json").read_text(encoding="utf-8"))
    on_disk = {
        p.relative_to(FIXTURES).as_posix()
        for directory in (FIXTURES, MALFORMED, REFUSALS)
        for p in directory.iterdir()
        if p.is_file() and p.name != "README.md"
    }
    assert set(pin["files"]) == on_disk and pin["file_count"] == len(on_disk)
    for name, record in pin["files"].items():
        assert digest(FIXTURES / name) == (record["sha256"], record["bytes"]), name
    assert pin["schema_file_count"] == len(pin["schema_files"]) == 4
    assert {
        name: binding["record"] for name, binding in pin["schema_binding"]["bindings"].items()
    } == {name: nv.BINDINGS[name].record_name for name in ("aixm45", "aixm45-update")}
    rows = pin["row_sets"]
    assert rows["feature_elements"]["count"] == len(aixm45.ELEMENTS) == 111
    assert rows["features_read"]["read"] == list(aixm45.READ)
    assert rows["features_read"]["count"] == len(aixm45.READ) == 15
    assert rows["repeatable_elements"]["count"] == len(aixm45.REPEATED)
    assert rows["datum_codes"]["count"] == len(set(aixm45.DATUMS)) == 25
    assert rows["border_path_codes"]["count"] == len(aixm45.BORDER_PATHS)
    assert rows["vertical_reference_codes"]["count"] == len(aixm45.VERTICAL_CODES)


def test_no_schema_or_published_document_is_in_the_fixture_set():
    assert sorted(p.name for p in SPEC.iterdir() if p.is_file()) == [
        "aixm45_pin.json", "aixm45_terms.json", "build_fixtures.py",
    ]
    assert not [p for p in FIXTURES.rglob("*") if p.suffix in (".xsd", ".zip", ".pdf")]


# -- coordinates and datum -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "latitude", "degrees"),
    [
        ("573000N", True, 57.5),
        ("573000S", True, -57.5),
        ("5730N", True, 57.5),
        ("57.5N", True, 57.5),
        ("570000.36N", True, 57.0001),
        ("5700.006N", True, 57.0001),
        ("900000N", True, 90.0),
        ("90.00000000S", True, -90.0),
        ("000000S", True, 0.0),
        ("0213000E", False, 21.5),
        ("02130W", False, -21.5),
        ("021.5E", False, 21.5),
        ("1800000W", False, -180.0),
        ("0000000.0001E", False, 0.0001 / 3600),
    ],
)
def test_a_coordinate_is_read_in_every_form_the_schema_admits(text, latitude, degrees):
    assert aixm45._degrees(text, latitude) == pytest.approx(degrees, abs=1e-12)


@pytest.mark.parametrize(
    ("text", "latitude"),
    [
        ("576000N", True), ("570060N", True), ("5760N", True), ("900001N", True), ("91N", True),
        ("570000.12345N", True), ("57.123456789N", True), ("570000", True), ("N570000", True),
        ("570000E", True), ("57 00 00N", True), ("570000N ", True), ("570000n", True), ("57.N", True),
        ("-570000N", True), ("57000N", True), ("٥٧N", True), ("", True),
        ("213000E", False), ("21E", False), ("1800001E", False), ("181E", False), ("0216000E", False),
        ("0213000N", False), ("+0213000", False),
    ],
)
def test_a_coordinate_the_schema_does_not_admit_is_none(text, latitude):
    assert aixm45._degrees(text, latitude) is None


def test_a_position_is_made_only_from_a_datum_stated_as_wgs_84():
    vor, dme, ndb, tcn, mkr, other = entities_of(octets("snapshot_navaids"))
    assert (vor.position.lat, vor.position.lon) == (56.75, 21.0)
    assert (vor.position.vertical.value, vor.position.vertical.unit.value,
            vor.position.vertical.reference.value) == (120.0, "ft", "MSL")
    assert vor.position.alt_m is None and vor.position.position_source.value == "MANUAL"
    assert all(e.position is not None and "no_position" not in e.attributes["aixm45"]
               for e in (vor, dme, ndb, tcn, mkr))
    assert dme.position.vertical is None
    assert other.position is None
    block = other.attributes["aixm45"]
    assert block["no_position"] == "other-datum"
    assert block["navaid"]["point"]["datum"] == "EUS"
    assert block["navaid"]["point"]["latitude"] == 57.25


@pytest.mark.parametrize("datum", [code for code in aixm45.DATUMS if code != "WGE"])
def test_no_other_datum_code_makes_a_position_or_an_area(datum):
    obstacle = edited("snapshot_obstacles", "<codeDatum>WGE<", f"<codeDatum>{datum}<")
    entity = entities_of(obstacle)[0]
    assert entity.position is None and entity.attributes["aixm45"]["no_position"] == "other-datum"
    document = snapshot_of(border_of(*SQUARE, datum=datum))
    assert plans_of(document) == []
    assert blocks_of(document, "Abd")[0]["border"]["not_drawn"] == "other-datum"


def test_a_feature_that_states_no_datum_has_typed_coordinates_and_no_position():
    aerodrome, heliport = (
        e for e in entities_of(octets("snapshot_aerodromes")) if "aerodrome" in e.attributes["aixm45"]
    )
    assert aerodrome.position.lat == pytest.approx(56 + 55 / 60)
    assert heliport.position is None
    assert heliport.attributes["aixm45"]["no_position"] == "no-datum"
    point = heliport.attributes["aixm45"]["aerodrome"]["point"]
    assert point == {"geo_lat": "5700N", "geo_long": "02400E", "latitude": 57.0, "longitude": 24.0}


def test_a_runway_direction_has_a_threshold_and_never_a_position():
    nine, twenty_seven = blocks_of(octets("snapshot_aerodromes"), "Rdn")
    assert nine["no_position"] == "no-datum"
    assert nine["runway_direction"]["threshold"]["geo_lat"] == "565500.12N"
    assert nine["runway_direction"]["true_bearing"] == 90.5
    assert nine["runway_direction"]["touchdown_zone_elevation"] == {"value": 34.0, "uom": "FT"}
    assert twenty_seven["no_position"] == "no-coordinates"


# -- the features --------------------------------------------------------------------------------


def test_each_feature_is_one_entity_in_document_order_and_areas_follow():
    objects = translate(octets("snapshot_airspace"))
    assert [(o.object_kind, getattr(o, "entity_type", o.__dict__.get("object_type")).value)
            for o in objects] == [
        *[("entity", "OVERLAY_OBJECT")] * 4, *[("plan_object", "CONTROL_MEASURE")] * 2,
    ]
    assert [o.source.record_index for o in objects] == [0, 1, 2, 3, 1, 3]
    assert [e.attributes["aixm45"]["element"] for e in objects[:4]] == ["Ase", "Abd", "Ase", "Abd"]


def test_an_airspace_states_its_limits_and_its_timetable():
    one, two = blocks_of(octets("snapshot_airspace"), "Ase")
    area = one["airspace"]
    assert (area["code_type"], area["code_id"], area["name"]) == ("R", "XZZA1", "EXERCISE AREA ONE")
    assert area["upper"]["cdm"] == {"value": 195.0, "unit": "FL", "reference": "FL"}
    assert area["lower"]["cdm"] == {"value": 0.0, "unit": "ft", "reference": "AGL"}
    assert area["activation"]["code"] == "TIMSH"
    assert area["activation"]["timesheets"] == [{
        "time_reference": "UTCW", "valid_from": "01-03", "valid_until": "31-10", "day": "MOFRI",
        "start_time": "06:00", "end_event": "SS", "end_event_offset": "-30", "end_combination": "E",
    }]
    ceiling = two["airspace"]["upper"]
    assert ceiling["kind"] == "unlimited" and "cdm" not in ceiling
    assert (ceiling["code"], ceiling["value"], ceiling["uom"]) == ("STD", 999.0, "FL")
    assert two["airspace"]["minimum"]["cdm"]["reference"] == "AGL"


@pytest.mark.parametrize(
    ("code", "value", "uom", "expected"),
    [
        ("HEI", "500", "FT", (500.0, "ft", "AGL")),
        ("ALT", "3000", "M", (3000.0, "m", "MSL")),
        ("W84", "10.5", "M", (10.5, "m", "HAE")),
        ("STD", "4000", "FT", (4000.0, "ft", "BARO")),
        ("STD", "95", "FL", (95.0, "FL", "FL")),
        ("ALT", "95", "FL", None),
        ("STD", "60", "SM", None),
        ("QNH", "2500", "FT", None),
        ("QFE", "2500", "FT", None),
        ("OTHER", "2500", "FT", None),
        ("STD", "999", "FL", (999.0, "FL", "FL")),  # unlimited is said of an upper limit only
    ],
)
def test_a_limit_is_projected_only_where_the_cdm_means_the_same(code, value, uom, expected):
    document = snapshot_of(
        "<Ase><AseUid><codeType>D</codeType><codeId>XZZA1</codeId></AseUid>"
        f"<codeDistVerLower>{code}</codeDistVerLower><valDistVerLower>{value}</valDistVerLower>"
        f"<uomDistVerLower>{uom}</uomDistVerLower></Ase>", border_of(*SQUARE),
    )
    limit = blocks_of(document, "Ase")[0]["airspace"]["lower"]
    (plan,) = plans_of(document)
    if expected is None:
        assert "cdm" not in limit and limit["not_projected"]
        assert plan.area.vertical.lower is None
        assert any("the lower limit is not in area.vertical" in t for t in plan.source.transformations)
    else:
        assert (limit["cdm"]["value"], limit["cdm"]["unit"], limit["cdm"]["reference"]) == expected
        lower = plan.area.vertical.lower
        assert (lower.value, lower.unit.value, lower.reference.value) == expected
    assert (limit["code"], limit["value"], limit["uom"]) == (code, float(value), uom)


def test_a_limit_without_its_unit_or_reference_is_carried_and_not_projected():
    limit = blocks_of(snapshot_of(
        "<Ase><AseUid><codeType>D</codeType><codeId>XZZA1</codeId></AseUid>"
        "<valDistVerUpper>95</valDistVerUpper></Ase>"
    ), "Ase")[0]["airspace"]["upper"]
    assert limit == {
        "value": 95.0, "kind": "numeric",
        "not_projected": "the unit or the reference is not stated",
    }


def test_a_runway_state_is_the_entity_status_and_an_unstated_one_is_absent():
    closed, open_ = (
        e for e in entities_of(octets("snapshot_aerodromes")) if "runway" in e.attributes["aixm45"]
    )
    assert (closed.status.state, closed.status.namespace, closed.status.since) == (
        "CLSD", "AIXM 4.5 codeStsSfc", None,
    )
    assert closed.attributes["aixm45"]["runway"]["length"] == {"value": 2550.0, "uom": "M"}
    assert open_.status is None


def test_a_landing_system_has_a_point_per_site_and_no_position():
    ils, mls = entities_of(octets("snapshot_landing_systems"))
    for entity in (ils, mls):
        assert entity.position is None
        assert entity.attributes["aixm45"]["no_position"] == "components"
    assert [c["component"] for c in ils.attributes["aixm45"]["navaid"]["components"]] == [
        "localizer", "glide-path",
    ]
    azimuths = mls.attributes["aixm45"]["navaid"]["components"][1:]
    assert [(c["component"], c["code_type"]) for c in azimuths] == [("azimuth", "F"), ("azimuth", "B")]
    assert ils.attributes["aixm45"]["navaid"]["components"][1]["slope"] == 3.0


def test_an_obstacle_keeps_its_height_apart_from_its_elevation():
    mast, chimney = entities_of(octets("snapshot_obstacles"))
    assert mast.attributes["aixm45"]["obstacle"]["elevation"] == {
        "value": 412.5, "height": 376.0, "accuracy": 3.0, "uom": "FT",
    }
    assert mast.position.vertical.value == 412.5
    assert chimney.attributes["aixm45"]["obstacle"]["elevation"] == {"value": 80.0, "uom": "M"}


def test_a_feature_outside_the_set_is_its_identity_and_its_verbatim_element():
    organisation, point, line = entities_of(octets("snapshot_other_features"))
    for entity in (organisation, point, line):
        assert entity.entity_type.value == "UNKNOWN"
        assert entity.position is None
        block = entity.attributes["aixm45"]
        assert block["reading"] == "identity"
        assert set(block) == {"contract", "element", "reading", "document", "key", "references"}
    assert line.residual.data["member"]["Gbr"]["Gbv"][1]["geoLat"] == "571000N"
    assert len(aixm45.ELEMENTS) == 111 and set(aixm45.READ) < aixm45.ELEMENTS


def test_every_feature_named_by_key_is_a_reference_to_the_id_that_key_makes():
    document = octets("snapshot_navaids")
    vor, dme = entities_of(document)[:2]
    reference = dme.attributes["aixm45"]["references"][1]
    assert (reference["role"], reference["element"]) == ("VorUid", "Vor")
    assert reference["entity_id"] == str(vor.entity_id)
    runway = next(e for e in entities_of(octets("snapshot_aerodromes")) if e.status)
    ils = blocks_of(octets("snapshot_landing_systems"), "Ils")[0]
    direction = blocks_of(octets("snapshot_aerodromes"), "Rdn")[0]
    assert ils["references"][0]["key"] == direction["key"]
    assert direction["references"][0]["entity_id"] == str(runway.entity_id)


# -- borders and areas ---------------------------------------------------------------------------


def test_a_drawn_border_is_the_stated_ring_closed_on_its_first_vertex():
    one, two = plans_of(octets("snapshot_airspace"))
    assert one.label == "XZZA1"
    (ring,) = one.geometry.coordinates
    assert ring == [
        [21.5, 57.0], [22 + 15 / 60 + 0.25 / 3600, 57 + 0.5 / 3600], [22.25, 57.4], [21.5, 57.4],
        [21.5, 57.0],
    ]
    # This one repeats its first vertex, and the ring is not closed twice.
    assert two.geometry.coordinates == [[[22.5, 57.5], [22.5, 58.0], [23.5, 58.0], [22.5, 57.5]]]
    assert one.area.geometry == one.geometry
    assert (one.area.vertical.lower.reference.value, one.area.vertical.upper.value) == ("AGL", 195.0)
    assert two.area.vertical.upper is None and two.area.vertical.lower.value == 1500.0
    assert any("no upper limit" in text for text in two.source.transformations)
    assert blocks_of(octets("snapshot_airspace"), "Abd")[0]["border"]["plan_object_id"] == str(
        one.object_id
    )


def test_a_border_that_is_not_drawn_says_why():
    document = octets("snapshot_borders_not_drawn")
    assert plans_of(document) == []
    circle, arc, front, other, datum = (b["border"] for b in blocks_of(document, "Abd"))
    assert [b["not_drawn"] for b in (circle, arc, front, other, datum)] == [
        "circle", "arc", "geographical-border", "other-path", "other-datum",
    ]
    assert circle["circle"]["radius"] == {"value": 5.0, "uom": "NM"} and circle["vertices"] == []
    assert arc["vertices"][1]["arc"]["centre"]["longitude"] == pytest.approx(23 + 10 / 60)
    assert arc["vertices"][1]["arc"]["radius"] == {"value": 5.4, "uom": "NM"}
    assert front["vertices"][1]["references"][0]["element"] == "Gbr"
    assert all("limits_from" not in b for b in (circle, arc, front, other, datum))


@pytest.mark.parametrize("path", ["ABE", "CIR", "CCA", "CWA"])
def test_no_arc_is_drawn_whichever_way_it_is_stated(path):
    document = snapshot_of(border_of(*SQUARE, path=path))
    assert plans_of(document) == []
    assert blocks_of(document, "Abd")[0]["border"]["not_drawn"] == "arc"


def test_an_arc_centre_on_a_straight_path_leaves_the_border_undrawn():
    centre = "<geoLatArc>57N</geoLatArc><geoLongArc>021E</geoLongArc>"
    document = snapshot_of(border_of(*SQUARE, extra=centre))
    assert plans_of(document) == []
    assert blocks_of(document, "Abd")[0]["border"]["not_drawn"] == "other-path"


def test_an_area_needs_three_different_points():
    for vertices in (SQUARE[:1], SQUARE[:2], (*SQUARE[:2], SQUARE[0])):
        document = snapshot_of(border_of(*vertices))
        assert plans_of(document) == []
        assert blocks_of(document, "Abd")[0]["border"]["not_drawn"] == "too-few-vertices"
    assert len(plans_of(snapshot_of(border_of(*SQUARE[:3])))) == 1


def test_a_border_across_the_antimeridian_is_typed_and_not_drawn():
    ring = (("57N", "179E"), ("57N", "179W"), ("58N", "179W"), ("58N", "179E"))
    document = snapshot_of(border_of(*ring))
    assert plans_of(document) == []
    assert blocks_of(document, "Abd")[0]["border"]["not_drawn"] == "antimeridian"


def test_a_border_stated_twice_is_not_drawn_either_time():
    document = snapshot_of(border_of(*SQUARE), border_of(*SQUARE[:3]), border_of(*SQUARE, code_id="XZZA2"))
    (plan,) = plans_of(document)
    assert plan.label == "XZZA2"
    assert [b["border"].get("not_drawn") for b in blocks_of(document, "Abd")] == [
        "stated-twice", "stated-twice", None,
    ]


def test_an_area_has_limits_only_when_the_document_states_its_airspace_once():
    changed, new = plans_of(octets("update_of_airspaces"))
    assert (changed.area.vertical.lower.reference.value, changed.area.vertical.lower.value) == (
        "HAE", 300.0,
    )
    assert (changed.area.vertical.upper.unit.value, changed.area.vertical.upper.value) == ("m", 6000.0)
    assert new.area.vertical is None
    assert aixm45.T_NO_LIMITS in new.source.transformations
    assert [b["border"]["limits_from"] for b in blocks_of(octets("update_of_airspaces"), "Abd")] == [
        "this-document", "not-in-this-document",
    ]
    airspace = "<Ase><AseUid><codeType>D</codeType><codeId>XZZA1</codeId></AseUid></Ase>"
    twice = snapshot_of(airspace, airspace, border_of(*SQUARE))
    assert blocks_of(twice, "Abd")[0]["border"]["limits_from"] == "stated-twice"
    assert plans_of(twice)[0].area.vertical is None
    unstated = plans_of(snapshot_of(airspace, border_of(*SQUARE)))[0]
    assert unstated.area.vertical is None
    assert aixm45.T_UNSTATED_LIMITS in unstated.source.transformations


def test_derived_geometry_and_a_corridor_are_typed_and_not_drawn():
    document = octets("snapshot_derived_and_corridor")
    assert plans_of(document) == []
    same, parts = (b["derived_geometry"] for b in blocks_of(document, "Adg"))
    assert same["same_extent_as"]["key"] == {"codeType": "D", "codeId": "XZZA3"}
    assert parts["base"]["key"]["codeId"] == "XZZA2"
    assert [(o["operation"], o["component"]["key"]["codeId"]) for o in parts["operations"]] == [
        ("UNION", "XZZA1"), ("SUBTR", "XZZA3"),
    ]
    corridor = blocks_of(document, "Acr")[0]["corridor"]
    assert corridor["width"] == {"value": 10.0, "uom": "NM"}
    assert [v["path"] for v in corridor["centreline"]] == ["GRC", "END"]


# -- identity ------------------------------------------------------------------------------------


def test_identity_is_the_natural_key_and_never_the_artificial_identifier():
    entity = entities_of(octets("snapshot_navaids"))[0]
    key = 'Vor:{"codeId":"XZA","geoLat":"564500N","geoLong":"0210000E"}'
    assert [(s.system, s.external_id) for s in entity.source_ids] == [("AIXM-4.5", key)]
    assert entity.entity_id == ids.derive("AIXM-4.5", key)
    assert entity.source.original_id == entity.attributes["aixm45"]["mid"] == "4500020"
    other = entities_of(edited("snapshot_navaids", 'mid="4500020"', 'mid="1"'))[0]
    assert other.entity_id == entity.entity_id and other.source.original_id == "1"


def test_the_area_of_an_airspace_has_one_id_in_every_document():
    first, second = plans_of(octets("snapshot_airspace"))[0], plans_of(octets("update_of_airspaces"))[0]
    assert first.object_id == second.object_id == ids.derive(
        "AIXM-4.5", 'Ase:{"codeId":"XZZA1","codeType":"R"}', kind="plan_object"
    )
    assert first.source_ids[1].external_id == 'Ase:{"codeId":"XZZA1","codeType":"R"}'


def test_a_changed_key_links_the_new_feature_to_the_old_id():
    old = entities_of(octets("snapshot_navaids"))[0]
    new = entities_of(octets("update_of_features"))[2]
    block = new.attributes["aixm45"]
    assert new.entity_id != old.entity_id
    assert block["previous_entity_id"] == str(old.entity_id)
    assert block["previous_key"]["geoLat"] == "564500N" and block["key"]["geoLat"] == "564512N"
    assert new.source_ids[1].external_id == old.source_ids[0].external_id


# -- times ---------------------------------------------------------------------------------------


def test_a_snapshot_is_the_instant_it_was_selected_for_and_no_beginning():
    entity, *_, plan = dumped(translate(octets("snapshot_airspace")))
    assert (entity["valid_from"], entity["valid_to"]) == (EFFECTIVE, None)
    assert aixm45.T_SNAPSHOT in entity["source"]["transformations"]
    assert plan["validity"] == plan["area"]["validity"]
    assert plan["validity"]["observed_at"] == EFFECTIVE and plan["validity"]["valid_from"] is None
    assert entity["source"]["observed_at"] == "2026-02-20T08:30:00.000Z"


def test_an_update_begins_a_version_and_ends_a_withdrawn_feature():
    objects = dumped(entities_of(octets("update_of_features")))
    assert [(o["attributes"]["aixm45"]["element"], o["attributes"]["aixm45"]["change"], o["valid_to"])
            for o in objects] == [
        ("Obs", "New", None), ("Rwy", "Changed", None), ("Vor", "Changed", None),
        ("Ndb", "Withdrawn", EFFECTIVE), ("Abd", "Withdrawn", EFFECTIVE), ("Org", "Withdrawn", EFFECTIVE),
    ]
    assert {o["valid_from"] for o in objects} == {EFFECTIVE}  # 02:00+02:00 in the document
    assert objects[0]["attributes"]["aixm45"]["group"] == {
        "index": 0, "name": "XZZ-2026-03", "sub_name": "1", "reason": "Runway works",
    }
    assert objects[2]["attributes"]["aixm45"]["group"] == {"index": 1}
    assert objects[0]["attributes"]["aixm45"]["document"]["number"] == 17
    plan = dumped(plans_of(octets("update_of_airspaces")))[0]
    assert plan["validity"]["valid_from"] == EFFECTIVE and plan["validity"]["observed_at"] is None


def test_a_withdrawn_border_names_the_area_that_ends():
    circle = blocks_of(octets("snapshot_borders_not_drawn"), "Abd")[0]["border"]
    ended = blocks_of(octets("update_of_features"), "Abd")[0]["border"]
    assert ended == {"plan_object_id": circle["plan_object_id"], "not_drawn": "withdrawn", "vertices": []}


def test_a_time_without_a_zone_needs_the_callers_statement():
    text = octets("snapshot_obstacles").replace(b':00Z"', b':00"')
    assert "@created states no time zone" in str(refused(text, "no-zone"))
    zone = ZoneBasis("+01:00", "the sender's interface agreement")
    entity = dumped(entities_of(text, zone=zone))[0]
    assert entity["valid_from"] == "2026-03-18T23:00:00.000Z"
    assert (
        "no zone is stated in @created or @effective: the caller stated +01:00 (the sender's interface "
        "agreement)" in entity["source"]["transformations"]
    )
    stated = dumped(entities_of(octets("snapshot_obstacles"), zone=zone))[0]
    assert stated["valid_from"] == EFFECTIVE
    assert not any("zone" in text for text in stated["source"]["transformations"])


@pytest.mark.parametrize(("offset", "basis"), [("", "a long basis"), ("+1", "a long basis"),
                                               ("+15:00", "a long basis"), ("Z", "short")])
def test_a_zone_is_an_offset_with_its_basis(offset, basis):
    with pytest.raises(ValueError):
        ZoneBasis(offset, basis)
    with pytest.raises(TypeError):
        Aixm45Adapter(zone="Z")


def test_the_result_does_not_depend_on_the_clock():
    objects = Aixm45Adapter().to_cdm(octets("update_of_features"))
    assert dumped(objects) == dumped(translate(octets("update_of_features")))


# -- nothing is dropped --------------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_each_entity_holds_its_feature_and_the_first_the_document(name):
    ((root, content),) = load(name).items()
    entities = entities_of(octets(name))
    assert [e.residual.data["member"] for e in entities] == content["members"]
    head = {key: value for key, value in content.items() if key != "members"}
    assert entities[0].residual.data["document"] == head
    assert all("document" not in e.residual.data for e in entities[1:])
    assert all(p.residual.data for p in plans_of(octets(name)))


def test_unknown_keys_and_attributes_of_a_twin_are_kept_and_never_read():
    document = load("snapshot_obstacles")
    document["note"] = "beside"
    document["AIXM-Snapshot"]["members"][0]["Obs"]["xtExtension"] = {"a": "b"}
    objects = entities_of(document)
    assert objects[0].residual.data["beside_root"] == {"note": "beside"}
    assert objects[0].residual.data["member"]["Obs"]["xtExtension"] == {"a": "b"}


def test_the_conformance_suite_finds_every_unknown_field_it_injects():
    verdict = suite.check_unknown_fields(Aixm45Adapter(clock=FROZEN), FIXTURES, clock=FROZEN)
    assert (verdict["verdict"], verdict["details"]["documents_probed"]) == ("PASS", len(CASES)), verdict


# -- refusals ------------------------------------------------------------------------------------

MALFORMED_CODES = {
    "circle_and_vertices.xml": "bad-structure",
    "date_that_does_not_exist.xml": "bad-time",
    "datum_not_listed.xml": "bad-code",
    "elevation_in_a_flight_level.xml": "bad-code",
    "elevation_not_a_number.xml": "bad-number",
    "entity_declaration.xml": "dtd",
    "feature_not_in_the_schema.xml": "unknown-feature",
    "latitude_past_the_pole.xml": "bad-coordinate",
    "latitude_with_an_easting.xml": "bad-coordinate",
    "latitude_with_five_decimals.xml": "bad-coordinate",
    "latitude_with_sixty_minutes.xml": "bad-coordinate",
    "longitude_with_a_sign.xml": "bad-coordinate",
    "longitude_with_two_degree_digits.xml": "bad-coordinate",
    "no_effective_date.xml": "missing-item",
    "no_feature.xml": "no-feature",
    "no_natural_key.xml": "no-key",
    "operation_without_a_component.xml": "bad-structure",
    "path_not_listed.xml": "bad-code",
    "text_among_elements.xml": "mixed-content",
    "time_without_zone.xml": "no-zone",
    "truncated.xml": "malformed",
    "vertex_without_a_longitude.xml": "missing-item",
    "vertical_reference_not_listed.xml": "bad-code",
    "withdrawal_of_a_whole_feature.xml": "bad-structure",
}

REFUSAL_CODES = {
    "aixm_5_1_1_message.xml": "unsupported-version",
    "release_4_0.xml": "unsupported-version",
    "root_spelled_as_in_the_primer.xml": "not-a-document",
}


@pytest.mark.parametrize(
    ("directory", "codes"), [(MALFORMED, MALFORMED_CODES), (REFUSALS, REFUSAL_CODES)]
)
def test_every_document_of_the_refusal_sets_is_refused_for_its_own_reason(directory, codes):
    assert [p.name for p in harness.select_fixtures(directory)] == sorted(codes)
    for name, code in codes.items():
        with pytest.raises((Aixm45Refused, XmlRefused)) as caught:
            translate((directory / name).read_bytes())
        found = caught.value
        assert (found.code if isinstance(found, Aixm45Refused) else found.kind) == code, name


@pytest.mark.parametrize(
    ("edit", "code"),
    [
        (lambda d: d["AIXM-Snapshot"].pop("members"), "bad-twin"),
        (lambda d: d["AIXM-Snapshot"]["members"].append("Obs"), "bad-twin"),
        (lambda d: d["AIXM-Snapshot"]["members"][0].update(Org={}), "bad-structure"),
        (lambda d: d["AIXM-Snapshot"]["members"][0]["Obs"].update(valElev=412.5), "bad-twin"),
        (lambda d: d["AIXM-Snapshot"]["members"][0]["Obs"].update(valElev=["1", "2"]), "bad-structure"),
        (lambda d: d["AIXM-Snapshot"]["members"][0]["Obs"].update(txtName={"a": "b"}), "bad-structure"),
        (lambda d: d["AIXM-Snapshot"]["members"][0]["Obs"].update(ObsUid="x"), "no-key"),
        (lambda d: d["AIXM-Snapshot"].update({"@number": "x"}), "bad-number"),
        (lambda d: d.update({"AIXM-update": {}}), "bad-twin"),
    ],
)
def test_a_twin_that_no_document_makes_is_refused(edit, code):
    document = load("snapshot_obstacles")
    edit(document)
    refused(document, code)


@pytest.mark.parametrize(
    ("edit", "code"),
    [
        (lambda m: m.update(change="Deleted"), "bad-structure"),
        (lambda m: m.pop("change"), "bad-structure"),
        (lambda m: m.update(group="2"), "bad-twin"),
        (lambda m: m.pop("group"), "bad-twin"),
    ],
)
def test_a_change_names_its_kind_and_its_group(edit, code):
    document = load("update_of_features")
    edit(document["AIXM-update"]["members"][0])
    refused(document, code)


def test_detect_reads_the_root_only():
    adapter = Aixm45Adapter()
    assert adapter.detect(octets("snapshot_navaids")) is True
    assert adapter.detect(octets("update_of_features")) is True
    assert adapter.detect(load("update_of_features")) is True
    assert adapter.detect((REFUSALS / "aixm_5_1_1_message.xml").read_bytes()) is False
    assert adapter.detect(b"not xml") is False
    assert adapter.detect({}) is False


def test_a_refusal_never_quotes_the_payload_and_survives_pickling():
    error = refused(edited("snapshot_obstacles", "565612.5N", "SECRET"), "bad-coordinate")
    assert "SECRET" not in str(error) and "members[0]/ObsUid/geoLat" in str(error)
    again = pickle.loads(pickle.dumps(error))
    assert (again.code, str(again)) == (error.code, str(error))


def test_input_that_is_not_a_document_or_a_twin_is_refused():
    refused(42, "unsupported-input")
    text = octets("snapshot_obstacles").decode("utf-8")
    assert dumped(translate(text)) == dumped(translate(text.encode("utf-8")))


def test_octets_past_the_input_bound_are_refused_before_a_parser_exists():
    with pytest.raises(InputTooLarge):
        translate(b" " * (aixm45.MAX_INPUT_BYTES + 1))


def test_a_document_past_the_depth_bound_is_refused():
    nested = "<a>" * aixm45.MAX_DEPTH + "</a>" * aixm45.MAX_DEPTH
    with pytest.raises(XmlRefused):
        translate(edited("snapshot_other_features", "<codeType>S</codeType>", nested))
    document = load("snapshot_obstacles")
    deep: object = "x"
    for _ in range(aixm45.MAX_DEPTH + 1):
        deep = {"a": deep}
    document["AIXM-Snapshot"]["members"][0]["Obs"]["xtExtension"] = deep
    with pytest.raises(InputTooDeep):
        translate(document)


def test_the_deepest_key_is_as_deep_as_the_declaration_says():
    path = "AIXM-update/Group/Withdrawn/IlsUid/RdnUid/RwyUid/AhpUid/codeId".split("/")
    changed = "AIXM-update/Group/Changed/Ils/IlsUid/RdnUid/RwyUid/AhpUid/codeId".split("/")
    assert (len(path), len(changed)) == (8, 9)
    source = Aixm45Adapter.metadata.capabilities.limits.declared_because["max_depth"].source
    assert "sits 9 elements deep" in source


def test_the_feature_bound(monkeypatch):
    monkeypatch.setattr(aixm45, "MAX_FEATURES", 4)
    areas = [border_of(*SQUARE, code_id=f"XZZA{i}") for i in range(5)]
    assert len(translate(snapshot_of(*areas[:4]))) == 8
    refused(snapshot_of(*areas), "too-many-features")


def test_the_declaration_states_its_caps_its_class_and_an_honest_claim():
    metadata = Aixm45Adapter.metadata
    limits = metadata.capabilities.limits
    assert (limits.max_input_bytes, limits.max_depth, limits.max_objects) == (
        16 * 1024 * 1024, 32, 40_000,
    )
    assert limits.max_objects == 2 * aixm45.MAX_FEATURES
    here = pathlib.Path(__file__).resolve().parent
    for name in ("max_input_bytes", "max_depth", "max_objects"):
        assert limits.declared_because[name].kind is LimitKind.IMPLEMENTATION_CAP
        module, function = limits.declared_because[name].test.split("::")
        assert f"def {function}(" in (here / pathlib.Path(module).name).read_text()
    assert metadata.license_class is LicenseClass.OPEN
    # Landed unreleased on 2026-12-25; the release commit that ships it flips this declaration.
    # The 3.12.0 release commit (2026-12-25) flips the evidence declaration it landed with.
    assert metadata.evidence.available is True
    assert metadata.claim_status is ClaimStatus.VERIFIED
    assert metadata.capabilities.unknown_fields is UnknownFields.PRESERVED
    assert {
        "features-in-scope", "release-4-5-only", "wgs-84-only", "runway-direction-has-no-position",
        "border-drawn-only-from-straight-paths", "antimeridian-not-split",
        "derived-geometry-not-computed", "limits-from-the-same-document", "vertical-references",
        "no-start-of-validity-in-a-snapshot", "zone-stated-by-the-caller",
        "identity-is-the-natural-key", "updates-not-merged", "schema-not-run",
        "synthetic-fixtures-only", "evidence-availability",
    } == {limitation.id for limitation in metadata.limitations}


# -- against the pinned schema -------------------------------------------------------------------


def binding_of(document: bytes) -> str:
    return "aixm45-update" if b"<AIXM-update" in document else "aixm45"


def held_schema(name: str) -> ET.Element:
    return ET.parse(normative_support.resource("aixm45").directory / name).getroot()


@pytest.mark.normative
@needs_validator
@pytest.mark.parametrize("name", CASES)
def test_every_harness_fixture_is_valid_against_the_pinned_schema(name):
    result = normative_support.verdict(binding_of(octets(name)), octets(name))
    assert result.outcome is nv.Outcome.VALID, result.describe()


@pytest.mark.normative
@needs_validator
def test_each_entry_schema_refuses_the_other_document():
    for name, other in (("snapshot_navaids", "aixm45-update"), ("update_of_features", "aixm45")):
        assert normative_support.verdict(other, octets(name)).outcome is nv.Outcome.INVALID


@pytest.mark.normative
@needs_validator
def test_the_schema_refuses_what_it_can_and_the_adapter_refuses_the_rest():
    """Both halves are stated, so neither the schema nor this module is credited with the other's
    refusal."""
    for name in MALFORMED_CODES:
        if name in ("entity_declaration.xml", "truncated.xml"):
            continue  # refused as XML, before either reads the document
        document = (MALFORMED / name).read_bytes()
        result = normative_support.verdict(binding_of(document), document)
        expected = nv.Outcome.VALID if name == "time_without_zone.xml" else nv.Outcome.INVALID
        assert result.outcome is expected, (name, result.describe())
    released = (REFUSALS / "release_4_0.xml").read_bytes()
    assert normative_support.verdict("aixm45", released).outcome is nv.Outcome.VALID
    spelled = (REFUSALS / "root_spelled_as_in_the_primer.xml").read_bytes()
    assert normative_support.verdict("aixm45-update", spelled).outcome is nv.Outcome.INVALID


@pytest.mark.normative
@needs_validator
def test_the_features_and_the_code_lists_are_the_schemas_own():
    choices = {
        element.get("name")
        for name in ("AIXM-Snapshot.xsd", "AIXM-Update.xsd")
        for element in held_schema(name).iter(f"{XSD}element")
        if re.fullmatch("[A-Z][a-z]{2}", element.get("name", ""))
    } - {"New"}
    assert choices == aixm45.ELEMENTS
    lists = {
        simple.get("name"): [e.get("value") for e in simple.iter(f"{XSD}enumeration")]
        for simple in held_schema("AIXM-DataTypes.xsd").iter(f"{XSD}simpleType")
    }
    for name, read in (
        ("codeDatumBase", aixm45.DATUMS),
        ("codeTypeAirspaceVertexBase", aixm45.BORDER_PATHS),
        ("codeTypeClineVertexBase", aixm45.CENTRELINE_PATHS),
        ("codeOprAsBase", aixm45.OPERATIONS),
        ("codeDistVerBase", aixm45.VERTICAL_CODES),
        ("uomDistVerBase", aixm45.VERTICAL_UOMS),
        ("uomElevBase", aixm45.ELEVATION_UOMS),
        ("uomDistHorzBase", aixm45.HORIZONTAL_UOMS),
        ("codeStsSfcBase", aixm45.RUNWAY_STATES),
    ):
        assert lists[name] == list(read), name


@pytest.mark.normative
@needs_validator
def test_the_repeated_names_are_the_ones_the_schema_lets_repeat():
    """Every element of AIXM-Features.xsd with maxOccurs above 1, on itself or on the sequence that
    holds it. `codeOpr` and `Fcc` are single in another type and a list in both."""
    repeated: set[str] = set()

    def walk(node: ET.Element, many: bool) -> None:
        for child in node:
            again = many or child.get("maxOccurs", "1") != "1"
            if child.tag == f"{XSD}element":
                if again:
                    repeated.add(child.get("name"))
                again = False
            walk(child, again)

    walk(held_schema("AIXM-Features.xsd"), False)
    assert repeated == aixm45.REPEATED


@pytest.mark.normative
@needs_validator
def test_the_coordinate_reading_agrees_with_the_schemas_patterns():
    """The adapter reads a form the schema admits and refuses one it does not, on the same rows."""
    for latitude, form in ((True, "565612.5N"), (False, "0235712.5E")):
        for digits in ("", "0", "5", "57", "090", "5760", "02399", "565612", "0235712", "1800000", "900000"):
            for fraction in ("", ".", ".5", ".0000", ".12345", ".123456789"):
                for letter in "NSEW":
                    text = digits + fraction + letter
                    document = edited("snapshot_obstacles", form, text)
                    valid = normative_support.verdict("aixm45", document).outcome is nv.Outcome.VALID
                    assert (aixm45._degrees(text, latitude) is not None) is valid, (latitude, text)


@pytest.mark.normative
def test_the_environment_variable_names_one_directory_with_two_records():
    assert copy.copy(nv.BINDINGS["aixm45"].env_var) == nv.BINDINGS["aixm45-update"].env_var
    assert nv.BINDINGS["aixm45"].record_name != nv.BINDINGS["aixm45-update"].record_name
