"""The never-drop rule. If these tests are weak, the rule is decoration."""
from synapse_cdm import lossless


def test_a_dropped_value_is_reported():
    raw = {"kept": "alpha", "dropped": "bravo"}
    missing = lossless.value_presence_heuristic(raw, [{"field": "alpha"}])
    assert missing == {"dropped": "bravo"}


def test_a_renamed_key_is_not_a_drop():
    """Renaming is what translation IS — comparing keys would flag every correct adapter."""
    assert lossless.value_presence_heuristic({"band": "L1"}, [{"frequency_band": "L1"}]) == {}


def test_numeric_forms_of_the_same_measurement_match():
    for value, rendered in ((71.5, "71.50"), (2500, 2500.0), (4, "4"), (1e3, 1000.0)):
        assert lossless.value_presence_heuristic({"v": value}, [{"v": rendered}]) == {}


def test_booleans_are_not_treated_as_uninteresting():
    """A dropped `"estimated": true` is exactly the loss this check exists to catch."""
    assert lossless.value_presence_heuristic({"estimated": True}, [{"other": 1}]) == {"estimated": True}
    assert lossless.value_presence_heuristic({"estimated": True}, [{"flag": "true"}]) == {}


def test_absent_values_are_not_losses():
    assert lossless.value_presence_heuristic({"a": None, "b": "", "c": [], "d": {}}, [{}]) == {}


def test_a_declared_transform_exempts_a_subtree():
    raw = {"vendor": {"firmware": "2.11.4", "nested": {"deep": 7}}}
    assert lossless.value_presence_heuristic(raw, [{}]) != {}
    assert lossless.value_presence_heuristic(raw, [{}], {"vendor": "handled elsewhere"}) == {}


def test_a_parked_key_name_counts_as_presence():
    """`attributes.receiver_count: 3` keeps the NAME as evidence even for a common number."""
    assert lossless.value_presence_heuristic({"receiver_count": 3},
                                  [{"attributes": {"receiver_count": 3}}]) == {}


def test_residual_preserves_lists_and_nesting():
    """The defect the first golden review caught: lists must not become key[0], key[1]."""
    raw = {"consumed": 1, "keep": {"list": ["GPS", "GALILEO"], "deep": {"x": 2}}}
    assert lossless.residual(raw, ["consumed"]) == {
        "keep": {"list": ["GPS", "GALILEO"], "deep": {"x": 2}}
    }


def test_residual_drops_husks_of_fully_consumed_blocks():
    raw = {"emitter": {"lat": 1.0, "lon": 2.0}, "other": 3}
    assert lossless.residual(raw, ["emitter.lat", "emitter.lon"]) == {"other": 3}


def test_residual_keeps_an_empty_block_the_source_actually_sent():
    """'The source sent an empty object here' is information, not noise."""
    assert lossless.residual({"detail": {}}, ["other"]) == {"detail": {}}


def test_residual_addresses_one_list_element():
    assert lossless.residual({"l": ["a", "b"]}, ["l[0]"]) == {"l": ["b"]}


def test_leaves_walks_lists_and_dicts():
    assert lossless.leaves({"a": [{"b": 1}]}) == {"a[0].b": 1}


# --- P3: the structured residual container (§28) -----------------------------------------------

import uuid

from synapse_cdm import harness
from synapse_cdm.adapter import Adapter, discover, packaged_fixtures
from synapse_cdm.enums import Affiliation, EntityType
from synapse_cdm.manifest import FormatRef, Residual as ResidualStance
from synapse_cdm.models import Entity
from tests import probe_metadata


def _double(stance="legacy", format_name="a test double's format"):
    """An adapter class built for one assertion.

    Built with `type()` rather than a `class` statement because the contract is enforced at
    CLASS-DEFINITION time (`adapter.py:__init_subclass__`), so the identity attributes have to be
    in the namespace before the class exists — assigning them afterwards is too late, which is
    the whole point of that enforcement and is worth meeting rather than working around.
    """
    name = f"test_residual_{stance}_{uuid.uuid4().hex[:8]}"

    def to_cdm(self, raw):
        return [Entity(source=self.source_ref(),
                       source_ids=[{"system": "TEST", "external_id": "E-1"}],
                       entity_id=uuid.uuid4(), entity_type=EntityType.UNKNOWN,
                       affiliation=Affiliation.UNKNOWN, valid_from=self.now())]

    return type(f"_Double_{name}", (Adapter,), {
        "name": name, "version": "0.1.0", "direction": "ingest", "system": "TEST",
        "metadata": probe_metadata(name, residual=ResidualStance(stance),
                                   format=FormatRef(name=format_name, version="0")),
        "to_cdm": to_cdm,
    })


