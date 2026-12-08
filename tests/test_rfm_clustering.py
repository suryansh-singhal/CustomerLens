import numpy as np
import pandas as pd
import pytest

from src.analytics import clustering, rfm


def test_rfm_values(tiny):
    out = rfm.compute_rfm(tiny, snapshot_date=pd.Timestamp("2024-04-01")).set_index("customer_id")
    assert out.loc[1, "frequency"] == 2 and out.loc[1, "monetary"] == 50.0
    assert out.loc[1, "recency_days"] == 27          # last order 2024-03-05
    assert out.loc[3, "recency_days"] == 12 and out.loc[3, "monetary"] == 40.0
    assert out.loc[2, "frequency"] == 1


def test_quintile_scores_range_and_ties():
    s = pd.Series([1] * 60 + list(range(2, 42)))
    sc = rfm.quintile_scores(s)
    assert sc.between(1, 5).all()
    assert sc[:60].nunique() == 1                    # ties share one score
    assert sc.iloc[-1] == 5
    assert (rfm.quintile_scores(s, reverse=True) == 6 - sc).all()


def test_segment_rules():
    r = pd.Series([5, 1, 4, 2, 5, 4, 3, 3, 2, 1])
    f = pd.Series([5, 5, 4, 3, 1, 2, 1, 3, 1, 1])
    m = pd.Series([5, 5, 2, 3, 1, 2, 1, 3, 1, 1])
    assert list(rfm.assign_segment(r, f, m)) == [
        "Champions", "Can't Lose Them", "Loyal Customers", "At Risk", "New Customers",
        "Potential Loyalists", "Promising Customers", "Customers Needing Attention", "Hibernating", "Lost Customers"]


def test_every_customer_gets_known_segment(cleaned):
    out = rfm.compute_rfm(cleaned[0])
    assert out["segment"].isin(rfm.SEGMENT_ORDER).all()
    assert out["customer_id"].is_unique
    assert out[["r_score", "f_score", "m_score"]].apply(lambda c: c.between(1, 5).all()).all()
    summ = rfm.segment_summary(out)
    assert summ["customers"].sum() == len(out)
    assert summ["pct_revenue"].sum() == pytest.approx(100, abs=0.5)


def test_rfm_empty_raises():
    with pytest.raises(ValueError):
        rfm.compute_rfm(pd.DataFrame(columns=["customer_id", "order_date", "order_id", "revenue"]))


def test_kmeans_labels_and_ordering(cleaned):
    base = rfm.compute_rfm(cleaned[0])
    out, profile, scores = clustering.fit_kmeans(base, k=3)
    assert set(out["kmeans_cluster"]) == {1, 2, 3}
    assert profile["avg_monetary"].is_monotonic_decreasing      # cluster 1 = highest spend
    assert scores["silhouette"].between(-1, 1).all() and len(scores) == 7
    ct, ari = clustering.compare_with_rfm(out)
    assert -1 <= ari <= 1 and ct.to_numpy().sum() == len(out)


def test_kmeans_is_deterministic(cleaned):
    base = rfm.compute_rfm(cleaned[0])
    a, _, _ = clustering.fit_kmeans(base, k=4, seed=3)
    b, _, _ = clustering.fit_kmeans(base, k=4, seed=3)
    assert np.array_equal(a["kmeans_cluster"], b["kmeans_cluster"])
