import pandas as pd
import pytest

from src.data import clean, generate


def test_generator_is_reproducible():
    a = generate.generate_transactions(n_customers=60, seed=1)
    b = generate.generate_transactions(n_customers=60, seed=1)
    c = generate.generate_transactions(n_customers=60, seed=2)
    pd.testing.assert_frame_equal(a, b)
    assert not a.equals(c)


def test_raw_contains_quality_issues(raw):
    s = clean.quality_summary(raw)
    assert s["duplicate_rows"] > 0 and s["cancelled_rows"] > 0
    assert s["invalid_quantity_rows"] > 0 and s["invalid_price_rows"] > 0
    assert s["missing_values"]["customer_id"] > 0


def test_clean_output_is_valid(cleaned):
    df, report = cleaned
    assert df["order_id"].str.startswith("C").sum() == 0
    assert (df["quantity"] > 0).all() and (df["unit_price"] > 0).all()
    assert df.isna().sum().sum() == 0
    assert not df.duplicated().any()
    assert pd.api.types.is_datetime64_any_dtype(df["order_date"])
    assert (df["revenue"] == (df["quantity"] * df["unit_price"]).round(2)).all()
    assert report["after"]["rows"] < report["before"]["rows"]
    assert set(df["country"]) <= set(generate.COUNTRIES)


def test_cancelled_original_orders_removed(raw, cleaned):
    df, _ = cleaned
    cancelled_originals = set(raw.loc[raw["invoice_no"].astype(str).str.startswith("C"), "invoice_no"].str[1:])
    assert not set(df["order_id"]) & cancelled_originals


def test_clean_rejects_missing_columns(raw):
    with pytest.raises(ValueError):
        clean.clean_transactions(raw.drop(columns=["unit_price"]))


def test_clean_does_not_mutate_input(raw):
    before = raw.copy()
    clean.clean_transactions(raw)
    pd.testing.assert_frame_equal(before, raw)
