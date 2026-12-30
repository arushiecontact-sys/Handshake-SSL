from datetime import datetime, timezone
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from database import (
    clean_hostname,
    create_tables,
    delete_domain,
    get_alert_history,
    get_domains,
    get_latest_scans,
    get_scan_history,
)
from email_ui import email_panel
from expiry_monitor import check_expiry
from export_data import alerts_csv, history_csv, latest_csv
from file_page import render_file_check
from gateway import ENTRIES
from layout import apply_layout, panel_title, section
from report_generator import build_report
from schedule_ui import schedule_panel
from scheduler import scan_one_domain
from style import apply_style, hero_html
from style_more import apply_more_style, sidebar_brand
from theme_switch import theme_switch
from chart_style import style_chart
from auth import require_google_user

MAX_BATCH = 20
HISTORY_COLUMNS = ["scanned_at", "status", "security_status", "days_remaining", "error"]
PAGE_NAMES = ["home"] + [entry[0] for entry in ENTRIES]
HEALTH_ORDER = {"INVALID": 0, "EXPIRED": 1, "CRITICAL": 2, "WARNING": 3, "NOT SCANNED": 4, "OK": 5}


def go(page):
    st.session_state.page = page


def days_left(row):
    if not row.get("expires_on"):
        return None
    expires = datetime.fromisoformat(row["expires_on"])
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    return (expires - datetime.now(timezone.utc)).days


def get_health(row, days):
    if row.get("status") == "INVALID":
        return "INVALID"
    if row.get("status") != "VALID" or days is None:
        return "NOT SCANNED"
    return check_expiry(days)["level"]


def scan_message(hostname):
    scan, _info, security_status, _alert = scan_one_domain(hostname)
    if scan["status"] == "VALID":
        return "success", hostname + ": VALID (" + str(security_status) + ")"
    if scan["status"] == "INVALID":
        return "warning", hostname + ": INVALID — " + str(scan["error"])
    return "warning", hostname + ": could not scan — " + str(scan["error"])


def show_message(box, kind, text):
    if kind == "success":
        box.success(text)
    else:
        box.warning(text)


def build_rows(scans):
    rows = []
    for scan in scans:
        days = days_left(scan)
        rows.append({
            "Domain": scan.get("hostname", ""),
            "Health": get_health(scan, days),
            "Days left": days,
            "Expires": scan.get("expires_on", "")[:10] if scan.get("expires_on") else "—",
            "Issuer": scan.get("issuer") or "—",
            "TLS": scan.get("tls_version") or "—",
            "Security": scan.get("security_status") or "—",
            "Last scan (UTC)": scan.get("scanned_at", "")[:16].replace("T", " ") or "—",
            "Reason": scan.get("error") or "—",
        })
    return rows


def _table_config(include_reason=True):
    config = {
        "Domain": st.column_config.TextColumn("Domain", help="Monitored hostname"),
        "Health": st.column_config.TextColumn("Health"),
        "Days left": st.column_config.NumberColumn("Days left", format="%d"),
        "Expires": st.column_config.TextColumn("Expires"),
        "Issuer": st.column_config.TextColumn("Issuer"),
        "TLS": st.column_config.TextColumn("TLS"),
        "Security": st.column_config.TextColumn("Security status"),
        "Last scan (UTC)": st.column_config.TextColumn("Last scan (UTC)"),
        "Reason": st.column_config.TextColumn("Scan detail", width="large"),
    }
    if not include_reason:
        config.pop("Reason")
    return config


def render_sidebar_navigation(active_page):
    with st.sidebar:
        sidebar_brand()
        st.button(
            "Home", key="side_home", on_click=go, args=("home",),
            type="primary" if active_page == "home" else "secondary",
            use_container_width=True,
        )
        st.markdown('<div class="side-label">Certificate tools</div>', unsafe_allow_html=True)
        for name, _number, title, _description in ENTRIES:
            st.button(
                title, key="side_" + name, on_click=go, args=(name,),
                type="primary" if active_page == name else "secondary",
                use_container_width=True,
            )
        st.markdown("---")
        st.caption("Signed in: " + st.session_state.user_email)
        st.button("Sign out", key="sign_out", on_click=st.logout, use_container_width=True)
        st.markdown(
            '<div class="sidebar-foot">CERTIFICATE HEALTH<br><span>One watchlist. Clear next steps.</span></div>',
            unsafe_allow_html=True,
        )


def _priority_frame(df):
    if df.empty:
        return df.copy()
    frame = df.copy()
    frame["_rank"] = frame["Health"].map(HEALTH_ORDER).fillna(6)
    frame["_days_sort"] = pd.to_numeric(frame["Days left"], errors="coerce")
    return frame.sort_values(["_rank", "_days_sort", "Domain"], ascending=[True, True, True], na_position="last")


