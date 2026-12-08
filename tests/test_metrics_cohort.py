import pandas as pd
import pytest

from src.analytics import cohort, metrics, recommendations, rfm


def test_kpis_known_values(tiny):
    k = metrics.kpis(tiny)
    assert k["revenue"] == 100.0 and k["orders"] == 4 and k["customers"] == 3
    assert k["aov"] == 25.0
    assert k["repeat_rate"] == pytest.approx(33.33, abs=0.01)    # only customer 1 has 2 orders


def test_kpis_empty():
    assert metrics.kpis(pd.DataFrame(columns=["revenue"]))["orders"] == 0


def test_monthly_revenue(tiny):
    m = metrics.monthly_revenue(tiny).set_index(m_col := "month")
    assert m["revenue"].tolist() == [20.0, 10.0, 70.0]
    assert m["orders"].tolist() == [1, 1, 2]


def test_top_products_and_customers(tiny):
    tp = metrics.top_products(tiny, 1)
    assert tp.loc[0, "product_id"] == "P2" and tp.loc[0, "revenue"] == 60.0
    assert metrics.top_customers(tiny, 1).loc[0, "customer_id"] == 1  # spend 50 vs 40


def test_revenue_by_country(tiny):
    c = metrics.revenue_by_country(tiny).set_index("country")
    assert c.loc["UK", "revenue"] == 90.0 and c["revenue_share_pct"].sum() == pytest.approx(100, abs=0.2)


def test_purchase_frequency(tiny):
    dist, gap = metrics.purchase_frequency(tiny)
    assert dist.set_index("orders_per_customer")["customers"].to_dict() == {"1": 2, "2": 1}
    assert gap == pytest.approx(55.0)                    # 2024-01-10 -> 2024-03-05


def test_cohort_retention(tiny):
    long = cohort.cohort_counts(tiny)
    jan = long[long["cohort_month"] == "2024-01-01"].set_index("months_since")
    assert jan.loc[0, "cohort_size"] == 1 and jan.loc[2, "retention_pct"] == 100.0   # customer 1 returns in March
    mat = cohort.retention_matrix(long)
    assert mat.loc["2024-02", 0] == 100.0
    curve = cohort.average_retention_curve(long)
    assert curve.loc[curve["months_since"] == 0, "retention_pct"].iloc[0] == 100.0


def test_recommendations_are_data_driven(cleaned):
    df = cleaned[0]
    r = rfm.compute_rfm(df)
    full = df.merge(r[["customer_id", "segment"]], on="customer_id")
    recs = recommendations.generate(full, r)
    assert recs and all(x.insight and x.action for x in recs)
    ch = rfm.segment_summary(r).set_index("segment").loc["Champions"]
    champ = next(x for x in recs if x.area == "Loyalty")
    assert f"{int(ch.customers):,}" in champ.insight and f"{ch.pct_revenue:.1f}%" in champ.insight
    assert recommendations.generate(full.iloc[0:0], r) == []
