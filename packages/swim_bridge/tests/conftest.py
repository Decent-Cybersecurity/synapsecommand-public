"""Certificates are generated here for each run, in a temporary directory, and nowhere else."""

import datetime
import socket

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

DAY = datetime.timedelta(days=1)
NOW = datetime.datetime.now(datetime.timezone.utc)


class Authority:
    """A test certification authority with its own key, revocation list and leaf certificates."""

    def __init__(self, directory, name: str) -> None:
        self.directory, self.name = directory, name
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
        self.certificate = self._sign(self.subject, self.key.public_key(), ca=True)
        self.ca_file = self._write(f"{name}-ca.pem", self.certificate)

    def _write(self, name: str, item) -> str:
        path = self.directory / name
        path.write_bytes(item.public_bytes(serialization.Encoding.PEM))
        return str(path)

    def _sign(self, subject, public, ca=False, san=(), usage=None, end=DAY):
        identifier = x509.SubjectKeyIdentifier.from_public_key(self.key.public_key())
        builder = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(self.subject)
            .public_key(public)
            .serial_number(x509.random_serial_number())
            .not_valid_before(NOW - 2 * DAY)
            .not_valid_after(NOW + end)
            .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(public), critical=False)
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_subject_key_identifier(identifier),
                critical=False,
            )
            .add_extension(
                x509.KeyUsage(not ca, False, False, False, False, ca, ca, False, False),
                critical=True,
            )
        )
        if san:
            builder = builder.add_extension(
                x509.SubjectAlternativeName([x509.DNSName(name) for name in san]), critical=False
            )
        if usage is not None:
            builder = builder.add_extension(x509.ExtendedKeyUsage([usage]), critical=False)
        return builder.sign(self.key, hashes.SHA256())

    def leaf(self, name: str, *, san=(), server=False, end=DAY, password=None):
        """The certificate, and the files that hold it and its key."""
        key = ec.generate_private_key(ec.SECP256R1())
        usage = ExtendedKeyUsageOID.SERVER_AUTH if server else ExtendedKeyUsageOID.CLIENT_AUTH
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
        certificate = self._sign(subject, key.public_key(), san=san, usage=usage, end=end)
        protection = (
            serialization.BestAvailableEncryption(password)
            if password
            else serialization.NoEncryption()
        )
        path = self.directory / f"{name}-key.pem"
        path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, protection
            )
        )
        return certificate, self._write(f"{name}.pem", certificate), str(path)

    def revocations(self, name: str, *serials: int, end=DAY) -> str:
        builder = (
            x509.CertificateRevocationListBuilder()
            .issuer_name(self.subject)
            .last_update(NOW - 2 * DAY)
            .next_update(NOW + end)
            .add_extension(x509.CRLNumber(1), critical=False)
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_public_key(self.key.public_key()),
                critical=False,
            )
        )
        for serial in serials:
            builder = builder.add_revoked_certificate(
                x509.RevokedCertificateBuilder()
                .serial_number(serial)
                .revocation_date(NOW - DAY)
                .build()
            )
        return self._write(name, builder.sign(self.key, hashes.SHA256()))


@pytest.fixture(scope="session")
def authority(tmp_path_factory):
    return Authority(tmp_path_factory.mktemp("pki"), "test-one")


@pytest.fixture(scope="session")
def other_authority(tmp_path_factory):
    return Authority(tmp_path_factory.mktemp("pki"), "test-two")


@pytest.fixture(scope="session")
def server_files(authority):
    return authority.leaf("broker", san=["localhost"], server=True)


@pytest.fixture(scope="session")
def client_files(authority):
    return authority.leaf("bridge")


@pytest.fixture(scope="session")
def document(authority, client_files):
    """A complete configuration for the loopback peer, as the JSON file would hold it."""

    def build(port: int = 5671, **changes) -> dict:
        _, cert_file, key_file = client_files
        base = {
            "broker": {"host": "localhost", "port": port},
            "tls": {
                "ca_file": authority.ca_file,
                "crl_file": authority.revocations("empty.crl"),
                "cert_file": cert_file,
                "key_file": key_file,
            },
            "sasl": {"mechanism": "ANONYMOUS"},
            "source": {"address": "swim.test", "payload": "aixm-5.1.1"},
            "synthetic": True,
            "limits": {"connect_seconds": 10, "delivery_seconds": 10, "idle_seconds": 10},
        }
        for name, value in changes.items():
            base[name] = {**base[name], **value} if name in ("tls", "limits") else value
        return base

    return build


@pytest.fixture(autouse=True)
def loopback_only(monkeypatch):
    """No test reaches another machine: a connection off the loopback interface fails here."""
    connect = socket.socket.connect

    def guarded(self, address):
        assert address[0] in ("127.0.0.1", "::1"), f"a test tried to reach {address[0]}"
        return connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
