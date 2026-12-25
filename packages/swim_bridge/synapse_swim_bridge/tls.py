"""The client side of mutual TLS. Peer verification is fixed here and no setting changes it."""

import ssl

from .config import Tls
from .errors import ConfigRefused


def client_context(tls: Tls) -> ssl.SSLContext:
    """TLS 1.2 or later, the server verified against `ca_file` and `crl_file`, our certificate sent.

    Only the named trust anchors count: the system trust store is not read. Every certificate of
    the server's chain needs a current revocation list from its issuer in `crl_file`, so a missing
    or expired list refuses the server.
    """
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.verify_flags |= ssl.VERIFY_CRL_CHECK_CHAIN | ssl.VERIFY_X509_STRICT
    try:
        context.load_verify_locations(tls.ca_file)
        anchors = context.cert_store_stats()
        context.load_verify_locations(tls.crl_file)
        loaded = context.cert_store_stats()
        # An empty password, because OpenSSL asks the terminal for one when it is given none.
        context.load_cert_chain(tls.cert_file, tls.key_file, password=tls.key_password or "")
    except (OSError, ValueError) as exc:
        reason = getattr(exc, "reason", None) or type(exc).__name__
        raise ConfigRefused(
            "tls-files-refused", f"a certificate, key or revocation list cannot be used: {reason}"
        ) from None
    if not anchors["x509_ca"]:
        raise ConfigRefused("tls-files-refused", "tls.ca_file holds no CA certificate")
    if not loaded["crl"]:
        raise ConfigRefused("tls-files-refused", "tls.crl_file holds no revocation list")
    if loaded["x509"] != anchors["x509"]:
        raise ConfigRefused("tls-files-refused", "tls.crl_file holds a certificate")
    return context
