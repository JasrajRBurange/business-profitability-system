import html
import math

import plotly.express as px
import streamlit as st

from bpcis.business.calculations import inventory_metrics, safe_divide
from components import ui
from components.data import query


def render() -> None:
    f = st.session_state["filters"]
    ui.header(
        "Inventory",
        "Stock valuation, turnover velocity, and days of cover across monthly snapshots.",
        eyebrow="Operations · Stock Intelligence",
        badge="Monthly Snapshots",
        filters=f,
    )

    rows = query("inventory_rows", f)
    if rows.empty:
        st.warning("No inventory records match the current filters.")
        return

    stock = inventory_metrics(rows)
    months = rows["snapshot_month"].nunique()
    turnover = safe_divide(stock["cogs"].sum(), stock["average_inventory"].sum())
    annual_turnover = turnover * 12 / months
    days_cover = safe_divide(stock["current_stock"].sum() * months * 365 / 12, stock["units_sold"].sum())

    ui.kpi_cards([
        {
            "label": "Current Stock",
            "value": f"{stock['current_stock'].sum():,.0f} units",
            "note": f"End of {rows['snapshot_month'].max():%b %Y}",
            "accent": ui.PRIMARY,
            "icon": "units",
        },
        {
            "label": "Stock Value",
            "value": ui.money(stock["stock_value"].sum()),
            "note": "Valued at unit cost",
            "accent": ui.TEAL,
            "icon": "revenue",
        },
        {
            "label": "Inventory Turnover",
            "value": f"{annual_turnover:.2f}×",
            "note": f"Annualised ({months} mo window)",
            "accent": ui.AMBER,
            "icon": "turnover",
        },
        {
            "label": "Days of Cover",
            "value": "—" if math.isnan(days_cover) else f"{days_cover:.0f} days",
            "note": "At current sales velocity",
            "accent": ui.SKY,
            "icon": "cover",
            "pill": (
                "N/A"
                if math.isnan(days_cover)
                else ("Optimal" if 20 <= days_cover <= 90 else ("Low stock" if days_cover < 20 else "Overstocked"))
            ),
            "pill_tone": "neutral" if math.isnan(days_cover) else ("success" if 20 <= days_cover <= 90 else "warning"),
        },
    ])

    counts = stock["movement"].value_counts().to_dict()
    st.markdown(
        '<div class="pl-movement-strip">'
        f'  <span class="pl-movement-pill"><span class="pl-dot pl-dot--live"></span>'
        f'    Fast-moving: {html.escape(str(counts.get("Fast", 0)))} SKUs</span>'
        f'  <span class="pl-movement-pill"><span class="pl-dot" style="background:{ui.PRIMARY}"></span>'
        f'    Normal: {html.escape(str(counts.get("Normal", 0)))} SKUs</span>'
        f'  <span class="pl-movement-pill"><span class="pl-dot pl-dot--warn"></span>'
        f'    Slow-moving: {html.escape(str(counts.get("Slow", 0)))} SKUs</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    count = min(10, len(stock))
    ui.section("Velocity Ranking", "Fastest and slowest turning SKUs by annualised turnover")
    left, right = st.columns(2, gap="medium")
    for column, title, sub, frame, colour, order in (
        (left, "Fast-Moving Products", "Top turnover — monitor reorder points", stock.head(count), ui.TEAL, "total ascending"),
        (right, "Slow-Moving Products", "Lowest turnover — capital tied up", stock.tail(count), ui.AMBER, "total descending"),
    ):
        with column:
            fig = px.bar(
                frame,
                x="annual_turnover",
                y="product_name",
                orientation="h",
                text="annual_turnover",
                labels={"annual_turnover": "Annualised turnover (×)", "product_name": ""},
            )
            fig.update_traces(
                marker=dict(color=colour, opacity=0.88),
                texttemplate="%{x:.2f}×",
                textposition="outside",
                cliponaxis=False,
            )
            fig.update_yaxes(categoryorder=order)
            ui.chart(fig, title, height=390, subtitle=sub)

    ui.section("Capital Allocation & Cover", "How closing inventory value evolves across categories")
    val_col, scat_col = st.columns([3, 2], gap="medium")
    with val_col:
        value = rows.assign(value=rows["closing_stock"] * rows["unit_cost"])
        value = value.groupby(["snapshot_month", "category"], as_index=False)["value"].sum()
        fig = px.area(
            value,
            x="snapshot_month",
            y="value",
            color="category",
            color_discrete_sequence=ui.PALETTE,
            labels={"value": "Closing stock value (₹)", "snapshot_month": ""},
        )
        ui.chart(fig, "Stock Value Over Time", height=360, subtitle="Monthly closing balance at cost", unified_hover=True)
    with scat_col:
        fig = px.scatter(
            stock,
            x="annual_turnover",
            y="days_of_cover",
            size="stock_value",
            color="movement",
            hover_name="product_name",
            color_discrete_map={"Fast": ui.TEAL, "Normal": ui.PRIMARY, "Slow": ui.AMBER},
            labels={"annual_turnover": "Annual turnover (×)", "days_of_cover": "Days of cover"},
        )
        ui.chart(fig, "Turnover vs Cover", height=360, subtitle="Bubble size = stock value")

    ui.section("Stock Detail", "Filter SKUs by movement tier for replenishment planning")
    movement = st.segmented_control("Movement tier", ["All", "Fast", "Normal", "Slow"], default="All")
    shown = stock if movement in (None, "All") else stock[stock["movement"] == movement]
    ui.table(
        shown,
        {
            "product_name": "Product",
            "category": "Category",
            "movement": "Movement",
            "current_stock": st.column_config.NumberColumn("Current Stock", format="%d"),
            "units_sold": st.column_config.NumberColumn("Units Sold", format="%d"),
            "stock_value": ui.money_column("Stock Value"),
            "annual_turnover": st.column_config.NumberColumn("Turnover (Annual)", format="%.2f×"),
            "days_of_cover": st.column_config.NumberColumn("Days of Cover", format="%.0f"),
        },
    )
