"""Streamlit entry point: streamlit run dashboard/app.py"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for path in (HERE, HERE.parent / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import psycopg2  # noqa: E402
import streamlit as st  # noqa: E402


def _load_cloud_secrets() -> None:
    """Expose top-level Streamlit Cloud secrets as environment variables (no-op locally)."""
    try:
        secrets = st.secrets
    except Exception:
        return
    for key in (
        "DATABASE_URL",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_SSLMODE",
        "DB_SCHEMA",
        "ALLOW_PUBLIC_ETL",
    ):
        try:
            if key in secrets:
                os.environ.setdefault(key, str(secrets[key]))
        except Exception:
            break


_load_cloud_secrets()

from bpcis.db.connection import init_db  # noqa: E402
from bpcis.logging_config import get_logger  # noqa: E402
from components import data, ui  # noqa: E402
from views import cashflow, inventory, monitoring, overview, profitability  # noqa: E402

st.set_page_config(
    page_title="ProfitLens | Business Intelligence",
    page_icon=str(HERE / "assets" / "icon.svg"),
    layout="wide",
    initial_sidebar_state="expanded",
)

# Theme preference
st.session_state.setdefault("dark_mode", False)

ui.inject_css()

logo_file = "logo_dark.svg" if ui.is_dark() else "logo.svg"
st.logo(str(HERE / "assets" / logo_file), size="large", icon_image=str(HERE / "assets" / "icon.svg"))

with st.sidebar:
    st.markdown(
        '<div class="pl-sidebar-brand">'
        '  <div class="pl-sidebar-tagline">Profitability &amp; Cash Flow Intelligence</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.toggle("Dark mode", key="dark_mode", help="Switch between light and dark theme")

# Keep filter choices when the user visits a page that does not draw them.
for key in data.FILTER_KEYS:
    if key in st.session_state:
        st.session_state[key] = st.session_state[key]

monitor_page = st.Page(
    monitoring.render,
    title="Pipeline Monitoring",
    icon=":material/monitor_heart:",
    url_path="pipeline",
)
business_pages = [
    st.Page(
        overview.render,
        title="Executive Overview",
        icon=":material/dashboard:",
        url_path="overview",
        default=True,
    ),
    st.Page(
        profitability.render,
        title="Profitability",
        icon=":material/trending_up:",
        url_path="profitability",
    ),
    st.Page(
        cashflow.render,
        title="Cash Flow",
        icon=":material/account_balance_wallet:",
        url_path="cash-flow",
    ),
    st.Page(
        inventory.render,
        title="Inventory",
        icon=":material/inventory_2:",
        url_path="inventory",
    ),
]
page = st.navigation({"Business Analytics": business_pages, "Data Operations": [monitor_page]})

try:
    if not st.session_state.get("db_ready"):
        init_db()
        st.session_state["db_ready"] = True
    version = data.queries.data_version()
    st.session_state["data_version"] = version

    if page.url_path == monitor_page.url_path:
        page.run()
    else:
        filters = data.sidebar_filters()
        if filters is None:
            ui.header("ProfitLens", "Business Profitability & Cash Flow Intelligence", eyebrow="Getting Started")
            ui.welcome_card()
            st.page_link(monitor_page, label="Open Pipeline Monitoring to load data", icon=":material/play_circle:")
        else:
            st.session_state["filters"] = filters
            page.run()

    with st.sidebar:
        has_data = bool(version and version != "None")
        dot_cls = "pl-dot--live" if has_data else "pl-dot--warn"
        status_text = "Warehouse Online" if has_data else "Awaiting Data"
        st.markdown(
            f'<div class="pl-sidebar-card">'
            f'  <div class="pl-sidebar-card-title">System Status</div>'
            f'  <div class="pl-sidebar-card-value"><span class="pl-dot {dot_cls}"></span>{status_text}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    ui.footer(version)
except psycopg2.OperationalError as exc:
    st.session_state.pop("db_ready", None)
    get_logger("bpcis.dashboard").error("Database unavailable: %s", exc)
    ui.header("Database Disconnected", "PostgreSQL could not be reached", eyebrow="Connection Error", badge="Offline")
    st.error("Cannot reach PostgreSQL. Check your database connection settings or container status, then refresh.")
except Exception:
    get_logger("bpcis.dashboard").exception("Dashboard error")
    st.error("Something went wrong while building this page. Details are in logs/pipeline.log.")
