"""Receives SWIM messages over AMQP 1.0 and hands each payload to its `synapse-cdm` adapter."""

from .config import Config, load
from .consumer import Consumer, Summary
from .errors import ConfigRefused, HandoverFailed, LinkFailed, PayloadRefused
from .payloads import Refusal, Result

__version__ = "0.1.0"

__all__ = [
    "Config",
    "ConfigRefused",
    "Consumer",
    "HandoverFailed",
    "LinkFailed",
    "PayloadRefused",
    "Refusal",
    "Result",
    "Summary",
    "load",
]
