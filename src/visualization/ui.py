"""Shared Streamlit helpers: page setup, cached data loading, sidebar filters, downloads."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from src.analytics.rfm import SEGMENT_ORDER
from src.config import get_settings, setup_logging
from src.data.access import load_data

CSS = """
<style>
div[data-testid="stMetric"] {background:#161B26;border:1px solid #2A3140;border-radius:12px;padding:14px 16px;}
div[data-testid="stMetricLabel"] p {color:#94A3B8;font-size:0.85rem;white-space:normal;}
div[data-testid="stMetricValue"] {font-size:1.7rem;}
div[data-testid="stMetricValue"] > div {overflow:visible;text-overflow:clip;}
.block-container {padding-top:2rem;}
</style>
"""


@dataclass
class Filters:
    start: pd.Timestamp
    end: pd.Timestamp
    countries: list[str]
    segments: list[str]
    categories: list[str]


def page_setup(title: str, icon: str = "📊") -> None:
    """Must be the first Streamlit call on each page."""
    st.set_page_config(page_title=f"CustomerLens | {title}", page_icon=icon, layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    setup_logging()


@st.cache_data(show_spinner="Loading data...", ttl=600)
def get_data() -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Cached (fact, rfm, source). Stops the page with a friendly message if no data exists."""
    return load_data()


def load_or_stop() -> tuple[pd.DataFrame, pd.DataFrame, str]:
    try:
        return get_data()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not load data: {exc}")
        st.code("python -m scripts.run_pipeline", language="bash")
        st.stop()


def sidebar_filters(fact: pd.DataFrame, rfm: pd.DataFrame, source: str) -> tuple[pd.DataFrame, pd.DataFrame, Filters]:
    """Render global filters; return filtered transactions, filtered RFM rows and the filter values."""
    sb = st.sidebar
    sb.title("CustomerLens")
    sb.caption(f"Data source: **{source}** · synthetic demo data")
    sb.header("Filters")
    dmin, dmax = fact["order_date"].min().date(), fact["order_date"].max().date()
    rng = sb.date_input("Order date range", value=(dmin, dmax), min_value=dmin, max_value=dmax, key="f_dates")
    start, end = (rng[0], rng[1]) if isinstance(rng, (tuple, list)) and len(rng) == 2 else (dmin, dmax)
    countries = sb.multiselect("Country", sorted(fact["country"].unique()), key="f_country", placeholder="All countries")
    segments = sb.multiselect("Customer segment", [s for s in SEGMENT_ORDER if s in set(fact["segment"].dropna())],
                              key="f_segment", placeholder="All segments")
    categories = sb.multiselect("Product category", sorted(fact["category"].unique()), key="f_category",
                                placeholder="All categories")

    mask = (fact["order_date"] >= pd.Timestamp(start)) & (fact["order_date"] < pd.Timestamp(end) + pd.Timedelta(days=1))
    if countries:
        mask &= fact["country"].isin(countries)
    if segments:
        mask &= fact["segment"].isin(segments)
    if categories:
        mask &= fact["category"].isin(categories)
    f = fact[mask]
    r = rfm[rfm["customer_id"].isin(f["customer_id"].unique())]
    sb.caption(f"{len(f):,} order lines · {r.shape[0]:,} customers selected")
    sb.info("RFM scores are computed once on the full history; filters slice transactions and customers.")
    return f, r, Filters(pd.Timestamp(start), pd.Timestamp(end), countries, segments, categories)


def csv_button(df: pd.DataFrame, label: str, filename: str, key: str) -> None:
    """Download a DataFrame as CSV."""
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=filename, mime="text/csv", key=key)


def money(x: float) -> str:
    return f"{get_settings().currency}{x:,.0f}"


def empty_guard(df: pd.DataFrame) -> None:
    """Stop the page politely if the current filters return no data."""
    if df.empty:
        st.warning("No data for the current filters. Widen the date range or clear some filters.")
        st.stop()
