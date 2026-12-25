"""Convergent Platt scaling, PAVA isotonic calibration, and binary metrics."""

from __future__ import annotations

from typing import Any

import numpy as np

from .logistic import sigmoid


class PlattCalibrator:
    def __init__(self, max_iter: int = 35, l2: float = 1e-4) -> None:
        self.max_iter = max_iter
        self.l2 = l2
        self.coef_: float = 1.0
        self.intercept_: float = 0.0

    def fit(self, logits: np.ndarray, y: np.ndarray) -> "PlattCalibrator":
        z = np.clip(np.asarray(logits, dtype=np.float64), -20.0, 20.0)
        y = np.asarray(y, dtype=np.float64)
        pm = float(np.clip(np.mean(y), 1e-4, 1.0 - 1e-4))
        beta = np.array([0.0, float(np.log(pm / (1.0 - pm)))], dtype=np.float64)
        X = np.column_stack([z, np.ones_like(z)])
        reg = np.diag([self.l2, 0.0])
        for _ in range(self.max_iter):
            p = sigmoid(X @ beta)
            w = np.clip(p * (1.0 - p), 1e-6, 0.25)
            grad = X.T @ (p - y) + reg @ beta
            H = (X.T * w) @ X + reg
            step = np.clip(np.linalg.solve(H + 1e-6 * np.eye(2), grad), -2.0, 2.0)
            beta -= step
            if np.max(np.abs(step)) < 1e-6:
                break
        self.coef_, self.intercept_ = float(beta[0]), float(beta[1])
        return self

    def transform(self, logits: np.ndarray) -> np.ndarray:
        z = np.clip(np.asarray(logits, dtype=np.float64), -20.0, 20.0)
        return sigmoid(self.coef_ * z + self.intercept_)


class IsotonicPAVACalibrator:
    def __init__(self) -> None:
        self.x_knots_: np.ndarray | None = None
        self.y_knots_: np.ndarray | None = None

    def fit(self, scores: np.ndarray, y: np.ndarray) -> "IsotonicPAVACalibrator":
        s = np.asarray(scores, dtype=np.float64)
        yv = np.asarray(y, dtype=np.float64)
        order = np.argsort(s, kind="mergesort")
        vals, wts, starts, ends = [], [], [], []
        for xi, yi in zip(s[order], yv[order]):
            vals.append(float(yi)); wts.append(1.0); starts.append(float(xi)); ends.append(float(xi))
            while len(vals) >= 2 and vals[-2] > vals[-1]:
                wt = wts[-2] + wts[-1]
                vals[-2] = (vals[-2] * wts[-2] + vals[-1] * wts[-1]) / wt
                wts[-2] = wt
                ends[-2] = ends[-1]
                vals.pop(); wts.pop(); starts.pop(); ends.pop()
        self.x_knots_ = np.array([(a + b) * 0.5 for a, b in zip(starts, ends)], dtype=np.float64)
        self.y_knots_ = np.clip(np.array(vals, dtype=np.float64), 1e-4, 1.0 - 1e-4)
        return self

    def transform(self, scores: np.ndarray) -> np.ndarray:
        assert self.x_knots_ is not None and self.y_knots_ is not None
        return np.interp(np.asarray(scores, dtype=np.float64), self.x_knots_, self.y_knots_)


def roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=np.int64)
    s = np.asarray(y_score, dtype=np.float64)
    n_pos, n_neg = int(np.sum(y == 1)), int(np.sum(y == 0))
    if n_pos == 0 or n_neg == 0:
        return 0.5
    order = np.argsort(s, kind="mergesort")
    ss = s[order]
    ranks = np.empty(len(s), dtype=np.float64)
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and ss[j + 1] == ss[i]:
            j += 1
        ranks[order[i : j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return float((np.sum(ranks[y == 1]) - n_pos * (n_pos + 1) * 0.5) / (n_pos * n_neg))


def pr_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=np.int64)
    s = np.asarray(y_score, dtype=np.float64)
    n_pos = int(np.sum(y == 1))
    if n_pos == 0:
        return 0.0
    order = np.argsort(-s, kind="mergesort")
    ys = y[order]
    tp = np.cumsum(ys)
    fp = np.cumsum(1 - ys)
    prec = tp / np.maximum(tp + fp, 1)
    rec = tp / n_pos
    return float(np.sum((rec - np.concatenate([[0.0], rec[:-1]])) * prec))


def brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    return float(np.mean((np.clip(y_prob, 0.0, 1.0) - y_true) ** 2))


def binary_log_loss(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    p = np.clip(y_prob, 1e-6, 1.0 - 1e-6)
    return float(-np.mean(y_true * np.log(p) + (1.0 - y_true) * np.log(1.0 - p)))


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 12) -> float:
    y = np.asarray(y_true, dtype=np.float64)
    p = np.clip(np.asarray(y_prob, dtype=np.float64), 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for k in range(n_bins):
        lo, hi = edges[k], edges[k + 1]
        m = (p >= lo) & (p <= hi) if k == n_bins - 1 else (p >= lo) & (p < hi)
        if np.any(m):
            ece += (float(np.sum(m)) / len(y)) * abs(float(np.mean(y[m])) - float(np.mean(p[m])))
    return float(ece)


def binary_metrics_dict(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    y = np.asarray(y_true, dtype=np.int64)
    p = np.asarray(y_prob, dtype=np.float64)
    pred = (p >= threshold).astype(np.int64)
    tp = int(np.sum((pred == 1) & (y == 1)))
    fn = int(np.sum((pred == 0) & (y == 1)))
    fp = int(np.sum((pred == 1) & (y == 0)))
    tn = int(np.sum((pred == 0) & (y == 0)))
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    fpr = fp / max(fp + tn, 1)
    f1 = 2.0 * prec * rec / max(prec + rec, 1e-12)
    return {
        "roc_auc": round(roc_auc(y, p), 4),
        "pr_auc": round(pr_auc(y, p), 4),
        "brier": round(brier_score(y, p), 4),
        "ece": round(expected_calibration_error(y, p), 4),
        "log_loss": round(binary_log_loss(y, p), 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "fpr": round(fpr, 4),
        "f1": round(f1, 4),
        "selection_rate": round(float(np.mean(pred)), 4),
        "threshold": round(float(threshold), 4),
        "tp": tp, "fn": fn, "fp": fp, "tn": tn,
    }