def _home_renewal_item(row):
    health = str(row.get("Health") or "NOT SCANNED")
    domain = escape(str(row.get("Domain") or "Unknown domain"))
    expires = str(row.get("Expires") or "—")
    days = row.get("Days left")
    reason = str(row.get("Reason") or "—")

    if health == "INVALID":
        detail = reason if reason != "—" else "Certificate could not be validated."
    elif health == "EXPIRED":
        detail = "Expired on " + expires if expires != "—" else "Certificate has expired."
    elif health in {"CRITICAL", "WARNING"}:
        detail = "Renew soon · expires " + expires if expires != "—" else "Certificate is approaching expiry."
    elif health == "NOT SCANNED":
        detail = reason if reason != "—" else "No successful certificate scan yet."
    else:
        detail = "Upcoming renewal · expires " + expires if expires != "—" else "Certificate is currently healthy."

    try:
        days = int(days) if pd.notna(days) else None
    except (TypeError, ValueError):
        days = None
    if days is None:
        countdown = ""
    elif days < 0:
        countdown = "Expired " + str(abs(days)) + "d ago"
    elif days == 0:
        countdown = "Due today"
    else:
        countdown = str(days) + (" day left" if days == 1 else " days left")

    level = escape(health.title())
    class_name = health.lower().replace(" ", "-")
    return (
        '<div class="renewal-item renewal-item--' + class_name + '">'
        '<span class="renewal-marker" aria-hidden="true"></span>'
        '<div class="renewal-copy"><strong>' + domain + '</strong><span>' + escape(detail) + '</span></div>'
        '<span class="renewal-level">' + level + '</span>'
        '<span class="renewal-countdown">' + escape(countdown) + '</span>'
        '</div>'
    )


def render_home(scans, df):
    st.markdown(
        '<div class="home-intro"><div><div class="section-kicker">YOUR NEXT STEPS</div>'
        '<h2>Renewals to watch</h2>'
        '<p>A short priority list, with the full searchable register in Overview.</p></div>'
        '<div class="home-queue-note">' + str(len(scans)) + ' monitored</div></div>',
        unsafe_allow_html=True,
    )
    if df.empty:
        st.markdown(
            '<div class="empty-home"><strong>Your watchlist is ready.</strong><br>'
            'Add a domain or paste a short list. The monitor will check its certificate dates, '
            'hostname and chain, then keep the result here.</div>',
            unsafe_allow_html=True,
        )
        st.button("Add your first domain", key="home_first_domain", type="primary", on_click=go, args=("add",))
        return

    priority = _priority_frame(df)
    attention = priority[priority["Health"] != "OK"]
    if attention.empty:
        selected = priority.head(3)
        st.markdown(
            '<div class="home-clear-note"><span class="home-clear-mark">✓</span>'
            '<div><strong>No urgent issues</strong><span>These are the next certificates due for renewal.</span></div></div>',
            unsafe_allow_html=True,
        )
    else:
        selected = attention.head(4)
        count = len(attention)
        more = max(0, count - len(selected))
        note = str(count) + (" domains need attention" if count != 1 else " domain needs attention")
        if more:
            note += " · " + str(more) + " more in Overview"
        st.markdown(
            '<div class="home-priority-note"><span class="home-priority-pulse"></span>'
            + escape(note) + '</div>',
            unsafe_allow_html=True,
        )

    items_html = "".join(_home_renewal_item(row) for _, row in selected.iterrows())
    st.markdown('<div class="renewal-list">' + items_html + '</div>', unsafe_allow_html=True)

    home_overview, home_add, _space = st.columns([1.15, .9, 2.2], gap="small")
    with home_overview:
        st.button("Open full overview", key="home_open_overview", type="primary", on_click=go, args=("overview",))
    with home_add:
        st.button("Add domains", key="home_add_domains", on_click=go, args=("add",))


