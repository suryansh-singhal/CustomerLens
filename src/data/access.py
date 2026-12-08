"""Single entry point for reading analysis data (PostgreSQL first, CSV fallback)."""
from __future__ import annotations

import json
import logging

import pandas as pd

from src.config import CLEAN_FILE, QUALITY_FILE, RFM_FILE, get_settings
from src.database.connection import db_available, get_engine, read_sql_file

logger = logging.getLogger(__name__)


def _from_postgres() -> tuple[pd.DataFrame, pd.DataFrame]:
    with get_engine().connect() as conn:
        fact = pd.read_sql(read_sql_file("20_fact_table.sql"), conn, parse_dates=["order_date"])
        rfm = pd.read_sql("SELECT * FROM rfm_scores", conn)
    for col in ("revenue", "unit_price"):
        fact[col] = fact[col].astype(float)
    rfm["monetary"] = rfm["monetary"].astype(float)
    return fact, rfm


def _from_csv() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not CLEAN_FILE.exists() or not RFM_FILE.exists():
        raise FileNotFoundError("No data found. Run: python -m scripts.run_pipeline")
    rfm = pd.read_csv(RFM_FILE)
    fact = pd.read_csv(CLEAN_FILE, parse_dates=["order_date"]).merge(
        rfm[["customer_id", "segment", "kmeans_cluster"]], on="customer_id", how="left")
    return fact, rfm


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Return ``(fact, rfm, source)`` where source is 'postgres' or 'csv'."""
    mode = get_settings().data_source
    if mode in ("auto", "postgres") and db_available():
        fact, rfm = _from_postgres()
        source = "postgres"
    elif mode == "postgres":
        raise RuntimeError("DATA_SOURCE=postgres but the database is not reachable/initialised")
    else:
        fact, rfm = _from_csv()
        source = "csv"
    fact["customer_id"] = fact["customer_id"].astype(int)
    logger.info("Loaded %d fact rows / %d customers from %s", len(fact), len(rfm), source)
    return fact, rfm, source


def load_quality_report() -> dict | None:
    """Return the before/after cleaning report if the pipeline has been run."""
    return json.loads(QUALITY_FILE.read_text()) if QUALITY_FILE.exists() else None
