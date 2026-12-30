from datetime import datetime, timezone
from html import escape

import streamlit as st

from expiry_monitor import check_expiry

DEFAULT_DESIGN = "A"
LINE_1 = "Every certificate."
LINE_2 = "Under watch."
KICKER = "SSL / TLS CERTIFICATE MONITOR"
LAYOUT_A = [[2, 1, 1], [1, 1, 2], [1]]

CSS = """
<style>
:root {
    --hp-text: var(--text, #F2EEE6);
    --hp-muted: var(--muted, #9A968C);
    --hp-line: var(--line, #2B2D35);
    --hp-line2: var(--line-strong, #34363F);
    --hp-accent: var(--accent, #FF5A1F);
    --hp-accent-text: var(--accent-text, #FF5A1F);
    --hp-ok: var(--ok, #B8E02A);
    --hp-warn: var(--warn, #FFB020);
    --hp-bad: var(--bad, #FF4D4D);
    --hp-a: var(--panel-a, #1D1E25);
    --hp-b: var(--panel-b, #121317);
    --hp-bg: var(--bg1, #121318);
    --hp-shadow: var(--shadow, rgba(0, 0, 0, 0.4));
    --hp-tint: var(--tint, rgba(255, 90, 31, 0.08));
}
.hp-kicker {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.2em;
    color: var(--hp-accent-text);
    margin-bottom: 1rem;
}
.hp-stats {
    display: flex;
    flex-wrap: wrap;
    gap: 2.4rem;
    margin-top: 1.6rem;
    padding-top: 1.2rem;
    border-top: 1px solid var(--hp-line);
}
.hp-stat b {
    display: block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 2.4rem;
    font-weight: 500;
    line-height: 1;
    color: var(--hp-text);
}
.hp-stat span {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--hp-muted);
}
.hp-stat.ok b { color: var(--hp-ok); }
.hp-stat.warn b { color: var(--hp-warn); }
.hp-stat.bad b { color: var(--hp-bad); }
.hp-switch {
    margin-top: 1.6rem;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.1em;
    color: var(--hp-muted);
}
.hp-switch a { margin-left: 0.8rem; text-decoration: none; }
.st-key-account_bar {
    margin-top: 2.4rem;
    padding-top: 1.2rem;
    border-top: 1px solid var(--hp-line);
}
.acct { font-family: 'IBM Plex Mono', monospace; font-size: 0.8rem; color: var(--hp-muted); }
.acct b { color: var(--hp-text); font-weight: 500; }
.st-key-account_bar .stButton > button { width: 100%; min-height: 2.8rem; font-weight: 700; }

.hpa-title {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: clamp(3rem, 7.5vw, 6.2rem);
    line-height: 0.98;
    letter-spacing: -0.03em;
    color: var(--hp-text);
    animation: hp-rise 0.7s ease both;
}
.hpa-title span { color: var(--hp-accent); }
[class*="st-key-tilea_"] {
    border: 1px solid var(--hp-line2);
    border-top: 4px solid var(--hp-accent);
    border-radius: 6px 26px 6px 26px;
    padding: 1.5rem 1.5rem 1.2rem 1.5rem;
    min-height: 13rem;
    background: linear-gradient(160deg, var(--hp-a) 0%, var(--hp-b) 100%);
    box-shadow: 0 18px 40px var(--hp-shadow);
    transition: transform 0.35s ease, border-color 0.3s ease;
    animation: hp-in 0.8s cubic-bezier(0.2, 0.8, 0.2, 1) both;
}
[class*="st-key-tilea_"]:hover { transform: translateY(-8px); border-color: var(--hp-accent); }
.hpa-num {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 3.2rem;
    line-height: 0.9;
    color: transparent;
    -webkit-text-stroke: 1.5px var(--hp-accent);
}
.hpa-name {
    margin-top: 0.8rem;
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 1.6rem;
    letter-spacing: -0.02em;
    color: var(--hp-text);
}
.hpa-text {
    margin-top: 0.5rem;
    min-height: 2.6rem;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.8rem;
    line-height: 1.6;
    color: var(--hp-muted);
}
[class*="st-key-tilea_"] .stButton > button { width: 100%; min-height: 3rem; font-weight: 700; }

.hpb-head { display: flex; align-items: center; gap: 2.6rem; flex-wrap: wrap; }
.hpb-title {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: clamp(2.2rem, 4.6vw, 3.6rem);
    line-height: 1;
    letter-spacing: -0.03em;
    color: var(--hp-text);
}
.hpb-title span { color: var(--hp-accent); }
.hpb-ring {
    flex: none;
    width: 14rem;
    height: 14rem;
    border-radius: 50%;
    display: grid;
    place-items: center;
    background: conic-gradient(var(--hp-ok) 0 var(--a), var(--hp-warn) var(--a) var(--b), var(--hp-bad) var(--b) 100%);
    box-shadow: 0 18px 40px var(--hp-shadow);
    animation: hp-rise 0.8s ease both;
}
.hpb-ring.empty { background: var(--hp-line2); }
.hpb-in {
    width: 10.6rem;
    height: 10.6rem;
    border-radius: 50%;
    display: grid;
    place-content: center;
    text-align: center;
    background: var(--hp-bg);
}
.hpb-in b { font-family: 'IBM Plex Mono', monospace; font-size: 2.8rem; font-weight: 500; color: var(--hp-text); }
.hpb-in span {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--hp-muted);
}
.hpb-list { margin-top: 2rem; }
.hpb-list-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.74rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--hp-accent-text);
    margin-bottom: 0.4rem;
}
.hpb-item {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    padding: 0.85rem 0;
    border-bottom: 1px solid var(--hp-line);
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.85rem;
    color: var(--hp-text);
}
.hpb-item i { margin-left: auto; font-style: normal; color: var(--hp-muted); }
.hpb-dot { width: 0.6rem; height: 0.6rem; border-radius: 50%; background: var(--c); flex: none; }
.hpb-dot.warn { --c: var(--hp-warn); }
.hpb-dot.bad { --c: var(--hp-bad); }
.hpb-clear { padding: 0.9rem 0; font-family: 'IBM Plex Mono', monospace; font-size: 0.85rem; color: var(--hp-ok); }
[class*="st-key-rowb_"] {
    border-bottom: 1px solid var(--hp-line);
    padding: 0.7rem 0.3rem;
    transition: background 0.25s ease, padding-left 0.25s ease;
}
[class*="st-key-rowb_"]:hover { background: var(--hp-tint); padding-left: 0.9rem; }
.hpb-n { font-family: 'IBM Plex Mono', monospace; font-size: 0.74rem; color: var(--hp-accent-text); }
.hpb-t {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 1.2rem;
    letter-spacing: -0.01em;
    color: var(--hp-text);
}
.hpb-d { font-family: 'IBM Plex Mono', monospace; font-size: 0.72rem; color: var(--hp-muted); }
[class*="st-key-rowb_"] .stButton > button { width: 100%; min-height: 2.6rem; font-weight: 700; }

.hpc-title {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: clamp(3.4rem, 9vw, 8rem);
    line-height: 0.92;
    letter-spacing: -0.04em;
    color: var(--hp-text);
    animation: hp-rise 0.7s ease both;
}
.hpc-title span { color: var(--hp-accent); }
.hpc-status {
    margin: 1.6rem 0 2.2rem 0;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.9rem;
    color: var(--hp-muted);
}
.hpc-status b { color: var(--hp-text); font-weight: 500; }
[class*="st-key-rowc_"] {
    border-top: 1px solid var(--hp-line2);
    padding: 1.1rem 0;
    transition: background 0.3s ease, padding-left 0.3s ease;
    animation: hp-in 0.8s cubic-bezier(0.2, 0.8, 0.2, 1) both;
}
[class*="st-key-rowc_"]:hover { background: var(--hp-tint); padding-left: 1.4rem; }
.hpc-row { display: flex; align-items: baseline; flex-wrap: wrap; gap: 1.6rem; }
.hpc-n { font-family: 'IBM Plex Mono', monospace; font-size: 0.9rem; color: var(--hp-accent-text); }
.hpc-t {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: clamp(1.8rem, 3.4vw, 2.8rem);
    letter-spacing: -0.03em;
    color: var(--hp-text);
}
.hpc-d { font-family: 'IBM Plex Mono', monospace; font-size: 0.8rem; color: var(--hp-muted); }
[class*="st-key-rowc_"] .stButton > button { width: 100%; min-height: 2.8rem; font-weight: 700; }

@keyframes hp-rise {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: none; }
}
@keyframes hp-in {
    from { opacity: 0; translate: 0 50px; }
    to { opacity: 1; translate: 0 0; }
}
@media (prefers-reduced-motion: reduce) {
    .hpa-title, .hpb-ring, .hpc-title, [class*="st-key-tilea_"], [class*="st-key-rowc_"] { animation: none; }
}
</style>
"""


