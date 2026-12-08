import pandas as pd
import pytest

from src.data import clean, generate


@pytest.fixture(scope="session")
def raw() -> pd.DataFrame:
    return generate.generate_transactions(n_customers=250, seed=7)


@pytest.fixture(scope="session")
def cleaned(raw):
    df, report = clean.clean_transactions(raw)
    return df, report


@pytest.fixture()
def tiny() -> pd.DataFrame:
    """Hand-built frame with known answers: 3 customers, 4 orders, revenue 100 total."""
    rows = [
        ("A1", 1, "2024-01-10", "P1", "Item 1", "Cat1", 2, 10.0, "UK"),   # 20
        ("A2", 1, "2024-03-05", "P2", "Item 2", "Cat2", 1, 30.0, "UK"),   # 30
        ("A3", 2, "2024-02-01", "P1", "Item 1", "Cat1", 1, 10.0, "FR"),   # 10
        ("A4", 3, "2024-03-20", "P2", "Item 2", "Cat2", 1, 30.0, "UK"),   # 30
        ("A4", 3, "2024-03-20", "P1", "Item 1", "Cat1", 1, 10.0, "UK"),   # 10
    ]
    df = pd.DataFrame(rows, columns=["order_id", "customer_id", "order_date", "product_id", "description", "category",
                                     "quantity", "unit_price", "country"])
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["revenue"] = df["quantity"] * df["unit_price"]
    return df
