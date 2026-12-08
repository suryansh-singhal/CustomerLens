"""Acquisition-cohort retention analysis."""
from __future__ import annotations

import pandas as pd


def cohort_counts(df: pd.DataFrame, history: pd.DataFrame | None = None) -> pd.DataFrame:
    """Active customers per (cohort_month, months_since) in long format.

    ``history`` (optional) is the unfiltered frame used to decide each customer's first
    order month, so filtering the date range does not re-label cohorts.
    """
    if df.empty:
        return pd.DataFrame(columns=["cohort_month", "months_since", "active_customers", "retention_pct"])
    src = history if history is not None else df
    first = src.groupby("customer_id")["order_date"].min().dt.to_period("M").rename("cohort")
    act = df[["customer_id", "order_date"]].assign(order_month=df["order_date"].dt.to_period("M")).drop_duplicates(
        ["customer_id", "order_month"]).join(first, on="customer_id")
    act["months_since"] = (act["order_month"] - act["cohort"]).apply(lambda x: x.n)
    out = (act.groupby(["cohort", "months_since"])["customer_id"].nunique().rename("active_customers").reset_index())
    sizes = out[out["months_since"] == 0].set_index("cohort")["active_customers"]
    out["cohort_size"] = out["cohort"].map(sizes)
    out = out.dropna(subset=["cohort_size"])
    out["retention_pct"] = (out["active_customers"] / out["cohort_size"] * 100).round(1)
    out["cohort_month"] = out["cohort"].dt.to_timestamp()
    return out[["cohort_month", "months_since", "active_customers", "cohort_size", "retention_pct"]]


def retention_matrix(long: pd.DataFrame) -> pd.DataFrame:
    """Pivot to a cohort x months_since matrix of retention percentages."""
    if long.empty:
        return pd.DataFrame()
    m = long.pivot(index="cohort_month", columns="months_since", values="retention_pct")
    m.index = m.index.strftime("%Y-%m")
    return m


def average_retention_curve(long: pd.DataFrame) -> pd.DataFrame:
    """Customer-weighted average retention by months since acquisition."""
    if long.empty:
        return pd.DataFrame(columns=["months_since", "retention_pct"])
    g = long.groupby("months_since").agg(active=("active_customers", "sum"), size=("cohort_size", "sum"))
    g["retention_pct"] = (g["active"] / g["size"] * 100).round(1)
    return g.reset_index()[["months_since", "retention_pct"]]
