from datetime import datetime, timezone
from html import escape

import streamlit as st

from expiry_monitor import check_expiry

RANK = {
    "INVALID": 0,
    "EXPIRED": 0,
    "CRITICAL": 0,
    "WARNING": 1,
    "NOT SCANNED": 2,
    "OK": 3,
}

CSS = """
<style>
.cards {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 275px), 1fr));
    gap: 1rem;
    margin: .9rem 0 1.5rem;
}
.card {
    --accent: var(--muted);
    min-width: 0;
    padding: 1.1rem 1.15rem;
    border: 1px solid var(--line);
    border-top: 3px solid var(--accent);
    border-radius: 10px;
    color: var(--text);
    background: var(--surface);
    box-shadow: var(--shadow);
}
.card[data-status="OK"] { --accent: var(--ok); }
.card[data-status="WARNING"] { --accent: var(--warning); }
.card[data-status="CRITICAL"], .card[data-status="EXPIRED"],
.card[data-status="INVALID"] { --accent: var(--danger); }
.card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: .75rem; }
.card .name {
    min-width: 0;
    color: var(--text);
    font-size: 1.04rem;
    font-weight: 640;
    line-height: 1.35;
    letter-spacing: -.018em;
    overflow-wrap: anywhere;
}
.card .state {
    flex: 0 0 auto;
    padding: .2rem .5rem;
    border-radius: 999px;
    color: var(--accent);
    background: color-mix(in srgb, var(--accent) 12%, transparent);
    font-size: .68rem;
    font-weight: 700;
    letter-spacing: .045em;
}
.card-number { display: flex; align-items: baseline; gap: .45rem; margin: 1rem 0 .85rem; }
.card .big { color: var(--accent); font-size: 2.25rem; line-height: 1; font-weight: 630; letter-spacing: -.055em; }
.card .unit { color: var(--muted); font-size: .84rem; }
.card-meta { display: grid; gap: .5rem; padding-top: .75rem; border-top: 1px solid var(--line); }
.card .detail { display: flex; justify-content: space-between; gap: .75rem; font-size: .82rem; line-height: 1.4; }
.card .detail span { color: var(--muted); }
.card .detail strong { color: var(--text); font-weight: 550; text-align: right; overflow-wrap: anywhere; }
.card .reason { margin-top: .8rem; padding: .65rem .75rem; border-radius: 7px; color: var(--accent); background: color-mix(in srgb, var(--accent) 9%, transparent); font-size: .8rem; line-height: 1.45; overflow-wrap: anywhere; }
@media (prefers-reduced-motion: reduce) { .card { transition: none; } }
</style>
"""


def card_state(row):
    if row["status"] == "INVALID":
        return "INVALID", None
    if row["status"] != "VALID" or not row["expires_on"]:
        return "NOT SCANNED", None

    expires = datetime.fromisoformat(row["expires_on"])
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    days = (expires - datetime.now(timezone.utc)).days
    return check_expiry(days)["level"], days


def short_issuer(issuer):
    if not issuer:
        return "-"
    for part in issuer.split(","):
        if part.startswith("CN="):
            return part[3:]
    return issuer[:48]


def one_card(row):
    level, days = card_state(row)
    state = escape(level)
    if days is None:
        big = "—"
        unit = "No expiry date"
    else:
        big = str(days)
        unit = "day left" if abs(days) == 1 else "days left"

    details = [
        ("Expires", row["expires_on"][:10] if row["expires_on"] else "-"),
        ("Issuer", short_issuer(row["issuer"])),
        ("TLS", row["tls_version"] or "-"),
    ]
    meta = "".join(
        '<div class="detail"><span>' + escape(label) + '</span><strong>'
        + escape(str(value)) + "</strong></div>"
        for label, value in details
    )
    reason = (
        '<div class="reason">' + escape(str(row["error"])) + "</div>"
        if row["error"] else ""
    )

    return (
        '<article class="card" data-status="' + state + '">'
        '<div class="card-head"><div class="name">' + escape(row["hostname"])
        + '</div><span class="state">' + state + "</span></div>"
        '<div class="card-number"><span class="big">' + escape(big)
        + '</span><span class="unit">' + escape(unit) + "</span></div>"
        '<div class="card-meta">' + meta + "</div>"
        + reason +
        "</article>"
    )


def render_cards(scans):
    ordered = sorted(scans, key=lambda row: (RANK[card_state(row)[0]], row["hostname"]))
    cards = "".join(one_card(row) for row in ordered)
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="cards">' + cards + "</div>", unsafe_allow_html=True)
