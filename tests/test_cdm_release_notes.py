"""`synapse release-notes` — §52's ten fields, and the refusal that makes them mean something.

WHAT IS WORTH TESTING HERE AND WHAT IS NOT
-------------------------------------------
A renderer's output is prose, and asserting on prose produces tests that break when a sentence is
improved and pass when the derivation is wrong. So nothing below reads the wording. Three
properties are checked instead, and each of them is a way the file could be wrong that a reader
could not see:

1. **All ten §52 fields are present.** The list is `release_notes.SECTION_52`, and the check is
   that every entry of it is reachable in the rendered document — so deleting a section from the
   template is a red test rather than a shorter release note.
2. **It is deterministic.** §53's witness carries a digest over this file. A renderer that read a
   clock would make the witness unverifiable on the second run, and the failure would appear as a
   digest mismatch in a release round rather than as a bug here.
3. **It refuses rather than misdescribing.** Notes about 2.0.0 published under a 2.1.0 tag are the
   §52 failure with no visible symptom: the heading carries the right number and the prose
   describes the previous release. `PUBLICATION.md` entry 10 records what a wrong number costs
   once a filename is permanent.

The fixtures are written here rather than read from the repository's own `RELEASE_NOTES.md`,
except where the point IS the repository's own file. A test that rendered the real tree and
asserted "14 adapters" would be a stale-count sweep site, and this repository has enough of those.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil
import tomllib

import pytest

from synapse_cdm import release_notes, version

REPO = pathlib.Path(__file__).resolve().parents[1]
MANIFESTS = REPO / "manifests"
SECURITY = REPO / "SECURITY.md"
EXCEPTIONS = REPO / "security" / "exceptions"

DECLARED = version.PACKAGE_VERSION


@pytest.fixture
def notes(tmp_path) -> pathlib.Path:
    path = tmp_path / "RELEASE_NOTES.md"
    path.write_text(f"# synapse-cdm {DECLARED}\n\nProse a person wrote.\n\n"
                    "## A heading of its own\n\nMore prose.\n", encoding="utf-8")
    return path


@pytest.fixture
def sweep() -> dict:
    """A two-adapter sweep in the shape `--all` writes, with no absolute path in it."""
    return {
        "pntmap": {"adapter": {"id": "pntmap", "adapter_version": "1.0.0", "direction": "ingest",
                               "fixtures": "<packaged>/pntmap"},
                   "result": "CONFORMANT", "maturity_eligible": "L5",
                   "checks": {"A": {"verdict": "PASS"}, "E": {"verdict": "SKIP"}}},
        "tak": {"adapter": {"id": "tak", "adapter_version": "1.0.0", "direction": "both",
                            "fixtures": "<packaged>/tak"},
                "result": "CONFORMANT", "maturity_eligible": "L5",
                "checks": {"A": {"verdict": "PASS"}, "E": {"verdict": "SKIP"}}},
    }


def render(notes: pathlib.Path, sweep: dict, **kwargs) -> str:
    return release_notes.render(
        DECLARED, notes_path=notes, manifests_dir=MANIFESTS, conformance=sweep,
        security_path=SECURITY,
        # 2026-09-08, round PB: `exceptions_dir` became overridable, because the empty-directory
        # branch below can no longer be proved on the repository's own directory — it has two
        # exceptions in it. The default is still the live directory, so every other caller reads
        # the tree.
        exceptions_dir=kwargs.pop("exceptions_dir", EXCEPTIONS),
        codeql=kwargs.pop("codeql", "0 findings at or above 7.0"),
        pip_audit=kwargs.pop("pip_audit", "0 findings"), **kwargs)


# ------------------------------------------------------------------------------ §52's ten fields

def test_section_52_lists_exactly_the_ten_fields_the_specification_names():
    """The tuple is read by the renderer and by this module. It is the specification, transcribed."""
    assert release_notes.SECTION_52 == (
        "package version", "CDM version", "SC-OES version", "Adapter API version",
        "manifest schema version", "major changes", "adapter status", "security status",
        "known limitations", "conformance summary")
    assert len(release_notes.SECTION_52) == 10


def test_every_one_of_the_ten_fields_appears_in_the_rendered_document(notes, sweep):
    """A section dropped from the template is a red test, not a shorter release note."""
    text = render(notes, sweep).lower()
    for field in release_notes.SECTION_52:
        assert field.lower() in text, f"§52 requires `{field}` and the rendered notes have no such"
    # Tightened 2026-12-25: a field named in passing is not a section. The five axes are rows of
    # the first table and the other five are headings of their own, each once and in §52's order.
    axes, sections = release_notes.SECTION_52[:5], release_notes.SECTION_52[5:]
    assert all(f"\n| {axis.lower()} | `" in text for axis in axes)
    places = [text.index(f"\n## {name}\n") for name in sections]
    assert places == sorted(places)
    assert all(text.count(f"\n## {name}\n") == 1 for name in sections)


def test_the_five_version_axes_are_the_constants_and_not_copies(notes, sweep):
    text = render(notes, sweep)
    for _, constant in release_notes.VERSION_AXES:
        assert f"`{getattr(version, constant)}`" in text, constant


def test_the_axes_are_read_from_version_py_rather_than_listed_here():
    """`VERSIONING.md` §2 is the authority; a second list is a second thing to drift."""
    for _, constant in release_notes.VERSION_AXES:
        assert hasattr(version, constant), f"{constant} is not a constant version.py declares"


# ------------------------------------------------------------------------------------ determinism

def test_two_renders_of_one_tree_are_byte_identical(notes, sweep):
    """§53's witness hashes this output. A renderer that read a clock would break the witness."""
    assert render(notes, sweep) == render(notes, sweep)


