import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from bpcis.business.calculations import cash_flow_table
from components import ui
from components.data import query


def render() -> None:
    f = st.session_state["filters"]
    ui.header("Cash Flow", "When money actually moved, which differs from when profit was earned")
    attributable = not f.products
    cash = cash_flow_table(query("cash_inflows", f), query("cash_purchases", f),
                           query("cash_expenses", f) if attributable else None)
    if cash.empty:
        st.warning("No cash movements match these filters.")
        return
    if not attributable:
        st.info("With a product filter, outflows include stock purchases only, not operating expenses.")

    ui.kpi_cards([
        ("Cash inflows", ui.money(cash["inflow"].sum()), "Customer payments", ui.TEAL),
        ("Cash outflows", ui.money(cash["outflow"].sum()), "Stock and expenses paid", ui.ROSE),
        ("Net cash flow", ui.money(cash["net_cash_flow"].sum()), "Inflows less outflows", ui.PRIMARY),
        ("Unpaid by customers", ui.money(query("receivables", f)), "From sales in this period", ui.AMBER),
    ])

    fig = go.Figure([
        go.Bar(x=cash["month"], y=cash["inflow"], name="Inflow", marker_color=ui.TEAL),
        go.Bar(x=cash["month"], y=-cash["outflow"], name="Outflow", marker_color=ui.ROSE),
        go.Scatter(x=cash["month"], y=cash["net_cash_flow"], name="Net", line=dict(color=ui.PRIMARY, width=3)),
    ])
    fig.update_layout(barmode="relative")
    ui.chart(fig, "Monthly cash flow", 400)

    left, right = st.columns(2)
    with left:
        fig = px.area(cash, x="month", y="cumulative_cash_flow", labels={"cumulative_cash_flow": "₹", "month": ""})
        ui.chart(fig, "Cumulative net cash flow")
    with right:
        if attributable:
            trend = query("monthly_category_expenses", f)
            fig = px.bar(trend, x="month", y="amount", color="category", color_discrete_sequence=ui.PALETTE,
                         labels={"amount": "₹", "month": ""})
            ui.chart(fig, "Monthly expense trend (incurred)")

    st.subheader("Monthly detail")
    ui.table(cash, {"month": st.column_config.DateColumn("Month", format="MMM YYYY"),
                    "inflow": ui.money_column("Inflow"), "purchases_paid": ui.money_column("Stock purchases"),
                    "expenses_paid": ui.money_column("Expenses paid"),
                    "net_cash_flow": ui.money_column("Net"),
                    "cumulative_cash_flow": ui.money_column("Cumulative")})
