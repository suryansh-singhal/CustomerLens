"""Headless Streamlit smoke tests (CSV mode, so no database is required)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest

from src.config import CLEAN_FILE, RFM_FILE

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["app.py"] + sorted(str(p.relative_to(ROOT)) for p in (ROOT / "pages").glob("*.py"))


@pytest.mark.skipif(not (CLEAN_FILE.exists() and RFM_FILE.exists()), reason="run scripts/run_pipeline.py first")
@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_exception(page, monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "csv")
    at = AppTest.from_file(str(ROOT / page), default_timeout=120).run()
    assert not at.exception, [e.value for e in at.exception]
