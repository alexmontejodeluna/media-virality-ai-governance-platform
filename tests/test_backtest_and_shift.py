from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_expanding_backtest_4folds() -> None:
    bt = METRICS["expanding_backtest"]
    assert len(bt) == 4
    for r in bt:
        assert r["n_folds"] == 4
        assert len(r["fold_rocs"]) == 4


def test_random_vs_chrono_mirage_populated() -> None:
    rv = METRICS["random_vs_chrono"]
    assert "prepublish_clean_gbt" in rv and "retrospective_kw_gbt" in rv
    assert 0.5 < rv["prepublish_clean_gbt"]["chrono_roc"] < 1.0


def test_hard_to_soft_news_shift_recorded() -> None:
    hs = METRICS["hard_to_soft_shift"]
    assert hs["n_hard_train"] > 10000
    assert hs["n_soft_eval"] > 5000
    assert 0.5 < hs["frozen_model"]["roc_auc"] < 1.0
