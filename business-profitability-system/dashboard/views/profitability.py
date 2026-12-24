import plotly.express as px
import streamlit as st

from bpcis.business.calculations import profit_table
from components import ui
from components.data import query


def _margin_column(label):
    return st.column_config.NumberColumn(label, format="percent")


def render() -> None:
    f = st.session_state["filters"]
    ui.header("Profitability", "Which products and branches earn money")
    products = profit_table(query("product_sales", f), None, "product_id")
    if products.empty:
        st.warning("No sales match these filters.")
        return
    attributable = not f.products

    count = min(10, len(products))
    ranked = products.sort_values("gross_profit", ascending=False)
    left, right = st.columns(2)
    for column, title, frame, colour, order in (
        (left, "Most profitable products", ranked.head(count), ui.TEAL, "total ascending"),
        (right, "Least profitable products", ranked.tail(count), ui.ROSE, "total descending"),
    ):
        with column:
            fig = px.bar(frame, x="gross_profit", y="product_name", orientation="h",
                         labels={"gross_profit": "Gross profit (₹)", "product_name": ""})
            fig.update_traces(marker_color=colour)
            fig.update_yaxes(categoryorder=order)
            ui.chart(fig, title, 380)

    fig = px.scatter(products, x="revenue", y="gross_margin", size="units", color="category",
                     hover_name="product_name", color_discrete_sequence=ui.PALETTE,
                     labels={"revenue": "Revenue (₹)", "gross_margin": "Gross margin"})
    fig.update_yaxes(tickformat=".0%")
    ui.chart(fig, "Revenue vs margin (bubble size = units sold)", 420)

    st.subheader("Branch profitability")
    branches = profit_table(query("branch_sales", f),
                            query("expenses_by", f, "branch_id") if attributable else None, "branch_id")
    columns = {"branch_name": "Branch", "revenue": ui.money_column("Revenue"),
               "gross_profit": ui.money_column("Gross profit"), "gross_margin": _margin_column("Gross margin")}
    if attributable:
        columns |= {"expenses": ui.money_column("Expenses"), "net_profit": ui.money_column("Net profit"),
                    "net_margin": _margin_column("Net margin")}
    else:
        st.caption("Net profit is hidden: operating expenses cannot be attributed to single products.")
    ui.table(branches, columns)

    st.subheader("All products")
    ui.table(ranked, {"product_name": "Product", "category": "Category", "units": "Units",
                      "revenue": ui.money_column("Revenue"), "cogs": ui.money_column("COGS"),
                      "gross_profit": ui.money_column("Gross profit"),
                      "gross_margin": _margin_column("Gross margin")})
    st.download_button("Download as CSV", ranked.to_csv(index=False), "product_profitability.csv", "text/csv")