def test_the_rendered_document_carries_no_absolute_path(notes, sweep):
    """A machine-local path in a published note is a digest that differs per runner."""
    text = render(notes, sweep)
    assert str(REPO) not in text, "the renderer leaked the checkout path into the notes"


# -------------------------------------------------------------------------------- the refusals

def test_notes_about_another_version_are_refused(tmp_path, sweep):
    other = tmp_path / "RELEASE_NOTES.md"
    other.write_text("# synapse-cdm 0.0.1\n\nAbout a different release.\n", encoding="utf-8")
    with pytest.raises(release_notes.NotesRefused) as refusal:
        render(other, sweep)
    assert "0.0.1" in str(refusal.value) and DECLARED in str(refusal.value)


def test_a_version_that_is_not_this_trees_package_version_is_refused(notes, sweep):
    with pytest.raises(release_notes.NotesRefused) as refusal:
        release_notes.render("99.0.0", notes_path=notes, manifests_dir=MANIFESTS,
                             conformance=sweep, security_path=SECURITY, exceptions_dir=EXCEPTIONS,
                             codeql="x", pip_audit="y")
    assert "condition 3" in str(refusal.value)


def test_notes_with_no_heading_are_refused(tmp_path, sweep):
    headless = tmp_path / "RELEASE_NOTES.md"
    headless.write_text("Prose with nothing saying what it is about.\n", encoding="utf-8")
    with pytest.raises(release_notes.NotesRefused):
        render(headless, sweep)


def test_a_missing_notes_file_is_refused(tmp_path, sweep):
    with pytest.raises(release_notes.NotesRefused):
        render(tmp_path / "absent.md", sweep)


def test_an_empty_manifest_directory_is_refused(tmp_path, notes, sweep):
    with pytest.raises(release_notes.NotesRefused) as refusal:
        release_notes.render(DECLARED, notes_path=notes, manifests_dir=tmp_path,
                             conformance=sweep, security_path=SECURITY, exceptions_dir=EXCEPTIONS,
                             codeql="x", pip_audit="y")
    assert "no manifest" in str(refusal.value)


def test_a_named_conformance_file_that_does_not_exist_is_refused(tmp_path):
    with pytest.raises(release_notes.NotesRefused):
        release_notes.load_conformance(tmp_path / "nothing.json")


# ------------------------------------------------------------------------- the derived sections

def test_the_adapter_table_has_one_row_per_shipped_manifest(notes, sweep):
    rows = release_notes.adapter_status(MANIFESTS, sweep)
    assert len(rows) == len(list(MANIFESTS.glob("*.json")))
    assert {r["id"] for r in rows} >= {"pntmap", "tak"}


def test_an_adapter_absent_from_the_sweep_says_so_rather_than_claiming_a_verdict(notes):
    """A missing reading reports as `not run`. A check that did not run is never a pass."""
    rows = release_notes.adapter_status(MANIFESTS, {})
    assert rows and all(r["eligible"] == "not run" and r["result"] == "not run" for r in rows)


