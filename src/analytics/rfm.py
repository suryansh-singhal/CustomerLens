"""Customer-level RFM analysis with documented scoring and rule-based segments.

Scoring method (quintiles, ties kept together)
----------------------------------------------
* Recency   = days between the snapshot date and the customer's latest order (lower = better).
* Frequency = number of distinct orders.
* Monetary  = total revenue.

For each metric the 20/40/60/80th percentile cut-points are computed. A value gets
score = 1 + (number of cut-points strictly below it); recency is reversed (5 = most recent).
Customers with identical values always receive identical scores (unlike ``rank`` based
bucketing, which splits ties arbitrarily - important for frequency, where many customers
share the same order count).

Segment rules (first match wins; R, F, M are 1-5 scores)
--------------------------------------------------------
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# (segment, rule description, predicate on r, f, m arrays) - evaluated top to bottom.
SEGMENT_RULES: list[tuple[str, str]] = [
    ("Champions", "R>=4 and F>=4 and M>=4"),
    ("Can't Lose Them", "R<=2 and F>=4 and M>=4"),
    ("Loyal Customers", "R>=3 and F>=4"),
    ("At Risk", "R<=2 and F>=3"),
    ("New Customers", "R>=4 and F=1"),
    ("Potential Loyalists", "R>=4 and F in {2,3}"),
    ("Promising Customers", "R=3 and F<=2"),
    ("Customers Needing Attention", "R=3 and F=3"),
    ("Hibernating", "R=2 and F<=2"),
    ("Lost Customers", "R=1 and F<=2 (everything else)"),
]
SEGMENT_ORDER = [s for s, _ in SEGMENT_RULES]
SEGMENT_DOC = "\n".join(f"* {s}: {r}" for s, r in SEGMENT_RULES)
__doc__ = (__doc__ or "") + SEGMENT_DOC + "\n"


def quintile_scores(values: pd.Series, reverse: bool = False) -> pd.Series:
    """Score a metric 1-5 using 20/40/60/80th percentile cut-points (ties share a score)."""
    cuts = np.quantile(values.to_numpy(dtype=float), [0.2, 0.4, 0.6, 0.8])
    score = 1 + np.searchsorted(cuts, values.to_numpy(dtype=float), side="left")
    if reverse:
        score = 6 - score
    return pd.Series(score.astype(int), index=values.index)


def assign_segment(r: pd.Series, f: pd.Series, m: pd.Series) -> pd.Series:
    """Map R/F/M scores to the named segments using SEGMENT_RULES."""
    conds = [
        (r >= 4) & (f >= 4) & (m >= 4),
        (r <= 2) & (f >= 4) & (m >= 4),
        (r >= 3) & (f >= 4),
        (r <= 2) & (f >= 3),
        (r >= 4) & (f == 1),
        (r >= 4) & f.isin([2, 3]),
        (r == 3) & (f <= 2),
        (r == 3) & (f == 3),
        (r == 2) & (f <= 2),
    ]
    choices = SEGMENT_ORDER[:-1]
    return pd.Series(np.select(conds, choices, default="Lost Customers"), index=r.index)


def compute_rfm(df: pd.DataFrame, snapshot_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Compute RFM values, scores and segments per customer.

    ``snapshot_date`` defaults to one day after the last order in ``df``.
    """
    if df.empty:
        raise ValueError("Cannot compute RFM on an empty dataset")
    snapshot = snapshot_date or (df["order_date"].max().normalize() + pd.Timedelta(days=1))
    g = df.groupby("customer_id").agg(last_order=("order_date", "max"), frequency=("order_id", "nunique"),
                                      monetary=("revenue", "sum"))
    g["recency_days"] = (snapshot - g["last_order"]).dt.days.astype(int)
    g["monetary"] = g["monetary"].round(2)
    g["r_score"] = quintile_scores(g["recency_days"], reverse=True)
    g["f_score"] = quintile_scores(g["frequency"])
    g["m_score"] = quintile_scores(g["monetary"])
    g["rfm_score"] = g["r_score"].astype(str) + g["f_score"].astype(str) + g["m_score"].astype(str)
    g["segment"] = assign_segment(g["r_score"], g["f_score"], g["m_score"])
    g["kmeans_cluster"] = pd.NA
    return g.drop(columns="last_order").reset_index()


def segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    """Per-segment customer count, share, average R/F/M and revenue contribution."""
    s = (rfm.groupby("segment").agg(customers=("customer_id", "count"), avg_recency_days=("recency_days", "mean"),
                                    avg_frequency=("frequency", "mean"), avg_monetary=("monetary", "mean"),
                                    total_revenue=("monetary", "sum")).reset_index())
    s["pct_customers"] = (s["customers"] / s["customers"].sum() * 100).round(1)
    s["pct_revenue"] = (s["total_revenue"] / s["total_revenue"].sum() * 100).round(1)
    s["segment"] = pd.Categorical(s["segment"], SEGMENT_ORDER, ordered=True)
    s = s.sort_values("segment").reset_index(drop=True)
    s["segment"] = s["segment"].astype(str)
    return s.round({"avg_recency_days": 1, "avg_frequency": 1, "avg_monetary": 2, "total_revenue": 2})
