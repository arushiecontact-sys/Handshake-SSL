import pytest

import app_logging
import database
from export_data import alerts_csv, history_csv, latest_csv, safe_cell


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "export_test.db"))
    database.create_tables()


def save_failed_scan(error="self-signed certificate"):
    scan = {"status": "INVALID", "tls_version": None, "error": error}
    database.save_scan("example.com", scan, None, "CRITICAL")


def test_logger_writes_to_a_file(tmp_path, monkeypatch):
    monkeypatch.setattr(app_logging, "LOG_DIR", str(tmp_path))
    logger = app_logging.get_logger("test_logger_writes")
    logger.info("hello log")
    for handler in logger.handlers:
        handler.flush()
    assert "hello log" in (tmp_path / "monitor.log").read_text(encoding="utf-8")
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


def test_safe_cell_blocks_formulas():
    assert safe_cell("=1+1") == "'=1+1"
    assert safe_cell("@name") == "'@name"
    assert safe_cell("normal text") == "normal text"
    assert safe_cell(5) == 5
    assert safe_cell(None) is None


def test_latest_csv_has_header_and_row():
    save_failed_scan()
    lines = latest_csv().strip().splitlines()
    assert lines[0].startswith("hostname,status")
    assert "example.com" in lines[1]
    assert "self-signed certificate" in lines[1]


def test_formula_in_data_is_neutralised():
    save_failed_scan(error="=1+1")
    assert "'=1+1" in latest_csv()


def test_history_csv_has_one_line_per_scan():
    save_failed_scan()
    save_failed_scan()
    lines = history_csv("example.com").strip().splitlines()
    assert len(lines) == 3


def test_alerts_csv_empty_has_only_header():
    lines = alerts_csv().strip().splitlines()
    assert lines == ["hostname,sent_at,level,message,sent_by_email"]