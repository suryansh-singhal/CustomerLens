"""Create the schema and bulk-load cleaned data + RFM results into PostgreSQL."""
from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy.engine import Engine

from src.database.connection import get_engine, read_sql_file

logger = logging.getLogger(__name__)


def init_schema(engine: Engine | None = None) -> None:
    """Run sql/00_schema.sql (drops & recreates tables)."""
    engine = engine or get_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql(read_sql_file("00_schema.sql"))
    logger.info("Schema created")


def load_all(clean: pd.DataFrame, rfm: pd.DataFrame, engine: Engine | None = None) -> dict[str, int]:
    """Load clean transactions and RFM scores. Returns row counts per table."""
    engine = engine or get_engine()
    init_schema(engine)

    first_order = clean.groupby("customer_id")["order_date"].min()
    cust_country = clean.sort_values("order_date").groupby("customer_id")["country"].first()
    customers = pd.DataFrame({"country": cust_country, "first_order_date": first_order}).reset_index()

    products = clean.groupby("product_id").agg(description=("description", "first"), category=("category", "first")).reset_index()
    orders = clean.groupby("order_id").agg(customer_id=("customer_id", "first"), order_date=("order_date", "first"),
                                           country=("country", "first")).reset_index()
    items = clean[["order_id", "product_id", "quantity", "unit_price", "revenue"]]
    rfm_out = rfm.reset_index() if rfm.index.name == "customer_id" else rfm.copy()
    rfm_out = rfm_out[["customer_id", "recency_days", "frequency", "monetary", "r_score", "f_score", "m_score",
                       "rfm_score", "segment", "kmeans_cluster"]]

    counts = {}
    with engine.begin() as conn:
        for name, frame in [("customers", customers), ("products", products), ("orders", orders),
                            ("order_items", items), ("rfm_scores", rfm_out)]:
            frame.to_sql(name, conn, if_exists="append", index=False, chunksize=5000, method="multi")
            counts[name] = len(frame)
            logger.info("Loaded %-12s %7d rows", name, len(frame))
    return counts
