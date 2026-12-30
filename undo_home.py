from pathlib import Path

p = Path("dashboard.py")
t = p.read_text(encoding="utf-8")
cut = "    from home_page import render_home_page\n    render_home_page(ENTRIES, scans, go)\n    return\n"
if cut in t:
    p.write_text(t.replace(cut, "", 1), encoding="utf-8")
    print("Old home page restored. Sign out stays under the menu.")
else:
    print("Nothing to undo.")
