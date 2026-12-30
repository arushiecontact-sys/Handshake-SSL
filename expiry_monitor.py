from config import ALERT_THRESHOLDS, CRITICAL_DAYS
from scanner import scan_certificate, parse_certificate


def check_expiry(days_remaining):
    if days_remaining < 0:
        return {
            "level": "EXPIRED",
            "color": "red",
            "threshold": None,
            "message": "Certificate expired " + str(abs(days_remaining)) + " day(s) ago",
        }

    for limit in sorted(ALERT_THRESHOLDS):
        if days_remaining <= limit:
            if days_remaining <= CRITICAL_DAYS:
                level = "CRITICAL"
                color = "red"
            else:
                level = "WARNING"
                color = "yellow"
            return {
                "level": level,
                "color": color,
                "threshold": limit,
                "message": "Expires in " + str(days_remaining) + " day(s) (within " + str(limit) + "-day warning)",
            }

    return {
        "level": "OK",
        "color": "green",
        "threshold": None,
        "message": "Expires in " + str(days_remaining) + " day(s)",
    }


if __name__ == "__main__":
    test_days = [-5, 0, 2, 3, 5, 7, 10, 15, 29, 30, 31, 90]
    for days in test_days:
        r = check_expiry(days)
        print(days, "->", r["level"], "|", r["color"], "|", r["message"])

    print()
    scan = scan_certificate("example.com")
    if scan["der"]:
        info = parse_certificate(scan["der"])
        r = check_expiry(info["days_remaining"])
        print("example.com ->", r["level"], "|", r["color"], "|", r["message"])
    else:
        print("example.com could not be scanned:", scan["error"])