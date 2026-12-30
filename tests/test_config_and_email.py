import os

from alert_manager import email_is_configured, send_test_email
from config import load_env_file


def test_env_file_values_are_loaded(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    env_file = tmp_path / ".env"
    env_file.write_text('# a comment\n\nDEMO_KEY="hello world"\n', encoding="utf-8")
    load_env_file(str(env_file))
    assert os.environ["DEMO_KEY"] == "hello world"


def test_real_environment_variable_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    os.environ["DEMO_KEY"] = "from the system"
    env_file = tmp_path / ".env"
    env_file.write_text("DEMO_KEY=from the file\n", encoding="utf-8")
    load_env_file(str(env_file))
    assert os.environ["DEMO_KEY"] == "from the system"


def test_missing_env_file_is_ignored(tmp_path):
    load_env_file(str(tmp_path / "does_not_exist.env"))


def test_email_not_configured_without_settings(monkeypatch):
    for name in ("ALERT_EMAIL_USER", "ALERT_EMAIL_PASSWORD", "ALERT_EMAIL_TO"):
        monkeypatch.delenv(name, raising=False)
    assert email_is_configured() is False


def test_email_configured_with_all_three_settings(monkeypatch):
    monkeypatch.setenv("ALERT_EMAIL_USER", "sender@example.com")
    monkeypatch.setenv("ALERT_EMAIL_PASSWORD", "not-a-real-password")
    monkeypatch.setenv("ALERT_EMAIL_TO", "recipient@example.com")
    assert email_is_configured() is True


def test_test_email_without_settings_explains_why(monkeypatch):
    for name in ("ALERT_EMAIL_USER", "ALERT_EMAIL_PASSWORD", "ALERT_EMAIL_TO"):
        monkeypatch.delenv(name, raising=False)
    ok, message = send_test_email()
    assert ok is False
    assert "missing" in message