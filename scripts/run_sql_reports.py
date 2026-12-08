"""Run every analytics .sql file against PostgreSQL and save results to data/processed/sql_reports/.

Usage: python -m scripts.run_sql_reports [--start 2023-01-01 --end 2024-12-31] [--top-n 10]
"""
from __future__ import annotations

import argparse
import logging
import sys

from src.config import PROCESSED_DIR, setup_logging
from src.database.connection import get_engine, list_query_files, run_sql_file
from sqlalchemy import text

logger = logging.getLogger("sql_reports")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--start", default="2000-01-01")
    p.add_argument("--end", default="2100-01-01")
    p.add_argument("--top-n", type=int, default=10)
    args = p.parse_args(argv)
    setup_logging()
    with get_engine().connect() as conn:
        countries = [r[0] for r in conn.execute(text("SELECT DISTINCT country FROM orders ORDER BY 1"))]
    params = {"start_date": args.start, "end_date": args.end, "countries": countries, "top_n": args.top_n}
    out_dir = PROCESSED_DIR / "sql_reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in list_query_files():
        df = run_sql_file(f.name, params)
        df.to_csv(out_dir / f"{f.stem}.csv", index=False)
        print(f"\n== {f.name} ({len(df)} rows) ==\n{df.head(8).to_string(index=False)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
