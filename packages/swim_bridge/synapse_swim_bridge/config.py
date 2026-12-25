"""The configuration: one JSON file, every key named, nothing guessed and no secret in it."""

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .errors import ConfigRefused
from .payloads import PAYLOADS

MECHANISMS = ("ANONYMOUS", "PLAIN")
AS_OF = ("refuse", "receipt")
MAX_CONFIG_BYTES = 64 * 1024
MAX_MESSAGE_BYTES = 16 * 1024 * 1024
#: Name to default, minimum and maximum. The largest message is the size both adapters accept.
LIMITS = {
    "max_message_bytes": (MAX_MESSAGE_BYTES, 1024, MAX_MESSAGE_BYTES),
    "queue_depth": (10, 1, 1000),
    "connect_seconds": (30, 1, 300),
    "delivery_seconds": (60, 1, 600),
    "idle_seconds": (120, 2, 3600),
}


@dataclass(frozen=True)
class Tls:
    ca_file: str
    crl_file: str
    cert_file: str
    key_file: str
    key_password: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Sasl:
    mechanism: str
    username: str | None = None
    password: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Source:
    """The queue or topic, and the payload its interface definition states.

    `payload` names the one kind the address carries. `payload_by_content_type` maps each exact
    content-type value to a kind, for an address that carries several.
    """

    address: str
    payload: str | None = None
    payload_by_content_type: dict[str, str] | None = None


@dataclass(frozen=True)
class Limits:
    max_message_bytes: int
    queue_depth: int
    connect_seconds: int
    delivery_seconds: int
    idle_seconds: int


@dataclass(frozen=True)
class Config:
    host: str
    port: int
    container_id: str
    tls: Tls
    sasl: Sasl
    source: Source
    synthetic: bool
    aixm_as_of: str
    limits: Limits


def _refuse(text: str):
    raise ConfigRefused("config-refused", text)


def _table(value, name: str, required: tuple, optional: tuple = ()) -> dict:
    if not isinstance(value, dict):
        _refuse(f"{name} is not an object")
    if missing := sorted(set(required) - set(value)):
        _refuse(f"{name} has no {', '.join(missing)}")
    if unknown := sorted(set(value) - set(required) - set(optional)):
        _refuse(f"{name} has a key this version does not know: {', '.join(unknown)}")
    return value


def _text(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        _refuse(f"{name} is not a non-empty printable string")
    return value


def _secret(value, name: str, environ) -> str:
    """The value of the environment variable the configuration names. Never echoed."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", _text(value, name)):
        _refuse(f"{name} is not the name of an environment variable")
    secret = environ.get(value, "")
    if not secret or "\0" in secret:
        _refuse(f"the environment variable {name} names is not set, or holds a NUL character")
    return secret


def _tls(value, base: Path, environ) -> Tls:
    files = ("ca_file", "crl_file", "cert_file", "key_file")
    table = _table(value, "tls", files, ("key_password_env",))
    paths = {}
    for name in files:
        path = base / _text(table[name], f"tls.{name}")
        if not path.is_file():
            _refuse(f"tls.{name} does not name a file")
        paths[name] = str(path)
    password = None
    if "key_password_env" in table:
        password = _secret(table["key_password_env"], "tls.key_password_env", environ)
    return Tls(**paths, key_password=password)


def _sasl(value, environ) -> Sasl:
    if not isinstance(value, dict) or value.get("mechanism") not in MECHANISMS:
        _refuse(
            "sasl.mechanism is not ANONYMOUS or PLAIN, the two SWIM-TIYP-0037 pairs with mutual TLS"
        )
    if value["mechanism"] == "ANONYMOUS":
        _table(value, "sasl", ("mechanism",))
        return Sasl("ANONYMOUS")
    table = _table(value, "sasl", ("mechanism", "username", "password_env"))
    return Sasl(
        "PLAIN",
        _text(table["username"], "sasl.username"),
        _secret(table["password_env"], "sasl.password_env", environ),
    )


def _kind(value, name: str) -> str:
    if not isinstance(value, str) or value not in PAYLOADS:
        _refuse(f"{name} is not a payload this version reads: {', '.join(PAYLOADS)}")
    return value


def _source(value) -> Source:
    table = _table(value, "source", ("address",), ("payload", "payload_by_content_type"))
    address = _text(table["address"], "source.address")
    if ("payload" in table) == ("payload_by_content_type" in table):
        _refuse("source states exactly one of payload and payload_by_content_type")
    if "payload" in table:
        return Source(address, payload=_kind(table["payload"], "source.payload"))
    mapping = table["payload_by_content_type"]
    if not isinstance(mapping, dict) or not mapping:
        _refuse("source.payload_by_content_type is not a non-empty object")
    for content_type, kind in mapping.items():
        _text(content_type, "a content type in source.payload_by_content_type")
        _kind(kind, "a payload in source.payload_by_content_type")
    return Source(address, payload_by_content_type=dict(mapping))


def _limits(value) -> Limits:
    table = _table(value, "limits", (), tuple(LIMITS))
    values = {}
    for name, (default, low, high) in LIMITS.items():
        number = table.get(name, default)
        if type(number) is not int or not low <= number <= high:
            _refuse(f"limits.{name} is not a whole number from {low} to {high}")
        values[name] = number
    return Limits(**values)


def parse(document, base: Path = Path("."), environ=os.environ) -> Config:
    """A checked configuration. Relative file names are read from `base`."""
    table = _table(
        document,
        "the configuration",
        ("broker", "tls", "sasl", "source", "synthetic"),
        ("aixm_as_of", "limits"),
    )
    broker = _table(table["broker"], "broker", ("host",), ("port", "container_id"))
    host = _text(broker["host"], "broker.host")
    if not re.fullmatch(r"[A-Za-z0-9:]([A-Za-z0-9.:-]*[A-Za-z0-9])?", host):
        _refuse("broker.host is not a host name or an IP address")
    port = broker.get("port", 5671)
    if type(port) is not int or not 1 <= port <= 65535:
        _refuse("broker.port is not a port number")
    if type(table["synthetic"]) is not bool:
        _refuse("synthetic is not true or false: say whether this source carries exercise data")
    as_of = table.get("aixm_as_of", "refuse")
    if as_of not in AS_OF:
        _refuse("aixm_as_of is not refuse or receipt")
    return Config(
        host=host,
        port=port,
        container_id=_text(broker.get("container_id", "synapse-swim-bridge"), "container_id"),
        tls=_tls(table["tls"], base, environ),
        sasl=_sasl(table["sasl"], environ),
        source=_source(table["source"]),
        synthetic=table["synthetic"],
        aixm_as_of=as_of,
        limits=_limits(table.get("limits", {})),
    )


def _once(pairs: list) -> dict:
    table = dict(pairs)
    if len(table) != len(pairs):
        _refuse("a key is written twice")
    return table


def load(path: str | Path, environ=os.environ) -> Config:
    """Read the file. Relative names in it are read from the directory that holds it."""
    path = Path(path)
    try:
        with path.open("rb") as file:
            octets = file.read(MAX_CONFIG_BYTES + 1)
    except OSError as exc:
        raise ConfigRefused("config-refused", f"the file cannot be read: {exc.strerror}") from None
    if len(octets) > MAX_CONFIG_BYTES:
        _refuse(f"the file is larger than {MAX_CONFIG_BYTES} bytes")
    try:
        document = json.loads(octets, object_pairs_hook=_once)
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
        raise ConfigRefused("config-refused", "the file is not JSON") from None
    return parse(document, path.parent, environ)