def test_the_declared_and_eligible_rungs_are_separate_columns(notes, sweep):
    """ARCHITECTURE.md §3.6 rule 5: a declared rung above an eligible one is the defect."""
    rows = {r["id"]: r for r in release_notes.adapter_status(MANIFESTS, sweep)}
    assert rows["pntmap"]["declared"] == "L3" and rows["pntmap"]["eligible"] == "L5"


def test_the_security_section_reads_securitys_own_controls_table():
    status = release_notes.security_status(SECURITY, EXCEPTIONS, codeql="clean", pip_audit="clean")
    assert len(status["controls"]) >= 10, status["controls"]
    assert all(c["control"] and c["state"] for c in status["controls"])


def test_an_empty_exception_directory_renders_as_none_rather_than_as_nothing(notes, sweep,
                                                                             tmp_path):
    """Proved on an EMPTY DIRECTORY given to the renderer, not on the repository's own.

    (2026-09-08, round PB: this test used to render the live directory and assert `**none**`,
    which held only while `security/exceptions/` was empty. The first two exceptions reddened it
    — and the renderer was right: it printed the count and the names, which is
    `release_notes.py`'s other branch working correctly. The empty case is still worth a test,
    so it is given a directory that is empty.)
    """
    empty = tmp_path / "no-exceptions"
    empty.mkdir()
    text = render(notes, sweep, exceptions_dir=empty)
    assert "Security exceptions in force: **none**" in text, (
        "an empty exceptions directory must be stated, not omitted: a section that is silent "
        "about exceptions reads the same whether there are none or nobody looked")


def test_the_exceptions_in_force_are_counted_and_named_from_the_directory(notes, sweep):
    """The live directory, DERIVED: the count is the number of files and the names are theirs.

    Nothing here is a constant about how many exceptions the repository has today. A release
    note that stated a count from a literal would keep stating it after an exception expired and
    was deleted, which is the failure `security/exceptions/README.md` is written against.
    """
    live = sorted(path.name for path in EXCEPTIONS.glob("*.json")
                  if path.name != "schema.json")
    text = render(notes, sweep)
    if not live:                      # true again the day the last exception is removed
        assert "Security exceptions in force: **none**" in text
        return
    assert f"Security exceptions in force: **{len(live)}**" in text, (
        f"{len(live)} exception file(s) in {EXCEPTIONS} and the notes do not state the count")
    for name in live:
        assert f"`{name}`" in text, (
            f"{name} is in force and the release notes do not name it; a reader is told a "
            "number and not which findings it covers")


def test_the_limitations_come_from_the_manifests_themselves():
    limits = release_notes.known_limitations(MANIFESTS)
    assert limits, "no adapter states a limitation, which the manifests refute"
    for entry in limits:
        assert all(isinstance(item, str) and item for item in entry["limitations"])


def test_a_structured_limitation_renders_as_its_summary_and_never_as_a_dict(tmp_path, notes,
                                                                             sweep):
    """REPAIRED 2026-10-10 (the Link 16 gateway arc): a structured limitation was rendered as its
    Python repr, because only a `statement` key was read and no manifest has one."""
    manifests = tmp_path / "manifests"
    manifests.mkdir()
    (manifests / "a.json").write_text(json.dumps({"adapter": {"id": "a", "limitations": [
        "a plain sentence", {"id": "structured", "summary": "a structured sentence"},
        {"statement": "an older keyed sentence"}]}}), encoding="utf-8")
    assert release_notes.known_limitations(manifests) == [
        {"id": "a", "limitations": ["a plain sentence", "a structured sentence",
                                    "an older keyed sentence"]}]
    for entry in release_notes.known_limitations(MANIFESTS):
        for text in entry["limitations"]:
            assert "{'" not in text, (entry["id"], text[:80])
    assert "{'id'" not in render(notes, sweep)


# ------------------------------------------- the limitations are counted and linked, and in reach
#
# CONTRACT CHANGE, 2026-12-25. Until this date the body repeated every limitation of every manifest
# in full. No test required it: the two above read `known_limitations`, and the ten-field test looks
# for the field's name. It was the behaviour of every body published, though, so what replaces it is
# held here more tightly than it ever was. The body must name every shipped adapter that states a
# limitation, give the exact count, and link a file that exists at that path in this tree and
# carries every text whole; the page it links for all of them must carry every text too.

