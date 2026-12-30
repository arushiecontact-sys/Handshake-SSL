import os

import streamlit as st

LIGHT_CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "light.css")


def remember_mode():
    st.query_params["mode"] = "light" if st.session_state.light_mode else "dark"


def theme_switch():
    if "light_mode" not in st.session_state:
        st.session_state.light_mode = st.query_params.get("mode") == "light"

    with st.container(key="theme_switch"):
        st.toggle("Light mode", key="light_mode", on_change=remember_mode)

    if st.session_state.light_mode:
        with open(LIGHT_CSS_PATH, encoding="utf-8") as css_file:
            st.markdown("<style>" + css_file.read() + "</style>", unsafe_allow_html=True)