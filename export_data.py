import csv
import io

from database import get_alert_history, get_latest_scans, get_scan_history

LATEST_COLUMNS = [
    "hostname", "status", "security_status", "tls_version", "common_name", "issuer",
    "issued_on", "expires_on", "days_remaining", "serial_number",
    "signature_algorithm", "san", "error", "scanned_at",
]
HISTORY_COLUMNS = [name for name in LATEST_COLUMNS if name != "hostname"]
ALERT_COLUMNS = ["hostname", "sent_at", "level", "message", "sent_by_email"]


def safe_cell(value):
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def rows_to_csv(rows, columns):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns)
    for row in rows:
        writer.writerow([safe_cell(row.get(column)) for column in columns])
    return buffer.getvalue()


def latest_csv():
    return rows_to_csv(get_latest_scans(), LATEST_COLUMNS)


def history_csv(hostname):
    return rows_to_csv(get_scan_history(hostname), HISTORY_COLUMNS)


def alerts_csv():
    return rows_to_csv(get_alert_history(), ALERT_COLUMNS)