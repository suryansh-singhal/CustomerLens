"""End-to-end pipeline: generate -> clean -> RFM + K-Means -> (optionally) load PostgreSQL.

Usage:
    python -m scripts.run_pipeline                 # full run (needs PostgreSQL)
    python -m scripts.run_pipeline --skip-db       # CSV outputs only
    python -m scripts.run_pipeline --regenerate    # force new synthetic raw data
"""
from __future__ import annotations

import argparse
import logging
import sys

import pandas as pd

from src.analytics import clustering, rfm as rfm_mod
from src.config import CLEAN_FILE, QUALITY_FILE, RAW_FILE, RFM_FILE, get_settings, setup_logging
from src.data import clean, generate

logger = logging.getLogger("pipeline")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skip-db", action="store_true", help="do not load PostgreSQL")
    parser.add_argument("--regenerate", action="store_true", help="regenerate the synthetic raw CSV")
    args = parser.parse_args(argv)
    setup_logging()
    settings = get_settings()

    if args.regenerate or not RAW_FILE.exists():
        raw = generate.write_raw()
    else:
        raw = pd.read_csv(RAW_FILE)
        logger.info("Using existing raw file %s (%d rows)", RAW_FILE, len(raw))

    df, report = clean.clean_transactions(raw)
    CLEAN_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_FILE, index=False)
    clean.save_report(report, QUALITY_FILE)

    rfm, profile, _ = clustering.fit_kmeans(rfm_mod.compute_rfm(df), seed=settings.seed)
    rfm.to_csv(RFM_FILE, index=False)
    logger.info("RFM segments:\n%s", rfm["segment"].value_counts().to_string())
    logger.info("K-Means profile:\n%s", profile.to_string(index=False))

    if args.skip_db:
        logger.info("--skip-db set: PostgreSQL load skipped")
        return 0
    from src.database import loader  # imported lazily so --skip-db needs no DB driver

    try:
        counts = loader.load_all(df, rfm)
    except Exception as exc:  # noqa: BLE001
        logger.error("Database load failed: %s", exc)
        logger.error("Is PostgreSQL running? (docker compose up -d db) Check POSTGRES_* variables in .env")
        return 1
    logger.info("Database loaded: %s", counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
