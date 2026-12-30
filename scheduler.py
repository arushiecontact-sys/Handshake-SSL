import sys
from datetime import datetime, timedelta

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app_logging import get_logger
from config import SCAN_FREQUENCY, SCAN_HOUR
from database import (
    create_tables,
    get_domains,
    get_scan_history,
    get_setting,
    save_scan,
    set_setting,
)
from scanner import scan_certificate, parse_certificate
from certificate_analyzer import analyze_scan, get_security_status
from expiry_monitor import check_expiry
from alert_manager import email_is_configured, process_alert
from report_generator import save_report

logger = get_logger()

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def scan_one_domain(hostname):
    scan = scan_certificate(hostname)
    info = parse_certificate(scan["der"]) if scan["der"] else None

    findings = analyze_scan(scan, info)
    security_status = get_security_status(findings)
    save_scan(hostname, scan, info, security_status)

    latest = get_scan_history(hostname)[0]
    latest["hostname"] = hostname
    save_report(latest)

    expiry_result = check_expiry(info["days_remaining"]) if info else None
    alert = process_alert(hostname, scan, expiry_result)

    days = info["days_remaining"] if info else None
    logger.info(
        "SCAN %s | %s | %s | days=%s | alert=%s | reason=%s",
        hostname, scan["status"], security_status, days, alert, scan["error"],
    )

    return scan, info, security_status, alert


def scan_all_domains():
    domains = get_domains()
    logger.info("Scheduled scan started for %d domain(s)", len(domains))

    for hostname in domains:
        try:
            scan_one_domain(hostname)
        except Exception:
            logger.exception("Unexpected error while scanning %s", hostname)

    logger.info("Scan finished")


def get_schedule():
    return {
        "enabled": get_setting("schedule_enabled", "1") == "1",
        "frequency": get_setting("schedule_frequency", SCAN_FREQUENCY),
        "hour": int(get_setting("schedule_hour", str(SCAN_HOUR))),
        "weekday": int(get_setting("schedule_weekday", "0")),
    }


def latest_due_time(now, frequency, hour, weekday):
    due = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if frequency == "weekly":
        due -= timedelta(days=(due.weekday() - weekday) % 7)
    if due > now:
        due -= timedelta(days=7 if frequency == "weekly" else 1)
    return due


def next_due_time(now, frequency, hour, weekday):
    due = latest_due_time(now, frequency, hour, weekday)
    return due + timedelta(days=7 if frequency == "weekly" else 1)


def scan_is_due(now, schedule, last_run):
    if not schedule["enabled"]:
        return False
    due = latest_due_time(now, schedule["frequency"], schedule["hour"], schedule["weekday"])
    return last_run is None or last_run < due


def run_if_due():
    schedule = get_schedule()
    saved = get_setting("last_scheduled_run")
    last_run = datetime.fromisoformat(saved) if saved else None

    if scan_is_due(datetime.now(), schedule, last_run):
        scan_all_domains()
        set_setting("last_scheduled_run", datetime.now().isoformat(timespec="seconds"))


def start_scheduler(mode):
    scheduler = BlockingScheduler()

    if mode == "test":
        scheduler.add_job(scan_all_domains, IntervalTrigger(seconds=30),
                          id="scan_all", max_instances=1, coalesce=True)
        logger.info("Scheduler started in test mode (a scan every 30 seconds)")
    else:
        scheduler.add_job(run_if_due, IntervalTrigger(seconds=60),
                          id="scan_if_due", max_instances=1, coalesce=True)
        logger.info("Scheduler started. It checks the dashboard schedule every minute")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")


if __name__ == "__main__":
    create_tables()

    mode = sys.argv[1] if len(sys.argv) > 1 else "normal"
    if mode not in ("normal", "test"):
        print("Unknown mode:", mode, "- run without an argument, or use: test")
        sys.exit(1)

    logger.info("Schedule: %s", get_schedule())
    logger.info("Email alerts: %s",
                "configured" if email_is_configured() else "not configured (alerts are saved, not emailed)")

    if mode == "test":
        scan_all_domains()
    else:
        run_if_due()

    start_scheduler(mode)