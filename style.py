from datetime import datetime, timezone
from html import escape
import math

import streamlit as st

from expiry_monitor import check_expiry


CSS = """
<style>
body, .stApp, .stApp input, .stApp textarea, .stApp select, .stApp button {
    font-family: "Instrument Sans", system-ui, sans-serif;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {
    font-family: "Syne", "Instrument Sans", system-ui, sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: -.035em;
}
.stApp h1 { font-size: clamp(2rem, 3.6vw, 3rem) !important; }
.stApp h2 { font-size: clamp(1.45rem, 2.4vw, 2rem) !important; }
.stApp code, .stApp pre, .stApp [data-testid="stMetricValue"] {
    font-family: "IBM Plex Mono", ui-monospace, monospace !important;
}
.stDeployButton, [data-testid="stDeployButton"] { display: none !important; }

.hero {
    position: relative;
    overflow: hidden;
    margin: .35rem 0 2.1rem;
    border: 1px solid var(--line-strong);
    border-radius: 22px;
    color: var(--text);
    background: var(--hero-bg);
    box-shadow: var(--hero-shadow);
}
.hero--landing {
    display: grid;
    grid-template-columns: minmax(0, 1.05fr) minmax(280px, .95fr);
    align-items: center;
    gap: clamp(1rem, 4vw, 4.3rem);
    min-height: 390px;
    padding: clamp(1.5rem, 4vw, 3.4rem);
}
.hero-copy { min-width: 0; position: relative; z-index: 1; }
.hero-eyebrow, .section-kicker {
    display: flex;
    align-items: center;
    gap: .65rem;
    color: var(--hero-muted);
    font-family: "IBM Plex Mono", ui-monospace, monospace;
    font-size: .74rem;
    letter-spacing: .12em;
    text-transform: uppercase;
}
.hero-eyebrow::before {
    content: "";
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--ok);
    box-shadow: 0 0 0 4px color-mix(in srgb, var(--ok) 18%, transparent);
}
.hero-title {
    max-width: 12ch;
    margin: 1.1rem 0 .9rem;
    color: var(--hero-text);
    font-family: "Syne", system-ui, sans-serif;
    font-size: clamp(2.8rem, 5.1vw, 5.25rem);
    font-weight: 800;
    letter-spacing: -.065em;
    line-height: .98;
}
.hero-title em { color: var(--accent); font-style: normal; }
.hero-quote {
    max-width: 47ch;
    color: var(--hero-muted);
    font-size: clamp(.98rem, 1.2vw, 1.1rem);
    line-height: 1.65;
}
.hero-counts {
    display: flex;
    flex-wrap: wrap;
    gap: .55rem 1.25rem;
    margin-top: 1.65rem;
    color: var(--hero-muted);
    font-size: .88rem;
}
.hero-counts span { display: inline-flex; align-items: baseline; gap: .45rem; }
.hero-counts b {
    color: var(--hero-text);
    font-family: "IBM Plex Mono", ui-monospace, monospace;
    font-size: 1.15rem;
    font-weight: 600;
}
.hero-counts .good b { color: var(--ok); }
.hero-counts .attention b { color: var(--warning); }
.hero-visual {
    position: relative;
    min-width: 0;
    width: 100%;
    max-width: 510px;
    justify-self: end;
}
.hero-visual svg { display: block; width: 100%; height: auto; overflow: visible; }
.hero-visual .sheet { fill: var(--visual-sheet); stroke: var(--visual-line); stroke-width: 1.4; }
.hero-visual .sheet-rule { stroke: var(--visual-line); stroke-width: 1.3; }
.hero-visual .cert-line { stroke: var(--visual-line); stroke-width: 5; stroke-linecap: round; }
.hero-visual .cert-line--short { stroke: var(--accent); opacity: .82; }
.hero-visual .route { fill: none; stroke: var(--visual-line); stroke-width: 1.4; stroke-dasharray: 4 7; }
.hero-visual .scan-route {
    fill: none;
    stroke: var(--accent);
    stroke-width: 2.5;
    stroke-dasharray: 10 120;
    stroke-linecap: round;
    animation: certificate-scan 6.5s ease-in-out infinite;
}
.hero-visual .node { fill: var(--hero-bg); stroke: var(--visual-line); stroke-width: 1.5; }
.hero-visual .node-core { fill: var(--ok); }
.hero-visual .node-core--attention { fill: var(--warning); }
.hero-visual .scan-dot { animation: node-arrive 6.5s ease-in-out infinite; transform-origin: center; }
.hero-visual .visual-label {
    fill: var(--hero-muted);
    font-family: "IBM Plex Mono", ui-monospace, monospace;
    font-size: 10px;
    letter-spacing: 1px;
}
.hero-visual .visual-value {
    fill: var(--hero-text);
    font-family: "Syne", system-ui, sans-serif;
    font-size: 16px;
    font-weight: 700;
}
.hero-visual .visual-badge { fill: color-mix(in srgb, var(--ok) 18%, var(--hero-bg)); }
.hero-visual .visual-check { fill: var(--ok); }
.hero--compact {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.5rem;
    padding: .78rem 1.1rem;
    border-radius: 12px;
    margin-bottom: 1.4rem;
}
.hero-compact-brand { color: var(--hero-text); font-family: "Syne", sans-serif; font-weight: 700; }
.hero-compact-stats { display: flex; flex-wrap: wrap; gap: .45rem 1rem; color: var(--hero-muted); font-size: .82rem; }
.hero-compact-stats b { color: var(--hero-text); font-family: "IBM Plex Mono", monospace; }
.hero-compact-stats .good b { color: var(--ok); }
.hero-compact-stats .attention b { color: var(--warning); }
.hero-compact-latest { color: var(--hero-muted); font-size: .75rem; text-align: right; }
.hero-compact-latest b { display: block; color: var(--hero-text); font-family: "IBM Plex Mono", monospace; font-size: .78rem; font-weight: 500; }

.home-intro {
    display: flex;
    align-items: end;
    justify-content: space-between;
    gap: 1rem;
    margin: .4rem 0 .85rem;
}
.home-intro h2 {
    margin: .25rem 0 0;
    color: var(--text);
    font-family: "Syne", sans-serif;
    font-size: clamp(1.45rem, 2.2vw, 2rem);
    letter-spacing: -.04em;
}
.home-intro p { margin: .3rem 0 0; color: var(--muted); font-size: .92rem; }
.home-queue-note { color: var(--muted); font-family: "IBM Plex Mono", monospace; font-size: .76rem; white-space: nowrap; }
.home-priority-note {
    display: flex;
    align-items: center;
    gap: .55rem;
    margin: 0 0 .3rem;
    color: var(--muted);
    font-size: .82rem;
}
.home-priority-pulse { width: .48rem; height: .48rem; border-radius: 50%; background: var(--warning); box-shadow: 0 0 0 4px color-mix(in srgb, var(--warning) 15%, transparent); }
.home-clear-note {
    display: flex;
    align-items: center;
    gap: .75rem;
    margin: 0 0 .35rem;
    color: var(--text);
}
.home-clear-mark {
    display: grid;
    width: 1.7rem;
    height: 1.7rem;
    place-items: center;
    border-radius: 50%;
    color: var(--ok);
    background: color-mix(in srgb, var(--ok) 13%, var(--surface));
}
.home-clear-note strong, .home-clear-note span:not(.home-clear-mark) { display: block; }
.home-clear-note div span { margin-top: .08rem; color: var(--muted); font-size: .82rem; }
.renewal-list { margin: .55rem 0 1.1rem; border-top: 1px solid var(--line); }
.renewal-item {
    display: grid;
    grid-template-columns: 3px minmax(0, 1fr) auto max-content;
    align-items: center;
    gap: .8rem;
    min-height: 4.2rem;
    padding: .65rem .45rem;
    border-bottom: 1px solid var(--line);
    --renewal-color: var(--accent);
}
.renewal-item--ok { --renewal-color: var(--ok); }
.renewal-item--warning, .renewal-item--critical, .renewal-item--expired { --renewal-color: var(--warning); }
.renewal-item--invalid, .renewal-item--not-scanned { --renewal-color: var(--accent); }
.renewal-marker { width: 3px; height: 2.15rem; border-radius: 4px; background: var(--renewal-color); }
.renewal-copy { display: flex; min-width: 0; flex-direction: column; gap: .13rem; }
.renewal-copy strong { overflow: hidden; color: var(--text); font-size: .96rem; font-weight: 650; text-overflow: ellipsis; white-space: nowrap; }
.renewal-copy span { overflow: hidden; color: var(--muted); font-size: .8rem; text-overflow: ellipsis; white-space: nowrap; }
.renewal-level { padding: .25rem .55rem; border: 1px solid color-mix(in srgb, var(--renewal-color) 38%, var(--line)); border-radius: 999px; color: var(--renewal-color); font-family: "IBM Plex Mono", monospace; font-size: .66rem; letter-spacing: .04em; white-space: nowrap; }
.renewal-countdown { min-width: 6rem; color: var(--text); font-family: "IBM Plex Mono", monospace; font-size: .78rem; text-align: right; white-space: nowrap; }
.empty-home {
    padding: 2rem;
    border: 1px dashed var(--line-strong);
    border-radius: 14px;
    color: var(--muted);
    background: var(--surface);
    line-height: 1.7;
}

.stApp .stButton > button,
.stApp .stDownloadButton > button,
.stApp [data-testid="stFormSubmitButton"] > button {
    min-height: 2.6rem;
    border-radius: 8px;
    font-size: .92rem;
    font-weight: 600;
    transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease, transform 160ms ease;
}
.stApp .stButton > button:hover,
.stApp .stDownloadButton > button:hover { transform: translateY(-1px); }

@keyframes certificate-scan {
    0%, 8% { stroke-dashoffset: 0; opacity: .05; }
    18%, 72% { stroke-dashoffset: -126; opacity: .9; }
    88%, 100% { stroke-dashoffset: -252; opacity: .05; }
}
@keyframes node-arrive {
    0%, 17%, 100% { opacity: .4; transform: scale(.85); }
    28%, 50% { opacity: 1; transform: scale(1.12); }
    60%, 90% { opacity: .58; transform: scale(1); }
}
.hero-visual .radar-shell { fill: color-mix(in srgb, var(--hero-bg) 82%, transparent); stroke: var(--visual-line); stroke-width: 1.2; }
.hero-visual .radar-ring { fill: none; stroke: var(--visual-line); stroke-width: 1; opacity: .64; }
.hero-visual .radar-axis { stroke: var(--visual-line); stroke-width: 1; stroke-dasharray: 2 7; opacity: .45; }
.hero-visual .radar-sweep { transform-box: view-box; transform-origin: center; animation: radar-spin 18s linear infinite; }
.hero-visual .radar-sector { fill: url(#radar-sweep-gradient); }
.hero-visual .radar-hand { stroke: var(--accent); stroke-width: 1.2; opacity: .78; }
.hero-visual .radar-node { stroke: var(--hero-bg); stroke-width: 2.5; }
.hero-visual .radar-node--ok { fill: var(--ok); }
.hero-visual .radar-node--warning { fill: var(--warning); }
.hero-visual .radar-node--critical, .hero-visual .radar-node--invalid, .hero-visual .radar-node--issue { fill: var(--danger); }
.hero-visual .radar-pulse { fill: none; stroke: var(--warning); stroke-width: 1.1; opacity: 0; transform-box: fill-box; transform-origin: center; animation: radar-pulse 3.8s ease-out infinite; }
.hero-visual .radar-pulse--critical, .hero-visual .radar-pulse--invalid, .hero-visual .radar-pulse--issue { stroke: var(--danger); }
.hero-visual .radar-pulse--ok { stroke: var(--ok); }
.hero-visual .radar-topline { fill: var(--hero-muted); font-family: "IBM Plex Mono", monospace; font-size: 12px; letter-spacing: 1.4px; }
.hero-visual .radar-core { fill: var(--visual-sheet); stroke: var(--visual-line); stroke-width: 1.1; }
.hero-visual .radar-core-label { fill: var(--hero-muted); font-family: "IBM Plex Mono", monospace; font-size: 10px; letter-spacing: 1px; }
.hero-visual .radar-core-value { fill: var(--hero-text); font-family: "Syne", sans-serif; font-size: 31px; font-weight: 800; letter-spacing: -1px; }
.hero-visual .radar-core-domain { fill: var(--hero-muted); font-family: "Instrument Sans", sans-serif; font-size: 10px; }
.hero-visual .radar-legend { fill: var(--hero-muted); font-family: "IBM Plex Mono", monospace; font-size: 10px; letter-spacing: .5px; }
.hero-visual .radar-legend-dot--ok { fill: var(--ok); }
.hero-visual .radar-legend-dot--warning { fill: var(--warning); }
.hero-visual .radar-legend-dot--issue { fill: var(--danger); }
@keyframes radar-spin { to { transform: rotate(360deg); } }
@keyframes radar-pulse { 0%, 100% { opacity: .1; transform: scale(.65); } 40% { opacity: .68; transform: scale(1.45); } }
@media (max-width: 1100px) {
    .hero--landing { grid-template-columns: 1fr; min-height: 0; }
    .hero-visual { max-width: 450px; justify-self: center; }
    .hero-title { max-width: 14ch; font-size: clamp(2.65rem, 8vw, 4.5rem); }
}
@media (max-width: 600px) {
    .hero--landing { padding: 1.35rem; border-radius: 16px; }
    .hero-visual { margin-top: -.6rem; }
    .hero--compact { align-items: flex-start; flex-direction: column; gap: .55rem; }
    .hero-compact-latest { text-align: left; }
    .home-intro { align-items: flex-start; flex-direction: column; }
.home-queue-note { margin-top: -.5rem; }
.renewal-item { grid-template-columns: 3px minmax(0, 1fr) auto; gap: .6rem; }
.renewal-copy { grid-column: 2; grid-row: 1 / span 2; }
.renewal-level { grid-column: 3; grid-row: 1; }
.renewal-countdown { grid-column: 3; grid-row: 2; min-width: 0; }
}
@media (prefers-reduced-motion: reduce) {
    .hero-visual .scan-route, .hero-visual .scan-dot, .hero-visual .radar-sweep, .hero-visual .radar-pulse { animation: none !important; }
    .stApp .stButton > button, .stApp .stDownloadButton > button { transition: none !important; }
}
</style>
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def _days(row):
    if not row.get("expires_on"):
        return None
    expiry = datetime.fromisoformat(row["expires_on"])
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    return (expiry - datetime.now(timezone.utc)).days


def hero_html(scans, landing=False):
    total = len(scans)
    healthy = 0
    attention = 0
    latest = None
    expiring = []
    radar_nodes = []

    for index, row in enumerate(scans):
        days = _days(row)
        if row.get("status") == "VALID" and days is not None:
            level = check_expiry(days)["level"]
            if level == "OK":
                healthy += 1
            else:
                attention += 1
            expiring.append((days, row.get("hostname", "")))
            node_level = {
                "OK": "ok", "WARNING": "warning", "CRITICAL": "critical", "EXPIRED": "critical",
            }.get(level, "issue")
            radius = 54 + min(max(days, 0), 90) * .82
        else:
            attention += 1
            node_level = "invalid" if row.get("status") == "INVALID" else "issue"
            radius = 128
        angle = -math.pi / 2 + index * 2.399963229728653
        x = round(260 + math.cos(angle) * radius, 1)
        y = round(171 + math.sin(angle) * radius, 1)
        radar_nodes.append(
            '<circle class="radar-pulse radar-pulse--' + node_level + '" cx="' + str(x) + '" cy="' + str(y)
            + '" r="9" style="animation-delay:' + str(round(index * .19, 2)) + 's"/>'
            '<circle class="radar-node radar-node--' + node_level + '" cx="' + str(x) + '" cy="' + str(y) + '" r="4.5"/>'
        )
        scanned_at = row.get("scanned_at")
        if scanned_at and (latest is None or scanned_at > latest):
            latest = scanned_at

    last_text = latest[:16].replace("T", " ") + " UTC" if latest else "No scans yet"
    if not landing:
        return (
            '<div class="hero hero--compact">'
            '<div class="hero-compact-brand">Handshake</div>'
            '<div class="hero-compact-stats">'
            '<span><b>' + str(total) + '</b> monitored</span>'
            '<span class="good"><b>' + str(healthy) + '</b> healthy</span>'
            '<span class="attention"><b>' + str(attention) + '</b> need attention</span>'
            '</div><div class="hero-compact-latest">Last scan<b>' + escape(last_text) + '</b></div></div>'
        )

    expiring.sort(key=lambda item: item[0])
    if expiring:
        nearest_days, nearest_host = expiring[0]
        center_label = "OVERDUE" if nearest_days < 0 else ("DUE TODAY" if nearest_days == 0 else "NEXT EXPIRY")
        center_value = str(abs(nearest_days)) + "d" if nearest_days < 0 else str(nearest_days) + "d"
        center_domain = escape(nearest_host)
    else:
        center_label, center_value, center_domain = "NEXT EXPIRY", "—", "Awaiting a valid scan"

    if total:
        quote = "A clear view of every monitored certificate, so renewals never arrive as a surprise."
    else:
        quote = "Bring certificate expiry dates into the open, then act before they interrupt a service."

    radar_description = (
        "Renewal radar showing " + str(total) + " monitored certificates; "
        + ("the closest valid expiry is " + center_value + " for " + str(nearest_host) if expiring else "no valid expiry date is available yet")
        + "."
    )
    svg = (
        '<svg viewBox="0 0 520 345" role="img" aria-label="' + escape(radar_description) + '">'
        '<defs><radialGradient id="radar-glow"><stop offset="0" stop-color="var(--accent)" stop-opacity=".08"/><stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="radar-sweep-gradient" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="var(--accent)" stop-opacity=".02"/><stop offset="1" stop-color="var(--accent)" stop-opacity=".32"/></linearGradient></defs>'
        '<text class="radar-topline" x="260" y="21" text-anchor="middle">RENEWAL RADAR · 90 DAY HORIZON</text>'
        '<circle cx="260" cy="171" r="151" fill="url(#radar-glow)"/>'
        '<circle class="radar-shell" cx="260" cy="171" r="132"/>'
        '<circle class="radar-ring" cx="260" cy="171" r="84"/><circle class="radar-ring" cx="260" cy="171" r="55"/>'
        '<path class="radar-axis" d="M128 171h264M260 39v264M167 78l186 186M353 78L167 264"/>'
        '<g class="radar-sweep"><path class="radar-sector" d="M260 171L260 40A131 131 0 0 1 352.6 78.4Z"/><line class="radar-hand" x1="260" y1="171" x2="260" y2="40"/></g>'
        + "".join(radar_nodes)
        + '<circle class="radar-core" cx="260" cy="171" r="43"/>'
        + '<text class="radar-core-label" x="260" y="153" text-anchor="middle">' + escape(center_label) + '</text>'
        + '<text class="radar-core-value" x="260" y="183" text-anchor="middle">' + escape(center_value) + '</text>'
        + '<text class="radar-core-domain" x="260" y="199" text-anchor="middle">' + center_domain[:25] + '</text>'
        + '<circle class="radar-legend-dot--ok" cx="161" cy="326" r="3.5"/><text class="radar-legend" x="170" y="329">HEALTHY</text>'
        + '<circle class="radar-legend-dot--warning" cx="248" cy="326" r="3.5"/><text class="radar-legend" x="257" y="329">EXPIRING</text>'
        + '<circle class="radar-legend-dot--issue" cx="345" cy="326" r="3.5"/><text class="radar-legend" x="354" y="329">CHECK</text>'
        + '</svg>'
    )
    return (
        '<div class="hero hero--landing">'
        '<div class="hero-copy">'
        '<div class="hero-eyebrow">Certificate monitoring / live watch</div>'
        '<div class="hero-title">Make expiry<br><em>visible.</em></div>'
        '<div class="hero-quote">' + quote + '</div>'
        '<div class="hero-counts">'
        '<span><b>' + str(total) + '</b> monitored</span>'
        '<span class="good"><b>' + str(healthy) + '</b> healthy</span>'
        '<span class="attention"><b>' + str(attention) + '</b> need attention</span>'
        '</div></div><div class="hero-visual">' + svg + '</div></div>'
    )
