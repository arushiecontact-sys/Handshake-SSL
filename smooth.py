import streamlit as st

CSS = """
<style>
html, body, [data-testid="stMain"], section.main { scroll-behavior: auto !important; }
[data-stale="true"] { opacity: 1 !important; transition: none !important; }
[data-testid="stHeader"] { backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }
.stApp::before { animation: none !important; }
.sec, [class*="st-key-m_"], .cards, [data-testid="stPlotlyChart"], [data-testid="stCode"] {
    animation: none !important;
    animation-timeline: auto !important;
}
[class*="st-key-page_"] { animation: sm-fade 0.22s ease-out both !important; translate: none !important; }
[class*="st-key-entry_"], [class*="st-key-tilea_"], [class*="st-key-rowc_"], .card, .hero {
    animation: sm-fade 0.3s ease-out both !important;
    animation-delay: 0s !important;
}
[class*="st-key-entry_"], [class*="st-key-tilea_"], [class*="st-key-panel"], [data-testid="stMetric"], .card {
    transition: transform 0.2s ease-out, border-color 0.2s ease-out, box-shadow 0.2s ease-out !important;
}
[class*="st-key-entry_"]:hover, [class*="st-key-tilea_"]:hover { transform: translateY(-4px) !important; }
.card:hover { transform: translateY(-3px) !important; }
button { transition: background-color 0.15s ease-out, border-color 0.15s ease-out, transform 0.15s ease-out !important; }
@keyframes sm-fade { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) {
    [class*="st-key-page_"], [class*="st-key-entry_"], [class*="st-key-tilea_"], [class*="st-key-rowc_"], .card, .hero {
        animation: none !important;
    }
}
</style>
"""


def apply_smooth():
    st.markdown(CSS, unsafe_allow_html=True)
