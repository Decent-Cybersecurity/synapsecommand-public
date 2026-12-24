"""Local HTTPS enrollment authority. No deployed CA, accounts or devices are used."""

import base64
import json
import ssl
import threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from synapse_cdm import times

from synapse_tak_bridge import cli

pytest.importorskip("cryptography")
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from synapse_tak_bridge import enrollment
from synapse_tak_bridge.transport import Credentials


@pytest.fixture
def authority(certificates, tmp_path, monkeypatch):
    ctx, creds = certificates
    ctx.verify_mode = ssl.CERT_NONE
    ca = x509.load_pem_x509_certificate(Path(creds.ca).read_bytes())
    ca_key = serialization.load_pem_private_key((tmp_path / "ca.key").read_bytes(), password=None)
    monkeypatch.setenv("TAK_USERNAME", "demo")
    monkeypatch.setenv("TAK_PASSWORD", "temporary")
    monkeypatch.setenv("TAK_KEY_PASSWORD", "temporary-key-secret")
    issued = []
    mode = {"error": None, "days": 2}

    class Authority(BaseHTTPRequestHandler):
        def reply(self, data):
            if (
                self.headers.get("Authorization")
                != "Basic " + base64.b64encode(b"demo:temporary").decode()
            ):
                self.send_error(401)
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path != "/Marti/api/tls/config":
                self.send_error(404)
                return
            if mode["error"] == "redirect":
                self.send_response(302)
                self.send_header("Location", "/other")
                self.end_headers()
                return
            self.reply(
                b'<certificateConfig xmlns="com.bbn.marti.config"><nameEntries>'
                b'<nameEntry name="O" value="Test"/></nameEntries></certificateConfig>'
            )

        def do_POST(self):
            if self.path != "/Marti/api/tls/signClient/v2?clientUid=client-1&version=2":
                self.send_error(404)
                return
            body = self.rfile.read(int(self.headers["Content-Length"]))
            csr = x509.load_der_x509_csr(base64.b64decode(body, validate=True))
            assert csr.is_signature_valid
            assert csr.subject.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)[0].value == "Test"
            subject = csr.subject
            if mode["error"] == "cn":
                subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "different")])
            pub = ca_key.public_key() if mode["error"] == "key" else csr.public_key()
            now = times.utc_now()
            leaf = (
                x509.CertificateBuilder()
                .subject_name(subject)
                .issuer_name(ca.subject)
                .public_key(pub)
                .serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(minutes=1))
                .not_valid_after(now + timedelta(days=mode["days"]))
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(
                    x509.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()),
                    critical=False,
                )
                .add_extension(
                    x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]), critical=False
                )
                .sign(ca_key, hashes.SHA256())
            )
            issued.append(leaf)

            def encode(cert):
                return base64.encodebytes(cert.public_bytes(serialization.Encoding.DER)).decode()

            self.reply(json.dumps({"signedCert": encode(leaf), "ca0": encode(ca)}).encode())

    with HTTPServer(("127.0.0.1", 0), Authority) as httpd:
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield (
                (
                    f"https://127.0.0.1:{httpd.server_port}",
                    tmp_path / "identity",
                    "client-1",
                    creds.ca,
                ),
                mode,
                issued,
            )
        finally:
            httpd.shutdown()
            thread.join()


def test_automated_enrollment_and_renewal(authority, capsys):
    args, mode, issued = authority
    url, folder, uid, ca = args
    assert cli.main(["enroll", url, str(folder), "--uid", uid, "--ca", ca]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "enrolled"
    data = (folder / "client.pem").read_bytes()
    assert b"BEGIN ENCRYPTED PRIVATE KEY" in data
    assert b"temporary-key-secret" not in data
    assert enrollment.enroll(*args, renew_before=1)["status"] == "current"
    assert len(issued) == 1
    mode["days"] = 30
    assert enrollment.enroll(*args)["status"] == "enrolled"
    assert len(issued) == 2 and issued[1].public_key() != issued[0].public_key()
    assert enrollment.enroll(*args)["status"] == "current"
    Credentials(ca, str(folder / "client.pem"), password="temporary-key-secret").context()
    with pytest.raises(ValueError, match="another profile"):
        enrollment.enroll(url, folder, "other", ca)


def test_failed_renewal_keeps_the_current_key(authority, monkeypatch):
    args, mode, _ = authority
    path = args[1] / "client.pem"
    enrollment.enroll(*args)
    original = path.read_bytes()
    for reason in ("redirect", "key", "cn"):
        mode["error"] = reason
        with pytest.raises(ValueError, match="HTTP 302|does not match"):
            enrollment.enroll(*args)
        assert path.read_bytes() == original
    mode.update(error=None, days=30)
    with pytest.raises(ValueError, match="validation failed"):
        enrollment.enroll(*args, issuer=str(path.parent.parent / "leaf.pem"))
    assert path.read_bytes() == original
    mode.update(error=None, days=1)
    with pytest.raises(ValueError, match="extend"):
        enrollment.enroll(*args)
    monkeypatch.setenv("TAK_PASSWORD", "incorrect")
    with pytest.raises(ValueError, match="HTTP 401"):
        enrollment.enroll(*args)
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    "data",
    [
        b"<!DOCTYPE x><certificateConfig/>",
        b"<html/>",
        b'<certificateConfig><nameEntries><nameEntry name="CN" value="other"/></nameEntries></certificateConfig>',
    ],
)
def test_config_constraints(data):
    with pytest.raises(ValueError):
        enrollment._subject(data, "demo")
