"""Benchmarks: random vs chronological mirage, 4-fold expanding backtest, calibration & Hard->Soft News shift."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..data.ingest import CLEAN_COLS, CLEAN_LOG_MASK, FULL_LOG_MASK, HARD_NEWS_DESKS, SOFT_NEWS_DESKS
from ..models.calibration import (
    IsotonicPAVACalibrator,
    PlattCalibrator,
    binary_metrics_dict,
    expected_calibration_error,
    pr_auc,
    roc_auc,
)
from ..models.gbt import FastBinnedGBTClassifier
from ..models.logistic import IRLSLogisticRegression, sigmoid
from ..models.preprocessing import RobustMediaScaler


def clickbait_score(X_clean: np.ndarray) -> np.ndarray:
    """Naive editorial rule combining title subjectivity, title polarity intensity & text subjectivity."""
    i_gs = CLEAN_COLS.index("global_subjectivity")
    i_ts = CLEAN_COLS.index("title_subjectivity")
    i_ap = CLEAN_COLS.index("abs_title_sentiment_polarity")
    return 0.4 * X_clean[:, i_gs] + 0.3 * X_clean[:, i_ts] + 0.3 * X_clean[:, i_ap]


def run_random_vs_chrono_mirage(
    X_clean: np.ndarray,
    X_full: np.ndarray,
    y: np.ndarray,
    seed: int = 2026,
) -> dict[str, Any]:
    """Compare random 80/20 split vs strict chronological 80/20 split (X already sorted oldest->newest)."""
    n = len(y)
    cut = int(0.80 * n)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    r_tr, r_te = perm[:cut], perm[cut:]
    c_tr, c_te = np.arange(0, cut), np.arange(cut, n)

    out: dict[str, Any] = {}
    for name, X_mat, log_m in (
        ("prepublish_clean_gbt", X_clean, CLEAN_LOG_MASK),
        ("retrospective_kw_gbt", X_full, FULL_LOG_MASK),
    ):
        scl_r = RobustMediaScaler(log_m).fit(X_mat[r_tr])
        mr = FastBinnedGBTClassifier(n_estimators=55, max_depth=3, learning_rate=0.09, n_bins=48, seed=seed).fit(
            scl_r.transform(X_mat[r_tr]), y[r_tr]
        )
        pr_r = mr.predict_proba(scl_r.transform(X_mat[r_te]))

        scl_c = RobustMediaScaler(log_m).fit(X_mat[c_tr])
        mc = FastBinnedGBTClassifier(n_estimators=55, max_depth=3, learning_rate=0.09, n_bins=48, seed=seed).fit(
            scl_c.transform(X_mat[c_tr]), y[c_tr]
        )
        pr_c = mc.predict_proba(scl_c.transform(X_mat[c_te]))

        roc_r, roc_c = roc_auc(y[r_te], pr_r), roc_auc(y[c_te], pr_c)
        pr_a_r, pr_a_c = pr_auc(y[r_te], pr_r), pr_auc(y[c_te], pr_c)
        out[name] = {
            "random_roc": round(roc_r, 4),
            "chrono_roc": round(roc_c, 4),
            "roc_inflation": round(roc_r - roc_c, 4),
            "random_pr": round(pr_a_r, 4),
            "chrono_pr": round(pr_a_c, 4),
            "pr_inflation": round(pr_a_r - pr_a_c, 4),
        }
    return out


def run_expanding_backtest(
    X_clean: np.ndarray,
    X_full: np.ndarray,
    y: np.ndarray,
    n_folds: int = 4,
    seed: int = 2026,
) -> list[dict[str, Any]]:
    """4-fold expanding-window chronological backtest (oldest->newest)."""
    n = len(y)
    # Train starts at 40%, each validation block is 15% (40->55, 55->70, 70->85, 85->100)
    splits = []
    for k in range(n_folds):
        tr_end = int((0.40 + 0.15 * k) * n)
        va_end = int((0.55 + 0.15 * k) * n) if k < n_folds - 1 else n
        splits.append((np.arange(0, tr_end), np.arange(tr_end, va_end)))

    acc: dict[str, dict[str, list[float]]] = {
        m: {"roc": [], "pr": []}
        for m in ("clickbait_sentiment_rule", "prepublish_irls_clean", "prepublish_gbt_clean", "retrospective_kw_leak_gbt")
    }
    cb_raw = clickbait_score(X_clean)

    for k, (tr, va) in enumerate(splits):
        # 1. Clickbait sentiment rule
        p_cb = PlattCalibrator().fit(cb_raw[tr], y[tr]).transform(cb_raw[va])
        acc["clickbait_sentiment_rule"]["roc"].append(roc_auc(y[va], p_cb))
        acc["clickbait_sentiment_rule"]["pr"].append(pr_auc(y[va], p_cb))

        # 2. Clean IRLS
        scl_c = RobustMediaScaler(CLEAN_LOG_MASK).fit(X_clean[tr])
        Xtr_c, Xva_c = scl_c.transform(X_clean[tr]), scl_c.transform(X_clean[va])
        p_irls = IRLSLogisticRegression(l2_reg=12.0).fit(Xtr_c, y[tr]).predict_proba(Xva_c)
        acc["prepublish_irls_clean"]["roc"].append(roc_auc(y[va], p_irls))
        acc["prepublish_irls_clean"]["pr"].append(pr_auc(y[va], p_irls))

        # 3. Clean GBT
        p_gc = FastBinnedGBTClassifier(n_estimators=55, max_depth=3, learning_rate=0.09, n_bins=48, seed=seed + k).fit(
            Xtr_c, y[tr]
        ).predict_proba(Xva_c)
        acc["prepublish_gbt_clean"]["roc"].append(roc_auc(y[va], p_gc))
        acc["prepublish_gbt_clean"]["pr"].append(pr_auc(y[va], p_gc))

        # 4. Retrospective KW leak GBT
        scl_f = RobustMediaScaler(FULL_LOG_MASK).fit(X_full[tr])
        Xtr_f, Xva_f = scl_f.transform(X_full[tr]), scl_f.transform(X_full[va])
        p_gf = FastBinnedGBTClassifier(n_estimators=55, max_depth=3, learning_rate=0.09, n_bins=48, seed=seed + k).fit(
            Xtr_f, y[tr]
        ).predict_proba(Xva_f)
        acc["retrospective_kw_leak_gbt"]["roc"].append(roc_auc(y[va], p_gf))
        acc["retrospective_kw_leak_gbt"]["pr"].append(pr_auc(y[va], p_gf))

    labels = {
        "clickbait_sentiment_rule": "Regla Clickbait / Sent.",
        "prepublish_irls_clean": "IRLS limpio (29 pre-pub)",
        "prepublish_gbt_clean": "GBT limpio (29 pre-pub)",
        "retrospective_kw_leak_gbt": "GBT fuga kw_* (41 cols)",
    }
    return [
        {
            "model": m,
            "label_es": labels[m],
            "n_folds": n_folds,
            "roc_mean": round(float(np.mean(d["roc"])), 4),
            "roc_std": round(float(np.std(d["roc"])), 4),
            "pr_mean": round(float(np.mean(d["pr"])), 4),
            "pr_std": round(float(np.std(d["pr"])), 4),
            "fold_rocs": [round(float(x), 4) for x in d["roc"]],
        }
        for m, d in acc.items()
    ]


def run_hard_to_soft_news_shift(
    X_clean: np.ndarray,
    y: np.ndarray,
    desks: np.ndarray,
    seed: int = 2026,
) -> dict[str, Any]:
    """Train clean GBT strictly on Hard News (World/Business/Tech) -> deploy on Soft News (Lifestyle/Ent/SocMed)."""
    hard_m = np.isin(desks, list(HARD_NEWS_DESKS))
    soft_m = np.isin(desks, list(SOFT_NEWS_DESKS))
    soft_idx = np.where(soft_m)[0]
    cal_cut = len(soft_idx) // 3
    soft_cal = soft_idx[:cal_cut]
    soft_eval = soft_idx[cal_cut:]

    scl = RobustMediaScaler(CLEAN_LOG_MASK).fit(X_clean[hard_m])
    model = FastBinnedGBTClassifier(n_estimators=65, max_depth=3, learning_rate=0.08, n_bins=64, seed=seed).fit(
        scl.transform(X_clean[hard_m]), y[hard_m]
    )
    cal_logits = model.decision_function(scl.transform(X_clean[soft_cal]))
    ev_logits = model.decision_function(scl.transform(X_clean[soft_eval]))
    p_frozen = sigmoid(ev_logits)
    p_recal = PlattCalibrator().fit(cal_logits, y[soft_cal]).transform(ev_logits)

    ece_f = expected_calibration_error(y[soft_eval], p_frozen)
    ece_r = expected_calibration_error(y[soft_eval], p_recal)
    return {
        "n_hard_train": int(np.sum(hard_m)),
        "hard_viral_rate_pct": round(100.0 * float(np.mean(y[hard_m])), 2),
        "n_soft_cal": int(len(soft_cal)),
        "n_soft_eval": int(len(soft_eval)),
        "soft_viral_rate_pct": round(100.0 * float(np.mean(y[soft_eval])), 2),
        "frozen_model": binary_metrics_dict(y[soft_eval], p_frozen, threshold=0.20),
        "platt_recalibrated": binary_metrics_dict(y[soft_eval], p_recal, threshold=0.20),
        "ece_reduction_pct": round(100.0 * (ece_f - ece_r) / max(ece_f, 1e-6), 1),
    }


def evaluate_calibration_methods(
    y_cal: np.ndarray,
    logits_cal: np.ndarray,
    y_test: np.ndarray,
    logits_test: np.ndarray,
    threshold: float,
) -> tuple[dict[str, Any], PlattCalibrator, IsotonicPAVACalibrator]:
    p_raw = sigmoid(logits_test)
    platt = PlattCalibrator().fit(logits_cal, y_cal)
    p_platt = platt.transform(logits_test)
    pava = IsotonicPAVACalibrator().fit(logits_cal, y_cal)
    p_pava = pava.transform(logits_test)
    return (
        {
            "gbt_uncalibrated": binary_metrics_dict(y_test, p_raw, threshold=threshold),
            "gbt_platt": binary_metrics_dict(y_test, p_platt, threshold=threshold),
            "gbt_pava": binary_metrics_dict(y_test, p_pava, threshold=threshold),
        },
        platt,
        pava,
    )
