import os
import smtplib
import ssl
import certifi
from datetime import datetime, timezone
from email.message import EmailMessage

from config import SMTP_HOST, SMTP_PORT
from database import save_alert, get_alert_history
from certificate_analyzer import classify_error, PROBLEM_MESSAGES


def get_email_settings():
    user = os.environ.get("ALERT_EMAIL_USER")
    password = os.environ.get("ALERT_EMAIL_PASSWORD")
    recipient = os.environ.get("ALERT_EMAIL_TO")
    return user, password, recipient


def email_is_configured():
    user, password, recipient = get_email_settings()
    return bool(user and password and recipient)


def send_email_checked(subject, body):
    user, password, recipient = get_email_settings()
    if not (user and password and recipient):
        return False, "Email settings are missing."

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = user
    message["To"] = recipient
    message.set_content(body)

    context = ssl.create_default_context(cafile=certifi.where())

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls(context=context)
            server.login(user, password)
            server.send_message(message)
        return True, "sent"
    except (smtplib.SMTPException, OSError) as e:
        return False, str(e)


def send_email(subject, body):
    if not email_is_configured():
        print("[DRY RUN] Email settings not found. Would have sent:")
        print("Subject:", subject)
        print(body)
        return False

    sent, detail = send_email_checked(subject, body)
    if not sent:
        print("Email failed:", detail)
    return sent


def send_test_email():
    if not email_is_configured():
        return False, "Email settings are missing. Add them to the .env file first."

    sent, detail = send_email_checked(
        "[SSL Monitor] Test email",
        "This is a test email from your SSL Certificate Monitor.",
    )
    if sent:
        return True, "Test email sent. Check the recipient's inbox (and the spam folder)."
    return False, "Sending failed: " + detail


def already_alerted_today(hostname, level):
    today = datetime.now(timezone.utc).date().isoformat()
    for row in get_alert_history():
        if row["hostname"] == hostname and row["level"] == level and row["sent_at"].startswith(today):
            return True
    return False


def create_alert(scan, expiry_result):
    if scan["status"] == "INVALID":
        category = classify_error(scan["error"])
        return "CRITICAL", PROBLEM_MESSAGES[category]

    if expiry_result is not None and expiry_result["level"] in ("WARNING", "CRITICAL", "EXPIRED"):
        return expiry_result["level"], expiry_result["message"]

    return None


def process_alert(hostname, scan, expiry_result):
    alert = create_alert(scan, expiry_result)
    if alert is None:
        return None

    level, message = alert

    if already_alerted_today(hostname, level):
        return "SKIPPED"

    subject = "[SSL Monitor] " + level + ": " + hostname
    body = (
        "Domain: " + hostname + "\n"
        "Level: " + level + "\n"
        "Details: " + message + "\n"
        "Time (UTC): " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M") + "\n"
    )

    sent = send_email(subject, body)
    save_alert(hostname, level, message, sent_by_email=sent)
    return level


if __name__ == "__main__":
    import database
    from expiry_monitor import check_expiry

    database.DB_FILE = "test_alerts.db"
    database.create_tables()

    fake_scan = {"status": "VALID", "tls_version": "TLSv1.3", "error": None}

    print("Result:", process_alert("example.com", fake_scan, check_expiry(5)))
    print("Result:", process_alert("example.com", fake_scan, check_expiry(5)))
    print("Result:", process_alert("example.com", fake_scan, check_expiry(90)))