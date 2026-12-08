"""Central configuration, read from environment variables (and an optional .env file)."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

try:  # python-dotenv is optional at runtime
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SQL_DIR = ROOT_DIR / "sql"

RAW_FILE = RAW_DIR / "online_retail_synthetic.csv"
CLEAN_FILE = PROCESSED_DIR / "clean_transactions.csv"
RFM_FILE = PROCESSED_DIR / "rfm_scores.csv"
QUALITY_FILE = PROCESSED_DIR / "data_quality_report.json"


@dataclass(frozen=True)
class Settings:
    """Runtime settings resolved from the environment."""

    db_user: str = os.getenv("POSTGRES_USER", "customerlens")
    db_password: str = os.getenv("POSTGRES_PASSWORD", "customerlens")
    db_name: str = os.getenv("POSTGRES_DB", "customerlens")
    db_host: str = os.getenv("POSTGRES_HOST", "localhost")
    db_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    data_source: str = os.getenv("DATA_SOURCE", "auto").lower()  # auto | postgres | csv
    seed: int = int(os.getenv("RANDOM_SEED", "42"))
    n_customers: int = int(os.getenv("N_CUSTOMERS", "1200"))
    currency: str = os.getenv("CURRENCY_SYMBOL", "$")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


def get_settings() -> Settings:
    """Return fresh settings (re-reads the environment, which keeps tests simple)."""
    return Settings()


def setup_logging() -> None:
    """Configure root logging once."""
    level = getattr(logging, get_settings().log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
