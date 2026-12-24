import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from bpcis.business.calculations import cash_flow_table, profit_summary, profit_table
from components import ui
from components.data import query


def render() -> None:
    f = st.session_state["filters"]
    ui.header("Executive Overview", f"{f.start:%d %b %Y} to {f.end:%d %b %Y}")
    sales = query("monthly_sales", f)
    attributable = not f.products  # expenses cannot be split by product
    expenses = query("expenses_by", f, "month") if attributable else None
    if sales.empty and (expenses is None or expenses.empty):
        st.warning("No records match these filters.")
        return

    totals = profit_summary(sales["revenue"].sum(), sales["cogs"].sum(),
                            expenses["amount"].sum() if attributable else None)
    cash = cash_flow_table(query("cash_inflows", f), query("cash_purchases", f),
                           query("cash_expenses", f) if attributable else None)
    ui.kpi_cards([
        ("Revenue", ui.money(totals["revenue"]), "Net of discounts", ui.PRIMARY),
        ("Gross profit", ui.money(totals["gross_profit"]),
         f"Margin {ui.percent(totals['gross_margin'])}", ui.TEAL),
        ("Operating expenses", ui.money(totals["operating_expenses"]),
         "Incurred in period" if attributable else "Not split by product", ui.AMBER),
        ("Net profit", ui.money(totals["net_profit"]),
         f"Margin {ui.percent(totals['net_margin'])}" if attributable else "Clear product filter", ui.ROSE),
        ("Net cash flow", ui.money(cash["net_cash_flow"].sum()),
         "Cash received less cash paid" if attributable else "Excludes operating expenses", ui.SLATE),
    ])

    monthly = profit_table(sales, expenses, "month").sort_values("month")
    fig = go.Figure([go.Bar(x=monthly["month"], y=monthly["revenue"], name="Revenue", marker_color=ui.PRIMARY),
                     go.Scatter(x=monthly["month"], y=monthly["gross_profit"], name="Gross profit",
                                line=dict(color=ui.TEAL, width=3))])
    if attributable:
        fig.add_scatter(x=monthly["month"], y=monthly["net_profit"], name="Net profit",
                        line=dict(color=ui.ROSE, width=3))
    ui.chart(fig, "Monthly revenue and profit", 380)

    branches = profit_table(query("branch_sales", f),
                            query("expenses_by", f, "branch_id") if attributable else None, "branch_id")
    left, right = st.columns([3, 2])
    with left:
        measures = ["revenue", "gross_profit"] + (["net_profit"] if attributable else [])
        fig = px.bar(branches.dropna(subset=["branch_name"]), x="branch_name", y=measures, barmode="group",
                     color_discrete_sequence=[ui.PRIMARY, ui.TEAL, ui.ROSE],
                     labels={"branch_name": "", "value": "₹"})
        fig.for_each_trace(lambda t: t.update(name=t.name.replace("_", " ").capitalize()))
        ui.chart(fig, "Branch performance")
    with right:
        if attributable:
            categories = query("expenses_by", f, "category")
            fig = px.pie(categories, names="category", values="amount", hole=0.62,
                         color_discrete_sequence=ui.PALETTE)
            ui.chart(fig, "Expense breakdown")
        else:
            st.info("Expense breakdown is hidden while a product filter is active.")
