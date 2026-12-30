from report_generator import build_report, hostname_match, chain_status


def test_valid_scan_passes_both_checks():
    assert hostname_match("VALID", None) == "PASS"
    assert chain_status("VALID", None) == "VALID"


def test_hostname_mismatch_fails_hostname_only():
    error = "Hostname mismatch, certificate is not valid for 'x.example.com'."
    assert hostname_match("INVALID", error) == "FAIL"
    assert chain_status("INVALID", error) == "NOT CHECKED"


def test_self_signed_fails_chain_only():
    assert chain_status("INVALID", "self-signed certificate") == "INVALID"
    assert hostname_match("INVALID", "self-signed certificate") == "NOT CHECKED"


def test_timeout_is_not_checked():
    assert hostname_match("ERROR", "Connection timed out") == "NOT CHECKED"
    assert chain_status("ERROR", "Connection timed out") == "NOT CHECKED"


def test_failed_scan_report_has_required_lines():
    row = {
        "hostname": "example.com",
        "status": "INVALID",
        "issuer": None,
        "issued_on": None,
        "expires_on": None,
        "tls_version": None,
        "error": "self-signed certificate",
        "security_status": "CRITICAL",
        "common_name": None,
        "san": None,
        "serial_number": None,
        "signature_algorithm": None,
        "scanned_at": "2026-12-15T06:07:11.123456+00:00",
    }
    text = build_report(row)
    assert "Domain: example.com" in text
    assert "Certificate Chain: INVALID" in text
    assert "Reason: self-signed certificate" in text
    assert "Days Remaining: -" in text