def summarize(scans):
    ok = warn = bad = 0
    watch = []
    for row in scans:
        name = row.get("hostname", "?")
        if row.get("status") == "VALID" and row.get("expires_on"):
            expires = datetime.fromisoformat(row["expires_on"])
            days = (expires - datetime.now(timezone.utc)).days
            level = check_expiry(days)["level"]
            if level == "OK":
                ok += 1
            elif level == "WARNING":
                warn += 1
                watch.append((1, name, str(days) + " days left", "warn"))
            else:
                bad += 1
                watch.append((0, name, level.lower() + ", " + str(days) + " days", "bad"))
        else:
            bad += 1
            watch.append((0, name, str(row.get("error") or "not scanned"), "bad"))
    watch.sort(key=lambda item: (item[0], item[1]))
    return {"total": len(scans), "ok": ok, "warn": warn, "bad": bad, "watch": watch}


def stat_html(stats):
    items = [
        ("", stats["total"], "domains"),
        ("ok", stats["ok"], "healthy"),
        ("warn", stats["warn"], "warnings"),
        ("bad", stats["bad"], "problems"),
    ]
    parts = ['<div class="hp-stats">']
    for kind, number, label in items:
        parts.append('<div class="hp-stat ' + kind + '"><b>' + str(number) + "</b><span>" + label + "</span></div>")
    parts.append("</div>")
    return "".join(parts)


