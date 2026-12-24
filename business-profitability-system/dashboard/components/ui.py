"""Shared look and feel: CSS, KPI cards, chart styling and formatting."""
import html
import math

import streamlit as st

PRIMARY, TEAL, AMBER, ROSE, SLATE = "#4F46E5", "#0D9488", "#D97706", "#E11D48", "#64748B"
PALETTE = [PRIMARY, TEAL, AMBER, ROSE, "#7C3AED", "#0284C7", SLATE]

CSS = """
<style>
.block-container {padding-top: 2.2rem; max-width: 1380px;}
h1 {font-size: 1.7rem !important; font-weight: 700 !important; letter-spacing: -.02em;}
h3 {font-size: 1.05rem !important; font-weight: 600 !important;}
[data-testid="stSidebar"] {background: #FFFFFF; border-right: 1px solid #E5E7EB;}
.subtitle {color: #64748B; margin: -.6rem 0 1.2rem 0;}
.kpi-grid {display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 14px; margin-bottom: 1rem;}
.kpi {background: #FFF; border: 1px solid #E5E7EB; border-radius: 14px; padding: 16px 18px;
      box-shadow: 0 1px 2px rgba(16,24,40,.05); border-top: 3px solid var(--accent);}
.kpi .label {color: #64748B; font-size: .78rem; font-weight: 600; text-transform: uppercase; letter-spacing: .04em;}
.kpi .value {color: #111827; font-size: 1.4rem; font-weight: 700; margin-top: 4px;}
.kpi .note {color: #64748B; font-size: .8rem; margin-top: 2px;}
[data-testid="stVerticalBlockBorderWrapper"] {background: #FFF; border-radius: 14px;}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def header(title: str, subtitle: str) -> None:
    st.title(title)
    st.markdown(f'<div class="subtitle">{html.escape(subtitle)}</div>', unsafe_allow_html=True)


def money(value) -> str:
    """Indian notation: crore / lakh."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    sign, v = ("-" if value < 0 else ""), abs(value)
    if v >= 1e7:
        return f"{sign}₹{v / 1e7:,.2f} Cr"
    if v >= 1e5:
        return f"{sign}₹{v / 1e5:,.2f} L"
    return f"{sign}₹{v:,.0f}"


def percent(value) -> str:
    return "—" if value is None or math.isnan(value) else f"{value:.1%}"


def kpi_cards(cards: list[tuple[str, str, str, str]]) -> None:
    """Each card is (label, value, note, accent colour)."""
    body = "".join(
        f'<div class="kpi" style="--accent:{accent}"><div class="label">{html.escape(label)}</div>'
        f'<div class="value">{html.escape(value)}</div><div class="note">{html.escape(note)}</div></div>'
        for label, value, note, accent in cards
    )
    st.markdown(f'<div class="kpi-grid">{body}</div>', unsafe_allow_html=True)


def chart(fig, title: str, height: int = 360, key: str | None = None) -> None:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10), colorway=PALETTE,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
        hoverlabel=dict(bgcolor="white"),
    )
    with st.container(border=True):
        st.subheader(title)
        st.plotly_chart(fig, key=key, config={"displaylogo": False})


def money_column(label: str):
    return st.column_config.NumberColumn(label, format="₹ %.0f")


def table(frame, columns: dict, **kwargs) -> None:
    """Show only the named columns, in order. Ratios given as percent are scaled."""
    st.dataframe(frame, column_order=list(columns), column_config=columns, hide_index=True, **kwargs)
