"""Cached query access and the global sidebar filters."""
import streamlit as st

from bpcis.analytics import queries
from bpcis.analytics.queries import Filters

FILTER_KEYS = ("f_dates", "f_branches", "f_products")


@st.cache_data(ttl=300, show_spinner="Loading data…")
def fetch(name: str, version: str, *args):
    """Run a function from analytics.queries. `version` busts the cache after ETL runs."""
    return getattr(queries, name)(*args)


def query(name: str, *args):
    return fetch(name, st.session_state["data_version"], *args)


def _reset() -> None:
    st.session_state["_reset_filters"] = True


def sidebar_filters() -> Filters | None:
    """Draw the filters. Returns None while there is no data."""
    options = query("filter_options")
    first, last = options["first"], options["last"]
    if first is None:
        return None
    branches = dict(zip(options["branches"]["branch_id"], options["branches"]["branch_name"]))
    products = dict(zip(options["products"]["product_id"], options["products"]["product_name"]))

    # When new data extends the range, move the selection to the new full range.
    if st.session_state.get("data_span") != (first, last):
        st.session_state["data_span"] = (first, last)
        st.session_state.pop("f_dates", None)
    st.session_state.setdefault("f_dates", (first, last))

    if st.session_state.pop("_reset_filters", False):
        st.session_state["f_dates"] = (first, last)
        st.session_state["f_branches"] = []
        st.session_state["f_products"] = []

    with st.sidebar:
        st.markdown("#### Filters")
        picked = st.date_input("Date range", min_value=first, max_value=last, key="f_dates", format="DD/MM/YYYY")
        chosen_branches = st.multiselect(
            "Branches",
            list(branches),
            format_func=branches.get,
            key="f_branches",
            placeholder="All branches",
        )
        chosen_products = st.multiselect(
            "Products",
            list(products),
            format_func=products.get,
            key="f_products",
            placeholder="All products",
        )
        active = int(bool(chosen_branches)) + int(bool(chosen_products))
        if len(picked) == 2 and (picked[0] != first or picked[1] != last):
            active += 1
        if active:
            st.caption(f"{active} filter{'s' if active > 1 else ''} active")
        st.button("Reset filters", on_click=_reset, icon=":material/restart_alt:", width="stretch")

    if len(picked) != 2:
        st.info("Select an end date to apply the date range.")
        st.stop()
    return Filters(picked[0], picked[1], tuple(chosen_branches), tuple(chosen_products))
