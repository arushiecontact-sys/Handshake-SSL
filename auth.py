
"""Google OIDC sign-in and multi-account access control for Handshake."""

from html import escape

import streamlit as st


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=IBM+Plex+Mono:wght@400;500&family=Manrope:wght@400;600;700&display=swap');

.stApp {
    background:
        radial-gradient(55% 45% at 88% 0%, rgba(255, 90, 31, 0.24), transparent 70%),
        radial-gradient(50% 45% at 0% 100%, rgba(20, 110, 120, 0.28), transparent 70%),
        #0C0D10 !important;
    color: #F2EEE6;
    font-family: 'Manrope', 'Segoe UI', sans-serif;
}

[data-testid="stHeader"] { background: transparent !important; }

[data-testid="stToolbar"],
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    display: none !important;
}

.block-container {
    max-width: 1250px !important;
    padding: 7vh 2rem 4rem 2rem !important;
}

.lg-brand {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    margin-bottom: 3.5rem;
}

.lg-brand i {
    width: 14px;
    height: 14px;
    background: #FF5A1F;
    border-radius: 2px 6px 2px 6px;
    display: block;
    animation: lg-pulse 2.4s ease-out infinite;
}

.lg-brand b {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 1.2rem;
    color: #F2EEE6;
}

.lg-kicker {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.2em;
    color: #FF5A1F;
    margin-bottom: 1.1rem;
}

.lg-title {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: clamp(3rem, 6.4vw, 5.6rem);
    line-height: 0.98;
    letter-spacing: -0.03em;
    color: #F2EEE6;
    animation: lg-rise 0.8s ease both;
}

