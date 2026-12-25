"""Pure-NumPy L2-regularized IRLS Logistic Regression with exact additive log-odds."""

from __future__ import annotations

import numpy as np


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-z))


class IRLSLogisticRegression:
    def __init__(self, l2_reg: float = 12.0, max_iter: int = 30, tol: float = 1e-6) -> None:
        self.l2_reg = l2_reg
        self.max_iter = max_iter
        self.tol = tol
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "IRLSLogisticRegression":
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n, p = X.shape
        Xb = np.hstack([np.ones((n, 1), dtype=np.float64), X])
        reg = np.diag([0.0] + [self.l2_reg] * p)
        beta = np.zeros(p + 1, dtype=np.float64)
        pm = float(np.clip(np.mean(y), 1e-4, 1.0 - 1e-4))
        beta[0] = float(np.log(pm / (1.0 - pm)))
        for _ in range(self.max_iter):
            probs = sigmoid(Xb @ beta)
            w = np.clip(probs * (1.0 - probs), 1e-6, 0.25)
            grad = Xb.T @ (probs - y) + reg @ beta
            H = (Xb.T * w) @ Xb + reg
            step = np.clip(np.linalg.solve(H + 1e-8 * np.eye(p + 1), grad), -2.5, 2.5)
            beta -= step
            if np.max(np.abs(step)) < self.tol:
                break
        self.intercept_ = float(beta[0])
        self.coef_ = beta[1:].copy()
        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        assert self.coef_ is not None
        return np.asarray(X, dtype=np.float64) @ self.coef_ + self.intercept_

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return sigmoid(self.decision_function(X))

    def explain_row(self, x_scaled: np.ndarray) -> tuple[float, np.ndarray]:
        assert self.coef_ is not None
        return float(self.intercept_), np.asarray(x_scaled, dtype=np.float64) * self.coef_