def test_the_residual_block_takes_its_namespace_from_the_adapters_own_declaration():
    """§28's origin rule, and the namespace is READ rather than passed in."""
    adapter = _double(format_name="PNTMAP GNSS interference alert")(synthetic=True)
    block = lossless.residual_block(adapter, {"kept": 1, "vendor": {"fw": "3.1"}}, ["kept"])
    assert block.namespace == "PNTMAP GNSS interference alert"
    assert block.data == {"vendor": {"fw": "3.1"}}


def test_the_residual_block_preserves_structure_and_not_dotted_leaves():
    """The defect `residual()`'s own docstring records, asserted through the new container."""
    adapter = _double()(synthetic=True)
    block = lossless.residual_block(
        adapter, {"consumed": 1, "affected_constellations": ["GPS", "GALILEO"]}, ["consumed"])
    assert block.data == {"affected_constellations": ["GPS", "GALILEO"]}


def test_an_empty_residual_is_still_a_block_so_the_caller_decides_whether_to_attach_it():
    adapter = _double()(synthetic=True)
    assert lossless.residual_block(adapter, {"consumed": 1}, ["consumed"]).data == {}


# --- the rule that makes "exactly one way" true for Part 2 --------------------------------------


def structured_residual_offences(adapter, objects):
    """Objects from a `residual: structured` adapter that still park in the legacy bag.

    THE RULE, in one function so the sweep below and the both-ways proof above are the same
    check. ARCHITECTURE.md §5 rules that the fourteen adapters shipped in Part 1 keep parking
    leftovers in `attributes.source_extras` / `payload.source_extras` and declare
    `residual: legacy`; every Part 2 adapter declares `residual: structured` and uses
    `Residual`. What must not happen is BOTH, because then one leftover is filed in two places
    and a consumer reading either is right — which is "exactly one way" being false on the first
    day of Part 2.

    Returns an empty list for a `legacy` adapter by construction: the rule is about what a
    STRUCTURED declaration promises, and applying it to the fourteen would contradict §5.
    """
    if adapter.metadata.residual is not ResidualStance.STRUCTURED:
        return []
    offending = []
    for index, obj in enumerate(objects):
        dumped = obj.model_dump(mode="json")
        for bag in ("attributes", "payload"):
            parked = (dumped.get(bag) or {}).get("source_extras")
            if parked:
                offending.append(f"object {index} [{dumped['object_kind']}]: {bag}."
                                 f"source_extras still carries {sorted(parked)}")
    return offending


def test_the_structured_rule_fires_on_a_structured_adapter_and_not_on_a_legacy_one():
    """Both ways, on classes defined here — the fourteen all declare `legacy`, so a sweep over
    them alone would assert nothing at all and would keep passing after the rule broke."""
    raw = {"consumed": 1, "vendor": {"fw": "3.1"}}

    def _objects_parking_in_attributes(stance):
        adapter = _double(stance)(synthetic=True)
        objects = adapter.to_cdm(raw)
        objects[0].attributes = {"source_extras": lossless.residual(raw, ["consumed"])}
        return adapter, objects

    legacy, legacy_objects = _objects_parking_in_attributes("legacy")
    assert structured_residual_offences(legacy, legacy_objects) == [], (
        "the legacy stance IS this parking (ARCHITECTURE.md §5); the rule must not touch it")

    structured, structured_objects = _objects_parking_in_attributes("structured")
    assert structured_residual_offences(structured, structured_objects) == [
        "object 0 [entity]: attributes.source_extras still carries ['vendor']"]


def test_a_structured_adapter_using_the_container_has_no_offence():
    raw = {"consumed": 1, "vendor": {"fw": "3.1"}}
    adapter = _double("structured")(synthetic=True)
    objects = adapter.to_cdm(raw)
    objects[0].residual = lossless.residual_block(adapter, raw, ["consumed"])
    assert objects[0].residual.data == {"vendor": {"fw": "3.1"}}
    assert structured_residual_offences(adapter, objects) == []