.lg-title span { color: #FF5A1F; }

.lg-lead {
    margin: 1.6rem 0 2.2rem 0;
    max-width: 34rem;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.9rem;
    line-height: 1.7;
    color: #9A968C;
}

.lg-point {
    display: flex;
    gap: 1.2rem;
    align-items: baseline;
    padding: 0.9rem 0;
    border-top: 1px solid #2B2D35;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.85rem;
    color: #D9D5CB;
}

.lg-point i {
    font-style: normal;
    color: #FF5A1F;
}

[class*="st-key-login_card"] {
    border: 1px solid #34363F;
    border-top: 4px solid #FF5A1F;
    border-radius: 6px 28px 6px 28px;
    padding: 2.2rem 2rem 2rem 2rem;
    background: linear-gradient(160deg, #1D1E25 0%, #121317 100%);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.5);
    animation: lg-in 0.9s cubic-bezier(0.2, 0.8, 0.2, 1) both;
}

.lg-tag {
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.12em;
    color: #0D0D0E;
    background: #FF5A1F;
    padding: 0.2rem 0.6rem;
    border-radius: 2px 8px 2px 8px;
    margin-bottom: 1.2rem;
}

.lg-card-title {
    font-family: 'Syne', 'Segoe UI', sans-serif;
    font-weight: 800;
    font-size: 2rem;
    letter-spacing: -0.02em;
    color: #F2EEE6;
}

.lg-card-text {
    margin: 0.7rem 0 1.6rem 0;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.85rem;
    line-height: 1.7;
    color: #9A968C;
}

.lg-card-text b {
    color: #F2EEE6;
    font-weight: 500;
}

.lg-steps {
    margin: 0 0 0.4rem 0;
    padding: 0;
    list-style: none;
}

.lg-steps li {
    padding: 0.55rem 0;
    border-top: 1px solid #2B2D35;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.8rem;
    color: #D9D5CB;
}

.lg-steps code {
    color: #FF8A5C;
    background: transparent;
}

.lg-note {
    margin-top: 1.4rem;
    padding-top: 1rem;
    border-top: 1px solid #2B2D35;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    line-height: 1.6;
    color: #77746C;
}

[class*="st-key-login_card"] .stButton > button {
    width: 100%;
    min-height: 3.3rem;
    border-radius: 4px;
    font-weight: 700;
    letter-spacing: 0.02em;
    background: #FF5A1F;
    border: 1px solid #FF5A1F;
    transition: transform 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
}

[class*="st-key-login_card"] .stButton > button p {
    color: #0D0D0E !important;
    font-size: 1rem;
}

[class*="st-key-login_card"] .stButton > button:hover {
    background: #FF7A45;
    transform: translateY(-2px);
    box-shadow: 0 10px 28px rgba(255, 90, 31, 0.4);
}

[class*="st-key-login_card"] .stButton > button[kind="secondary"],
[class*="st-key-login_card"] [data-testid="stBaseButton-secondary"] {
    background: transparent;
}

[class*="st-key-login_card"] [data-testid="stBaseButton-secondary"] p {
    color: #F2EEE6 !important;
}

@keyframes lg-rise {
    from { opacity: 0; transform: translateY(16px); }
    to { opacity: 1; transform: none; }
}

@keyframes lg-in {
    from { opacity: 0; translate: 0 40px; }
    to { opacity: 1; translate: 0 0; }
}

@keyframes lg-pulse {
    0% { box-shadow: 0 0 0 0 rgba(255, 90, 31, 0.55); }
    70% { box-shadow: 0 0 0 10px rgba(255, 90, 31, 0); }
    100% { box-shadow: 0 0 0 0 rgba(255, 90, 31, 0); }
}

@media (prefers-reduced-motion: reduce) {
    .lg-title, .lg-brand i, [class*="st-key-login_card"] {
        animation: none;
    }
}
</style>
"""


HERO = (
    '<div class="lg-brand"><i></i><b>Handshake</b></div>'
    '<div class="lg-kicker">SSL / TLS CERTIFICATE MONITOR</div>'
    '<div class="lg-title">Know before<br>it <span>expires.</span></div>'
    '<div class="lg-lead">One private watchlist for every certificate you care about. '
    "Live checks, clear warnings and the next step, in one place.</div>"
    '<div class="lg-point"><i>/01</i><span>Live checks of dates, hostname and chain</span></div>'
    '<div class="lg-point"><i>/02</i><span>Warnings at 30, 15, 7 and 3 days</span></div>'
    '<div class="lg-point"><i>/03</i><span>Only your approved Google accounts get in</span></div>'
)


def _card():
    st.markdown(CSS, unsafe_allow_html=True)

    left, right = st.columns([6, 5], gap="large")

    with left:
        st.markdown(HERO, unsafe_allow_html=True)

    return right


def _text(tag, title, body):
    st.markdown(
        '<div class="lg-tag">' + tag + "</div>"
        '<div class="lg-card-title">' + title + "</div>"
        '<div class="lg-card-text">' + body + "</div>",
        unsafe_allow_html=True,
    )


def require_google_user():
    """Require Google sign-in and check against all approved email addresses."""

    try:
        access = st.secrets["access"]
        st.secrets["auth"]

    except Exception:
        with _card():
            with st.container(key="login_card"):
                _text(
                    "SETUP",
                    "Sign-in is not set up yet",
                    "Two quick steps, then this page turns into your login.",
                )

                st.markdown(
                    '<ul class="lg-steps">'
                    "<li>1. Copy <code>.streamlit/secrets.toml.example</code> "
                    "to <code>.streamlit/secrets.toml</code></li>"
                    "<li>2. Add your Google OAuth credentials and approved emails</li>"
                    "<li>3. Restart the app</li></ul>",
                    unsafe_allow_html=True,
                )

        st.stop()

    # Google login
    if not st.user.is_logged_in:
        with _card():
            with st.container(key="login_card"):
                _text(
                    "SIGN IN",
                    "Welcome back",
                    "Use an approved Google account to open your certificate watchlist.",
                )

                st.button(
                    "Continue with Google",
                    key="login_btn",
                    type="primary",
                    on_click=st.login,
                )

                st.markdown(
                    '<div class="lg-note">Sign in with Google to access your '
                    "private certificate watchlist.</div>",
                    unsafe_allow_html=True,
                )

        st.stop()

    # Get signed-in Google email
    email = str(st.user.get("email", "")).strip().casefold()

    # Read comma-separated approved emails from secrets.toml
    raw_allowed_emails = str(
        access.get("allowed_email", "")
    )

    allowed_emails = {
        item.strip().casefold()
        for item in raw_allowed_emails.split(",")
        if item.strip()
    }

    # No approved emails configured
    if not allowed_emails:
        with _card():
            with st.container(key="login_card"):
                _text(
                    "LOCKED",
                    "Access is locked",
                    "No approved email addresses are configured. "
                    "Add <b>allowed_email</b> to "
                    "<b>.streamlit/secrets.toml</b>.",
                )

        st.stop()

    # Reject accounts not in the approved list
    if not email or email not in allowed_emails:
        with _card():
            with st.container(key="login_card"):
                _text(
                    "NOT APPROVED",
                    "This account can't open it",
                    "You are signed in as <b>"
                    + escape(email or "an unknown account")
                    + "</b>, which is not an approved account for this watchlist.",
                )

                st.button(
                    "Sign out and try another account",
                    key="login_out",
                    on_click=st.logout,
                )

        st.stop()

    # Approved account
    return email
