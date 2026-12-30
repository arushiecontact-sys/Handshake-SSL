from scanner import scan_certificate, parse_certificate

WEAK_ALGORITHMS = ["md5", "sha1"]
DEPRECATED_TLS = ["SSLv2", "SSLv3", "TLSv1", "TLSv1.1"]

PROBLEM_MESSAGES = {
    "HOSTNAME_MISMATCH": "Certificate is not valid for this hostname",
    "SELF_SIGNED": "Certificate is self-signed (not issued by a trusted authority)",
    "EXPIRED": "Certificate has expired",
    "UNTRUSTED_CHAIN": "Certificate chain is not trusted (issuer unknown)",
    "OTHER_INVALID": "Certificate failed verification",
}


def classify_error(error_message):
    if error_message is None:
        return None

    msg = error_message.lower()

    if "hostname mismatch" in msg:
        return "HOSTNAME_MISMATCH"
    if "self-signed" in msg or "self signed" in msg:
        return "SELF_SIGNED"
    if "expired" in msg:
        return "EXPIRED"
    if "unable to get local issuer" in msg or "unable to get issuer" in msg:
        return "UNTRUSTED_CHAIN"
    return "OTHER_INVALID"


def analyze_scan(scan_result, cert_info=None):
    findings = []

    if scan_result["status"] == "ERROR":
        findings.append(("ERROR", scan_result["error"]))

    if scan_result["status"] == "INVALID":
        category = classify_error(scan_result["error"])
        findings.append(("CRITICAL", PROBLEM_MESSAGES[category]))

    if scan_result["tls_version"] in DEPRECATED_TLS:
        findings.append(("WARNING", "Deprecated TLS version: " + scan_result["tls_version"]))

    if cert_info is not None:
        algorithm = cert_info["signature_algorithm"].lower()
        for weak in WEAK_ALGORITHMS:
            if weak in algorithm:
                findings.append(("WARNING", "Weak signature algorithm: " + cert_info["signature_algorithm"]))
                break

    return findings


def get_security_status(findings):
    severities = [severity for severity, text in findings]

    if "CRITICAL" in severities:
        return "CRITICAL"
    if "ERROR" in severities:
        return "SCAN FAILED"
    if "WARNING" in severities:
        return "WARNINGS"
    return "OK"


if __name__ == "__main__":
    sites = [
        "example.com",
        "self-signed.badssl.com",
        "wrong.host.badssl.com",
        "nosuchsite-abc123.com",
    ]

    for site in sites:
        scan = scan_certificate(site)

        info = None
        if scan["der"]:
            info = parse_certificate(scan["der"])

        findings = analyze_scan(scan, info)
        status = get_security_status(findings)

        print(site, "->", scan["status"], "| Security:", status)
        for severity, text in findings:
            print("    ", severity, "-", text)
