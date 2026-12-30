import base64
import os

import streamlit as st

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")


def apply_more_style():
    with open(os.path.join(ASSETS, "instrument_sans.css"), encoding="utf-8") as font_file:
        instrument = font_file.read()

    with open(os.path.join(ASSETS, "syne-latin.woff2"), "rb") as font_file:
        syne = base64.b64encode(font_file.read()).decode("ascii")
    with open(os.path.join(ASSETS, "ibm-plex-mono-latin.woff2"), "rb") as font_file:
        plex_mono = base64.b64encode(font_file.read()).decode("ascii")

    brand_fonts = """
    <style>
    @font-face {
        font-family: "Syne";
        font-style: normal;
        font-weight: 400 800;
        font-display: swap;
        src: url(data:font/woff2;base64,%s) format("woff2");
    }
    @font-face {
        font-family: "IBM Plex Mono";
        font-style: normal;
        font-weight: 400 600;
        font-display: swap;
        src: url(data:font/woff2;base64,%s) format("woff2");
    }
    </style>
    """ % (syne, plex_mono)
    st.markdown("<style>" + instrument + "</style>", unsafe_allow_html=True)
    st.markdown(brand_fonts, unsafe_allow_html=True)

    css_path = os.path.join(ROOT, "theme.css")
    with open(css_path, encoding="utf-8") as css_file:
        st.markdown("<style>" + css_file.read() + "</style>", unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown(
        '<div class="brand"><svg class="brand-mark" viewBox="0 0 32 32" aria-hidden="true"><path d="M5 8h8l7 8-7 8H5v-5h6l3-3-3-3H5z"/><path d="M27 8h-8l-7 8 7 8h8v-5h-6l-3-3 3-3h6z"/></svg><div><b>Handshake</b>'
        '<span>SSL/TLS Certificate Monitor</span></div></div>',
        unsafe_allow_html=True,
    )
