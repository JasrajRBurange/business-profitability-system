"""Shared look and feel: theme CSS, hero headers, KPI cards, chart styling, and formatting."""
from __future__ import annotations

import html
import math
from pathlib import Path

import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
STYLES_PATH = ASSETS_DIR / "styles.css"

PRIMARY = "#4F46E5"
TEAL = "#0D9488"
AMBER = "#D97706"
ROSE = "#E11D48"
VIOLET = "#7C3AED"
SKY = "#0284C7"
SLATE = "#64748B"

PALETTE = [PRIMARY, TEAL, AMBER, ROSE, VIOLET, SKY, SLATE]

ICONS: dict[str, str] = {
    "revenue": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="12" y1="2" x2="12" y2="22"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'
        '</svg>'
    ),
    "profit": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>'
        '</svg>'
    ),
    "expenses": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/>'
        '<path d="M14 8H8"/><path d="M16 12H8"/><path d="M13 16H8"/>'
        '</svg>'
    ),
    "net": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 2 2 7l10 5 10-5-10-5Z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>'
        '</svg>'
    ),
    "cash": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/>'
        '<path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>'
        '</svg>'
    ),
    "inflow": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="7" y1="17" x2="17" y2="7"/><polyline points="17 17 17 7 7 7"/>'
        '</svg>'
    ),
    "outflow": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="7" y1="7" x2="17" y2="17"/><polyline points="17 7 17 17 7 17"/>'
        '</svg>'
    ),
    "receivable": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>'
        '</svg>'
    ),
    "units": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/>'
        '<path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>'
        '</svg>'
    ),
    "turnover": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>'
        '<path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/>'
        '</svg>'
    ),
    "cover": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect width="18" height="18" x="3" y="4" rx="2"/><line x1="16" x2="16" y1="2" y2="6"/>'
        '<line x1="8" x2="8" y1="2" y2="6"/><line x1="3" x2="21" y1="10" y2="10"/>'
        '</svg>'
    ),
    "status": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>'
        '</svg>'
    ),
    "rows": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/>'
        '<path d="M3 12a9 3 0 0 0 18 0"/>'
        '</svg>'
    ),
    "valid": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>'
        '</svg>'
    ),
    "invalid": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/>'
        '<path d="M12 9v4"/><path d="M12 17h.01"/>'
        '</svg>'
    ),
    "dup": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>'
        '</svg>'
    ),
    "clock": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 14 14"/>'
        '</svg>'
    ),
    "percent": (
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>'
        '</svg>'
    ),
}


def is_dark() -> bool:
    return bool(st.session_state.get("dark_mode", False))