def render_add():
    section(
        "add", "02", "Add domains",
        "Scan one hostname or paste a list into the same field. Each result is saved to the watchlist, "
        "so the overview and renewal history update together.",
    )

    with st.container(key="panel_add"):
        panel_title("", "Add or update the watchlist")
        st.markdown('<div class="form-guidance">One domain per line. You can also paste a comma-separated list; up to 20 unique domains per scan.</div>', unsafe_allow_html=True)
        with st.form("domains_form", clear_on_submit=False):
            domains_text = st.text_area(
                "Domain names",
                placeholder="example.com\nexample.org",
                height=132,
                help="Enter a bare hostname such as example.com, or paste several. Do not include https://.",
            )
            authorized = st.checkbox(
                "I own these domains or have permission to assess them",
                key="auth_domains",
            )
            submitted = st.form_submit_button("Scan domains", type="primary")

    results = st.container()
    if submitted:
        raw_names = [
            part.strip()
            for line in domains_text.replace(",", "\n").splitlines()
            for part in [line]
            if part.strip()
        ]
        if not raw_names:
            results.error("Enter at least one domain name.")
        elif not authorized:
            results.error("Confirm you have permission to scan these domains.")
        else:
            normalized = []
            invalid = []
            seen = set()
            for raw_name in raw_names:
                try:
                    hostname = clean_hostname(raw_name)
                except ValueError as error:
                    invalid.append((raw_name, str(error)))
                    continue
                key = hostname.casefold()
                if key not in seen:
                    seen.add(key)
                    normalized.append(hostname)

            if len(raw_names) > MAX_BATCH:
                results.error("This form accepts at most " + str(MAX_BATCH) + " entries at a time.")
            else:
                for bad_name, error in invalid:
                    results.warning(bad_name + ": " + error)
                if normalized:
                    progress = results.progress(0)
                    for number, hostname in enumerate(normalized, start=1):
                        with results:
                            with st.spinner("Checking " + hostname + "..."):
                                kind, message = scan_message(hostname)
                            show_message(results, kind, message)
                        progress.progress(number / len(normalized))
                elif not invalid:
                    results.info("All entered domains are already listed in this batch.")

    domains = get_domains()
    with st.expander("Rescan or remove monitored domains", expanded=False):
        if not domains:
            st.caption("Your watchlist is empty.")
        else:
            rescan_col, remove_col = st.columns([1, 2], gap="large")
            with rescan_col:
                st.markdown('<div class="ctitle">Refresh certificates</div>', unsafe_allow_html=True)
                st.caption("Run a fresh check for every domain currently in your watchlist.")
                rescan_clicked = st.button("Rescan all domains", key="rescan_all")
            with remove_col:
                st.markdown('<div class="ctitle">Remove a domain</div>', unsafe_allow_html=True)
                remove_choice = st.selectbox("Choose a domain", domains, key="remove_domain")
                confirm_remove = st.checkbox("I understand removal also deletes this domain's scan and alert history", key="confirm_remove")
                removed = st.button("Remove domain", key="remove_domain_button")

            if rescan_clicked:
                progress = st.progress(0)
                for number, hostname in enumerate(domains, start=1):
                    with st.spinner("Checking " + hostname + "..."):
                        kind, message = scan_message(hostname)
                    show_message(st, kind, message)
                    progress.progress(number / len(domains))

            if removed:
                if not confirm_remove:
                    st.error("Tick the history box to confirm removal.")
                elif delete_domain(remove_choice):
                    st.success(remove_choice + " removed from the watchlist.")


def render_auto():
    section(
        "auto", "03", "Automation",
        "Set a recurring scan and choose where alerts should go. Scheduled scans run while the monitor's scheduler is active.",
    )
    auto_col, email_col = st.columns([1.1, .9], gap="large")
    with auto_col:
        with st.container(key="panel_auto"):
            schedule_panel()
    with email_col:
        with st.container(key="panel_email"):
            email_panel()


