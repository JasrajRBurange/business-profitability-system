import plotly.express as px
import streamlit as st

from bpcis.business.calculations import inventory_metrics, safe_divide
from components import ui
from components.data import query


def render() -> None:
    f = st.session_state["filters"]
    ui.header("Inventory", "Stock position and movement (monthly snapshots; whole months are included)")
    rows = query("inventory_rows", f)
    if rows.empty:
        st.warning("No inventory records match these filters.")
        return
    stock = inventory_metrics(rows)
    months = rows["snapshot_month"].nunique()
    turnover = safe_divide(stock["cogs"].sum(), stock["average_inventory"].sum())
    ui.kpi_cards([
        ("Current stock", f"{stock['current_stock'].sum():,.0f} units",
         f"End of {rows['snapshot_month'].max():%b %Y}", ui.PRIMARY),
        ("Stock value", ui.money(stock["stock_value"].sum()), "At cost", ui.TEAL),
        ("Inventory turnover", f"{turnover * 12 / months:.2f}×", "Annualised", ui.AMBER),
        ("Days of cover", f"{safe_divide(stock['current_stock'].sum() * months * 365 / 12, stock['units_sold'].sum()):.0f}",
         "At the period's sales rate", ui.SLATE),
    ])

    count = min(10, len(stock))
    left, right = st.columns(2)
    for column, title, frame, colour, order in (
        (left, "Fast-moving products", stock.head(count), ui.TEAL, "total ascending"),
        (right, "Slow-moving products", stock.tail(count), ui.AMBER, "total descending"),
    ):
        with column:
            fig = px.bar(frame, x="annual_turnover", y="product_name", orientation="h",
                         labels={"annual_turnover": "Annualised turnover", "product_name": ""})
            fig.update_traces(marker_color=colour)
            fig.update_yaxes(categoryorder=order)
            ui.chart(fig, title, 380)

    value = rows.assign(value=rows["closing_stock"] * rows["unit_cost"])
    value = value.groupby(["snapshot_month", "category"], as_index=False)["value"].sum()
    fig = px.area(value, x="snapshot_month", y="value", color="category", color_discrete_sequence=ui.PALETTE,
                  labels={"value": "Closing stock value (₹)", "snapshot_month": ""})
    ui.chart(fig, "Stock value over time")

    st.subheader("Stock detail")
    movement = st.segmented_control("Movement", ["All", "Fast", "Normal", "Slow"], default="All")
    shown = stock if movement in (None, "All") else stock[stock["movement"] == movement]
    ui.table(shown, {"product_name": "Product", "category": "Category", "movement": "Movement",
                     "current_stock": st.column_config.NumberColumn("Current stock", format="%d"),
                     "units_sold": "Units sold", "stock_value": ui.money_column("Stock value"),
                     "annual_turnover": st.column_config.NumberColumn("Turnover (annual)", format="%.2f"),
                     "days_of_cover": st.column_config.NumberColumn("Days of cover", format="%.0f")})