def tile_a(entry, go):
    name, number, title, text = entry
    with st.container(key="tilea_" + name):
        st.markdown(
            '<div class="hpa-num">/' + escape(str(number)) + "</div>"
            '<div class="hpa-name">' + escape(title) + "</div>"
            '<div class="hpa-text">' + escape(text) + "</div>",
            unsafe_allow_html=True,
        )
        st.button("Enter →", key="btn_a_" + name, on_click=go, args=(name,))


def render_a(entries, stats, go):
    st.markdown(
        '<div class="hp-kicker">' + KICKER + "</div>"
        '<div class="hpa-title">' + escape(LINE_1) + "<br><span>" + escape(LINE_2) + "</span></div>"
        + stat_html(stats),
        unsafe_allow_html=True,
    )
    st.write("")
    queue = list(entries)
    for ratios in LAYOUT_A:
        columns = st.columns(ratios, gap="large")
        for column in columns:
            if queue:
                with column:
                    tile_a(queue.pop(0), go)
    while queue:
        columns = st.columns(3, gap="large")
        for column in columns:
            if queue:
                with column:
                    tile_a(queue.pop(0), go)


def render_b(entries, stats, go):
    total = stats["total"]
    if total:
        a = round(stats["ok"] / total * 100)
        b = round((stats["ok"] + stats["warn"]) / total * 100)
        percent = str(a) + "%"
        ring = '<div class="hpb-ring" style="--a:' + str(a) + "%;--b:" + str(b) + '%">'
    else:
        percent = "-"
        ring = '<div class="hpb-ring empty">'

    items = []
    for rank, name, label, kind in stats["watch"][:6]:
        items.append(
            '<div class="hpb-item"><span class="hpb-dot ' + kind + '"></span><b>'
            + escape(name) + "</b><i>" + escape(label) + "</i></div>"
        )
    if total and not items:
        items.append('<div class="hpb-clear">All clear. Every certificate is healthy.</div>')
    if not total:
        items.append('<div class="hpb-clear">No domains yet. Open Add domains to start.</div>')

    left, right = st.columns([5, 3], gap="large")
    with left:
        st.markdown(
            '<div class="hp-kicker">' + KICKER + "</div>"
            '<div class="hpb-head">' + ring
            + '<div class="hpb-in"><b>' + percent + "</b><span>healthy</span></div></div>"
            '<div class="hpb-title">' + escape(LINE_1) + "<br><span>" + escape(LINE_2) + "</span></div></div>"
            + stat_html(stats)
            + '<div class="hpb-list"><div class="hpb-list-title">Needs attention</div>' + "".join(items) + "</div>",
            unsafe_allow_html=True,
        )
    with right:
        st.markdown('<div class="hp-kicker">WHERE TO?</div>', unsafe_allow_html=True)
        for name, number, title, text in entries:
            with st.container(key="rowb_" + name):
                text_col, button_col = st.columns([4, 1], vertical_alignment="center")
                text_col.markdown(
                    '<div class="hpb-n">/' + escape(str(number)) + "</div>"
                    '<div class="hpb-t">' + escape(title) + "</div>"
                    '<div class="hpb-d">' + escape(text) + "</div>",
                    unsafe_allow_html=True,
                )
                button_col.button("→", key="btn_b_" + name, on_click=go, args=(name,))


