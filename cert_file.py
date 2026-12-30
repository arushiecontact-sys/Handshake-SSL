from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from certificate_analyzer import WEAK_ALGORITHMS
from expiry_monitor import check_expiry
from scanner import parse_certificate

MAX_FILE_BYTES = 1_000_000
MAX_CERTS = 10
BLOCKED_EXTENSIONS = (".key", ".pfx", ".p12", ".jks")
ALLOWED_EXTENSIONS = (".crt", ".pem", ".cer", ".der")


class CertFileError(ValueError):
    pass


class PrivateKeyError(CertFileError):
    pass


def load_certificates(filename, data):
    name = filename.lower()

    if name.endswith(BLOCKED_EXTENSIONS) or b"PRIVATE KEY" in data:
        raise PrivateKeyError("This file holds a private key.")
    if not name.endswith(ALLOWED_EXTENSIONS):
        raise CertFileError("Please use a .crt, .pem, .cer or .der certificate file.")
    if len(data) > MAX_FILE_BYTES:
        raise CertFileError("This file is too large to be a certificate.")

    try:
        if b"-----BEGIN CERTIFICATE-----" in data:
            certs = x509.load_pem_x509_certificates(data)
        else:
            certs = [x509.load_der_x509_certificate(data)]
    except ValueError:
        raise CertFileError("This file could not be read as a certificate.") from None

    return certs[:MAX_CERTS]


def is_ca(cert):
    try:
        return cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    except x509.ExtensionNotFound:
        return False


def key_details(cert):
    key = cert.public_key()
    if isinstance(key, rsa.RSAPublicKey):
        return "RSA " + str(key.key_size) + " bit", key.key_size
    if isinstance(key, ec.EllipticCurvePublicKey):
        return "EC " + key.curve.name, None
    return type(key).__name__, None


def overall_status(findings):
    levels = [level for level, text in findings]
    if "EXPIRED" in levels or "CRITICAL" in levels:
        return "CRITICAL"
    if "WARNING" in levels:
        return "WARNINGS"
    return "OK"


def describe_certificate(cert):
    info = parse_certificate(cert.public_bytes(serialization.Encoding.DER))
    now = datetime.now(timezone.utc)

    key_text, rsa_bits = key_details(cert)
    ca = is_ca(cert)
    self_signed = cert.issuer == cert.subject

    findings = []

    expiry = check_expiry(info["days_remaining"])
    if expiry["level"] != "OK":
        findings.append((expiry["level"], expiry["message"]))

    if info["issued_on"] > now:
        findings.append(("WARNING", "Certificate is not valid yet (starts " + str(info["issued_on"].date()) + ")"))

    algorithm = info["signature_algorithm"].lower()
    for weak in WEAK_ALGORITHMS:
        if weak in algorithm:
            findings.append(("WARNING", "Weak signature algorithm: " + info["signature_algorithm"]))
            break

    if rsa_bits is not None and rsa_bits < 2048:
        findings.append(("WARNING", "Short RSA key: " + str(rsa_bits) + " bit"))

    if self_signed and not ca:
        findings.append(("WARNING", "Self-signed certificate (not issued by a trusted authority)"))

    if self_signed and ca:
        role = "Root CA"
    elif ca:
        role = "CA certificate"
    else:
        role = "Server certificate"

    subject = cert.subject.rfc4514_string()
    info.update({
        "label": info["common_name"] or subject,
        "subject": subject,
        "role": role,
        "key_text": key_text,
        "findings": findings,
        "status": overall_status(findings),
    })
    return info


def check_file(filename, data):
    return [describe_certificate(cert) for cert in load_certificates(filename, data)]


def file_card_row(info):
    return {
        "hostname": info["label"],
        "status": "VALID",
        "expires_on": info["expires_on"].isoformat(),
        "issuer": info["issuer"],
        "tls_version": None,
        "error": "; ".join(text for level, text in info["findings"]) or None,
    }


def file_report(filename, info):
    lines = [
        "File: " + filename,
        "Certificate Role: " + info["role"],
        "Subject: " + info["subject"],
        "Common Name: " + (info["common_name"] or "-"),
        "Subject Alternative Names: " + (", ".join(info["san"]) if info["san"] else "-"),
        "Issuer: " + info["issuer"],
        "Issue Date: " + str(info["issued_on"].date()),
        "Expiry Date: " + str(info["expires_on"].date()),
        "Days Remaining: " + str(info["days_remaining"]),
        "Signature Algorithm: " + info["signature_algorithm"],
        "Public Key: " + info["key_text"],
        "Serial Number: " + info["serial_number"],
        "Security Status: " + info["status"],
    ]
    for level, text in info["findings"]:
        lines.append("Finding [" + level + "]: " + text)
    lines.append("Checked offline from a file. Hostname match and chain trust were not tested.")
    return "\n".join(lines)
