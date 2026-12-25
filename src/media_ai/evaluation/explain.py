"""Permutation importance (clean vs kw_* leak), exact IRLS log-odds & pre-publish editorial recourse."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..data.ingest import CLEAN_COLS, CLEAN_GROUPS, CLEAN_LABELS_ES, FULL_COLS, FULL_LABELS_ES
from ..models.calibration import pr_auc, roc_auc
from ..models.gbt import FastBinnedGBTClassifier
from ..models.logistic import IRLSLogisticRegression, sigmoid

# Strictly mutable pre-publication editorial levers (NEVER desk or leaked keyword stats!)
EDITORIAL_LEVERS: dict[str, tuple[float, str]] = {
    "num_imgs": (+3.0, "Añadir 3 imágenes editoriales (+3)"),
    "num_videos": (+1.0, "Incrustar 1 vídeo de apoyo (+1)"),
    "num_self_hrefs": (+2.0, "Añadir 2 enlaces internos contextuales (+2)"),
    "n_tokens_content": (+250.0, "Ampliar profundidad del artículo (+250 palabras)"),
    "n_tokens_title": (-2.0, "Acortar titular para legibilidad (−2 palabras)"),
    "is_weekend": (+1.0, "Programar en ventana fin de semana"),
}
FEAT_IDX: dict[str, int] = {c: i for i, c in enumerate(CLEAN_COLS)}


def compute_permutation_importance(
    model: FastBinnedGBTClassifier,
    X_scaled: np.ndarray,
    y: np.ndarray,
    cols: list[str] = CLEAN_COLS,
    labels_es: list[str] = CLEAN_LABELS_ES,
    groups: list[str] | None = None,
    n_repeats: int = 4,
    max_eval: int = 4500,
    seed: int = 2026,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    n = len(y)
    if n > max_eval:
        idx = rng.choice(n, size=max_eval, replace=False)
        X_ev, y_ev = X_scaled[idx].copy(), y[idx].copy()
    else:
        X_ev, y_ev = X_scaled.copy(), y.copy()

    base_p = model.predict_proba(X_ev)
    base_roc, base_pr = roc_auc(y_ev, base_p), pr_auc(y_ev, base_p)
    rows = []
    for j, c in enumerate(cols):
        rd, pd_ = [], []
        orig = X_ev[:, j].copy()
        for _ in range(n_repeats):
            X_ev[:, j] = rng.permutation(orig)
            pp = model.predict_proba(X_ev)
            rd.append(base_roc - roc_auc(y_ev, pp))
            pd_.append(base_pr - pr_auc(y_ev, pp))
        X_ev[:, j] = orig
        rows.append(
            {
                "feature": c,
                "label_es": labels_es[j],
                "group": groups[j] if groups is not None else "Retrospective / Leak",
                "roc_drop_mean": round(float(np.mean(rd)), 4),
                "roc_drop_std": round(float(np.std(rd)), 4),
                "pr_drop_mean": round(float(np.mean(pd_)), 4),
            }
        )
    rows.sort(key=lambda r: r["roc_drop_mean"], reverse=True)
    return {"n_eval": int(len(y_ev)), "base_roc": round(base_roc, 4), "base_pr": round(base_pr, 4), "features": rows}


def explain_single_article(
    irls_model: IRLSLogisticRegression,
    x_raw: np.ndarray,
    x_scaled: np.ndarray,
    q0: float,
    q1: float,
) -> dict[str, Any]:
    intercept, contribs = irls_model.explain_row(x_scaled)
    raw_logit = float(intercept + np.sum(contribs))
    prob = float(sigmoid(np.array([raw_logit]))[0])
    in0, in1 = prob <= q0, (1.0 - prob) <= q1
    zone = "AUTO_SKIP" if (in0 and not in1) else ("AUTO_BOOST" if (in1 and not in0) else "EDITORIAL_HITL")
    items = [
        {
            "feature": col,
            "label_es": CLEAN_LABELS_ES[j],
            "group": CLEAN_GROUPS[j],
            "raw_value": round(float(x_raw[j]), 4),
            "contribution_log_odds": round(float(contribs[j]), 5),
        }
        for j, col in enumerate(CLEAN_COLS)
    ]
    items.sort(key=lambda r: abs(r["contribution_log_odds"]), reverse=True)
    return {
        "base_log_odds": round(intercept, 5),
        "raw_logit": round(raw_logit, 5),
        "viral_probability": round(prob, 5),
        "viral_pct": round(100.0 * prob, 2),
        "mondrian_zone": zone,
        "contributions": items,
    }


def pick_viral_article_example(
    irls_model: IRLSLogisticRegression,
    X_raw_test: np.ndarray,
    X_scaled_test: np.ndarray,
    y_test: np.ndarray,
    shares_test: np.ndarray,
    desk_test: np.ndarray,
    row_id_test: np.ndarray,
    q0: float,
    q1: float,
) -> dict[str, Any]:
    probs = irls_model.predict_proba(X_scaled_test)
    cands = [i for i in range(len(y_test)) if int(y_test[i]) == 1 and float(probs[i]) >= 0.30]
    idx = int(cands[0]) if cands else int(np.argmax(probs * (y_test == 1)))
    expl = explain_single_article(irls_model, X_raw_test[idx], X_scaled_test[idx], q0, q1)
    return {
        "row_id": int(row_id_test[idx]),
        "editorial_desk": str(desk_test[idx]),
        "actual_shares": int(round(float(shares_test[idx]))),
        "explanation": expl,
    }


def compute_editorial_recourse(
    irls_model: IRLSLogisticRegression,
    transform_fn,
    X_raw_test: np.ndarray,
    target_prob: float = 0.28,
) -> dict[str, Any]:
    """Evaluate 1-step & 2-step mutable pre-publish edits on borderline non-boosted articles."""
    probs = irls_model.predict_proba(transform_fn(X_raw_test))
    borderline = np.where((probs >= 0.14) & (probs < target_prob))[0]
    levers = list(EDITORIAL_LEVERS.keys())
    n1, n2, n0 = 0, 0, 0

    for idx in borderline:
        base = X_raw_test[idx].copy()
        best_p, best_f = float(probs[idx]), None
        for f in levers:
            j = FEAT_IDX[f]
            if f == "is_weekend" and base[j] >= 1.0:
                continue
            cand = base.copy()
            cand[j] = max(0.0, cand[j] + EDITORIAL_LEVERS[f][0]) if f != "is_weekend" else 1.0
            pc = float(irls_model.predict_proba(transform_fn(cand.reshape(1, -1)))[0])
            if pc > best_p:
                best_p, best_f = pc, f
        if best_p >= target_prob:
            n1 += 1
            continue
        found2 = False
        if best_f is not None:
            j1 = FEAT_IDX[best_f]
            c1 = base.copy()
            c1[j1] = max(0.0, c1[j1] + EDITORIAL_LEVERS[best_f][0]) if best_f != "is_weekend" else 1.0
            for f2 in levers:
                if f2 == best_f or (f2 == "is_weekend" and c1[FEAT_IDX[f2]] >= 1.0):
                    continue
                j2 = FEAT_IDX[f2]
                c2 = c1.copy()
                c2[j2] = max(0.0, c2[j2] + EDITORIAL_LEVERS[f2][0]) if f2 != "is_weekend" else 1.0
                p2 = float(irls_model.predict_proba(transform_fn(c2.reshape(1, -1)))[0])
                if p2 >= target_prob:
                    found2 = True
                    n2 += 1
                    break
        if not found2:
            n0 += 1

    tot = int(len(borderline))
    return {
        "band_low_pct": 14.0,
        "target_boost_pct": round(100.0 * target_prob, 1),
        "n_borderline": tot,
        "n_1step_boostable": n1,
        "n_2step_boostable": n2,
        "n_content_ceiling": n0,
        "boostable_pct": round(100.0 * (n1 + n2) / max(tot, 1), 1),
        "one_step_pct": round(100.0 * n1 / max(tot, 1), 1),
        "two_step_pct": round(100.0 * n2 / max(tot, 1), 1),
        "ceiling_pct": round(100.0 * n0 / max(tot, 1), 1),
    }
