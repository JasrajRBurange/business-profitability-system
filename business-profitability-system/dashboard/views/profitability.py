import math

import plotly.express as px
import streamlit as st

from bpcis.business.calculations import profit_table, safe_divide
from components import ui
from components.data import query


def render() -> None:
    f = st.session_state["filters"]
    ui.header(
        "Profitability",
        "Identify high-margin winners, low-performing SKUs, and branch contribution.",
        eyebrow="Analytics · Margin Intelligence",
        badge="Product & Branch",
        filters=f,
    )

    products = profit_table(query("product_sales", f), None, "product_id")
    if products.empty:
        st.warning("No sales match the current filters.")
        return
    attributable = not f.products

    total_rev = float(products["revenue"].sum())
    total_gp = float(products["gross_profit"].sum())
    total_units = int(products["units"].sum())
    overall_margin = safe_divide(total_gp, total_rev)

    ui.kpi_cards([
        {
            "label": "Total Revenue",
            "value": ui.money(total_rev),
            "note": f"{len(products)} active products",
            "accent": ui.PRIMARY,
            "icon": "revenue",
        },
        {
            "label": "Total Gross Profit",
            "value": ui.money(total_gp),
            "note": f"COGS {ui.money(products['cogs'].sum())}",
            "accent": ui.TEAL,
            "icon": "profit",
        },
        {
            "label": "Blended Gross Margin",
            "value": ui.percent(overall_margin),
            "note": "Gross profit ÷ revenue",
            "accent": ui.VIOLET,
            "icon": "percent",
            "pill": "N/A" if math.isnan(overall_margin) else ("Healthy" if overall_margin >= 0.25 else "Watch"),
            "pill_tone": "neutral" if math.isnan(overall_margin) else ("success" if overall_margin >= 0.25 else "warning"),
        },
        {
            "label": "Units Sold",
            "value": f"{total_units:,}",
            "note": "Across selected filters",
            "accent": ui.SKY,
            "icon": "units",
        },
    ])

    count = min(10, len(products))
    ranked = products.sort_values("gross_profit", ascending=False)

    ui.section("Product Leaders & Laggards", f"Top {count} and bottom {count} SKUs ranked by gross profit")
    left, right = st.columns(2, gap="medium")
    for column, title, sub, frame, colour, order in (
        (left, "Most Profitable Products", "Highest gross profit earners", ranked.head(count), ui.TEAL, "total ascending"),
        (right, "Least Profitable Products", "Candidates for repricing or review", ranked.tail(count), ui.ROSE, "total descending"),
    ):
        with column:
            fig = px.bar(
                frame,
                x="gross_profit",
                y="product_name",
                orientation="h",
                text="gross_profit",
                labels={"gross_profit": "Gross profit (₹)", "product_name": ""},
            )
            fig.update_traces(
                marker=dict(color=colour, opacity=0.88),
                texttemplate="₹%{x:,.0s}",
                textposition="outside",
                cliponaxis=False,
            )
            fig.update_yaxes(categoryorder=order)
            ui.chart(fig, title, height=400, subtitle=sub)

    ui.section("Portfolio Matrix & Category Mix", "Spot high-revenue / low-margin leaks immediately")
    mat_col, cat_col = st.columns([3, 2], gap="medium")
    with mat_col:
        avg_rev = float(products["revenue"].mean())
        avg_margin = float(products["gross_margin"].mean())
        fig = px.scatter(
            products,
            x="revenue",
            y="gross_margin",
            size="units",
            color="category",
            hover_name="product_name",
            color_discrete_sequence=ui.PALETTE,
            labels={"revenue": "Revenue (₹)", "gross_margin": "Gross margin"},
        )
        t = ui.theme_tokens()
        fig.add_hline(y=avg_margin, line_dash="dash", line_color=t["muted"], line_width=1, opacity=0.55)
        fig.add_vline(x=avg_rev, line_dash="dash", line_color=t["muted"], line_width=1, opacity=0.55)
        fig.update_yaxes(tickformat=".0%")
        ui.chart(
            fig,
            "Revenue vs Gross Margin",
            height=420,
            subtitle="Bubble size = units sold · dashed lines = averages",
        )
    with cat_col:
        cat_df = (
            products.groupby("category", as_index=False)
            .agg(revenue=("revenue", "sum"), gross_profit=("gross_profit", "sum"))
        )
        cat_df["gross_margin"] = safe_divide(cat_df["gross_profit"], cat_df["revenue"])
        cat_df = cat_df.sort_values("gross_profit", ascending=True)
        fig = px.bar(
            cat_df,
            x="gross_profit",
            y="category",
            orientation="h",
            color="category",
            color_discrete_sequence=ui.PALETTE,
            hover_data={"revenue": ":,.0f", "gross_margin": ":.1%"},
            labels={"gross_profit": "Gross profit (₹)", "category": ""},
        )
        fig.update_layout(showlegend=False)
        ui.chart(fig, "Profit by Category", height=420, subtitle="Gross profit contribution")

    ui.section("Branch Profitability", "Compare revenue, cost, and margin across branches")
    branches = profit_table(
        query("branch_sales", f),
        query("expenses_by", f, "branch_id") if attributable else None,
        "branch_id",
    )
    b_cols = {
        "branch_name": "Branch",
        "revenue": ui.money_column("Revenue"),
        "gross_profit": ui.money_column("Gross Profit"),
        "gross_margin": ui.progress_percent_column("Gross Margin"),
    }
    if attributable:
        b_cols |= {
            "expenses": ui.money_column("Expenses"),
            "net_profit": ui.money_column("Net Profit"),
            "net_margin": ui.progress_percent_column("Net Margin", min_value=-0.5, max_value=0.6),
        }
    else:
        st.caption("Net profit is hidden: operating expenses cannot be attributed to single products.")
    ui.table(branches, b_cols)

    hdr_l, hdr_r = st.columns([4, 1], vertical_alignment="center")
    with hdr_l:
        ui.section("All Products", f"Complete SKU-level breakdown ({len(ranked)} products)")
    with hdr_r:
        st.download_button(
            "Export CSV",
            ranked.to_csv(index=False),
            "product_profitability.csv",
            "text/csv",
            icon=":material/download:",
            width="stretch",
        )
    ui.table(
        ranked,
        {
            "product_name": "Product",
            "category": "Category",
            "units": st.column_config.NumberColumn("Units", format="%d"),
            "revenue": ui.money_column("Revenue"),
            "cogs": ui.money_column("COGS"),
            "gross_profit": ui.money_column("Gross Profit"),
            "gross_margin": ui.progress_percent_column("Gross Margin"),
        },
    )
