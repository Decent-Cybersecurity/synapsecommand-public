"""Shared by the test modules: the CDM's own fixtures, and one run of the bridge."""

from pathlib import Path

import synapse_cdm
from synapse_swim_bridge import Consumer
from synapse_swim_bridge.config import parse

FIXTURES = Path(synapse_cdm.__file__).parent / "fixtures"
AIXM = (FIXTURES / "aixm511/airport_runway_navaid.xml").read_bytes()
NOTAM = (FIXTURES / "aixm511/dnotam/atsa_act_baseline_and_activation.xml").read_bytes()
IWXXM = (FIXTURES / "iwxxm/metar_bulletin.xml").read_bytes()


def receive(document, handover=None, *, environ=None, **limits):
    """Run the bridge to the end of `limits`, and return its records. A test never hangs."""
    limits.setdefault("max_seconds", 30)
    records = []
    config = parse(document, environ=environ or {})
    Consumer(config).run(handover or records.append, **limits)
    return records
