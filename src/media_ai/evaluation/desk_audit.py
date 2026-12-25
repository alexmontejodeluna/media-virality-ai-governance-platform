"""Editorial desk algorithmic amplification & Equal-FPR equity audit across all 7 Mashable desks."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..data.ingest import DESK_NAMES
from ..models.calibration import expected_calibration_error, roc_auc


def _verdict(delta_fpr_pp: float) -> str:
    if delta_fpr_pp <= 5.0:
        return "PASS"
    if delta_fpr_pp <= 15.0:
        return "REVIEW_REQUIRED"
    return "FAIL"


def _compute(
    y: np.ndarray,
    p: np.ndarray,
    desks: np.ndarray,
    thresholds: dict[str, float],
) -> tuple[list[dict[str, Any]], float, float]:
    rows, fprs, sels = [], [], []
    for d in DESK_NAMES:
        m = desks == d
        yd, pd = y[m], p[m]
        th = thresholds[d]
        pred = (pd >= th).astype(np.int64)
        np_d, nn_d = int(np.sum(yd == 1)), int(np.sum(yd == 0))
        tp = int(np.sum((pred == 1) & (yd == 1)))
        fp = int(np.sum((pred == 1) & (yd == 0)))
        fpr = fp / max(nn_d, 1)
        tpr = tp / max(np_d, 1)
        sel = float(np.mean(pred))
        fprs.append(fpr)
        sels.append(sel)
        rows.append(
            {
                "desk": d,
                "n": int(np.sum(m)),
                "n_viral": np_d,
                "viral_rate_pct": round(100.0 * np_d / max(int(np.sum(m)), 1), 2),
                "threshold": round(float(th), 4),
                "roc_auc": round(roc_auc(yd, pd), 4),
                "recall_pct": round(100.0 * tpr, 2),
                "fpr_pct": round(100.0 * fpr, 2),
                "selection_rate_pct": round(100.0 * sel, 2),
                "ece": round(expected_calibration_error(yd, pd, n_bins=8), 4),
            }
        )
    return rows, round(100.0 * (max(fprs) - min(fprs)), 2), round(100.0 * (max(sels) - min(sels)), 2)


def run_desk_equity_audit(
    y_cal: np.ndarray,
    p_cal: np.ndarray,
    desks_cal: np.ndarray,
    y_test: np.ndarray,
    p_test: np.ndarray,
    desks_test: np.ndarray,
    global_threshold: float,
) -> dict[str, Any]:
    g_ths = {d: float(global_threshold) for d in DESK_NAMES}
    bef_rows, dfpr_b, dsel_b = _compute(y_test, p_test, desks_test, g_ths)
    rec_b = round(
        100.0 * float(np.sum((p_test >= global_threshold) & (y_test == 1))) / max(int(np.sum(y_test == 1)), 1), 2
    )

    target_fpr = float(np.mean(p_cal[y_cal == 0] >= global_threshold))
    mit_ths: dict[str, float] = {}
    for d in DESK_NAMES:
        neg = np.sort(p_cal[(desks_cal == d) & (y_cal == 0)])
        mit_ths[d] = float(np.clip(np.quantile(neg, 1.0 - np.clip(target_fpr, 0.02, 0.50)), 0.05, 0.90)) if neg.size else global_threshold

    aft_rows, dfpr_a, dsel_a = _compute(y_test, p_test, desks_test, mit_ths)
    preds_a = np.array([p_test[i] >= mit_ths[str(desks_test[i])] for i in range(len(y_test))], dtype=bool)
    rec_a = round(100.0 * float(np.sum(preds_a & (y_test == 1))) / max(int(np.sum(y_test == 1)), 1), 2)

    return {
        "global_threshold": round(float(global_threshold), 4),
        "target_cal_fpr_pct": round(100.0 * target_fpr, 2),
        "before_mitigation": {
            "desks": bef_rows,
            "delta_fpr_pp": dfpr_b,
            "delta_selection_pp": dsel_b,
            "global_recall_pct": rec_b,
            "verdict": _verdict(dfpr_b),
        },
        "after_equal_fpr_mitigation": {
            "desks": aft_rows,
            "delta_fpr_pp": dfpr_a,
            "delta_selection_pp": dsel_a,
            "global_recall_pct": rec_a,
            "verdict": _verdict(dfpr_a),
        },
    }
