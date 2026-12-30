from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from scanner import parse_certificate


def make_test_certificate(days_valid):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test.example.com")])
    now = datetime.now(timezone.utc)

    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=days_valid, hours=12))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName("test.example.com"),
                x509.DNSName("www.test.example.com"),
            ]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    return cert.public_bytes(serialization.Encoding.DER)


def test_parse_common_name_and_san():
    info = parse_certificate(make_test_certificate(10))
    assert info["common_name"] == "test.example.com"
    assert info["san"] == ["test.example.com", "www.test.example.com"]


def test_parse_days_remaining():
    info = parse_certificate(make_test_certificate(10))
    assert info["days_remaining"] == 10


def test_parse_signature_algorithm():
    info = parse_certificate(make_test_certificate(10))
    assert "sha256" in info["signature_algorithm"].lower()


def test_parse_issuer_and_serial():
    info = parse_certificate(make_test_certificate(10))
    assert info["issuer"] == "CN=test.example.com"
    assert int(info["serial_number"], 16) > 0