def _limitations_section(text: str) -> str:
    start = text.index("\n## Known limitations\n")
    return text[start:text.index("\n## ", start + 4)]


_ROW = re.compile(r"^\| `(?P<id>[^`]+)` \| (?P<count>\d+) \| "
                  r"\[`(?P<label>[^`]+)`\]\((?P<url>[^)]+)\) \|$", re.MULTILINE)


def _source_url() -> str:
    """The repository, as the distribution's own metadata names it."""
    project = tomllib.loads((REPO / "packages" / "cdm" / "pyproject.toml").read_text("utf-8"))
    return project["project"]["urls"]["Source"]


def test_every_adapters_limitations_are_counted_and_linked_at_the_releases_own_tag(notes, sweep):
    """Every shipped manifest, its exact count, and a link to the file that holds the full text."""
    section = _limitations_section(render(notes, sweep))
    rows = {m["id"]: m for m in _ROW.finditer(section)}
    stated = {}
    for path in sorted(MANIFESTS.glob("*.json")):
        adapter = json.loads(path.read_text(encoding="utf-8"))["adapter"]
        if adapter.get("limitations"):
            stated[adapter["id"]] = len(adapter["limitations"])
    assert stated and {name: int(m["count"]) for name, m in rows.items()} == stated
    prefix = f"{_source_url()}/blob/v{DECLARED}/"
    for name, row in rows.items():
        assert row["url"].startswith(prefix), (
            f"{name} is linked at {row['url']}, which is not this release's tag; a link to a branch "
            "shows a reader whatever the file says later")
        relative = row["url"].removeprefix(prefix)
        assert relative == row["label"] and (REPO / relative).is_file(), (
            f"{name}'s link names {relative}, which this tree does not hold, so it would be a 404")
        linked = json.loads((REPO / relative).read_text(encoding="utf-8"))["adapter"]
        assert linked["id"] == name and len(linked["limitations"]) == int(row["count"])
    assert f"{sum(stated.values())} limitations are stated, by {len(stated)} of the " in section


def test_the_body_says_where_the_full_text_is_and_that_page_carries_all_of_it(notes, sweep):
    """The one-page link is a claim that every text is on it, so every text is looked for."""
    section = _limitations_section(render(notes, sweep))
    assert "Their text is not repeated here" in section and "source archives" in section
    page = "docs/docs/cdm/support-matrix.mdx"
    assert f"({_source_url()}/blob/v{DECLARED}/{page})" in section
    text = (REPO / page).read_text(encoding="utf-8")
    for mark, plain in (("&lt;", "<"), ("&gt;", ">"), ("&#123;", "{"), ("&#125;", "}"),
                        ("\\|", "|"), ("&amp;", "&")):
        text = text.replace(mark, plain)
    flat = " ".join(text.split())
    for entry in release_notes.known_limitations(MANIFESTS):
        for limitation in entry["limitations"]:
            assert " ".join(limitation.split()) in flat, (
                f"{entry['id']}'s limitation is not on {page}, which the notes say carries every "
                f"one of them: {limitation[:90]}")


def test_a_document_no_manifest_carries_is_still_quoted_in_full(tmp_path, notes, sweep):
    """§57's extra document has no home at the tag to link, so nothing about it changed."""
    extra = tmp_path / "BLOCKERS.md"
    extra.write_text("Nothing here has met a partner system.\n", encoding="utf-8")
    section = _limitations_section(render(notes, sweep, limitations_extra=extra))
    assert "**`BLOCKERS.md`**\n\n* Nothing here has met a partner system.\n" in section
    assert "`BLOCKERS.md` |" not in section, "the extra document is linked as if it were a manifest"


# ------------------------------------------------------------------------- the length of the body
#
# GitHub refuses a Release body over 125,000 characters, and it does so AFTER the index has taken
# the files: 3.9.0's Release was refused at 133,865 and made by hand. Until 2026-12-25 nothing in
# this repository measured the body. These run in the suite, which is condition 1 of the gate job,
# so a body that outgrows its budget stops a release before anything is uploaded.

#: The budget, in characters. Under half of GitHub's figure, so that a roster can double and a long
#: `RELEASE_NOTES.md` can be written without anybody looking at the limit during a release.
BODY_BUDGET = 60_000

