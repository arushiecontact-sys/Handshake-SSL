from html import escape

import streamlit as st


def account_bar():
    with st.container(key="account_bar"):
        left, right = st.columns([4, 1], vertical_alignment="center")
        if st.user.is_logged_in:
            email = getattr(st.user, "email", None) or "your account"
            left.markdown(
                '<div class="acct">Signed in as <b>' + escape(str(email)) + "</b></div>",
                unsafe_allow_html=True,
            )
            right.button("Sign out", key="acct_out", on_click=st.logout)
        else:
            left.markdown('<div class="acct">You are not signed in.</div>', unsafe_allow_html=True)
            right.button("Sign in with Google", key="acct_in", on_click=st.login)
