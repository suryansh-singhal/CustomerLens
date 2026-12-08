"""Database connection management and SQL file helpers."""
from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config import SQL_DIR, get_settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return a cached SQLAlchemy engine built from environment settings."""
    return create_engine(get_settings().database_url, pool_pre_ping=True, connect_args={"connect_timeout": 3})


def db_available() -> bool:
    """True if PostgreSQL is reachable and the schema has been initialised."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1 FROM order_items LIMIT 1"))
        return True
    except Exception as exc:  # noqa: BLE001 - any failure means "not usable"
        logger.warning("PostgreSQL not usable (%s)", str(exc).splitlines()[0][:120])
        return False


def read_sql_file(name: str) -> str:
    """Read a query from the sql/ directory."""
    path = SQL_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"SQL file not found: {path}")
    return path.read_text()


def run_sql_file(name: str, params: dict[str, Any] | None = None, engine: Engine | None = None) -> pd.DataFrame:
    """Execute a parameterised .sql file and return a DataFrame.

    Only parameters that actually appear in the query (as ``:name``) are bound, so one
    shared parameter dict can be reused across every query file.
    """
    sql = read_sql_file(name)
    used = set(re.findall(r"(?<![:\w]):(\w+)", sql))
    bound = {k: v for k, v in (params or {}).items() if k in used}
    missing = used - set(bound)
    if missing:
        raise ValueError(f"{name} needs parameters: {sorted(missing)}")
    with (engine or get_engine()).connect() as conn:
        return pd.read_sql(text(sql), conn, params=bound)


def list_query_files() -> list[Path]:
    """Analytics query files (01_..11_), excluding schema and fact-table files."""
    return sorted(p for p in SQL_DIR.glob("*.sql") if re.match(r"(0[1-9]|1\d)_", p.name))
