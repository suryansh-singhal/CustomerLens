"""Business KPIs and descriptive analytics on the (clean) transaction frame.

Expected columns: order_id, customer_id, order_date, product_id, description, category,
quantity, unit_price, country, revenue (+ optional segment).
"""
from __future__ import annotations

import pandas as pd


def order_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per order with value, items and customer."""
    return (df.groupby("order_id")
              .agg(customer_id=("customer_id", "first"), order_date=("order_date", "first"),
                   country=("country", "first"), order_value=("revenue", "sum"), units=("quantity", "sum"))
              .reset_index())


def kpis(df: pd.DataFrame) -> dict[str, float]:
    """Headline KPIs. Empty input returns zeros."""
    if df.empty:
        return {"revenue": 0.0, "orders": 0, "customers": 0, "aov": 0.0, "repeat_rate": 0.0,
                "orders_per_customer": 0.0, "revenue_per_customer": 0.0}
    orders = order_table(df)
    per_cust = orders.groupby("customer_id")["order_id"].nunique()
    revenue = float(df["revenue"].sum())
    return {
        "revenue": round(revenue, 2),
        "orders": int(orders["order_id"].nunique()),
        "customers": int(per_cust.size),
        "aov": round(float(orders["order_value"].mean()), 2),
        "repeat_rate": round(float((per_cust >= 2).mean() * 100), 2),
        "orders_per_customer": round(float(per_cust.mean()), 2),
        "revenue_per_customer": round(revenue / per_cust.size, 2),
    }


def monthly_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue, orders, active customers per calendar month + MoM growth."""
    if df.empty:
        return pd.DataFrame(columns=["month", "revenue", "orders", "active_customers", "mom_growth_pct"])
    m = df.assign(month=df["order_date"].dt.to_period("M").dt.to_timestamp())
    out = (m.groupby("month").agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"),
                                  active_customers=("customer_id", "nunique")).reset_index())
    out["mom_growth_pct"] = (out["revenue"].pct_change() * 100).round(1)
    return out


def top_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top-n products by revenue."""
    return (df.groupby(["product_id", "description", "category"])
              .agg(units_sold=("quantity", "sum"), revenue=("revenue", "sum"), orders=("order_id", "nunique"))
              .reset_index().sort_values("revenue", ascending=False).head(n).reset_index(drop=True))


def category_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue by product category."""
    return df.groupby("category", as_index=False)["revenue"].sum().sort_values("revenue", ascending=False)


def top_customers(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top-n customers by spend."""
    g = df.groupby("customer_id").agg(orders=("order_id", "nunique"), total_spend=("revenue", "sum"),
                                      last_order_date=("order_date", "max"))
    if "segment" in df:
        g["segment"] = df.groupby("customer_id")["segment"].first()
    g["avg_order_value"] = (g["total_spend"] / g["orders"]).round(2)
    g["total_spend"] = g["total_spend"].round(2)
    return g.sort_values("total_spend", ascending=False).head(n).reset_index()


def revenue_by_country(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue, orders, customers and share by country."""
    g = (df.groupby("country").agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"),
                                   customers=("customer_id", "nunique")).reset_index()
           .sort_values("revenue", ascending=False))
    g["revenue_share_pct"] = (g["revenue"] / g["revenue"].sum() * 100).round(1) if len(g) else []
    return g


def purchase_frequency(df: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Distribution of orders per customer and mean days between consecutive orders."""
    orders = order_table(df).sort_values(["customer_id", "order_date"])
    counts = orders.groupby("customer_id")["order_id"].nunique()
    bucket = counts.clip(upper=10).astype(int).astype(str).replace({"10": "10+"})
    dist = bucket.value_counts().rename_axis("orders_per_customer").reset_index(name="customers")
    dist["_k"] = dist["orders_per_customer"].str.replace("+", "", regex=False).astype(int)
    dist = dist.sort_values("_k").drop(columns="_k").reset_index(drop=True)
    gaps = orders.groupby("customer_id")["order_date"].diff().dt.total_seconds() / 86400
    return dist, float(gaps.mean()) if gaps.notna().any() else float("nan")


def seasonality(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Average revenue by calendar month (per year observed) and revenue by weekday."""
    if df.empty:
        return pd.DataFrame(columns=["month", "avg_monthly_revenue"]), pd.DataFrame(columns=["weekday", "revenue"])
    m = df.assign(year=df["order_date"].dt.year, month=df["order_date"].dt.month)
    by_ym = m.groupby(["year", "month"])["revenue"].sum().reset_index()
    by_month = by_ym.groupby("month", as_index=False)["revenue"].mean().rename(columns={"revenue": "avg_monthly_revenue"})
    by_month["month_name"] = pd.to_datetime(by_month["month"], format="%m").dt.strftime("%b")
    wd = df.assign(weekday=df["order_date"].dt.day_name()).groupby("weekday", as_index=False)["revenue"].sum()
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    wd["weekday"] = pd.Categorical(wd["weekday"], order, ordered=True)
    return by_month, wd.sort_values("weekday")
