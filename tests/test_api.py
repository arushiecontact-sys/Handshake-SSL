import pytest

import app as app_module
import database


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "api_test.db"))
    database.create_tables()


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_home_reports_running(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json()["status"] == "running"


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_post_without_permission_is_refused(client):
    response = client.post("/api/domains", json={"hostname": "example.com"})
    assert response.status_code == 400


def test_post_with_bad_hostname_is_refused(client):
    response = client.post("/api/domains", json={"hostname": "bad domain; DROP TABLE scans", "authorized": True})
    assert response.status_code == 400
    assert "Invalid hostname" in response.get_json()["error"]


def test_post_with_non_text_hostname_is_refused(client):
    response = client.post("/api/domains", json={"hostname": 123, "authorized": True})
    assert response.status_code == 400


def test_post_valid_domain_runs_a_scan(client, monkeypatch):
    def fake_scan(hostname):
        return {"status": "VALID", "error": None}, {"days_remaining": 60}, "OK", None

    monkeypatch.setattr(app_module, "scan_one_domain", fake_scan)
    response = client.post("/api/domains", json={"hostname": "example.com", "authorized": True})
    assert response.status_code == 201
    assert response.get_json()["status"] == "VALID"
    assert response.get_json()["days_remaining"] == 60


def test_history_for_unknown_domain_is_404(client):
    assert client.get("/api/scans/never-scanned.example.com").status_code == 404


def test_delete_unknown_domain_is_404(client):
    assert client.delete("/api/domains/never-added.example.com").status_code == 404


def test_delete_existing_domain(client):
    database.add_domain("example.com")
    response = client.delete("/api/domains/example.com")
    assert response.status_code == 200
    assert database.get_domains() == []


def test_report_for_scanned_domain(client):
    scan = {"status": "INVALID", "tls_version": None, "error": "self-signed certificate"}
    database.save_scan("example.com", scan, None, "CRITICAL")
    response = client.get("/api/report/example.com")
    assert response.status_code == 200
    assert "Certificate Chain: INVALID" in response.get_data(as_text=True)


def test_report_for_unknown_domain_is_404(client):
    assert client.get("/api/report/never-scanned.example.com").status_code == 404


def test_unknown_url_returns_json_404(client):
    response = client.get("/nothing-here")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Not found"