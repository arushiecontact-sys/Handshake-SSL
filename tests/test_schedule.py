from datetime import datetime

from scheduler import latest_due_time, next_due_time, scan_is_due

# 16 December 2026 is a Wednesday. Weekday numbers: Monday = 0, Wednesday = 2.
WED_1030 = datetime(2026, 12, 16, 10, 30)
WED_0800 = datetime(2026, 12, 16, 8, 0)


def test_daily_after_the_hour():
    assert latest_due_time(WED_1030, "daily", 9, 0) == datetime(2026, 12, 16, 9, 0)


def test_daily_before_the_hour():
    assert latest_due_time(WED_0800, "daily", 9, 0) == datetime(2026, 12, 15, 9, 0)


def test_weekly_picks_most_recent_weekday():
    assert latest_due_time(WED_1030, "weekly", 9, 0) == datetime(2026, 12, 14, 9, 0)


def test_weekly_same_day_before_the_hour():
    assert latest_due_time(WED_0800, "weekly", 9, 2) == datetime(2026, 12, 9, 9, 0)


def test_next_daily():
    assert next_due_time(WED_1030, "daily", 9, 0) == datetime(2026, 12, 17, 9, 0)


def test_next_weekly():
    assert next_due_time(WED_1030, "weekly", 9, 0) == datetime(2026, 12, 21, 9, 0)


def test_disabled_schedule_is_never_due():
    schedule = {"enabled": False, "frequency": "daily", "hour": 9, "weekday": 0}
    assert scan_is_due(WED_1030, schedule, None) is False


def test_never_run_is_due():
    schedule = {"enabled": True, "frequency": "daily", "hour": 9, "weekday": 0}
    assert scan_is_due(WED_1030, schedule, None) is True


def test_due_only_if_last_run_was_before_the_slot():
    schedule = {"enabled": True, "frequency": "daily", "hour": 9, "weekday": 0}
    assert scan_is_due(WED_1030, schedule, datetime(2026, 12, 15, 9, 5)) is True
    assert scan_is_due(WED_1030, schedule, datetime(2026, 12, 16, 9, 5)) is False