#: What one more adapter may add: a row in each of the three tables.
PER_ADAPTER_BUDGET = 400


def _full_sweep(manifests: pathlib.Path) -> dict:
    """A sweep that covers every manifest and every check the suite declares, as `--all` writes."""
    from synapse_cdm import suite
    return {path.stem: {"adapter": {"id": path.stem}, "result": "NONCONFORMANT",
                        "maturity_eligible": "L5",
                        "checks": {check.letter: {"verdict": "PASS"} for check in suite.CHECKS}}
            for path in manifests.glob("*.json")}


def _published_body(manifests: pathlib.Path, notes_path: pathlib.Path = REPO / "RELEASE_NOTES.md",
                    ) -> str:
    """The body the pipeline would publish: the live prose, the live controls, a whole sweep.

    The two verdict lines are the gate job's outputs and no test can have them, so each is given
    1,000 characters, several times what 3.10.0's were.
    """
    return release_notes.render(
        DECLARED, notes_path=notes_path, manifests_dir=manifests,
        conformance=_full_sweep(manifests), security_path=SECURITY, exceptions_dir=EXCEPTIONS,
        codeql="c" * 1000, pip_audit="p" * 1000)


def _add(manifests: pathlib.Path, source: pathlib.Path, name: str, **adapter) -> None:
    payload = json.loads(source.read_text(encoding="utf-8"))
    payload["adapter"] |= {"id": name, **adapter}
    (manifests / f"{name}.json").write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture
def roster(tmp_path) -> pathlib.Path:
    """A copy of the live manifests that a test may add to."""
    copy = tmp_path / "roster"
    copy.mkdir()
    for path in MANIFESTS.glob("*.json"):
        shutil.copy(path, copy / path.name)
    return copy


def test_this_trees_own_release_body_is_under_the_budget():
    body = _published_body(MANIFESTS)
    assert len(body) < BODY_BUDGET, (
        f"the Release body is {len(body)} characters and the budget is {BODY_BUDGET}. GitHub "
        "refuses one over 125,000 after the files are on the index. Shorten RELEASE_NOTES.md or "
        "the table that grew; the budget is not the thing to move")


def test_twice_todays_roster_is_still_under_the_budget(roster):
    """Every shipped adapter again under a second, longer name, limitations and all."""
    live = sorted(MANIFESTS.glob("*.json"))
    before = len(_published_body(roster))
    for path in live:
        _add(roster, path, f"{path.stem}_second")
    assert len(list(roster.glob("*.json"))) == 2 * len(live)
    after = _published_body(roster)
    assert len(_ROW.findall(_limitations_section(after))) == 2 * len(live), "the doubling is vacuous"
    assert len(after) < BODY_BUDGET, f"{len(after)} characters at {2 * len(live)} adapters"
    assert (after_each := (len(after) - before) / len(live)) <= PER_ADAPTER_BUDGET, (
        f"one more adapter adds {after_each:.0f} characters to the body")


def test_the_length_does_not_depend_on_how_much_an_adapter_admits_to(roster):
    """A budget that a long limitation could break would be a reason to write a short one."""
    source = MANIFESTS / "tak.json"
    before = len(_published_body(roster))
    _add(roster, source, "candid", limitations=[{"id": f"l{n}", "summary": "x" * 5000}
                                                for n in range(400)])
    body = _published_body(roster)
    assert "| `candid` | 400 | " in body and "xxxxx" not in body
    assert len(body) - before <= PER_ADAPTER_BUDGET, "a limitation's text reaches the body"


def test_the_budget_refuses_the_body_that_repeated_every_limitation():
    """The gate can fail: with the texts back in, today's roster is far over the budget."""
    texts = sum(len(f"* {text}\n") for entry in release_notes.known_limitations(MANIFESTS)
                for text in entry["limitations"])
    assert len(_published_body(MANIFESTS)) + texts > BODY_BUDGET


def _notes_of(tmp_path: pathlib.Path, length: int) -> pathlib.Path:
    path = tmp_path / "RELEASE_NOTES.md"
    path.write_text(f"# synapse-cdm {DECLARED}\n\n{'y' * length}\n", encoding="utf-8")
    return path


