"""The package's own files agree with each other: locks, licences, pins, README and workflow."""

import importlib.metadata
import json
import re
import tomllib
from pathlib import Path

import release_sbom
import synapse_swim_bridge
from synapse_cdm.adapter import Adapter
from synapse_swim_bridge import config

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = ROOT.parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
README = (ROOT / "README.md").read_text("utf-8")
WORKFLOW = (REPOSITORY / ".github/workflows/swim-bridge.yml").read_text("utf-8")


def test_the_licence_files_are_the_repositorys_own():
    for name in ("LICENSE", "NOTICE"):
        assert (ROOT / name).read_bytes() == (REPOSITORY / name).read_bytes()


def test_the_dependencies_are_the_cdm_floor_and_one_exact_library():
    assert PROJECT["dependencies"] == ["synapse-cdm>=3.10.0,<4", "python-qpid-proton==0.41.1"]
    locked = {entry["name"]: entry["version"] for entry in release_sbom.read_lock("runtime.lock")}
    assert (locked["synapse-cdm"], locked["python-qpid-proton"]) == ("3.10.0", "0.41.1")
    tested = {entry["name"]: entry["version"] for entry in release_sbom.read_lock("test.lock")}
    assert locked.items() <= tested.items()


def test_the_sbom_is_what_the_lock_gives():
    assert release_sbom.OUTPUT.read_bytes() == release_sbom.sbom()


def test_every_licence_is_the_one_the_installed_distribution_declares():
    entries = {entry["name"] for entry in release_sbom.read_lock("runtime.lock")}
    assert entries == set(release_sbom.LICENCES)
    for name, licence in release_sbom.LICENCES.items():
        assert importlib.metadata.metadata(name)["License-Expression"] == licence, name
    table = (ROOT / "licences/README.md").read_text("utf-8")
    versions = {entry["name"]: entry["version"] for entry in release_sbom.read_lock("runtime.lock")}
    for name in ("python-qpid-proton", "cffi", "pycparser", "synapse-cdm"):
        assert f"| {name} | {versions[name]} | {release_sbom.LICENCES[name]} |" in table


def test_the_pin_record_names_the_edition_and_every_requirement_the_readme_cites():
    pins = json.loads((ROOT / "synapse_swim_bridge/pins.json").read_text("utf-8"))
    specification = pins["specification"]
    assert (specification["reference"], specification["edition"]) == ("EUROCONTROL-SPEC-170", "1.1")
    for document in (specification, *pins["also_read"]):
        assert re.fullmatch("[0-9a-f]{64}", document["sha256"]) and document["bytes"] > 0
        assert document["source"].startswith("https://")
    pinned = {requirement["id"] for requirement in pins["requirements"]}
    # 0002 and 0003 are the conformance statements the README says were not assessed.
    cited = set(re.findall(r"SWIM-TIYP-\d{4}", README)) - {"SWIM-TIYP-0002", "SWIM-TIYP-0003"}
    assert cited == pinned


def test_no_document_or_key_is_in_the_package():
    suffixes = {path.suffix for path in ROOT.rglob("*") if path.is_file()}
    assert not suffixes & {".pdf", ".pem", ".crl", ".key", ".crt", ".der", ".p12", ".xsd"}


def test_the_readme_example_is_a_configuration(document):
    example = json.loads(README.split("```json\n", 1)[1].split("```", 1)[0])
    example["tls"] = document()["tls"]
    parsed = config.parse(example, environ={})
    assert parsed.source.payload == "digital-notam"
    for name, (default, low, high) in config.LIMITS.items():
        row = next(line for line in README.splitlines() if line.startswith(f"| `{name}`"))
        assert f"| {default} | {low} to {high}" in row


def test_every_test_the_readme_names_exists():
    named = set(re.findall(r"`(test_\w+)`", README))
    sources = "".join(path.read_text("utf-8") for path in (ROOT / "tests").glob("test_*.py"))
    assert named and all(f"def {name}(" in sources for name in named)


def test_every_refusal_code_the_readme_names_exists():
    table = README.split("## What happens to a message", 1)[1].split("- **Rejected**", 1)[0]
    codes = set(re.findall(r"`([a-z]+(?:-[a-z]+)+)`", table))
    sources = "".join(path.read_text("utf-8") for path in (ROOT / "synapse_swim_bridge").glob("*.py"))
    assert len(codes) == 7 and all(f'"{code}"' in sources for code in codes)


def test_the_workflow_runs_the_readmes_commands_on_every_declared_version():
    blocks = README.split("## Test", 1)[1].split("```sh\n")[1:3]
    commands = [line for block in blocks for line in block.split("```", 1)[0].splitlines()]
    assert len(commands) == 5
    lines = [line.strip().removeprefix("run: ") for line in WORKFLOW.splitlines()]
    assert [lines.index(command) for command in commands] == sorted(map(lines.index, commands))
    declared = [
        name.rsplit(" ", 1)[1]
        for name in PROJECT["classifiers"]
        if re.fullmatch(r"Programming Language :: Python :: 3\.\d+", name)
    ]
    assert f"python: {declared}" in WORKFLOW
    code = "\n".join(line for line in WORKFLOW.splitlines() if not line.lstrip().startswith("#"))
    assert "permissions:\n  contents: read\n" in code
    assert not re.search(r"pull_request|schedule|workflow_dispatch|secrets\.", code)
    assert all(re.search(r"@[0-9a-f]{40}", use) for use in re.findall(r"uses: .*", code))


def test_the_bridge_registers_no_adapter():
    found, waiting = [], [Adapter]
    while waiting:
        found.append(waiting.pop())
        waiting += found[-1].__subclasses__()
    modules = {adapter.__module__ for adapter in found}
    assert "synapse_cdm.adapters.iwxxm" in modules
    assert not [name for name in modules if name.startswith("synapse_swim_bridge")]
    assert set(PROJECT["scripts"]) == {"synapse-swim-bridge"}
    assert synapse_swim_bridge.__version__ == "0.1.0"
