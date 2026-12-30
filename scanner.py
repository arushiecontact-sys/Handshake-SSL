import socket
import ssl
import certifi
from datetime import datetime, timezone
from cryptography import x509
from cryptography.x509.oid import NameOID


def scan_certificate(hostname, port=443):
    result = {
        "hostname": hostname,
        "status": None,
        "tls_version": None,
        "der": None,
        "error": None,
    }

    context = ssl.create_default_context(cafile=certifi.where())

    try:
        with socket.create_connection((hostname, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as secure_sock:
                result["tls_version"] = secure_sock.version()
                result["der"] = secure_sock.getpeercert(binary_form=True)
                result["status"] = "VALID"
    except ssl.SSLCertVerificationError as e:
        result["status"] = "INVALID"
        result["error"] = e.verify_message
    except socket.gaierror:
        result["status"] = "ERROR"
        result["error"] = "DNS lookup failed (domain name not found)"
    except TimeoutError:
        result["status"] = "ERROR"
        result["error"] = "Connection timed out"
    except OSError as e:
        result["status"] = "ERROR"
        result["error"] = "Connection problem: " + str(e)

    return result


def parse_certificate(der_bytes):
    cert = x509.load_der_x509_certificate(der_bytes)

    names = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    common_name = names[0].value if names else None

    try:
        san_extension = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
        san_list = san_extension.value.get_values_for_type(x509.DNSName)
    except x509.ExtensionNotFound:
        san_list = []

    expiry = cert.not_valid_after_utc
    days_remaining = (expiry - datetime.now(timezone.utc)).days

    return {
        "common_name": common_name,
        "issuer": cert.issuer.rfc4514_string(),
        "san": san_list,
        "issued_on": cert.not_valid_before_utc,
        "expires_on": expiry,
        "days_remaining": days_remaining,
        "serial_number": format(cert.serial_number, "X"),
        "signature_algorithm": cert.signature_algorithm_oid._name,
    }


if __name__ == "__main__":
    r = scan_certificate("example.com")
    print("Status:", r["status"])
    print("TLS version:", r["tls_version"])
    if r["der"]:
        info = parse_certificate(r["der"])
        for key, value in info.items():
            print(key + ":", value)