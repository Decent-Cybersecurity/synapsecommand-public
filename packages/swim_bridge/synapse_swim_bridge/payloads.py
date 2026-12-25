"""From a received message to CDM objects: the configured adapter, and the payload unchanged."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from synapse_cdm import times
from synapse_cdm.adapter import Adapter
from synapse_cdm.adapters.aixm511 import Aixm511Adapter
from synapse_cdm.adapters.geojson import AsOf
from synapse_cdm.adapters.iwxxm import IwxxmAdapter

from .errors import PayloadRefused
from .message import Message, read

#: The payloads version 0.1.0 reads, and the adapter of each. The configuration names one of
#: these; the payload itself is never looked at to choose.
PAYLOADS: dict[str, type[Adapter]] = {
    "aixm-5.1.1": Aixm511Adapter,
    "digital-notam": Aixm511Adapter,
    "iwxxm": IwxxmAdapter,
}
AS_OF_BASIS = "the instant synapse-swim-bridge received the message, chosen by its configuration"
MAX_DETAIL = 500


@dataclass(frozen=True)
class Result:
    """A payload an adapter read. An empty `objects` means the payload carries nothing."""

    payload: str
    adapter: str
    adapter_version: str
    objects: tuple
    provenance: dict

    def record(self) -> dict[str, Any]:
        return {
            "outcome": "translated",
            "payload": self.payload,
            "adapter": {"id": self.adapter, "version": self.adapter_version},
            "provenance": self.provenance,
            "objects": [obj.model_dump(mode="json") for obj in self.objects],
        }


@dataclass(frozen=True)
class Refusal:
    """A message this bridge could not translate. `detail` is the adapter's own message."""

    code: str
    text: str
    detail: str | None
    provenance: dict

    def record(self) -> dict[str, Any]:
        return {
            "outcome": "refused",
            "code": self.code,
            "text": self.text,
            "detail": self.detail,
            "provenance": self.provenance,
        }


def select(source, message: Message) -> str:
    """The configured payload kind, or a refusal that names what has no adapter."""
    if source.payload is not None:
        return source.payload
    kind = source.payload_by_content_type.get(message.content_type)
    if kind is None:
        stated = (
            "no content-type"
            if message.content_type is None
            else f"content-type {message.content_type[:200]!r}"
        )
        raise PayloadRefused(
            "no-adapter-configured",
            f"no adapter is configured for {stated} on source {source.address!r}",
        )
    return kind


def provenance(config, received_at: datetime, octets: int | None, settled: bool) -> dict:
    """What the bridge itself knows about a message before it reads it."""
    return {
        "transport": "AMQP 1.0 over TLS",
        "broker": f"{config.host}:{config.port}",
        "source_address": config.source.address,
        "received_at": times.render(received_at),
        "settled_by_sender": settled,
        "message_bytes": octets,
        "message_properties": None,
        "payload_bytes": None,
        "payload_sha256": None,
    }


def translate(
    config,
    octets: bytes,
    clock: Callable[[], datetime] = times.utc_now,
    settled: bool = False,
) -> Result | Refusal:
    """One complete AMQP message in, one record out. A payload never raises past this call."""
    received_at = clock()
    known = provenance(config, received_at, len(octets), settled)
    try:
        message = read(octets)
        known["message_properties"] = message.properties()
        known["payload_bytes"] = len(message.payload)
        known["payload_sha256"] = hashlib.sha256(message.payload).hexdigest()
        if message.content_encoding is not None:
            raise PayloadRefused(
                "content-encoding-unsupported",
                f"the payload states content-encoding {message.content_encoding[:200]!r}, "
                "and this version hands payloads over without decoding them",
            )
        kind = select(config.source, message)
    except PayloadRefused as exc:
        return Refusal(exc.code, exc.text, None, known)
    adapter = _adapter(config, PAYLOADS[kind], received_at)
    try:
        objects = tuple(adapter.to_cdm(message.payload))
    except MemoryError:
        raise
    except Exception as exc:  # whatever an adapter raises, this one payload is refused
        return Refusal(
            "adapter-refused",
            f"the adapter {adapter.name} refused the payload configured as {kind}",
            f"{type(exc).__name__}: {exc}"[:MAX_DETAIL],
            known,
        )
    return Result(kind, adapter.name, adapter.version, objects, known)


def _adapter(config, adapter: type[Adapter], received_at: datetime) -> Adapter:
    options = {}
    if adapter is Aixm511Adapter and config.aixm_as_of == "receipt":
        options["as_of"] = AsOf(received_at, AS_OF_BASIS)
    return adapter(lambda: received_at, synthetic=config.synthetic, **options)
