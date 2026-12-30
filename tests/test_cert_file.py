from datetime import datetime, timedelta, timezone

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from cert_file import CertFileError, PrivateKeyError, check_file, file_report


def make_cert(days_valid, ca=False, started_days_ago=1):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test.example.com")])
    now = datetime.now(timezone.utc)

    builder = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=started_days_ago))
        .not_valid_after(now + timedelta(days=days_valid, hours=12))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("test.example.com")]),
            critical=False,
        )
    )
    if ca:
        builder = builder.add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
    return builder.sign(key, hashes.SHA256())


def pem(cert):
    return cert.public_bytes(serialization.Encoding.PEM)


def test_reads_a_pem_certificate():
    results = check_file("site.pem", pem(make_cert(10)))
    assert len(results) == 1
    assert results[0]["common_name"] == "test.example.com"
    assert results[0]["days_remaining"] == 10


def test_reads_a_der_certificate():
    der = make_cert(10).public_bytes(serialization.Encoding.DER)
    assert check_file("site.der", der)[0]["common_name"] == "test.example.com"


def test_private_key_inside_a_file_is_refused():
    data = pem(make_cert(10)) + b"-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----\n"
    with pytest.raises(PrivateKeyError):
        check_file("bundle.pem", data)


def test_key_file_name_is_refused():
    with pytest.raises(PrivateKeyError):
        check_file("wildcard.key", pem(make_cert(10)))


def test_wrong_file_type_is_refused():
    with pytest.raises(CertFileError):
        check_file("notes.txt", pem(make_cert(10)))


def test_garbage_is_refused():
    with pytest.raises(CertFileError):
        check_file("broken.crt", b"hello")


def test_expired_certificate_is_critical():
    info = check_file("old.pem", pem(make_cert(-5, started_days_ago=30)))[0]
    assert info["findings"][0][0] == "EXPIRED"
    assert info["status"] == "CRITICAL"


def test_self_signed_server_certificate_is_flagged():
    info = check_file("site.pem", pem(make_cert(200)))[0]
    assert any("Self-signed" in text for level, text in info["findings"])


def test_root_ca_is_not_flagged_as_self_signed():
    info = check_file("root.pem", pem(make_cert(400, ca=True)))[0]
    assert info["role"] == "Root CA"
    assert info["findings"] == []
    assert info["status"] == "OK"


def test_report_says_what_was_not_tested():
    info = check_file("site.pem", pem(make_cert(10)))[0]
    assert "not tested" in file_report("site.pem", info)