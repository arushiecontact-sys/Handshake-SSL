import os
import re
import sqlite3
from datetime import datetime, timezone

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "certificates.db")


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS domains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hostname TEXT NOT NULL UNIQUE,
            added_on TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            domain_id INTEGER NOT NULL,
            scanned_at TEXT NOT NULL,
            status TEXT,
            security_status TEXT,
            tls_version TEXT,
            common_name TEXT,
            issuer TEXT,
            issued_on TEXT,
            expires_on TEXT,
            days_remaining INTEGER,
            serial_number TEXT,
            signature_algorithm TEXT,
            san TEXT,
            error TEXT,
            FOREIGN KEY (domain_id) REFERENCES domains (id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            domain_id INTEGER NOT NULL,
            sent_at TEXT NOT NULL,
            level TEXT,
            message TEXT,
            sent_by_email INTEGER,
            FOREIGN KEY (domain_id) REFERENCES domains (id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def clean_hostname(hostname):
    hostname = hostname.strip().lower()
    if "." not in hostname or not re.fullmatch(r"[a-z0-9.-]+", hostname):
        raise ValueError("Invalid hostname: " + hostname)
    return hostname


def add_domain(hostname):
    hostname = clean_hostname(hostname)
    now = datetime.now(timezone.utc).isoformat()

    conn = get_connection()
    conn.execute(
        "INSERT OR IGNORE INTO domains (hostname, added_on) VALUES (?, ?)",
        (hostname, now),
    )
    conn.commit()
    row = conn.execute("SELECT id FROM domains WHERE hostname = ?", (hostname,)).fetchone()
    conn.close()
    return row["id"]


def get_domains():
    conn = get_connection()
    rows = conn.execute("SELECT hostname FROM domains ORDER BY hostname").fetchall()
    conn.close()
    return [row["hostname"] for row in rows]


def save_scan(hostname, scan, info, security_status):
    domain_id = add_domain(hostname)
    now = datetime.now(timezone.utc).isoformat()

    if info is not None:
        values = (
            info["common_name"],
            info["issuer"],
            info["issued_on"].isoformat(),
            info["expires_on"].isoformat(),
            info["days_remaining"],
            info["serial_number"],
            info["signature_algorithm"],
            ",".join(info["san"]),
        )
    else:
        values = (None, None, None, None, None, None, None, None)

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO scans (
            domain_id, scanned_at, status, security_status, tls_version, error,
            common_name, issuer, issued_on, expires_on, days_remaining,
            serial_number, signature_algorithm, san
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (domain_id, now, scan["status"], security_status, scan["tls_version"], scan["error"]) + values,
    )
    conn.commit()
    conn.close()


def get_latest_scans():
    conn = get_connection()
    rows = conn.execute("""
        SELECT d.hostname, s.*
        FROM scans s
        JOIN domains d ON d.id = s.domain_id
        WHERE s.id IN (SELECT MAX(id) FROM scans GROUP BY domain_id)
        ORDER BY d.hostname
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_scan_history(hostname):
    conn = get_connection()
    rows = conn.execute("""
        SELECT s.*
        FROM scans s
        JOIN domains d ON d.id = s.domain_id
        WHERE d.hostname = ?
        ORDER BY s.id DESC
    """, (hostname,)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def save_alert(hostname, level, message, sent_by_email=False):
    domain_id = add_domain(hostname)
    now = datetime.now(timezone.utc).isoformat()

    conn = get_connection()
    conn.execute(
        "INSERT INTO alerts (domain_id, sent_at, level, message, sent_by_email) VALUES (?, ?, ?, ?, ?)",
        (domain_id, now, level, message, 1 if sent_by_email else 0),
    )
    conn.commit()
    conn.close()


def get_alert_history():
    conn = get_connection()
    rows = conn.execute("""
        SELECT d.hostname, a.sent_at, a.level, a.message, a.sent_by_email
        FROM alerts a
        JOIN domains d ON d.id = a.domain_id
        ORDER BY a.id DESC
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def delete_domain(hostname):
    hostname = clean_hostname(hostname)

    conn = get_connection()
    row = conn.execute("SELECT id FROM domains WHERE hostname = ?", (hostname,)).fetchone()
    if row is None:
        conn.close()
        return False

    domain_id = row["id"]
    conn.execute("DELETE FROM alerts WHERE domain_id = ?", (domain_id,))
    conn.execute("DELETE FROM scans WHERE domain_id = ?", (domain_id,))
    conn.execute("DELETE FROM domains WHERE id = ?", (domain_id,))
    conn.commit()
    conn.close()
    return True


def get_setting(key, default=None):
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_connection()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    from scanner import scan_certificate, parse_certificate
    from certificate_analyzer import analyze_scan, get_security_status

    create_tables()

    scan = scan_certificate("example.com")
    info = parse_certificate(scan["der"]) if scan["der"] else None
    security_status = get_security_status(analyze_scan(scan, info))
    save_scan("example.com", scan, info, security_status)

    print("Monitored domains:", get_domains())
    for row in get_latest_scans():
        print(row["hostname"], "|", row["status"], "|", row["security_status"],
              "| days left:", row["days_remaining"], "| error:", row["error"])