def test_the_shipped_adapters_declare_legacy_and_the_sweep_says_so_rather_than_passing_silently():
    """The sweep over the real roster, and it states its own vacuity instead of hiding it.

    Fourteen `legacy` is ARCHITECTURE.md §5's Part 1 ruling, read from the declarations rather
    than quoted. The day this docstring foretold arrived on 2026-09-20 (adapter expansion phase
    1): `geojson` is the first `structured` adapter, the count moved from fourteen-and-none to
    fourteen-and-one, and the `structured` branch of `structured_residual_offences` now does work
    on real fixtures — every object `geojson` produces from every fixture it ships is swept, and
    an object that parked anything under `source_extras` would fail here.
    """
    # SHIPPED only. `discover()` returns the process-wide registry, and this module defines test
    # doubles that land in it — a sweep that counted them would report a roster that depends on
    # test execution order, which is the least reproducible reading there is.
    roster = {name: cls for name, cls in discover().items()
              if cls.__module__.startswith("synapse_cdm.adapters")}
    census = {stance: sorted(cls.name for cls in roster.values()
                             if cls.metadata.residual is stance)
              for stance in ResidualStance}
    # the STANAG 4559 translators (2026-10-24, DECISIONS L-03 of that arc and ARCHITECTURE.md §5's
    # dated paragraph): `stanag4559_catalog`, `stanag4559_stream` and `stanag4559_workflow` declare
    # `legacy` BY RULING, so the legacy census is the fourteen of Part 1 and these three, named;
    # their bundle's goldens carry the whole record under `payload.record` and `residual` null,
    # which the sweep below holds them to. The structured roster does not move.
    assert len(census[ResidualStance.LEGACY]) == 17
    assert [name for name in census[ResidualStance.LEGACY] if name.startswith("stanag4559_")] == [
        "stanag4559_catalog", "stanag4559_stream", "stanag4559_workflow"]
    # phase 2 (2026-09-20): `geopackage` is the second `structured` adapter; fourteen-and-two.
    # phase 3 (2026-09-21): `c2sim` is the third; fourteen-and-three.
    # phase 4 (2026-09-21): `aixm511` is the fourth; fourteen-and-four.
    # phase 6 (2026-09-21): `aixm52` is the fifth; fourteen-and-five.
    # the DIS 7 arc: `dis7` is the sixth; fourteen-and-six.
    # the TacticalAPI arc (2026-10-06): `tacticalapi` is the seventh; fourteen-and-seven. Every
    # object it makes carries a residual with data, which the sweep below asserts of it as of the
    # six before it.
    # the Link 16 gateway arc (2026-10-10): `link16_gateway` is the eighth; fourteen-and-eight. Its
    # Entity carries the whole report and its Track the record identifier, never an empty `data`.
    # the NYC observations arc (2026-10-15): `readsb_trace` is the ninth; fourteen-and-nine. Its
    # Entity carries the whole trace document, its Track and Event the address and time base.
    # the same arc, the same day: `nexrad2` is the tenth; fourteen-and-ten. Its site Entity carries
    # the volume header, the site and the record census, each sweep Event the sweep's radials.
    # the same arc, the same day: `ndbc_stdmet`, `coops_csv` and `airnow_hourly` are the eleventh
    # to thirteenth; fourteen-and-thirteen. Each Event carries its own row or record as written.
    # the same arc's 3.6.0 content (2026-10-17): `grib2` is the fourteenth; fourteen-and-fourteen.
    # Each field's Event carries the message's Sections 0 to 2 and its own Sections 3 to 7.
    # the same day: `cog` is the fifteenth; fourteen-and-fifteen. Each object carries the file's
    # directories, GeoKeys, GDAL metadata and decoded window, or a VRT's index.
    # the same day: `iem_n0q` is the sixteenth; fourteen-and-sixteen. Its Event carries the PNG's
    # header, palette, ancillary chunks and index summary.
    # the HIGH NORTH adapters (2026-10-22): `barentswatch_hais` is the seventeenth and
    # `frost_observations` the eighteenth; fourteen-and-eighteen. The first's Entity carries the
    # whole track array, the second's Events the response header and their own data item.
    # `cesmo_internal` (2026-10-24) is the nineteenth; fourteen-and-nineteen. Every object carries
    # the Exchange's envelope without its records and its own record verbatim.
    # `cat010` (2026-12-24) is the twentieth. Every object carries its block's header; the Entity
    # carries its record whole and the Event names the Entity and the record.
    # `cat020` (2026-12-24, ASTERIX category 020) is structured: its Entity carries the parsed
    # record and the block's envelope, its Event the envelope and which record it is.
    # `cat019` (2026-12-24, ASTERIX category 019) is structured in `cat020`'s shape.
    # `iwxxm` (2026-12-24) is the twenty-third; fourteen-and-twenty-three. The first Event of a report
    # carries the whole report, every other Event its own forecast group, and the Entity the
    # aerodrome as each report states it.
    # `cat063` (2026-12-25, ASTERIX category 063) is structured in `cat020`'s shape.
    # `cat065` (2026-12-25, ASTERIX category 065) is structured in `cat020`'s shape.
    # `cat001` (2026-12-25, ASTERIX category 001) is structured in `cat020`'s shape.
    # `cat002` (2026-12-25, ASTERIX category 002) is structured in `cat020`'s shape.
    # `fixm` (2026-12-25) is the twenty-eighth; fourteen-and-twenty-eight. The Event carries the whole
    # message and each PlanObject its own route group.
    # `aixm45` (2026-12-25) is the twenty-ninth; fourteen-and-twenty-nine. Each Entity carries its own
    # feature element, the first one the document's attributes too, and each PlanObject its border's key.
    # `adexp` (2026-12-25) is the thirtieth; fourteen-and-thirty. Its Event carries the whole
    # message, field by field.
    # `oldi` (2026-12-25) is the thirty-first; fourteen-and-thirty-one. Its Event carries the
    # whole message, field by field.
    # `aidc` (2026-12-25) is the thirty-second; fourteen-and-thirty-two. Its Event carries the
    # header, the text and the fields of the message.
    # `netrid` (2026-12-25) is the thirty-third; fourteen-and-thirty-three. Each object carries the
    # response with its own flight or cluster and no other.
    # `gmdss_dsc` (2026-12-25) is the thirty-fourth; fourteen-and-thirty-four. Its Event carries
    # every symbol of the call.
    assert census[ResidualStance.STRUCTURED] == ["adexp", "aidc", "airnow_hourly", "aixm45",
                                                 "aixm511", "aixm52", "barentswatch_hais",
                                                 "c2sim", "cat001", "cat002", "cat010", "cat019",
                                                 "cat020", "cat063", "cat065", "cesmo_internal",
                                                 "cog", "coops_csv", "dis7", "fixm",
                                                 "frost_observations", "geojson", "geopackage",
                                                 "gmdss_dsc", "grib2", "iem_n0q", "iwxxm",
                                                 "link16_gateway", "ndbc_stdmet", "netrid",
                                                 "nexrad2", "oldi", "readsb_trace",
                                                 "tacticalapi"]
    assert len(roster) == 51
    swept = 0
    for cls in roster.values():
        adapter = cls.fixture_instance(synthetic=True)
        assert structured_residual_offences(adapter, []) == []
        if cls.metadata.residual is ResidualStance.STRUCTURED:
            for path in harness.select_fixtures(packaged_fixtures(cls)):
                objects = adapter.to_cdm(harness.load_raw(path))
                assert objects, f"{cls.name}/{path.name} produced nothing to sweep"
                assert structured_residual_offences(adapter, objects) == [], path.name
                assert all(o.residual is not None and o.residual.data for o in objects), path.name
                swept += len(objects)
        elif cls.name.startswith("stanag4559_"):
            # The ruled exception's own shape: one Event, the record verbatim in the payload, no
            # container and nothing under `source_extras`.
            for path in harness.select_fixtures(packaged_fixtures(cls)):
                raw = harness.load_raw(path)
                objects = adapter.to_cdm(raw)
                assert [o.object_kind for o in objects] == ["event"], path.name
                assert objects[0].residual is None, path.name
                assert objects[0].payload["record"] == raw, path.name
                assert "source_extras" not in objects[0].payload, path.name
    assert swept >= 4, "the structured branch swept real objects, not an empty list"
