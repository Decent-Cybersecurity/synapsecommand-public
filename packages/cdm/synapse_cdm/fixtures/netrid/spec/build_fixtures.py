"""Write the SYNTHETIC fixture set of `netrid` from the literal documents below.

Every flight id is `EX-RID-` and four digits, every operator id `EXOPR` and four digits, every
aircraft id `EX-UAS-` and four digits, every position (an operator's included) lies inside
CONTRIBUTING.md's Baltic rectangle (56.0 to 58.5 N, 20.0 to 24.5 E), and the day is 2026-12-22 UTC.
No value is copied from a response, an example or a test of the publisher. Edit this script and run
it; never edit a fixture by hand:

    python -I -B spec/build_fixtures.py          # rewrite the set
    python -I -B spec/build_fixtures.py --check  # print CURRENT when the tree matches

Each valid fixture is a pair: `<name>.netrid`, the response body's octets (compact UTF-8 JSON), and
`<name>.parsed.json`, the same document parsed, which is what the harness's `lossless` column reads.
"""

from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
MALFORMED = ROOT / "malformed"
REFUSALS = ROOT / "refusals"
PIN = "netrid/spec/netrid_pin.json"


def flight(number: int, time: str | None = "2026-12-22T10:00:00Z", **members) -> dict:
    """A flight with an id and, unless `time` is None, a timestamp."""
    out: dict = {"id": f"EX-RID-{number:04d}"}
    state = members.pop("current_state", {})
    if time is not None:
        state = {"timestamp": time, **state}
    if state:
        out["current_state"] = state
    return {**out, **members}


# ------------------------------------------------------------------ valid fixtures

every_member_stated = {
    "flights": [
        flight(
            1,
            "2026-12-22T11:59:58.250+02:00",
            aircraft_type="Helicopter",
            current_state={
                "timestamp_accuracy": 0.5,
                "operational_status": "Airborne",
                "track": 47.0,
                "speed": 11.25,
                "speed_accuracy": "SA1mps",
                "vertical_speed": -1.5,
            },
            most_recent_position={
                "lat": 57.0512,
                "lng": 21.4033,
                "alt": 131.4,
                "accuracy_h": "HA10m",
                "accuracy_v": "VA3m",
                "msl_alt": {"meters": 109.9, "reference_datum": "EGM96"},
                "height": {"distance": 80.0, "reference": "TakeoffLocation"},
            },
            recent_paths=[
                {
                    "positions": [
                        {"lat": 57.05, "lng": 21.4, "alt": 134.0},
                        {"lat": 57.0506, "lng": 21.4017, "alt": 132.7},
                    ]
                },
                {"positions": [{"lat": 57.0512, "lng": 21.4033, "alt": 131.4}]},
            ],
        )
    ]
}

heights_without_alt = {
    "flights": [
        flight(
            11,
            aircraft_type="Aeroplane",
            most_recent_position={
                "lat": 57.31,
                "lng": 22.01,
                "msl_alt": {"meters": 212.5, "reference_datum": "EGM2008"},
                "height": {"distance": 190.0, "reference": "GroundLevel"},
            },
        ),
        flight(
            12,
            most_recent_position={
                "lat": 57.32,
                "lng": 22.02,
                "height": {"distance": 60.0, "reference": "GroundLevel"},
            },
        ),
        flight(
            13,
            most_recent_position={
                "lat": 57.33,
                "lng": 22.03,
                "height": {"distance": 45.0, "reference": "TakeoffLocation"},
            },
        ),
        # A mean sea level height against an ellipsoid, and one against no datum: neither is read.
        flight(
            14,
            most_recent_position={
                "lat": 57.34,
                "lng": 22.04,
                "msl_alt": {"meters": 88.0, "reference_datum": "W84"},
            },
        ),
        flight(
            15,
            most_recent_position={"lat": 57.35, "lng": 22.05, "msl_alt": {"meters": 77.0}},
        ),
    ]
}

null_absent_and_zero = {
    "flights": [
        # Every optional member null.
        flight(
            21,
            aircraft_type=None,
            current_state={
                "timestamp_accuracy": None,
                "operational_status": None,
                "track": None,
                "speed": None,
                "speed_accuracy": None,
                "vertical_speed": None,
            },
            most_recent_position=None,
            recent_paths=None,
        ),
        # Every optional member absent.
        flight(22),
        # Zero is a measurement: standing still, due north, level, on the ellipsoid.
        flight(
            23,
            current_state={
                "timestamp_accuracy": 0,
                "operational_status": "Ground",
                "track": 0,
                "speed": 0,
                "vertical_speed": 0,
            },
            most_recent_position={"lat": 57, "lng": 21, "alt": 0},
            recent_paths=[],
        ),
    ],
    "clusters": [],
}