def render_c(entries, stats, go):
    st.markdown(
        '<div class="hp-kicker">' + KICKER + "</div>"
        '<div class="hpc-title">' + escape(LINE_1) + "<br><span>" + escape(LINE_2) + "</span></div>"
        '<div class="hpc-status"><b>' + str(stats["total"]) + "</b> domains &nbsp;·&nbsp; <b>"
        + str(stats["ok"]) + "</b> healthy &nbsp;·&nbsp; <b>"
        + str(stats["warn"] + stats["bad"]) + "</b> need attention</div>",
        unsafe_allow_html=True,
    )
    for name, number, title, text in entries:
        with st.container(key="rowc_" + name):
            text_col, button_col = st.columns([6, 1], vertical_alignment="center")
            text_col.markdown(
                '<div class="hpc-row"><span class="hpc-n">/' + escape(str(number)) + "</span>"
                '<span class="hpc-t">' + escape(title) + "</span>"
                '<span class="hpc-d">' + escape(text) + "</span></div>",
                unsafe_allow_html=True,
            )
            button_col.button("Enter →", key="btn_c_" + name, on_click=go, args=(name,))


DESIGNS = {"A": render_a, "B": render_b, "C": render_c}


def design_links(current):
    mode = st.query_params.get("mode")
    extra = "&mode=" + str(mode) if mode in ("light", "dark") else ""
    links = []
    for letter in DESIGNS:
        label = "[" + letter + "]" if letter == current else letter
        links.append('<a href="?home=' + letter + extra + '" target="_self">' + label + "</a>")
    return '<div class="hp-switch">HOME DESIGN ' + " ".join(links) + "</div>"


def render_home_page(entries, scans, go):
    choice = str(st.query_params.get("home", DEFAULT_DESIGN)).upper()
    if choice not in DESIGNS:
        choice = DEFAULT_DESIGN
    st.markdown(CSS, unsafe_allow_html=True)
    DESIGNS[choice](entries, summarize(scans), go)
    st.markdown(design_links(choice), unsafe_allow_html=True)
