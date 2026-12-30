import streamlit as st

from alert_manager import email_is_configured, get_email_settings, send_test_email


def email_panel():
    st.header("Email alerts")

    if email_is_configured():
        _, _, recipient = get_email_settings()
        st.caption("Email is set up. Alerts go to: " + recipient)
    else:
        st.caption(
            "Email is not set up. Alerts are still saved and shown here, "
            "but not emailed. Add your settings to the .env file (see the README)."
        )

    if st.button("Send test email"):
        ok, message = send_test_email()
        if ok:
            st.success(message)
        else:
            st.warning(message)