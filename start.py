import os
import subprocess
import sys

folder = os.path.dirname(os.path.abspath(__file__))

print("Starting the scheduler and the dashboard. Press Ctrl+C to stop both.")

scheduler_process = subprocess.Popen([sys.executable, "scheduler.py"], cwd=folder)
dashboard_process = subprocess.Popen(
    [sys.executable, "-m", "streamlit", "run", "dashboard.py"], cwd=folder
)

try:
    dashboard_process.wait()
except KeyboardInterrupt:
    print("Stopping...")
finally:
    for process in (scheduler_process, dashboard_process):
        if process.poll() is None:
            process.terminate()