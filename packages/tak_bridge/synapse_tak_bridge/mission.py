"""Explicit HTTPS transfers and portable mission packages. No automatic extraction."""

import hashlib
import http.client
import io
import re
import stat
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from .wire import MAX_SIZE, parse

MAX_BYTES = 32 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
MAX_FILES = 256
MANIFEST = "MANIFEST/manifest.xml"


def _name(path):
    if (
        not path
        or "\\" in path
        or ":" in path
        or any(p in ("", ".", "..") for p in path.split("/"))
        or any(ord(c) < 32 for c in path)
    ):
        raise ValueError("invalid package member path")
    return path


def check_offer(fields):
    if not all(
        fields.get(key)
        for key in (
            "senderUrl",
            "filename",
            "sha256",
            "sizeInBytes",
            "senderUid",
            "senderCallsign",
            "name",
        )
    ):
        raise ValueError("incomplete transfer offer")
    if "/" in _name(fields["filename"]) or not re.fullmatch("[0-9a-fA-F]{64}", fields["sha256"]):
        raise ValueError("invalid filename or digest")
    if not 0 < int(fields["sizeInBytes"]) <= MAX_BYTES:
        raise ValueError("invalid offer size")
    _url(fields["senderUrl"])


def _url(value):
    u = urlsplit(value)
    if (
        u.scheme != "https"
        or not u.hostname
        or u.username is not None
        or u.password is not None
        or u.fragment
        or "\\" in value
    ):
        raise ValueError("only HTTPS server URLs without credentials are allowed")
    return u


def bounded_read(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("file exceeds transfer size limit or is empty")
    return data


def pack(name, paths):
    if not name.strip() or not 1 <= len(paths) <= MAX_FILES:
        raise ValueError("supply a package name and 1–256 files")
    manifest = ET.Element("MissionPackageManifest", version="2")
    config = ET.SubElement(manifest, "Configuration")
    ET.SubElement(config, "Parameter", name="uid", value=str(uuid.uuid4()))
    ET.SubElement(config, "Parameter", name="name", value=name)
    contents = ET.SubElement(manifest, "Contents")
    result = io.BytesIO()
    total = 0
    with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as archive:
        for index, path in enumerate(map(Path, paths)):
            data = bounded_read(path)
            total += len(data)
            if total > MAX_EXPANDED or result.tell() > MAX_BYTES:
                raise ValueError("package size limit exceeded")
            key = _name(f"files/{index}/{path.name}")
            item = ET.SubElement(contents, "Content", zipEntry=key, ignore="false")
            if path.suffix.lower() == ".cot":
                event = parse(data)
                if not event.get("uid"):
                    raise ValueError("CoT package entry needs a UID")
                ET.SubElement(item, "Parameter", name="uid", value=event.get("uid"))
                ET.SubElement(item, "Parameter", name="isCoT", value="true")
            archive.writestr(key, data)
        archive.writestr(MANIFEST, ET.tostring(manifest, encoding="utf-8", xml_declaration=True))
    data = result.getvalue()
    inspect(data)
    return data


def inspect(data):
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("invalid package size")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set()
        total = 0
        members = archive.infolist()
        if len(members) > MAX_FILES + 1:
            raise ValueError("too many files")
        for member in members:
            name = _name(member.filename.rstrip("/") if member.is_dir() else member.filename)
            total += member.file_size
            if (
                name in names
                or total > MAX_EXPANDED
                or stat.S_ISLNK(member.external_attr >> 16)
                or member.flag_bits & 1
                or member.orig_filename != member.filename
            ):
                raise ValueError("invalid archive member or expanded size")
            if not member.is_dir():
                names.add(name)
        if MANIFEST not in names or archive.getinfo(MANIFEST).file_size > MAX_SIZE:
            raise ValueError("missing or oversized manifest")
        root = parse(archive.read(MANIFEST), "MissionPackageManifest")
        config = {p.get("name"): p.get("value") for p in root.findall("./Configuration/Parameter")}
        if root.get("version") != "2" or not config.get("uid") or not config.get("name"):
            raise ValueError("invalid manifest metadata")
        entries = [_name(e.get("zipEntry")) for e in root.findall("./Contents/Content")]
        if not entries or set(entries) != names - {MANIFEST} or len(set(entries)) != len(entries):
            raise ValueError("package contents do not match manifest")
        if archive.testzip() is not None:
            raise ValueError("corrupt archive member")
        return {
            "uid": config["uid"],
            "name": config["name"],
            "files": entries,
            "size": len(data),
            "digest": hashlib.sha256(data).hexdigest(),
        }


class Marti:
    """No redirects. The configured HTTPS origin is the only network authority."""

    def __init__(self, server, credentials):
        self.server = _url(server)
        if self.server.path not in ("", "/") or self.server.query:
            raise ValueError("specify the TAK HTTPS origin without a path")
        self.credentials = credentials

    def _path(self, url):
        u = _url(url)
        if (
            (u.hostname, u.port or 443) != (self.server.hostname, self.server.port or 443)
            or not u.path.startswith("/Marti/")
            or ".." in u.path.split("/")
        ):
            raise ValueError("transfer URL outside configured Marti server")
        return u.path + ("?" + u.query if u.query else "")

    def _request(self, method, path, body=None, headers=None, limit=8192):
        connection = http.client.HTTPSConnection(
            self.server.hostname,
            self.server.port or 443,
            context=self.credentials.context(),
            timeout=30,
        )
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            if response.status not in (200, 201):
                raise ValueError(f"Marti returned HTTP {response.status}")
            result = response.read(limit + 1)
            if len(result) > limit:
                raise ValueError("oversized Marti response")
            return result
        finally:
            connection.close()

    def upload(self, path, creator):
        data = bounded_read(path)
        summary = inspect(data)
        name = Path(path).name
        if not re.fullmatch(r"[a-zA-Z0-9_. -]+", name):
            raise ValueError("use a simple ZIP filename")
        boundary = uuid.uuid4().hex
        pre = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="assetfile"; '
            f'filename="{name}"\r\nContent-Type: application/x-zip-compressed\r\n\r\n'
        )
        query = urlencode({"hash": summary["digest"], "filename": name, "creatorUid": creator})
        response = self._request(
            "POST",
            "/Marti/sync/missionupload?" + query,
            pre.encode() + data + f"\r\n--{boundary}--\r\n".encode(),
            {"Content-Type": "multipart/form-data; boundary=" + boundary},
        )
        url = response.decode().strip()
        self._path(url)
        return {"url": url, "filename": name, "digest": summary["digest"], "size": len(data)}

    def download(self, url, digest, size):
        if not 0 < size <= MAX_BYTES or not re.fullmatch("[0-9a-fA-F]{64}", digest):
            raise ValueError("invalid expected size or digest")
        data = self._request("GET", self._path(url), limit=size)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest.lower():
            raise ValueError("package size or digest mismatch")
        inspect(data)
        return data
