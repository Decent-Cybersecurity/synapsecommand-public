# netrid fixtures

**Every file here is synthetic**, written by `spec/build_fixtures.py` from literal documents in that
script after the member names of the InterUSS remote ID display data observation interface 0.3.0.
Flight ids are `EX-RID-` and four digits, operator ids `EXOPR` and four digits, aircraft ids
`EX-UAS-` and four digits; every position, an operator's included, lies inside CONTRIBUTING.md's
Baltic rectangle (56.0 to 58.5 N, 20.0 to 24.5 E), and the day is 2026-12-22 UTC. No value is copied
from a real response or from an example of the publisher.

Edit the script and run `python -I -B spec/build_fixtures.py`; `--check` prints `CURRENT` when the
tree matches it and writes nothing. Never edit a fixture by hand.

## The pairs

Each valid fixture is written twice: `<name>.netrid`, the response body's octets (compact UTF-8
JSON), and `<name>.parsed.json`, the same document parsed, which is what the harness's `lossless`
column reads. The adapter takes either form, and `tests/test_cdm_netrid_adapter.py` holds the two
translations and the two goldens of every pair equal.

| Fixture | What it exercises |
|---|---|
| `every_member_stated` | one flight with every member of the interface, a `+02:00` timestamp and two recent paths |
| `heights_without_alt` | the heights read when `alt` is absent: above mean sea level, above ground, above takeoff, and two with a datum the CDM has no reference for |
| `null_absent_and_zero` | the optional members null, then absent, then zero; an empty cluster list |
| `special_values_and_emergency` | the four numbers read as no value, beside readings, and an `Emergency` status |
| `clusters_only` | a null flight list and two clusters, their corners on either diagonal |
| `unnamed_members_and_no_timestamp` | members the interface does not name at four depths, a flight without a timestamp, a ground obstacle |
| `details_every_member_stated` | a details response with every operator and aircraft member |
| `details_null_and_empty` | a null operator location, an empty operator altitude, a null aircraft |

The last two and the flight without a timestamp need the caller's context.
`NetridAdapter.fixture_instance()` supplies it: the flight id `EX-RID-0001` and the instant
2026-12-22T10:00:05Z.

`malformed/` holds payloads the adapter must refuse even with that context (read by the conformance
suite's check H and by the test module): structural cases as `.json`, and octet-level cases as
`.netrid`. `refusals/` holds three documents the interface's schema admits and the adapter refuses by
its own reading: an empty object, members of both responses in one, and a position inside
`current_state`. `golden/` is written by the harness's `--update-golden` and was read before it was
kept.

`spec/netrid_pin.json` cites the interface definition by repository, commit, digest and line, and
never carries it; `spec/netrid_terms.json` records the licence readings behind the adapter's `OPEN`
class, and why the unofficial API definition that follows ASTM F3411 was not used.
