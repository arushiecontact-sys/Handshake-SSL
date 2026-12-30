import streamlit as st

ACCENT = "#ff642f"
DARK = {"text": "#aab4b7", "grid": "#2a373e", "line": "#405159"}
LIGHT = {"text": "#58666b", "grid": "#d6dfe0", "line": "#b6c3c6"}


def style_chart(fig, left_margin=12):
    look = LIGHT if st.session_state.get("light_mode") else DARK

    for trace in fig.data:
        if trace.type == "bar":
            trace.update(marker_line_width=0, opacity=0.96)
        else:
            trace.update(
                line_color=ACCENT,
                line_width=2.7,
                marker_color=ACCENT,
                marker_size=7,
            )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Instrument Sans, system-ui, sans-serif", color=look["text"], size=12),
        margin=dict(l=left_margin, r=38, t=18, b=34),
        legend=dict(title_text="", orientation="h", x=0, y=1.12, font=dict(size=11)),
        bargap=0.34,
        hoverlabel=dict(font=dict(family="Instrument Sans, system-ui, sans-serif", size=12)),
        hovermode="closest",
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=look["grid"],
        linecolor=look["line"],
        zeroline=False,
        tickfont=dict(color=look["text"], size=11),
        title_font=dict(color=look["text"], size=12),
    )
    fig.update_yaxes(
        showgrid=False,
        linecolor=look["line"],
        zeroline=False,
        tickfont=dict(color=look["text"], size=11),
        title_font=dict(color=look["text"], size=12),
    )
    return fig
