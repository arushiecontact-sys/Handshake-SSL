from pathlib import Path

dash = Path("dashboard.py")
text = dash.read_text(encoding="utf-8")

if "render_home_page" in text:
    print("Dashboard already patched.")
else:
    sign_out = (
        '        st.caption("Signed in: " + st.session_state.user_email)\n'
        '        st.button("Sign out", key="sign_out", on_click=st.logout, use_container_width=True)\n'
    )
    foot = (
        "        st.markdown(\n"
        "            '<div class=\"sidebar-foot\">CERTIFICATE HEALTH"
    )
    home = "def render_home(scans, df):\n"
    if text.count(sign_out) != 1 or text.count(foot) != 1 or text.count(home) != 1:
        print("NOT PATCHED: anchors not found exactly once")
        raise SystemExit
    Path("dashboard.py.bak").write_text(text, encoding="utf-8")
    text = text.replace(sign_out, "", 1)
    text = text.replace(foot, '        st.markdown("---")\n' + sign_out + foot, 1)
    text = text.replace(
        home,
        home + "    from home_page import render_home_page\n"
        "    render_home_page(ENTRIES, scans, go)\n"
        "    return\n",
        1,
    )
    dash.write_text(text, encoding="utf-8")
    print("Dashboard patched. Backup: dashboard.py.bak")

page = Path("home_page.py")
if page.exists():
    body = page.read_text(encoding="utf-8")
    body = body.replace("from account import account_bar\n", "").replace("    account_bar()\n", "")
    page.write_text(body, encoding="utf-8")
    print("home_page.py cleaned.")
else:
    print("home_page.py is missing from this folder.")
