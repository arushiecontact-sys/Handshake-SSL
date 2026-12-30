from pathlib import Path

p = Path("dashboard.py")
t = p.read_text(encoding="utf-8")
if "apply_smooth" in t:
    print("Already patched.")
    raise SystemExit
anchor = "st.session_state.user_email = require_google_user()\n"
if t.count(anchor) != 1:
    print("NOT PATCHED: login line not found exactly once")
    raise SystemExit
Path("dashboard.py.smooth.bak").write_text(t, encoding="utf-8")
p.write_text(t.replace(anchor, anchor + "from smooth import apply_smooth; apply_smooth()\n", 1), encoding="utf-8")
print("Smooth animations added. Backup: dashboard.py.smooth.bak")
