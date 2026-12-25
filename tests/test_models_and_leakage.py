from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from media_ai.models.calibration import PlattCalibrator, binary_log_loss, roc_auc
from media_ai.models.preprocessing import RobustMediaScaler

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_clean_ml_beats_clickbait_and_leak_beats_clean() -> None:
    by_m = {m["model"]: m for m in METRICS["models_summary"]}
    assert by_m["prepublish_gbt_clean"]["roc_auc"] > by_m["clickbait_sentiment_rule"]["roc_auc"]
    assert by_m["prepublish_irls_clean"]["roc_auc"] > by_m["clickbait_sentiment_rule"]["roc_auc"]
    assert by_m["retrospective_kw_leak_gbt"]["roc_auc"] > by_m["prepublish_gbt_clean"]["roc_auc"]
    assert METRICS["delta_roc_kw_leak"] > 0.0


def test_platt_calibrator_converges() -> None:
    rng = np.random.default_rng(11)
    z = rng.normal(0.0, 1.5, size=500)
    y = rng.binomial(1, 1.0 / (1.0 + np.exp(-(z - 1.3))))
    p = PlattCalibrator().fit(z, y).transform(z)
    assert binary_log_loss(y, p) < 0.55
    assert roc_auc(y, p) > 0.72


def test_robust_scaler_finite() -> None:
    X = np.array([[0.0, 1e5], [1.0, 2.0], [2.0, 3.0], [3.0, 4.0], [4.0, -1e4]])
    Xt = RobustMediaScaler(np.array([False, True])).fit(X).transform(X)
    assert np.all(np.isfinite(Xt))