def theme_tokens() -> dict[str, str]:
    """Return active color tokens for both CSS custom properties and Plotly charts."""
    if is_dark():
        return {
            "bg": "#0B1120",
            "sidebar": "#0F172A",
            "sidebar_shadow": "rgba(0, 0, 0, 0.35)",
            "card": "#131C2E",
            "card_hover": "#19243B",
            "surface_soft": "#0F172A",
            "input_bg": "#0F172A",
            "hero_bg": "linear-gradient(135deg, #131C2E 0%, #101A30 60%, #14223B 100%)",
            "hero_orb_1": "rgba(99, 102, 241, 0.22)",
            "hero_orb_2": "rgba(14, 165, 233, 0.16)",
            "glow_1": "rgba(79, 70, 229, 0.12)",
            "glow_2": "rgba(14, 165, 233, 0.08)",
            "border": "#233046",
            "border_subtle": "rgba(148, 163, 184, 0.10)",
            "border_strong": "#334460",
            "text": "#F1F5F9",
            "text_secondary": "#CBD5E1",
            "muted": "#94A3B8",
            "accent": "#6366F1",
            "accent_text": "#A5B4FC",
            "accent_glow": "rgba(99, 102, 241, 0.22)",
            "nav_hover": "rgba(148, 163, 184, 0.10)",
            "nav_active_bg": "rgba(99, 102, 241, 0.18)",
            "nav_active_border": "rgba(129, 140, 248, 0.36)",
            "chip_bg": "rgba(99, 102, 241, 0.16)",
            "shadow_sm": "0 2px 8px rgba(0, 0, 0, 0.25)",
            "shadow_md": "0 8px 24px rgba(0, 0, 0, 0.32)",
            "shadow_lg": "0 14px 32px rgba(0, 0, 0, 0.42)",
            "kpi_glow_opacity": "0.18",
            "badge_success": "#34D399",
            "badge_warning": "#FBBF24",
            "badge_danger": "#FB7185",
            "grid": "rgba(148, 163, 184, 0.12)",
            "zero_line": "rgba(148, 163, 184, 0.32)",
            "hover_bg": "#1E293B",
            "hover_border": "#334460",
        }
    return {
        "bg": "#F4F6FB",
        "sidebar": "#FFFFFF",
        "sidebar_shadow": "rgba(15, 23, 42, 0.04)",
        "card": "#FFFFFF",
        "card_hover": "#F8FAFF",
        "surface_soft": "#F8FAFC",
        "input_bg": "#FFFFFF",
        "hero_bg": "linear-gradient(135deg, #FFFFFF 0%, #F7F9FF 65%, #F0F7FF 100%)",
        "hero_orb_1": "rgba(79, 70, 229, 0.10)",
        "hero_orb_2": "rgba(14, 165, 233, 0.09)",
        "glow_1": "rgba(79, 70, 229, 0.06)",
        "glow_2": "rgba(14, 165, 233, 0.05)",
        "border": "#E3E8F0",
        "border_subtle": "rgba(15, 23, 42, 0.06)",
        "border_strong": "#CBD5E1",
        "text": "#0F172A",
        "text_secondary": "#334155",
        "muted": "#64748B",
        "accent": "#4F46E5",
        "accent_text": "#4338CA",
        "accent_glow": "rgba(79, 70, 229, 0.14)",
        "nav_hover": "#F1F5F9",
        "nav_active_bg": "rgba(79, 70, 229, 0.09)",
        "nav_active_border": "rgba(79, 70, 229, 0.22)",
        "chip_bg": "rgba(79, 70, 229, 0.09)",
        "shadow_sm": "0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03)",
        "shadow_md": "0 8px 24px rgba(15, 23, 42, 0.06)",
        "shadow_lg": "0 14px 32px rgba(15, 23, 42, 0.09)",
        "kpi_glow_opacity": "0.10",
        "badge_success": "#059669",
        "badge_warning": "#D97706",
        "badge_danger": "#E11D48",
        "grid": "rgba(15, 23, 42, 0.07)",
        "zero_line": "rgba(15, 23, 42, 0.22)",
        "hover_bg": "#FFFFFF",
        "hover_border": "#CBD5E1",
    }


def inject_css() -> None:
    """Inject theme CSS custom properties and external stylesheet (safe from f-string brace bugs)."""
    t = theme_tokens()
    vars_lines = [f"    --pl-{key.replace('_', '-')}: {val};" for key, val in t.items()]
    root_block = ":root {\n" + "\n".join(vars_lines) + "\n}\n"
    stylesheet = STYLES_PATH.read_text(encoding="utf-8") if STYLES_PATH.exists() else ""
    st.markdown(f"<style>\n{root_block}\n{stylesheet}\n</style>", unsafe_allow_html=True)


def _filter_chips(filters) -> str:
    if filters is None:
        return ""
    chips = [
        f'<span class="pl-chip pl-chip--accent">'
        f'{html.escape(f"{filters.start:%d %b %Y} – {filters.end:%d %b %Y}")}</span>'
    ]
    branch_label = f"{len(filters.branches)} branch(es)" if filters.branches else "All branches"
    product_label = f"{len(filters.products)} product(s)" if filters.products else "All products"
    chips.append(f'<span class="pl-chip">{html.escape(branch_label)}</span>')
    chips.append(f'<span class="pl-chip">{html.escape(product_label)}</span>')
    return f'<div class="pl-chips">{"".join(chips)}</div>'