def test_a_body_github_would_refuse_is_refused_by_the_renderer_at_the_exact_character(tmp_path):
    """`gh release create` answered 3.9.0's with HTTP 422. The limit itself is a body it accepts."""
    room = 125_000 - len(_published_body(MANIFESTS, _notes_of(tmp_path, 0)))
    assert len(_published_body(MANIFESTS, _notes_of(tmp_path, room))) == 125_000
    with pytest.raises(release_notes.NotesRefused) as refusal:
        _published_body(MANIFESTS, _notes_of(tmp_path, room + 1))
    assert "125001 characters" in str(refusal.value) and "125000" in str(refusal.value)


def test_an_oversized_body_exits_non_zero_and_writes_no_file(tmp_path, capsys):
    from synapse_cdm import suite
    out = tmp_path / "notes.md"
    code = suite.main(["release-notes", "--version", DECLARED, "--from",
                       str(_notes_of(tmp_path, 130_000)), "--manifests", str(MANIFESTS),
                       "--security", str(SECURITY), "--exceptions", str(EXCEPTIONS),
                       "--evidence", str(tmp_path / "absent"), "--out", str(out)])
    assert code == 2 and "125000" in capsys.readouterr().err
    assert not out.exists(), "a refused body was left where the next step would publish it"


def test_the_conformance_summary_covers_every_adapter_in_the_sweep(sweep):
    letters, rows = release_notes.conformance_summary(sweep)
    assert letters == ["A", "E"]
    assert [r["id"] for r in rows] == ["pntmap", "tak"]
    assert rows[0]["verdicts"] == {"A": "PASS", "E": "SKIP"}


def test_a_sweep_missing_a_check_reports_a_dash_and_not_a_pass(sweep):
    del sweep["tak"]["checks"]["A"]
    _, rows = release_notes.conformance_summary(sweep)
    assert {r["id"]: r["verdicts"]["A"] for r in rows}["tak"] == "—"


# ------------------------------------------------------------- the quoted prose stays a person's

def test_the_human_prose_is_quoted_and_not_summarised(notes, sweep):
    assert "Prose a person wrote." in render(notes, sweep)


def test_the_quoted_proses_own_headings_are_demoted_under_major_changes(notes, sweep):
    """Embedded unchanged, `RELEASE_NOTES.md`'s H2s become siblings of §52's ten sections."""
    text = render(notes, sweep)
    assert "### A heading of its own" in text
    assert "\n## A heading of its own" not in text


def test_a_hash_at_the_start_of_a_fenced_line_is_not_a_heading(tmp_path, sweep):
    """A shell comment inside a code fence is not a heading and must not be demoted."""
    fenced = tmp_path / "RELEASE_NOTES.md"
    fenced.write_text(f"# synapse-cdm {DECLARED}\n\n```bash\n# a comment, not a heading\n```\n",
                      encoding="utf-8")
    assert "# a comment, not a heading" in render(fenced, sweep)
    assert "## a comment, not a heading" not in render(fenced, sweep)


# ------------------------------------------------------------------------------------- the CLI

def test_the_command_is_reachable_through_the_synapse_entry_point(tmp_path, notes, sweep, capsys):
    """`synapse release-notes …` is what §50's pipeline invokes; the module path is not."""
    from synapse_cdm import suite
    payload = tmp_path / "sweep.json"
    payload.write_text(json.dumps({"adapters": sweep}), encoding="utf-8")
    out = tmp_path / "notes.md"
    code = suite.main(["release-notes", "--version", DECLARED, "--from", str(notes),
                       "--manifests", str(MANIFESTS), "--conformance", str(payload),
                       "--security", str(SECURITY), "--exceptions", str(EXCEPTIONS),
                       "--out", str(out)])
    assert code == 0, capsys.readouterr()
    assert out.is_file() and "## Conformance summary" in out.read_text(encoding="utf-8")


def test_the_cli_exits_non_zero_on_a_refusal(tmp_path, sweep, capsys):
    other = tmp_path / "RELEASE_NOTES.md"
    other.write_text("# synapse-cdm 0.0.1\n\nAbout a different release.\n", encoding="utf-8")
    from synapse_cdm import suite
    code = suite.main(["release-notes", "--version", DECLARED, "--from", str(other),
                       "--manifests", str(MANIFESTS), "--evidence", str(tmp_path / "absent")])
    assert code == 2, "a refusal that exits 0 is a pipeline that publishes the wrong notes"
    assert "0.0.1" in capsys.readouterr().err
