from datetime import datetime

import streamlit as st

from database import get_setting, set_setting
from scheduler import WEEKDAYS, get_schedule, next_due_time, scan_is_due


def schedule_panel():
    st.header("Automatic scanning")
    schedule = get_schedule()

    with st.form("schedule_form"):
        enabled = st.checkbox("Scan automatically", value=schedule["enabled"])
        frequency = st.selectbox(
            "How often", ["daily", "weekly"],
            index=0 if schedule["frequency"] == "daily" else 1,
        )
        weekday = st.selectbox("Day (weekly only)", WEEKDAYS, index=schedule["weekday"])
        hour = st.selectbox(
            "Time (24-hour)", list(range(24)), index=schedule["hour"],
            format_func=lambda h: str(h).zfill(2) + ":00",
        )
        saved = st.form_submit_button("Save schedule")

    if saved:
        set_setting("schedule_enabled", "1" if enabled else "0")
        set_setting("schedule_frequency", frequency)
        set_setting("schedule_weekday", WEEKDAYS.index(weekday))
        set_setting("schedule_hour", hour)
        st.success("Schedule saved.")
        schedule = get_schedule()

    last_run = get_setting("last_scheduled_run")
    last_time = datetime.fromisoformat(last_run) if last_run else None
    now = datetime.now()

    if not schedule["enabled"]:
        st.caption("Automatic scanning is off.")
    elif scan_is_due(now, schedule, last_time):
        st.caption("A scan is due. It runs as soon as scheduler.py is running.")
    else:
        next_run = next_due_time(now, schedule["frequency"], schedule["hour"], schedule["weekday"])
        st.caption("Next scan: " + next_run.strftime("%a %d %b %Y, %H:%M"))

    st.caption("Last automatic scan: " + (last_run.replace("T", " ") if last_run else "never"))
    st.caption("Scans only run while scheduler.py is running (start.py runs it for you).")