def render_overview(df):
    section(
        "overview", "01", "Certificate overview",
        "Search the whole watchlist, narrow it by domain or health, and set a days-left range. Select any table heading to sort.",
    )
    if df.empty:
        st.info("No domains are being monitored yet. Add one to start your watchlist.")
        st.button("Add domains", key="overview_add_first", type="primary", on_click=go, args=("add",))
        return

    with st.container(key="overview_filters"):
        search_col, domain_col, health_col = st.columns([1.1, 1.25, 1.1], gap="medium")
        with search_col:
            search = st.text_input("Find a domain", placeholder="Type part of a hostname", key="overview_search")
        with domain_col:
            domain_filter = st.multiselect("Specific domains", df["Domain"].tolist(), placeholder="All domains", key="overview_domain_filter")
        with health_col:
            health_filter = st.multiselect("Health", sorted(df["Health"].dropna().unique()), placeholder="All health levels", key="overview_health_filter")
        range_col, unscanned_col = st.columns([2.2, 1], gap="medium")
        with range_col:
            days_range = st.slider(
                "Days remaining",
                min_value=-365,
                max_value=3650,
                value=(-30, 3650),
                help="Expired certificates are negative. Include unscanned certificates with the checkbox beside this filter.",
                key="overview_days_range",
            )
        with unscanned_col:
            include_unknown = st.checkbox("Include unknown dates", value=True, key="overview_unknown")

    filtered = df.copy()
    if search.strip():
        filtered = filtered[filtered["Domain"].str.contains(search.strip(), case=False, na=False, regex=False)]
    if domain_filter:
        filtered = filtered[filtered["Domain"].isin(domain_filter)]
    if health_filter:
        filtered = filtered[filtered["Health"].isin(health_filter)]
    numeric_days = pd.to_numeric(filtered["Days left"], errors="coerce")
    in_range = numeric_days.between(days_range[0], days_range[1], inclusive="both")
    if include_unknown:
        in_range = in_range | numeric_days.isna()
    filtered = filtered.loc[in_range].copy()

    st.markdown(
        '<div class="table-summary"><span><b>' + str(len(filtered)) + '</b> shown</span>'
        '<span>of ' + str(len(df)) + ' monitored</span>'
        '<span class="table-summary-hint">Search by hostname or narrow the list with the controls above.</span></div>',
        unsafe_allow_html=True,
    )
    if filtered.empty:
        st.info("No domains match these filters. Clear one or more filters to see results.")
        return

    filtered = _priority_frame(filtered)
    filtered = filtered.drop(columns=["_rank", "_days_sort"])
    st.dataframe(
        filtered,
        hide_index=True,
        use_container_width=True,
        height=min(760, max(230, 38 * (len(filtered) + 1))),
        column_config=_table_config(),
    )
    st.download_button(
        "Export latest scans as CSV",
        data=latest_csv(),
        file_name="latest_scans.csv",
        mime="text/csv",
        key="overview_export",
    )


def render_analytics(df):
    section(
        "analytics", "04", "Expiry analytics",
        "Compare days remaining across certificates, then inspect one domain's scan history. Shortest time to expiry appears first.",
    )

    with st.container(key="analytics_picker"):
        chosen = st.selectbox("Domain to inspect", df["Domain"].tolist(), key="chart_domain")

    chart_history = pd.DataFrame(get_scan_history(chosen), columns=HISTORY_COLUMNS)
    st.markdown('<div class="ctitle">Days remaining by domain</div>', unsafe_allow_html=True)
    chart_df = df[df["Days left"].notna()].copy()
    if chart_df.empty:
        st.info("No valid expiry dates to compare yet.")
    else:
        st.caption("Green means healthy, amber means renewal is close, and red means expired or urgent.")
        chart_df["Days left"] = pd.to_numeric(chart_df["Days left"], errors="coerce")
        chart_df = chart_df.sort_values("Days left", ascending=True)
        chart_df["Status"] = chart_df["Days left"].map(lambda days: check_expiry(int(days))["level"])
        chart = px.bar(
            chart_df,
            x="Days left",
            y="Domain",
            color="Status",
            orientation="h",
            text="Days left",
            category_orders={"Domain": chart_df["Domain"].tolist()},
            color_discrete_map={
                "OK": "#49b98a" if not st.session_state.get("light_mode") else "#17774e",
                "WARNING": "#e8ad42" if not st.session_state.get("light_mode") else "#9a6100",
                "CRITICAL": "#e36262" if not st.session_state.get("light_mode") else "#b4232f",
                "EXPIRED": "#e36262" if not st.session_state.get("light_mode") else "#b4232f",
            },
            labels={"Days left": "Days remaining", "Domain": ""},
            hover_data={"Status": True, "Days left": True},
        )
        chart.update_traces(textposition="outside", cliponaxis=False, texttemplate="%{x} d")
        chart.update_yaxes(title_text="")
        chart.update_xaxes(rangemode="tozero", title_text="Days remaining")
        chart.update_layout(
            height=max(350, min(690, 48 * len(chart_df) + 105)),
            showlegend=False,
        )
        st.plotly_chart(style_chart(chart, left_margin=190), theme=None, use_container_width=True)

    st.markdown('<div class="ctitle trend-heading">Countdown history</div>', unsafe_allow_html=True)
    trend_df = chart_history.dropna(subset=["days_remaining"]).copy()
    if len(trend_df) >= 2:
        trend_df["scanned_at"] = pd.to_datetime(trend_df["scanned_at"], utc=True)
        trend = px.line(
            trend_df.sort_values("scanned_at"),
            x="scanned_at",
            y="days_remaining",
            markers=True,
            labels={"scanned_at": "Scan date", "days_remaining": "Days remaining"},
        )
        trend.update_traces(hovertemplate="%{x|%d %b %Y}<br>%{y:.0f} days<extra></extra>")
        trend.update_yaxes(rangemode="tozero", title_text="Days remaining")
        trend.update_xaxes(tickformat="%d %b", tickangle=0)
        trend.update_layout(height=350)
        st.plotly_chart(style_chart(trend, left_margin=68), theme=None, use_container_width=True)
    else:
        st.markdown(
            '<div class="chart-empty">A countdown trend appears after at least two successful scans of this domain.</div>',
            unsafe_allow_html=True,
        )


