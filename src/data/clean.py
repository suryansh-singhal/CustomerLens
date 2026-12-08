"""Reusable data-cleaning pipeline with a documented, auditable list of decisions."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = ["invoice_no", "customer_id", "invoice_date", "stock_code", "description",
                    "category", "quantity", "unit_price", "country", "transaction_amount"]

CLEANING_DECISIONS = [
    "Dates: parsed from ISO ('%Y-%m-%d %H:%M:%S') or '%d-%b-%Y %H:%M'; unparseable dates are dropped.",
    "Exact duplicate rows are removed (keep first).",
    "Cancellations: invoices starting with 'C' are cancellation records. Both the cancellation and the "
    "original invoice it references are removed (treated as fully cancelled orders).",
    "Rows without a customer_id (guest checkout) are dropped: they cannot be used for customer analytics.",
    "Rows with quantity <= 0 or missing/non-numeric quantity are dropped (invalid).",
    "Rows with unit_price <= 0 or missing price are dropped (invalid).",
    "Missing description/category are filled from the product's most frequent value; otherwise 'UNKNOWN'.",
    "Country text is trimmed and title-cased.",
    "revenue = quantity * unit_price (rounded to 2 dp); the raw transaction_amount is NOT trusted "
    "(it is missing in some rows) and is only used for a mismatch count.",
]


def quality_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute simple quality metrics for a (raw or clean) transaction frame."""
    qty = pd.to_numeric(df["quantity"], errors="coerce")
    price = pd.to_numeric(df["unit_price"], errors="coerce")
    inv = df["invoice_no"].astype(str)
    return {
        "rows": int(len(df)),
        "unique_orders": int(inv.nunique()),
        "unique_customers": int(df["customer_id"].nunique()),
        "duplicate_rows": int(df.duplicated().sum()),
        "cancelled_rows": int(inv.str.startswith("C").sum()),
        "invalid_quantity_rows": int(((qty <= 0) | qty.isna()).sum()) if not inv.str.startswith("C").any()
        else int((((qty <= 0) | qty.isna()) & ~inv.str.startswith("C")).sum()),
        "invalid_price_rows": int(((price <= 0) | price.isna()).sum()),
        "missing_values": {c: int(df[c].isna().sum()) for c in df.columns if df[c].isna().any()},
    }


def _parse_dates(s: pd.Series) -> pd.Series:
    first = pd.to_datetime(s, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    second = pd.to_datetime(s, format="%d-%b-%Y %H:%M", errors="coerce")
    return first.fillna(second)


def _fill_from_mode(df: pd.DataFrame, col: str) -> pd.Series:
    modes = df.dropna(subset=[col]).groupby("stock_code")[col].agg(lambda x: x.mode().iloc[0])
    return df[col].fillna(df["stock_code"].map(modes)).fillna("UNKNOWN")


def clean_transactions(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean raw transactions.

    Returns ``(clean_df, report)`` where ``report`` holds before/after summaries and the
    number of rows removed by each step.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = raw[REQUIRED_COLUMNS].copy()
    report: dict[str, Any] = {"before": quality_summary(df), "steps": [], "decisions": CLEANING_DECISIONS}

    def log_step(name: str, before: int, after: int) -> None:
        report["steps"].append({"step": name, "rows_removed": before - after, "rows_remaining": after})
        logger.info("%-28s removed %6d rows -> %d", name, before - after, after)

    df["invoice_no"] = df["invoice_no"].astype(str).str.strip()
    df["invoice_date"] = _parse_dates(df["invoice_date"].astype(str))
    n = len(df); df = df.dropna(subset=["invoice_date"]); log_step("invalid dates", n, len(df))

    n = len(df); df = df.drop_duplicates().copy(); log_step("duplicate rows", n, len(df))

    is_cancel = df["invoice_no"].str.startswith("C")
    cancelled_ids = set(df.loc[is_cancel, "invoice_no"]) | set(df.loc[is_cancel, "invoice_no"].str[1:])
    report["cancelled_value_removed"] = float(
        (pd.to_numeric(df.loc[df["invoice_no"].isin(cancelled_ids) & ~is_cancel, "quantity"], errors="coerce")
         * pd.to_numeric(df.loc[df["invoice_no"].isin(cancelled_ids) & ~is_cancel, "unit_price"], errors="coerce")).sum().round(2))
    n = len(df); df = df[~df["invoice_no"].isin(cancelled_ids)].copy(); log_step("cancelled orders", n, len(df))

    n = len(df); df = df.dropna(subset=["customer_id"]).copy(); log_step("missing customer_id", n, len(df))
    df["customer_id"] = df["customer_id"].astype("int64")

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    n = len(df); df = df[df["quantity"] > 0].copy(); log_step("invalid quantity", n, len(df))
    df["quantity"] = df["quantity"].astype("int64")

    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    n = len(df); df = df[df["unit_price"] > 0].copy(); log_step("invalid unit price", n, len(df))

    df["description"] = _fill_from_mode(df, "description")
    df["category"] = _fill_from_mode(df, "category")
    df["country"] = df["country"].astype(str).str.strip().str.title()

    df["revenue"] = (df["quantity"] * df["unit_price"]).round(2)
    amount = pd.to_numeric(df["transaction_amount"], errors="coerce")
    report["amount_mismatch_rows"] = int((amount.notna() & ~np.isclose(amount, df["revenue"], atol=0.01)).sum())
    report["amount_missing_rows"] = int(amount.isna().sum())
    df = df.drop(columns=["transaction_amount"])

    df = df.rename(columns={"invoice_no": "order_id", "invoice_date": "order_date", "stock_code": "product_id"})
    df = df.sort_values(["order_date", "order_id", "product_id"]).reset_index(drop=True)

    after = quality_summary(df.rename(columns={"order_id": "invoice_no", "order_date": "invoice_date"}).assign(
        transaction_amount=df["revenue"], stock_code=df["product_id"]))
    after["total_revenue"] = float(df["revenue"].sum().round(2))
    report["after"] = after
    report["before"]["total_raw_amount"] = float(pd.to_numeric(raw["transaction_amount"], errors="coerce").sum().round(2))
    return df, report


def save_report(report: dict[str, Any], path: Path) -> None:
    """Persist the cleaning report as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, default=str))
