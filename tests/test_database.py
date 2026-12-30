from datetime import datetime, timedelta, timezone

import pytest

import database


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "test.db"))
    database.create_tables()


def make_info(days):
    now = datetime.now(timezone.utc)
    return {
        "common_name": "example.com",
        "issuer": "CN=Test CA",
        "san": ["example.com", "www.example.com"],
        "issued_on": now - timedelta(days=30),
        "expires_on": now + timedelta(days=days),
        "days_remaining": days,
        "serial_number": "ABC123",
        "signature_algorithm": "ecdsa-with-SHA256",
    }


VALID_SCAN = {"status": "VALID", "tls_version": "TLSv1.3", "error": None}


def test_clean_hostname_accepts_normal_domain():
    assert database.clean_hostname("  Example.COM ") == "example.com"


@pytest.mark.parametrize("bad", [
    "",
    "localhost",
    "bad domain; DROP TABLE scans",
    "exa mple.com",
    "example.com/path",
    "a@b.com",
])
def test_clean_hostname_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        database.clean_hostname(bad)


def test_add_domain_twice_keeps_one_row():
    first = database.add_domain("example.com")
    second = database.add_domain("example.com")
    assert first == second
    assert database.get_domains() == ["example.com"]


def test_save_scan_and_read_back():
    database.save_scan("example.com", VALID_SCAN, make_info(60), "OK")
    latest = database.get_latest_scans()
    assert len(latest) == 1
    row = latest[0]
    assert row["hostname"] == "example.com"
    assert row["status"] == "VALID"
    assert row["days_remaining"] == 60
    assert row["san"] == "example.com,www.example.com"


def test_history_keeps_every_scan_newest_first():
    database.save_scan("example.com", VALID_SCAN, make_info(60), "OK")
    database.save_scan("example.com", VALID_SCAN, make_info(59), "OK")
    history = database.get_scan_history("example.com")
    assert len(history) == 2
    assert history[0]["days_remaining"] == 59
    assert len(database.get_latest_scans()) == 1


def test_failed_scan_is_saved_without_dates():
    scan = {"status": "INVALID", "tls_version": None, "error": "self-signed certificate"}
    database.save_scan("self-signed.example.com", scan, None, "CRITICAL")
    row = database.get_latest_scans()[0]
    assert row["status"] == "INVALID"
    assert row["expires_on"] is None
    assert row["error"] == "self-signed certificate"


def test_alert_is_saved():
    database.save_alert("example.com", "CRITICAL", "Expires in 5 day(s)", sent_by_email=False)
    alerts = database.get_alert_history()
    assert len(alerts) == 1
    assert alerts[0]["level"] == "CRITICAL"
    assert alerts[0]["sent_by_email"] == 0


def test_history_lookup_is_safe_from_sql_injection():
    database.save_scan("example.com", VALID_SCAN, make_info(60), "OK")
    assert database.get_scan_history("example.com' OR '1'='1") == []

def test_delete_domain_removes_everything():
    database.save_scan("example.com", VALID_SCAN, make_info(60), "OK")
    database.save_alert("example.com", "CRITICAL", "test", sent_by_email=False)
    assert database.delete_domain("example.com") is True
    assert database.get_domains() == []
    assert database.get_scan_history("example.com") == []
    assert database.get_alert_history() == []


def test_delete_unknown_domain_returns_false():
    assert database.delete_domain("never-added.example.com") is False

def test_settings_default_and_update():
    assert database.get_setting("schedule_hour", "9") == "9"
    database.set_setting("schedule_hour", 14)
    assert database.get_setting("schedule_hour", "9") == "14"
    database.set_setting("schedule_hour", 15)
    assert database.get_setting("schedule_hour") == "15"