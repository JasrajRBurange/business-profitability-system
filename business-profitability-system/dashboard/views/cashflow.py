import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from bpcis.business.calculations import cash_flow_table, safe_divide
from components import ui
from components.data import query


def render() -> None:
    f = st.session_state["filters"]
    ui.header(
        "Cash Flow",
        "Track when money actually moved — separate from accrual revenue and profit.",
        eyebrow="Treasury · Liquidity View",
        badge="Cash Basis",
        filters=f,
    )

    attributable = not f.products
    cash = cash_flow_table(
        query("cash_inflows", f),
        query("cash_purchases", f),
        query("cash_expenses", f) if attributable else None,
    )
    if cash.empty:
        st.warning("No cash movements match the current filters.")
        return
    if not attributable:
        st.info("With a product filter active, outflows include stock purchases only (operating expenses excluded).")

    inflow = float(cash["inflow"].sum())
    outflow = float(cash["outflow"].sum())
    net = float(cash["net_cash_flow"].sum())
    receivables = float(query("receivables", f))
    coverage = safe_divide(inflow, outflow)

    ui.kpi_cards([
        {
            "label": "Cash Inflows",
            "value": ui.money(inflow),
            "note": "Customer payments received",
            "accent": ui.TEAL,
            "icon": "inflow",
        },
        {
            "label": "Cash Outflows",
            "value": ui.money(outflow),
            "note": "Stock & expenses paid" if attributable else "Stock purchases only",
            "accent": ui.ROSE,
            "icon": "outflow",
        },
        {
            "label": "Net Cash Flow",
            "value": ui.money(net),
            "note": "Inflows less outflows",
            "accent": ui.PRIMARY,
            "icon": "cash",
            "pill": f"{coverage:.2f}× coverage" if coverage == coverage else "—",
            "pill_tone": "success" if net >= 0 else "danger",
        },
        {
            "label": "Unpaid Receivables",
            "value": ui.money(receivables),
            "note": "Pending customer payments",
            "accent": ui.AMBER,
            "icon": "receivable",
            "pill": "Follow up" if receivables > 0 else "All collected",
            "pill_tone": "warning" if receivables > 0 else "success",
        },
    ])

    ui.section("Monthly Liquidity Movement", "Cash entering vs leaving the business each month")
    fig = go.Figure([
        go.Bar(
            x=cash["month"],
            y=cash["inflow"],
            name="Inflow",
            marker=dict(color=ui.TEAL, opacity=0.86),
            hovertemplate="₹%{y:,.0f}<extra>Inflow</extra>",
        ),
        go.Bar(
            x=cash["month"],
            y=-cash["outflow"],
            name="Outflow",
            marker=dict(color=ui.ROSE, opacity=0.84),
            hovertemplate="₹%{y:,.0f}<extra>Outflow</extra>",
        ),
        go.Scatter(
            x=cash["month"],
            y=cash["net_cash_flow"],
            name="Net cash flow",
            mode="lines+markers",
            line=dict(color=ui.PRIMARY, width=3, shape="spline"),
            marker=dict(size=6, color=ui.PRIMARY),
            hovertemplate="₹%{y:,.0f}<extra>Net</extra>",
        ),
    ])
    fig.update_layout(barmode="relative", bargap=0.28)
    ui.chart(
        fig,
        "Monthly Cash Flow",
        height=400,
        subtitle="Inflows positive · Outflows negative · Line = net",
        unified_hover=True,
    )

    ui.section("Cumulative Balance & Operating Spend", "Running liquidity position and incurred cost trend")
    left, right = st.columns(2, gap="medium")
    with left:
        fig = go.Figure(go.Scatter(
            x=cash["month"],
            y=cash["cumulative_cash_flow"],
            name="Cumulative cash flow",
            mode="lines+markers",
            line=dict(color=ui.PRIMARY, width=3, shape="spline"),
            marker=dict(size=5, color=ui.PRIMARY),
            fill="tozeroy",
            fillcolor="rgba(79, 70, 229, 0.14)",
            hovertemplate="₹%{y:,.0f}<extra>Cumulative</extra>",
        ))
        ui.chart(
            fig,
            "Cumulative Net Cash Flow",
            height=360,
            subtitle="Running net cash balance across selected period",
            unified_hover=True,
        )
    with right:
        if attributable:
            trend = query("monthly_category_expenses", f)
            fig = px.bar(
                trend,
                x="month",
                y="amount",
                color="category",
                color_discrete_sequence=ui.PALETTE,
                labels={"amount": "INR (₹)", "month": ""},
            )
            fig.update_layout(bargap=0.25)
            ui.chart(fig, "Monthly Expense Trend (Incurred)", height=360, subtitle="Stacked by cost category")
        else:
            with st.container(border=True):
                st.markdown(
                    '<div class="pl-chart-header">'
                    '  <span class="pl-chart-title">Monthly Expense Trend</span>'
                    '  <span class="pl-chart-sub">Unavailable</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                st.info("Expense trend is hidden while a product filter is active.")

    ui.section("Monthly Detail", "Line-by-line cash inflows, stock purchases, expenses paid, and net balance")
    ui.table(
        cash,
        {
            "month": st.column_config.DateColumn("Month", format="MMM YYYY"),
            "inflow": ui.money_column("Inflow"),
            "purchases_paid": ui.money_column("Stock Purchases"),
            "expenses_paid": ui.money_column("Expenses Paid"),
            "net_cash_flow": ui.money_column("Net"),
            "cumulative_cash_flow": ui.money_column("Cumulative"),
        },
    )
