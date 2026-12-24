"""Streamlit entry point: streamlit run dashboard/app.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for path in (HERE, HERE.parent / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import psycopg2  # noqa: E402
import streamlit as st  # noqa: E402

from bpcis.db.connection import init_db  # noqa: E402
from bpcis.logging_config import get_logger  # noqa: E402
from components import data, ui  # noqa: E402
from views import cashflow, inventory, monitoring, overview, profitability  # noqa: E402

st.set_page_config(page_title="ProfitLens | Business Intelligence", page_icon="📊", layout="wide")
ui.inject_css()

# Keep filter choices when the user visits a page that does not draw them.
for key in data.FILTER_KEYS:
    if key in st.session_state:
        st.session_state[key] = st.session_state[key]

monitor_page = st.Page(monitoring.render, title="Pipeline Monitoring", icon=":material/monitor_heart:",
                       url_path="pipeline")
business_pages = [
    st.Page(overview.render, title="Executive Overview", icon=":material/dashboard:",
            url_path="overview", default=True),
    st.Page(profitability.render, title="Profitability", icon=":material/trending_up:", url_path="profitability"),
    st.Page(cashflow.render, title="Cash Flow", icon=":material/account_balance_wallet:", url_path="cash-flow"),
    st.Page(inventory.render, title="Inventory", icon=":material/inventory_2:", url_path="inventory"),
]
page = st.navigation({"Business Analytics": business_pages, "Data Operations": [monitor_page]})
st.logo(str(HERE / "assets" / "logo.svg"), size="large")

try:
    if not st.session_state.get("db_ready"):
        init_db()
        st.session_state["db_ready"] = True
    st.session_state["data_version"] = data.queries.data_version()

    if page.url_path == monitor_page.url_path:
        page.run()
    else:
        filters = data.sidebar_filters()
        if filters is None:
            ui.header("Welcome", "No data has been loaded yet.")
            st.info("Run the ETL pipeline once to fill the dashboards.")
            st.page_link(monitor_page, label="Go to Pipeline Monitoring", icon=":material/play_circle:")
        else:
            st.session_state["filters"] = filters
            page.run()
except psycopg2.OperationalError as exc:
    st.session_state.pop("db_ready", None)
    get_logger("bpcis.dashboard").error("Database unavailable: %s", exc)
    st.error("Cannot reach PostgreSQL. Check that the database container is running, then refresh.")
except Exception:
    get_logger("bpcis.dashboard").exception("Dashboard error")
    st.error("Something went wrong while building this page. Details are in logs/pipeline.log.")