special_values_and_emergency = {
    "flights": [
        flight(
            31,
            aircraft_type="HybridLift",
            current_state={
                "operational_status": "Emergency",
                "track": 361,
                "speed": 255.0,
                "speed_accuracy": "SAUnknown",
                "vertical_speed": 63,
            },
            most_recent_position={
                "lat": 56.801,
                "lng": 23.402,
                "height": {"distance": -1000.0, "reference": "GroundLevel"},
                "accuracy_h": "HAUnknown",
                "accuracy_v": "VAUnknown",
            },
        ),
        # One special value beside two readings.
        flight(
            32,
            current_state={"track": 361, "speed": 3.0, "vertical_speed": 0.5},
            most_recent_position={"lat": 56.802, "lng": 23.403, "alt": 40.0},
        ),
    ]
}

clusters_only = {
    "flights": None,
    "clusters": [
        {
            "corners": [{"lat": 57.6, "lng": 22.6}, {"lat": 57.62, "lng": 22.65}],
            "area_sqm": 6651000.0,
            "number_of_flights": 4,
        },
        # The corners in the other diagonal, one of them with a height.
        {
            "corners": [{"lat": 57.72, "lng": 22.8, "alt": 90.0}, {"lat": 57.7, "lng": 22.83}],
            "area_sqm": 3982000,
            "number_of_flights": 1,
        },
    ],
}

unnamed_members_and_no_timestamp = {
    "flights": [
        # Members the interface does not name, at three depths.
        flight(
            41,
            current_state={"speed": 5.5, "wind_estimate": 3.25},
            most_recent_position={"lat": 58.01, "lng": 20.51, "alt": 55.5, "fix": {"count": 9}},
            provider_note="EX SYNTHETIC NOTE",
        ),
        # No timestamp: the caller's as-of instant. A fixed object, not an aircraft.
        flight(
            42,
            None,
            aircraft_type="GroundObstacle",
            most_recent_position={"lat": 58.02, "lng": 20.52, "alt": 62.0},
        ),
    ],
    "clusters": [
        {
            "corners": [{"lat": 58.1, "lng": 20.6}, {"lat": 58.13, "lng": 20.7}],
            "area_sqm": 19650000.0,
            "number_of_flights": 2,
            "shape_hint": "EX",
        }
    ],
    "provider": {"name": "EX DISPLAY PROVIDER", "revision": 7},
}

details_every_member_stated = {
    "operator": {
        "id": "EXOPR0001",
        "location": {"lat": 57.0498, "lng": 21.3991},
        "altitude": {"altitude": 51.4, "altitude_type": "Takeoff"},
    },
    "uas": {
        "id": "EX-UAS-0001",
        "eu_classification": {"category": "Open", "class": "Class2"},
    },
}

details_null_and_empty = {
    "operator": {"id": "EXOPR0002", "location": None, "altitude": {}},
    "uas": None,
}

VALID = {
    "every_member_stated": every_member_stated,
    "heights_without_alt": heights_without_alt,
    "null_absent_and_zero": null_absent_and_zero,
    "special_values_and_emergency": special_values_and_emergency,
    "clusters_only": clusters_only,
    "unnamed_members_and_no_timestamp": unnamed_members_and_no_timestamp,
    "details_every_member_stated": details_every_member_stated,
    "details_null_and_empty": details_null_and_empty,
}

# ------------------------------------------------------------------ refused payloads

_AT = {"lat": 57.0, "lng": 21.0}
_BOX = {
    "corners": [_AT, {"lat": 57.1, "lng": 21.1}],
    "area_sqm": 1000.0,
    "number_of_flights": 1,
}


def _position(**members) -> dict:
    return {"flights": [flight(91, most_recent_position={**_AT, **members})]}


def _state(**members) -> dict:
    return {"flights": [flight(91, current_state=members)]}


def _cluster(**members) -> dict:
    return {"clusters": [{**_BOX, **members}]}


