"""Train-only robust winsorization, signed log1p, and z-score scaler for media features."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


def signed_log1p(arr: np.ndarray) -> np.ndarray:
    return np.sign(arr) * np.log1p(np.abs(arr))


@dataclass
class RobustMediaScaler:
    log_mask: np.ndarray
    medians: np.ndarray | None = None
    p01: np.ndarray | None = None
    p99: np.ndarray | None = None
    means: np.ndarray | None = None
    stds: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> "RobustMediaScaler":
        X = np.asarray(X, dtype=np.float64)
        nf = X.shape[1]
        self.medians = np.zeros(nf, dtype=np.float64)
        self.p01 = np.zeros(nf, dtype=np.float64)
        self.p99 = np.zeros(nf, dtype=np.float64)
        for j in range(nf):
            col = X[:, j]
            fin = col[np.isfinite(col)]
            if fin.size == 0:
                self.medians[j], self.p01[j], self.p99[j] = 0.0, -1.0, 1.0
            else:
                self.medians[j] = float(np.median(fin))
                self.p01[j] = float(np.quantile(fin, 0.01))
                self.p99[j] = float(np.quantile(fin, 0.99))
                if self.p99[j] <= self.p01[j]:
                    self.p99[j] = self.p01[j] + 1e-6
        Xt = self._clip_log(X)
        self.means = np.mean(Xt, axis=0)
        stds = np.std(Xt, axis=0)
        self.stds = np.where(stds < 1e-6, 1.0, stds)
        return self

    def _clip_log(self, X: np.ndarray) -> np.ndarray:
        assert self.medians is not None and self.p01 is not None and self.p99 is not None
        out = np.asarray(X, dtype=np.float64).copy()
        for j in range(out.shape[1]):
            col = out[:, j]
            bad = ~np.isfinite(col)
            if np.any(bad):
                col[bad] = self.medians[j]
            col = np.clip(col, self.p01[j], self.p99[j])
            if bool(self.log_mask[j]):
                col = signed_log1p(col)
            out[:, j] = col
        return out

    def transform(self, X: np.ndarray) -> np.ndarray:
        assert self.means is not None and self.stds is not None
        return (self._clip_log(X) - self.means) / self.stds

    def to_dict(self) -> dict[str, Any]:
        assert self.medians is not None and self.p01 is not None and self.p99 is not None
        assert self.means is not None and self.stds is not None
        return {
            "log_mask": [bool(x) for x in self.log_mask],
            "medians": [round(float(x), 6) for x in self.medians],
            "p01": [round(float(x), 6) for x in self.p01],
            "p99": [round(float(x), 6) for x in self.p99],
            "means": [round(float(x), 6) for x in self.means],
            "stds": [round(float(x), 6) for x in self.stds],
        }
