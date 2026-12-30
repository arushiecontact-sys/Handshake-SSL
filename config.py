import os

ALERT_THRESHOLDS = [30, 15, 7, 3]
CRITICAL_DAYS = 7

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

SCAN_FREQUENCY = "daily"
SCAN_HOUR = 9


def load_env_file(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return

    with open(path, encoding="utf-8") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()