def render_logs(df):
    section(
        "logs", "05", "Scan and alert history",
        "The left table shows every scan for the selected domain, newest first. The right table records alerts raised across the watchlist.",
    )
    with st.container(key="logs_picker"):
        log_domain = st.selectbox("Show scan history for", df["Domain"].tolist(), key="log_domain")

    log_df = pd.DataFrame(get_scan_history(log_domain), columns=HISTORY_COLUMNS)
    log_left, log_right = st.columns([3, 2], gap="large")
    with log_left:
        st.markdown('<div class="ctitle">Scan history</div>', unsafe_allow_html=True)
        st.dataframe(log_df, hide_index=True, use_container_width=True)
    with log_right:
        st.markdown('<div class="ctitle">Alert history</div>', unsafe_allow_html=True)
        alert_rows = get_alert_history()
        if alert_rows:
            st.dataframe(pd.DataFrame(alert_rows), hide_index=True, use_container_width=True)
        else:
            st.caption("No alerts have been raised yet.")


def render_reports(scans, df):
    section(
        "reports", "06", "Reports and export",
        "Review a certificate's hostname match, chain and security status. Download a report or export scan and alert history as CSV.",
    )
    rep_left, rep_right = st.columns([3, 2], gap="large")
    with rep_left:
        report_domain = st.selectbox("Choose a domain for the report", df["Domain"].tolist(), key="report_domain")
        report_text = ""
        for scan in scans:
            if scan["hostname"] == report_domain:
                report_text = build_report(scan)
                break
        st.code(report_text, language=None)
        st.download_button(
            "Download this report",
            data=report_text,
            file_name=report_domain + "_report.txt",
            mime="text/plain",
        )
    with rep_right:
        with st.container(key="panel_export"):
            panel_title("", "Export data")
            st.download_button("Latest scans (CSV)", data=latest_csv(), file_name="latest_scans.csv", mime="text/csv")
            st.download_button("History of " + report_domain + " (CSV)", data=history_csv(report_domain),
                               file_name=report_domain + "_history.csv", mime="text/csv")
            st.download_button("Alert history (CSV)", data=alerts_csv(), file_name="alert_history.csv", mime="text/csv")


def render_empty_page(page):
    messages = {
        "analytics": ("04", "Expiry analytics", "Scan at least one domain to compare expiry dates and view scan trends."),
        "logs": ("05", "Scan and alert history", "Scan a domain to start a searchable history of certificate checks."),
        "reports": ("06", "Reports and export", "Add a domain to generate its certificate report and data exports."),
    }
    number, title, note = messages[page]
    section(page, number, title, note)
    st.info("There is nothing to display yet. Add a domain to get started.")
    st.button("Add domains", key="empty_page_add", type="primary", on_click=go, args=("add",))


st.set_page_config(
    page_title="Handshake — SSL/TLS Certificate Monitor",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_style()
apply_more_style()
apply_layout()
theme_switch()
st.session_state.user_email = require_google_user()
from smooth import apply_smooth; apply_smooth()
create_tables()

if "page" not in st.session_state:
    st.session_state.page = "home"
page = st.session_state.page
if page not in PAGE_NAMES:
    page = "home"
    st.session_state.page = page
render_sidebar_navigation(page)

latest = get_latest_scans()
rows = build_rows(latest)
table_df = pd.DataFrame(rows, columns=[
    "Domain", "Health", "Days left", "Expires", "Issuer", "TLS", "Security", "Last scan (UTC)", "Reason",
])
hero_slot = st.empty()

with st.container(key="page_" + page):
    if page == "home":
        render_home(latest, table_df)
    elif page == "add":
        render_add()
    elif page == "auto":
        render_auto()
    elif page == "file":
        render_file_check()
    elif page == "overview":
        render_overview(table_df)
    elif table_df.empty:
        render_empty_page(page)
    elif page == "analytics":
        render_analytics(table_df)
    elif page == "logs":
        render_logs(table_df)
    elif page == "reports":
        render_reports(latest, table_df)

hero_slot.markdown(
    '<div class="' + ("gate-hero" if page == "home" else "page-hero") + '">'
    + hero_html(get_latest_scans(), landing=(page == "home")) + "</div>",
    unsafe_allow_html=True,
)
