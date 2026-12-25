from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_real_dataset_integrity_and_zero_synthetic() -> None:
    assert METRICS["synthetic_rows"] == 0
    assert METRICS["n_bronze_rows"] == 39644
    assert METRICS["n_quarantined_scrape"] == 1182
    assert METRICS["n_silver_clean"] == 38462
    assert METRICS["zip_sha256"] == "dba2ae526f62ccef6f2f8efb53b0268319f4d0d2719bb98d88958cfe31d58a22"


def test_all_eight_sql_assertions_pass() -> None:
    assert len(METRICS["sql_assertions"]) == 8
    assert all(a["passed"] for a in METRICS["sql_assertions"])


def test_seven_editorial_desks_populated() -> None:
    assert len(METRICS["desk_summary"]) == 7
    assert sum(d["n_articles"] for d in METRICS["desk_summary"]) == 38462