def header(
    title: str,
    subtitle: str,
    *,
    eyebrow: str | None = None,
    badge: str | None = None,
    filters=None,
) -> None:
    """Render an executive hero banner with optional eyebrow pill, right meta pill, and filter chips."""
    eyebrow_html = f'<div class="pl-eyebrow">{html.escape(eyebrow)}</div>' if eyebrow else ""
    badge_html = (
        f'<div class="pl-hero-meta"><div class="pl-meta-pill">{html.escape(badge)}</div></div>'
        if badge
        else ""
    )
    chips_html = _filter_chips(filters)
    st.markdown(
        f'<div class="pl-hero">'
        f'  <div class="pl-hero-main">'
        f'    {eyebrow_html}'
        f'    <h1 class="pl-hero-title">{html.escape(title)}</h1>'
        f'    <div class="pl-hero-subtitle">{html.escape(subtitle)}</div>'
        f'    {chips_html}'
        f'  </div>'
        f'  {badge_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def section(title: str, subtitle: str | None = None) -> None:
    """Render a crisp section heading with an indigo-to-sky accent bar."""
    sub_html = f'<div class="pl-section-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="pl-section">'
        f'  <div class="pl-section-left">'
        f'    <span class="pl-section-bar"></span>'
        f'    <div><div class="pl-section-title">{html.escape(title)}</div>{sub_html}</div>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def money(value) -> str:
    """Indian notation: crore / lakh."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    sign, v = ("-" if value < 0 else ""), abs(float(value))
    if v >= 1e7:
        return f"{sign}₹{v / 1e7:,.2f} Cr"
    if v >= 1e5:
        return f"{sign}₹{v / 1e5:,.2f} L"
    return f"{sign}₹{v:,.0f}"


def percent(value) -> str:
    return "—" if value is None or (isinstance(value, float) and math.isnan(value)) else f"{value:.1%}"


def kpi_cards(cards: list[tuple[str, str, str, str] | dict]) -> None:
    """Render responsive executive KPI cards.

    Accepts either legacy 4-tuples `(label, value, note, accent)` or dicts with keys:
    `label`, `value`, `note`, `accent`, optional `icon`, `pill`, `pill_tone`.
    """
    parts = []
    for item in cards:
        if isinstance(item, dict):
            label = item["label"]
            value = item["value"]
            note = item.get("note", "")
            accent = item.get("accent", PRIMARY)
            icon_key = item.get("icon")
            pill = item.get("pill")
            pill_tone = item.get("pill_tone", "neutral")
        else:
            label, value, note, accent = item
            icon_key = None
            pill = None
            pill_tone = "neutral"

        svg = ICONS.get(icon_key, "") if icon_key else ""
        icon_html = f'<div class="pl-kpi-icon">{svg}</div>' if svg else ""
        pill_html = (
            f'<span class="pl-badge pl-badge--{html.escape(pill_tone)}">{html.escape(pill)}</span>'
            if pill
            else ""
        )
        parts.append(
            f'<div class="pl-kpi" style="--accent:{accent}">'
            f'  <div class="pl-kpi-top">'
            f'    <span class="pl-kpi-label">{html.escape(label)}</span>'
            f'    {icon_html}'
            f'  </div>'
            f'  <div class="pl-kpi-value">{html.escape(value)}</div>'
            f'  <div class="pl-kpi-bottom">'
            f'    <span class="pl-kpi-note">{html.escape(note)}</span>'
            f'    {pill_html}'
            f'  </div>'
            f'</div>'
        )
    st.markdown(f'<div class="pl-kpi-grid">{"".join(parts)}</div>', unsafe_allow_html=True)


def insights(items: list[tuple[str, str, str, str]]) -> None:
    """Render a strip of data-driven highlights: `(title, value, detail, accent)`."""
    if not items:
        return
    cards = "".join(
        f'<div class="pl-insight" style="--accent:{accent}">'
        f'  <div class="pl-insight-title">{html.escape(title)}</div>'
        f'  <div class="pl-insight-value">{html.escape(value)}</div>'
        f'  <div class="pl-insight-detail">{html.escape(detail)}</div>'
        f'</div>'
        for title, value, detail, accent in items
    )
    st.markdown(f'<div class="pl-insight-grid">{cards}</div>', unsafe_allow_html=True)


def status_banner(status: str, title: str, subtitle: str, meta: str | None = None) -> None:
    """Render a sleek status bar for pipeline execution state."""
    tone_map = {
        "SUCCESS": ("#10B981", "pl-dot--live", "success"),
        "FAILED": ("#F43F5E", "pl-dot--err", "danger"),
        "RUNNING": ("#F59E0B", "pl-dot--warn", "warning"),
    }
    accent, dot_cls, badge_cls = tone_map.get(status, (SLATE, "pl-dot--warn", "neutral"))
    meta_html = (
        f'<span class="pl-badge pl-badge--{badge_cls}">{html.escape(meta)}</span>'
        if meta
        else ""
    )
    st.markdown(
        f'<div class="pl-status-banner" style="--banner-accent:{accent}">'
        f'  <div>'
        f'    <div class="pl-status-title"><span class="pl-dot {dot_cls}"></span>{html.escape(title)}</div>'
        f'    <div class="pl-status-sub">{html.escape(subtitle)}</div>'
        f'  </div>'
        f'  {meta_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def chart(
    fig,
    title: str,
    height: int = 360,
    key: str | None = None,
    *,
    subtitle: str | None = None,
    unified_hover: bool = False,
) -> None:
    """Wrap a Plotly figure inside a polished themed card container."""
    t = theme_tokens()
    layout_kwargs: dict = dict(
        height=height,
        margin=dict(l=12, r=12, t=26, b=14),
        colorway=PALETTE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color=t["text_secondary"], size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            title_text="",
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=t["text_secondary"], size=12),
        ),
        hoverlabel=dict(
            bgcolor=t["hover_bg"],
            bordercolor=t["hover_border"],
            font=dict(family="Inter, Segoe UI, sans-serif", color=t["text"], size=12),
        ),
    )
    if unified_hover:
        layout_kwargs["hovermode"] = "x unified"

    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor=t["grid"],
        tickfont=dict(color=t["muted"], size=11),
        title_font=dict(color=t["text_secondary"], size=12),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=t["grid"],
        gridwidth=1,
        griddash="dot",
        zeroline=True,
        zerolinecolor=t["zero_line"],
        zerolinewidth=1,
        tickfont=dict(color=t["muted"], size=11),
        title_font=dict(color=t["text_secondary"], size=12),
    )

    sub_html = f'<span class="pl-chart-sub">{html.escape(subtitle)}</span>' if subtitle else ""
    with st.container(border=True):
        st.markdown(
            f'<div class="pl-chart-header">'
            f'  <span class="pl-chart-title">{html.escape(title)}</span>'
            f'  {sub_html}'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(fig, key=key, width="stretch", config={"displaylogo": False})


def money_column(label: str):
    return st.column_config.NumberColumn(label, format="₹ %.0f")


def progress_percent_column(label: str, min_value: float = 0.0, max_value: float = 1.0):
    return st.column_config.ProgressColumn(
        label,
        format="percent",
        min_value=min_value,
        max_value=max_value,
    )


def table(frame, columns: dict, **kwargs) -> None:
    """Show only the named columns, in order, stretched cleanly across the container."""
    kwargs.setdefault("width", "stretch")
    st.dataframe(
        frame,
        column_order=list(columns),
        column_config=columns,
        hide_index=True,
        **kwargs,
    )


def welcome_card() -> None:
    """Onboarding hero card displayed before the first ETL run."""
    st.markdown(
        '<div class="pl-welcome">'
        '  <span class="pl-eyebrow">ProfitLens · First Run</span>'
        '  <h2>Welcome to your Business Intelligence Workspace</h2>'
        '  <p>Your PostgreSQL warehouse is connected and ready. Run the ETL pipeline once to extract, '
        '  validate, deduplicate, and load your sales, expenses, and inventory data.</p>'
        '  <div class="pl-step-grid">'
        '    <div class="pl-step"><div class="pl-step-num">1</div>'
        '      <div class="pl-step-title">Extract &amp; Validate</div>'
        '      <div class="pl-step-desc">Reads CSV datasets and flags malformed rows with reasons.</div></div>'
        '    <div class="pl-step"><div class="pl-step-num">2</div>'
        '      <div class="pl-step-title">Upsert Warehouse</div>'
        '      <div class="pl-step-desc">Loads clean records idempotently into PostgreSQL.</div></div>'
        '    <div class="pl-step"><div class="pl-step-num">3</div>'
        '      <div class="pl-step-title">Explore Insights</div>'
        '      <div class="pl-step-desc">Unlock Profitability, Cash Flow &amp; Inventory dashboards.</div></div>'
        '  </div>'
        '</div>',
        unsafe_allow_html=True,
    )


def footer(data_version: str | None = None) -> None:
    """Subtle branded footer with optional warehouse sync info."""
    sync_label = (
        f"Data synced: <strong>{html.escape(str(data_version)[:19])}</strong>"
        if data_version and data_version != "None"
        else "Waiting for initial ETL run"
    )
    st.markdown(
        f'<div class="pl-footer">'
        f'  <span><strong>ProfitLens</strong> · Business Profitability &amp; Cash Flow Intelligence</span>'
        f'  <span>{sync_label}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