#: name -> (the refusal's code, the document)
MALFORMED_JSON: dict[str, tuple[str, object]] = {
    "flights_not_an_array": ("wrong-type", {"flights": {"id": "EX-RID-0091"}}),
    "flight_not_an_object": ("wrong-type", {"flights": ["EX-RID-0091"]}),
    "flight_without_an_id": (
        "missing-member",
        {"flights": [{"current_state": {"timestamp": "2026-12-22T10:00:00Z"}}]},
    ),
    "flight_with_a_null_id": ("missing-member", {"flights": [{"id": None}]}),
    "flight_with_an_empty_id": ("empty-id", {"flights": [{"id": ""}]}),
    "position_without_longitude": (
        "missing-member",
        {"flights": [flight(91, most_recent_position={"lat": 57.0})]},
    ),
    "latitude_out_of_range": ("out-of-range", _position(lat=90.5)),
    "longitude_out_of_range": ("out-of-range", _position(lng=-180.5)),
    "altitude_as_text": ("wrong-type", _position(alt="131.4")),
    "height_without_a_reference": ("missing-member", _position(height={"distance": 80.0})),
    "unknown_accuracy_category": ("unknown-enumeration-value", _position(accuracy_h="HA5m")),
    "timestamp_without_an_offset": (
        "bad-timestamp",
        {"flights": [flight(91, "2026-12-22T10:00:00")]},
    ),
    "timestamp_of_no_calendar_day": (
        "bad-timestamp",
        {"flights": [flight(91, "2026-02-30T10:00:00Z")]},
    ),
    "timestamp_as_an_object": (
        "wrong-type",
        {"flights": [flight(91, None, current_state={"timestamp": {"value": "10:00"}})]},
    ),
    "track_of_360": ("out-of-range", _state(track=360)),
    "negative_speed": ("out-of-range", _state(speed=-1)),
    "speed_as_a_boolean": ("wrong-type", _state(speed=True)),
    "cluster_with_one_corner": ("wrong-corner-count", _cluster(corners=[_AT])),
    "cluster_without_area": ("cluster-without-area", _cluster(corners=[_AT, _AT])),
    "cluster_of_no_flight": ("out-of-range", _cluster(number_of_flights=0)),
    "cluster_of_half_a_flight": ("out-of-range", _cluster(number_of_flights=1.5)),
    "operator_location_without_latitude": (
        "missing-member",
        {"operator": {"location": {"lng": 21.0}}},
    ),
    "unknown_classification": (
        "unknown-enumeration-value",
        {"uas": {"eu_classification": {"category": "EX"}}},
    ),
}
#: What the interface's schema admits and the adapter does not read. name -> (code, the document)
REFUSED_JSON: dict[str, tuple[str, object]] = {
    "empty_object": ("unrecognised-response", {}),
    "both_responses": ("mixed-response", {"flights": [], "operator": {"id": "EXOPR0009"}}),
    "position_in_current_state": (
        "position-in-current-state",
        _state(position={**_AT, "alt": 100.0}),
    ),
}
_compact = json.dumps({"flights": [flight(91)]}, separators=(",", ":"))
#: name -> (the refusal's code, the octets)
MALFORMED_OCTETS: dict[str, tuple[str, bytes]] = {
    "duplicate_member": (
        "duplicate-key",
        _compact.replace('"id":"EX-RID-0091"', '"id":"EX-RID-0091","id":"EX-RID-0092"').encode(),
    ),
    "not_a_number": ("non-finite-number", b'{"flights":[{"id":"EX-RID-0091","x":NaN}]}'),
    "number_past_a_float": ("not-json-value", b'{"flights":[{"id":"EX-RID-0091","x":1e999}]}'),
    "lone_surrogate": ("not-unicode", b'{"flights":[{"id":"EX-RID-\\ud800"}]}'),
    "not_utf_8": ("not-utf-8", b'{"flights":[{"id":"EX-RID-\xff"}]}'),
    "cut_short": ("not-json", _compact[: len(_compact) // 2].encode()),
    "an_array": ("not-an-object", b"[]"),
}

ORIGIN = (
    "Synthetic response written for the netrid adapter by "
    "fixtures/netrid/spec/build_fixtures.py from a literal document in that script, after the "
    "members of the InterUSS remote ID display data observation interface 0.3.0; every "
    "identifier begins EX, every position lies inside CONTRIBUTING.md's Baltic rectangle, the "
    "operators and their locations are invented, and nothing is recorded data."
)


def provenance(directory: str, names: list[str]) -> bytes:
    entries = [
        {
            "classification": "PUBLIC",
            "file": name,
            "operational_data": False,
            "origin": ORIGIN,
            "personal_data": False,
            "standard_ref": PIN,
            "synthetic": True,
        }
        for name in sorted(names)
    ]
    record = {
        "schema_id": "synapse.fixture-provenance/v1",
        "directory": directory,
        "fixtures": entries,
    }
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()


def rendered() -> dict[pathlib.Path, bytes]:
    files: dict[pathlib.Path, bytes] = {}
    for name, document in VALID.items():
        files[ROOT / f"{name}.netrid"] = json.dumps(document, separators=(",", ":")).encode()
        files[ROOT / f"{name}.parsed.json"] = (json.dumps(document, indent=2) + "\n").encode()
    for directory, documents in ((MALFORMED, MALFORMED_JSON), (REFUSALS, REFUSED_JSON)):
        for name, (_code, document) in documents.items():
            files[directory / f"{name}.json"] = (json.dumps(document, indent=2) + "\n").encode()
    for name, (_code, data) in MALFORMED_OCTETS.items():
        files[MALFORMED / f"{name}.netrid"] = data
    for directory, path in (
        ("netrid", ROOT),
        ("netrid/malformed", MALFORMED),
        ("netrid/refusals", REFUSALS),
    ):
        files[path / "PROVENANCE.json"] = provenance(
            directory, [p.name for p in files if p.parent == path]
        )
    return files


def main(argv: list[str]) -> int:
    files = rendered()
    if "--check" in argv:
        stale = [p for p, data in files.items() if not p.exists() or p.read_bytes() != data]
        print("CURRENT" if not stale else "STALE: " + ", ".join(p.name for p in stale))
        return 1 if stale else 0
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"wrote {len(files)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
