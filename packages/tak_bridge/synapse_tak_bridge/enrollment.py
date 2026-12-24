"""TAK Server v2 enrollment with an operator-provided CA and a local encrypted key."""

import base64
import http.client
import json
import os
import subprocess
import tempfile
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from synapse_cdm import times

from .mission import _url
from .outbox import private_directory
from .transport import Credentials

PEM = serialization.Encoding.PEM
NAMES = {
    "O": NameOID.ORGANIZATION_NAME,
    "OU": NameOID.ORGANIZATIONAL_UNIT_NAME,
    "C": NameOID.COUNTRY_NAME,
    "ST": NameOID.STATE_OR_PROVINCE_NAME,
    "L": NameOID.LOCALITY_NAME,
    "DC": NameOID.DOMAIN_COMPONENT,
    "emailAddress": NameOID.EMAIL_ADDRESS,
}


def _subject(config, user):
    text = config.decode("utf-8")
    if "<!DOCTYPE" in text.upper():
        raise ValueError("invalid certificate configuration")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("invalid certificate configuration") from exc
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    entries = root.findall("nameEntries")
    if root.tag != "certificateConfig" or len(entries) != 1 or len(entries[0]) > 32:
        raise ValueError("unexpected certificate configuration")
    parts = [x509.NameAttribute(NameOID.COMMON_NAME, user)]
    for entry in entries[0]:
        name = entry.get("name")
        value = entry.get("value")
        if entry.tag != "nameEntry" or name not in NAMES or not value:
            raise ValueError("unsupported certificate name entry")
        parts.append(x509.NameAttribute(NAMES[name], value))
    return x509.Name(parts)


def _request(server, context, auth, route, body=None):
    conn = http.client.HTTPSConnection(
        server.hostname, server.port or 443, context=context, timeout=30
    )
    try:
        headers = {
            "Authorization": "Basic " + auth,
            "Accept": "application/json" if body else "application/xml",
        }
        if body:
            headers["Content-Type"] = "text/plain"
        conn.request("POST" if body else "GET", "/Marti/api/tls/" + route, body, headers)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"enrollment returned HTTP {response.status}")
        data = response.read(262145)
        if not 0 < len(data) <= 262144:
            raise ValueError("invalid enrollment response length")
        return data
    finally:
        conn.close()


def _certificate(text):
    if not isinstance(text, str):
        raise TypeError("invalid enrollment certificate")
    return x509.load_der_x509_certificate(base64.b64decode("".join(text.split()), validate=True))


def _verify(leaf, chain, issuer, user, key):
    cn = leaf.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    if len(cn) != 1 or cn[0].value != user or leaf.public_key() != key.public_key():
        raise ValueError("certificate does not match the requested identity or local key")
    try:
        if leaf.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:
            raise ValueError("refusing a CA certificate as a client identity")
    except x509.ExtensionNotFound:
        pass
    # -trusted excludes system roots. The reply may contain intermediates, never new trust anchors.
    with tempfile.TemporaryDirectory() as d:
        cmd = ["openssl", "verify", "-purpose", "sslclient", "-trusted", str(issuer)]
        if chain:
            path = Path(d) / "chain.pem"
            path.write_bytes(chain)
            cmd.extend(["-untrusted", str(path)])
        result = subprocess.run(
            cmd, input=leaf.public_bytes(PEM), timeout=10, capture_output=True, check=False
        )
        if result.returncode:
            raise ValueError("client certificate validation failed against configured issuer")


def enroll(server, directory, uid, ca, *, issuer=None, renew_before=7):
    target = _url(server)
    if target.path not in ("", "/") or target.query or not uid or not 0 <= renew_before <= 3650:
        raise ValueError("use an HTTPS enrollment origin, UID and valid renewal window")
    user = os.environ.get("TAK_USERNAME", "")
    password = os.environ.get("TAK_PASSWORD", "")
    secret = os.environ.get("TAK_KEY_PASSWORD", "")
    if not user or ":" in user or not password or not secret:
        raise ValueError("set TAK_USERNAME, TAK_PASSWORD and TAK_KEY_PASSWORD")
    root = private_directory(directory)
    path = root / "client.pem"
    profile = root / "profile.json"
    if profile.is_symlink() or path.is_symlink():
        raise ValueError("refusing enrollment symlinks")
    binding = [target.hostname, target.port or 443, uid, user]
    if not profile.exists():
        if path.exists():
            raise ValueError("refusing to replace an unmanaged certificate")
        with profile.open("x") as stream:
            json.dump(binding, stream)
    if json.loads(profile.read_bytes()) != binding:
        raise ValueError("enrollment directory belongs to another profile")
    issuer = issuer or ca
    context = Credentials(ca).context()
    old = []
    if path.exists():
        data = path.read_bytes()
        old = x509.load_pem_x509_certificates(data)
        key = serialization.load_pem_private_key(data, password=secret.encode())
        if not old or old[0].public_key() != key.public_key():
            raise ValueError("inconsistent local identity")
        if old[0].not_valid_after_utc > times.utc_now() + timedelta(days=renew_before):
            _verify(old[0], b"".join(c.public_bytes(PEM) for c in old[1:]), issuer, user, key)
            return {"status": "current", "expires": times.render(old[0].not_valid_after_utc)}
    auth = base64.b64encode(f"{user}:{password}".encode()).decode()
    config = _request(target, context, auth, "config")
    subject = _subject(config, user)
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    csr = x509.CertificateSigningRequestBuilder().subject_name(subject).sign(key, hashes.SHA256())
    request = base64.b64encode(csr.public_bytes(serialization.Encoding.DER))
    route = "signClient/v2?" + urlencode({"clientUid": uid, "version": "2"})
    result = json.loads(_request(target, context, auth, route, request))
    if not isinstance(result, dict) or "signedCert" not in result or len(result) > 12:
        raise ValueError("invalid enrollment reply")
    leaf = _certificate(result["signedCert"])
    intermediates = []
    for i in range(len(result) - 1):
        cert = _certificate(result.get(f"ca{i}"))
        if cert.subject != cert.issuer and cert != leaf:
            intermediates.append(cert)
    chain = b"".join(c.public_bytes(PEM) for c in intermediates)
    _verify(leaf, chain, issuer, user, key)
    if old and leaf.not_valid_after_utc <= old[0].not_valid_after_utc:
        raise ValueError("renewal did not extend certificate lifetime")
    encrypted = key.private_bytes(
        PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.BestAvailableEncryption(secret.encode()),
    )
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(leaf.public_bytes(PEM) + chain + encrypted)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        Credentials(ca, str(tmp), password=secret).context()
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return {"status": "enrolled", "expires": times.render(leaf.not_valid_after_utc)}
