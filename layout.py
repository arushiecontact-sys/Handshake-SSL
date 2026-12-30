import os
from html import escape

import streamlit as st

CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.css")

NAV = """
<div class="topnav">
    <div class="topnav-brand"><svg class="brand-mark" viewBox="0 0 32 32" aria-hidden="true"><path d="M5 8h8l7 8-7 8H5v-5h6l3-3-3-3H5z"/><path d="M27 8h-8l-7 8 7 8h8v-5h-6l-3-3 3-3h6z"/></svg><b>Handshake</b></div>
    <span class="topnav-note">SSL/TLS CERTIFICATE MONITOR</span>
</div>
"""


def apply_layout():
    with open(CSS_PATH, encoding="utf-8") as css_file:
        st.markdown("<style>" + css_file.read() + "</style>", unsafe_allow_html=True)
    st.markdown(NAV, unsafe_allow_html=True)


def section(anchor, number, title, note):
    html = (
        '<div class="sec" id="sec-' + escape(anchor) + '">'
        '<div class="section-kicker">CERTIFICATE CONTROL / ' + escape(number) + '</div>'
        '<div class="sec-title">' + escape(title) + "</div>"
        '<div class="sec-note">' + escape(note) + "</div></div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def panel_title(tag, text):
    st.markdown(
        '<div class="ptitle"><span>' + escape(text) + "</span></div>",
        unsafe_allow_html=True,
    )
