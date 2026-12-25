"""Writes locks/sbom.cdx.json (CycloneDX 1.6 JSON) from locks/runtime.lock.

    python tests/release_sbom.py            (from packages/swim_bridge: write the file)
    python tests/release_sbom.py --check    (exit 1 when the file is not what the lock gives)

The document carries no time stamp and no serial number, so the same lock always gives the same
bytes, and no digest of a build: this package is not published as a file.
"""

import json
import re
import sys
from pathlib import Path

from synapse_swim_bridge import __version__

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "locks" / "sbom.cdx.json"

#: The licence each locked distribution declares in its own metadata, by SPDX expression.
#: `test_package.py` compares every one with the installed distribution.
LICENCES = {
    "annotated-types": "MIT",
    "attrs": "MIT",
    "cffi": "MIT-0",
    "jsonschema": "MIT",
    "jsonschema-specifications": "MIT",
    "pycparser": "BSD-3-Clause",
    "pydantic": "MIT",
    "pydantic-core": "MIT",
    "python-qpid-proton": "Apache-2.0",
    "referencing": "MIT",
    "rpds-py": "MIT",
    "synapse-cdm": "Apache-2.0",
    "typing-extensions": "PSF-2.0",
    "typing-inspection": "MIT",
}
REQUIREMENT = re.compile(r"([a-z0-9-]+)==([^ ;\\]+)(?: ; ([^\\]+?))? \\")
DIGEST = re.compile(r"    --hash=sha256:([0-9a-f]{64})(?: \\)?")


def read_lock(name: str) -> list[dict]:
    """The pinned requirements of a lock, in file order. Any other line is refused."""
    entries: list[dict] = []
    for line in (ROOT / "locks" / name).read_text("utf-8").splitlines():
        if line.lstrip().startswith("#"):
            continue
        if found := REQUIREMENT.fullmatch(line):
            package, version, marker = found.groups()
            entries.append({"name": package, "version": version, "marker": marker, "sha256": []})
        elif found := DIGEST.fullmatch(line):
            entries[-1]["sha256"].append(found[1])
        else:
            raise ValueError(f"{name}: unexpected line {line!r}")
    if not all(entry["sha256"] for entry in entries):
        raise ValueError(f"{name}: a requirement has no digest")
    return entries


def sbom() -> bytes:
    components = []
    for entry in read_lock("runtime.lock"):
        purl = f"pkg:pypi/{entry['name']}@{entry['version']}"
        component = {
            "type": "library",
            "bom-ref": purl,
            "name": entry["name"],
            "version": entry["version"],
            "purl": purl,
            "licenses": [{"expression": LICENCES[entry["name"]]}],
            "hashes": [{"alg": "SHA-256", "content": digest} for digest in entry["sha256"]],
        }
        if entry["marker"]:
            marker = {"name": "synapse-swim-bridge:marker", "value": entry["marker"]}
            component["properties"] = [marker]
        components.append(component)
    purl = f"pkg:pypi/synapse-swim-bridge@{__version__}"
    document = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "bom-ref": purl,
                "name": "synapse-swim-bridge",
                "version": __version__,
                "licenses": [{"expression": "Apache-2.0"}],
            }
        },
        "components": components,
    }
    return (json.dumps(document, indent=2) + "\n").encode("ascii")


def main(argv: list[str]) -> int:
    if argv == ["--check"]:
        return 0 if OUTPUT.read_bytes() == sbom() else 1
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    OUTPUT.write_bytes(sbom())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
