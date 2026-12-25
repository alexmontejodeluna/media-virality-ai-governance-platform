"""Marginal and Mondrian Split Conformal Prediction for editorial promotion HITL triage."""

from __future__ import annotations

from typing import Any

import numpy as np


def _q(scores: np.ndarray, alpha: float) -> float:
    s = np.sort(np.asarray(scores, dtype=np.float64))
    n = len(s)
    k = min(max(int(np.ceil((n + 1) * (1.0 - alpha))), 1), n)
    return float(s[k - 1])


def evaluate_conformal_sets(
    y_cal: np.ndarray,
    p_cal: np.ndarray,
    y_test: np.ndarray,
    p_test: np.ndarray,
    alpha: float = 0.10,
) -> dict[str, Any]:
    y_cal = np.asarray(y_cal, dtype=np.int64)
    p_cal = np.clip(np.asarray(p_cal, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y_test = np.asarray(y_test, dtype=np.int64)
    p_test = np.clip(np.asarray(p_test, dtype=np.float64), 1e-6, 1.0 - 1e-6)

    q_marg = _q(np.where(y_cal == 1, 1.0 - p_cal, p_cal), alpha)
    q0 = _q(p_cal[y_cal == 0], alpha)
    q1 = _q(1.0 - p_cal[y_cal == 1], alpha)

    def _sum(method: str, in0: np.ndarray, in1: np.ndarray, qs: dict[str, float]) -> dict[str, Any]:
        cov_g = float(np.mean(np.where(y_test == 1, in1, in0)))
        cov_0 = float(np.mean(in0[y_test == 0]))
        cov_1 = float(np.mean(in1[y_test == 1]))
        auto_skip = in0 & (~in1)
        auto_boost = in1 & (~in0)
        hitl = in0 & in1
        empty = (~in0) & (~in1)
        return {
            "method": method,
            "alpha": alpha,
            "target_coverage": round(1.0 - alpha, 4),
            "global_coverage": round(cov_g, 4),
            "nonviral_y0_coverage": round(cov_0, 4),
            "viral_y1_coverage": round(cov_1, 4),
            "auto_skip_count": int(np.sum(auto_skip)),
            "auto_boost_count": int(np.sum(auto_boost)),
            "editorial_hitl_count": int(np.sum(hitl)),
            "editorial_hitl_pct": round(100.0 * float(np.mean(hitl)), 2),
            "empty_set_count": int(np.sum(empty)),
            "quantiles": {k: round(float(v), 4) for k, v in qs.items()},
        }

    marg = _sum("marginal_split", p_test <= q_marg, (1.0 - p_test) <= q_marg, {"q_global": q_marg})
    c0, c1 = p_test <= q0, (1.0 - p_test) <= q1
    mond = _sum("mondrian_split", c0, c1, {"q0_nonviral": q0, "q1_viral": q1})
    return {
        "alpha": alpha,
        "marginal": marg,
        "mondrian": mond,
        "quantiles_mondrian": {"q0_nonviral": round(q0, 4), "q1_viral": round(q1, 4)},
        "viral_coverage_gain_pp": round(100.0 * (mond["viral_y1_coverage"] - marg["viral_y1_coverage"]), 1),
        "mondrian_masks": {
            "auto_skip": c0 & (~c1),
            "auto_boost": c1 & (~c0),
            "hitl": c0 & c1,
            "empty": (~c0) & (~c1),
        },
    }
