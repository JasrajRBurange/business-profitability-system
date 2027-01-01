import math

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from bpcis.business.calculations import cash_flow_table, profit_summary, profit_table
from components import ui
from components.data import query


def render() -> None:
    f = st.session_state["filters"]
    span_days = (f.end - f.start).days + 1
    ui.header(
        "Executive Overview",
        "Revenue, profit margins, operating expenses, and cash movement at a glance.",
        eyebrow="ProfitLens · Executive Suite",
        badge=f"{span_days:,} day window",
        filters=f,
    )

    sales = query("monthly_sales", f)
    attributable = not f.products  # expenses cannot be split by product
    expenses = query("expenses_by", f, "month") if attributable else None
    if sales.empty and (expenses is None or expenses.empty):
        st.warning("No records match the current filters. Try widening the date range or clearing selections.")
        return

    totals = profit_summary(
        sales["revenue"].sum(),
        sales["cogs"].sum(),
        expenses["amount"].sum() if attributable else None,
    )
    cash = cash_flow_table(
        query("cash_inflows", f),
        query("cash_purchases", f),
        query("cash_expenses", f) if attributable else None,
    )
    net_cash = float(cash["net_cash_flow"].sum())
    expense_ratio = (
        totals["operating_expenses"] / totals["revenue"]
        if attributable and totals["revenue"]
        else None
    )

    ui.kpi_cards([
        {
            "label": "Revenue",
            "value": ui.money(totals["revenue"]),
            "note": "Net of discounts",
            "accent": ui.PRIMARY,
            "icon": "revenue",
            "pill": f"{int(sales['units'].sum()):,} units",
            "pill_tone": "neutral",
        },
        {
            "label": "Gross Profit",
            "value": ui.money(totals["gross_profit"]),
            "note": f"COGS {ui.money(totals['cogs'])}",
            "accent": ui.TEAL,
            "icon": "profit",
            "pill": f"{ui.percent(totals['gross_margin'])} margin",
            "pill_tone": (
                "neutral"
                if totals["gross_margin"] is None or math.isnan(totals["gross_margin"])
                else ("success" if totals["gross_margin"] >= 0.25 else "warning")
            ),
        },
        {
            "label": "Operating Expenses",
            "value": ui.money(totals["operating_expenses"]),
            "note": "Incurred in period" if attributable else "Not split by product",
            "accent": ui.AMBER,
            "icon": "expenses",
            "pill": f"{ui.percent(expense_ratio)} of rev" if expense_ratio is not None else "Hidden",
            "pill_tone": "neutral",
        },
        {
            "label": "Net Profit",
            "value": ui.money(totals["net_profit"]),
            "note": "Before tax & interest" if attributable else "Clear product filter",
            "accent": ui.ROSE,
            "icon": "net",
            "pill": f"{ui.percent(totals['net_margin'])} margin" if attributable else "Product filtered",
            "pill_tone": (
                "success"
                if attributable and (totals["net_profit"] or 0) >= 0
                else ("danger" if attributable else "neutral")
            ),
        },
        {
            "label": "Net Cash Flow",
            "value": ui.money(net_cash),
            "note": "Received less paid" if attributable else "Excludes op. expenses",
            "accent": ui.SKY,
            "icon": "cash",
            "pill": "Cash positive" if net_cash >= 0 else "Cash negative",
            "pill_tone": "success" if net_cash >= 0 else "danger",
        },
    ])

    monthly = profit_table(sales, expenses, "month").sort_values("month")
    branches = profit_table(
        query("branch_sales", f),
        query("expenses_by", f, "branch_id") if attributable else None,
        "branch_id",
    )

    # Automated executive highlights strip
    highlight_items: list[tuple[str, str, str, str]] = []
    if not branches.dropna(subset=["branch_name"]).empty:
        top_b = branches.dropna(subset=["branch_name"]).sort_values("revenue", ascending=False).iloc[0]
        share = top_b["revenue"] / totals["revenue"] if totals["revenue"] else 0
        highlight_items.append((
            "Top Performing Branch",
            str(top_b["branch_name"]),
            f"{ui.money(top_b['revenue'])} · {ui.percent(share)} of revenue",
            ui.PRIMARY,
        ))
    if not monthly.empty:
        best_m = monthly.sort_values("revenue", ascending=False).iloc[0]
        month_label = pd.Timestamp(best_m["month"]).strftime("%b %Y")
        highlight_items.append((
            "Peak Revenue Month",
            month_label,
            f"{ui.money(best_m['revenue'])} · Gross {ui.percent(best_m['gross_margin'])}",
            ui.TEAL,
        ))
    if attributable and totals["net_profit"] is not None:
        conversion = totals["net_profit"] / totals["gross_profit"] if totals["gross_profit"] else 0
        highlight_items.append((
            "Profit Conversion",
            ui.percent(conversion),
            "Share of gross profit kept as net profit",
            ui.VIOLET,
        ))
    ui.insights(highlight_items)

    ui.section("Performance Trends", "Monthly accrual revenue vs profitability trajectory")
    fig = go.Figure([
        go.Bar(
            x=monthly["month"],
            y=monthly["revenue"],
            name="Revenue",
            marker=dict(color=ui.PRIMARY, opacity=0.82, line=dict(width=0)),
            hovertemplate="₹%{y:,.0f}<extra>Revenue</extra>",
        ),
        go.Scatter(
            x=monthly["month"],
            y=monthly["gross_profit"],
            name="Gross profit",
            mode="lines+markers",
            line=dict(color=ui.TEAL, width=3, shape="spline"),
            marker=dict(size=6, color=ui.TEAL),
            hovertemplate="₹%{y:,.0f}<extra>Gross profit</extra>",
        ),
    ])
    if attributable:
        fig.add_scatter(
            x=monthly["month"],
            y=monthly["net_profit"],
            name="Net profit",
            mode="lines+markers",
            line=dict(color=ui.ROSE, width=3, shape="spline"),
            marker=dict(size=6, color=ui.ROSE),
            hovertemplate="₹%{y:,.0f}<extra>Net profit</extra>",
        )
    fig.update_layout(bargap=0.28)
    ui.chart(
        fig,
        "Monthly Revenue & Profit",
        height=400,
        subtitle="Hover to compare accrual figures across months",
        unified_hover=True,
    )

    ui.section("Branch & Cost Mix", "Regional contribution and operating cost structure")
    left, right = st.columns([3, 2], gap="medium")
    with left:
        measures = ["revenue", "gross_profit"] + (["net_profit"] if attributable else [])
        fig = px.bar(
            branches.dropna(subset=["branch_name"]),
            x="branch_name",
            y=measures,
            barmode="group",
            color_discrete_sequence=[ui.PRIMARY, ui.TEAL, ui.ROSE],
            labels={"branch_name": "", "value": "INR (₹)"},
        )
        fig.for_each_trace(lambda tr: tr.update(name=tr.name.replace("_", " ").capitalize()))
        fig.update_layout(bargap=0.22, bargroupgap=0.08)
        ui.chart(fig, "Branch Performance", height=360, subtitle="Revenue vs profit by location")
    with right:
        if attributable:
            categories = query("expenses_by", f, "category")
            total_exp = float(categories["amount"].sum()) if not categories.empty else 0.0
            fig = px.pie(
                categories,
                names="category",
                values="amount",
                hole=0.66,
                color_discrete_sequence=ui.PALETTE,
            )
            fig.update_traces(
                textposition="inside",
                textinfo="percent",
                hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>",
            )
            t = ui.theme_tokens()
            fig.add_annotation(
                text=f"<b style='font-size:15px'>{ui.money(total_exp)}</b><br><span style='font-size:11px'>Total</span>",
                showarrow=False,
                font=dict(color=t["text"]),
            )
            ui.chart(fig, "Expense Breakdown", height=360, subtitle="Share of operating costs")
        else:
            with st.container(border=True):
                st.markdown(
                    '<div class="pl-chart-header">'
                    '  <span class="pl-chart-title">Expense Breakdown</span>'
                    '  <span class="pl-chart-sub">Unavailable</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                st.info("Expense breakdown is hidden while a product filter is active, because operating expenses cannot be attributed to single products.")

    # Secondary row: Margin trend + Branch leaderboard
    col_l, col_r = st.columns([3, 2], gap="medium")
    with col_l:
        m_fig = go.Figure()
        m_fig.add_trace(go.Scatter(
            x=monthly["month"],
            y=monthly["gross_margin"],
            name="Gross margin",
            mode="lines+markers",
            line=dict(color=ui.TEAL, width=2.5, shape="spline"),
            fill="tozeroy",
            fillcolor="rgba(13, 148, 136, 0.14)",
            hovertemplate="%{y:.1%}<extra>Gross margin</extra>",
        ))
        if attributable and "net_margin" in monthly.columns:
            m_fig.add_trace(go.Scatter(
                x=monthly["month"],
                y=monthly["net_margin"],
                name="Net margin",
                mode="lines+markers",
                line=dict(color=ui.PRIMARY, width=2.5, shape="spline"),
                hovertemplate="%{y:.1%}<extra>Net margin</extra>",
            ))
        m_fig.update_yaxes(tickformat=".0%")
        ui.chart(m_fig, "Margin Trend", height=300, subtitle="Monthly profitability efficiency", unified_hover=True)
    with col_r:
        with st.container(border=True):
            st.markdown(
                '<div class="pl-chart-header">'
                '  <span class="pl-chart-title">Branch Leaderboard</span>'
                '  <span class="pl-chart-sub">Ranked by revenue</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            ranked_branches = branches.dropna(subset=["branch_name"]).sort_values("revenue", ascending=False)
            cols = {
                "branch_name": "Branch",
                "revenue": ui.money_column("Revenue"),
                "gross_margin": ui.progress_percent_column("Gross Margin"),
            }
            if attributable and "net_profit" in ranked_branches.columns:
                cols["net_profit"] = ui.money_column("Net Profit")
            ui.table(ranked_branches, cols, height=265)
