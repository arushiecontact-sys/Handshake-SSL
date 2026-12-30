import os
from datetime import datetime, timezone

from certificate_analyzer import classify_error
from database import clean_hostname

REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")


def short_date(text):
    return text[:10] if text else "-"


def hostname_match(status, error):
    if status == "VALID":
        return "PASS"
    if status == "INVALID" and classify_error(error) == "HOSTNAME_MISMATCH":
        return "FAIL"
    return "NOT CHECKED"


def chain_status(status, error):
    if status == "VALID":
        return "VALID"
    if status == "INVALID" and classify_error(error) in ("SELF_SIGNED", "UNTRUSTED_CHAIN"):
        return "INVALID"
    return "NOT CHECKED"


def build_report(row):
    days = None
    if row["expires_on"]:
        expires = datetime.fromisoformat(row["expires_on"])
        days = (expires - datetime.now(timezone.utc)).days

    lines = [
        "Domain: " + row["hostname"],
        "Certificate Status: " + str(row["status"]),
        "Issuer: " + (row["issuer"] or "-"),
        "Issue Date: " + short_date(row["issued_on"]),
        "Expiry Date: " + short_date(row["expires_on"]),
        "Days Remaining: " + (str(days) if days is not None else "-"),
        "TLS Version: " + (row["tls_version"] or "-"),
        "Hostname Match: " + hostname_match(row["status"], row["error"]),
        "Certificate Chain: " + chain_status(row["status"], row["error"]),
        "Security Status: " + str(row["security_status"]),
    ]

    extra = [
        ("Common Name", row["common_name"]),
        ("Subject Alternative Names", row["san"].replace(",", ", ") if row["san"] else None),
        ("Serial Number", row["serial_number"]),
        ("Signature Algorithm", row["signature_algorithm"]),
    ]
    for label, value in extra:
        if value:
            lines.append(label + ": " + value)

    if row["error"]:
        lines.append("Reason: " + row["error"])

    lines.append("Scanned At (UTC): " + row["scanned_at"][:16].replace("T", " "))
    return "\n".join(lines)

def save_report(row):
    hostname = clean_hostname(row["hostname"])
    os.makedirs(REPORTS_DIR, exist_ok=True)

    stamp = row["scanned_at"][:19].replace(":", "-").replace("T", "_")
    path = os.path.join(REPORTS_DIR, hostname + "_" + stamp + ".txt")

    with open(path, "w", encoding="utf-8") as report_file:
        report_file.write(build_report(row))
    return path

if __name__ == "__main__":
    from database import get_latest_scans

    scans = get_latest_scans()
    if not scans:
        print("No scans in the database yet. Scan a domain from the dashboard first.")
    for row in scans:
        print(build_report(row))
        print("-" * 40)