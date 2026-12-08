"""Secondary segmentation: K-Means on log-scaled, standardised RFM values.

Why secondary? RFM rules are transparent and stable (a marketer can read "R>=4, F>=4"),
whereas K-Means clusters are data-driven, shift when the data changes and need profiling
before they can be named. K-Means is useful to *validate* RFM (do natural groups agree?)
and to discover structure that fixed rules miss.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

FEATURES = ["recency_days", "frequency", "monetary"]


def prepare_features(rfm: pd.DataFrame) -> np.ndarray:
    """log1p-transform (R/F/M are right-skewed) then standardise."""
    return StandardScaler().fit_transform(np.log1p(rfm[FEATURES].astype(float)))


def silhouette_by_k(rfm: pd.DataFrame, k_range: range = range(2, 9), seed: int = 42) -> pd.DataFrame:
    """Inertia (elbow) and silhouette score for each candidate k."""
    X = prepare_features(rfm)
    rows = []
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X)
        rows.append({"k": k, "inertia": float(km.inertia_), "silhouette": float(silhouette_score(X, km.labels_))})
    return pd.DataFrame(rows)


def fit_kmeans(rfm: pd.DataFrame, k: int | None = None, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Fit K-Means. If ``k`` is None, the best silhouette in 3..6 is used (interpretable range).

    Returns (rfm with ``kmeans_cluster`` 1..k ordered by average monetary value, descending;
    cluster profile; silhouette table). Cluster 1 = highest-spending cluster.
    """
    scores = silhouette_by_k(rfm, range(2, 9), seed)
    if k is None:
        k = int(scores[scores["k"].between(3, 6)].sort_values("silhouette", ascending=False).iloc[0]["k"])
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(prepare_features(rfm))
    out = rfm.copy()
    out["_raw"] = km.labels_
    order = out.groupby("_raw")["monetary"].mean().sort_values(ascending=False).index
    out["kmeans_cluster"] = out["_raw"].map({old: i + 1 for i, old in enumerate(order)}).astype(int)
    out = out.drop(columns="_raw")
    profile = (out.groupby("kmeans_cluster").agg(customers=("customer_id", "count"), avg_recency_days=("recency_days", "mean"),
                                                 avg_frequency=("frequency", "mean"), avg_monetary=("monetary", "mean"))
               .round(1).reset_index())
    profile["pct_customers"] = (profile["customers"] / profile["customers"].sum() * 100).round(1)
    return out, profile, scores


def compare_with_rfm(rfm: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Cross-tab of RFM segments vs clusters and the adjusted Rand index (0 = unrelated, 1 = identical)."""
    ct = pd.crosstab(rfm["segment"], rfm["kmeans_cluster"])
    ari = float(adjusted_rand_score(rfm["segment"], rfm["kmeans_cluster"]))
    return ct, ari
