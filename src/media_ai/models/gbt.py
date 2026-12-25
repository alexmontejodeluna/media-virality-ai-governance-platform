"""Fast pure-NumPy histogram-binned Gradient Boosted Trees (uint8 + np.bincount)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .logistic import sigmoid


@dataclass
class _Node:
    is_leaf: bool
    value: float = 0.0
    feat: int = -1
    bin_thresh: int = -1
    left: "_Node | None" = None
    right: "_Node | None" = None


class FastBinnedGBTClassifier:
    def __init__(
        self,
        n_estimators: int = 70,
        max_depth: int = 3,
        learning_rate: float = 0.08,
        reg_lambda: float = 5.0,
        min_samples_leaf: int = 45,
        n_bins: int = 64,
        subsample: float = 0.85,
        seed: int = 2026,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.reg_lambda = reg_lambda
        self.min_samples_leaf = min_samples_leaf
        self.n_bins = n_bins
        self.subsample = subsample
        self.seed = seed
        self.base_score_: float = 0.0
        self.bin_edges_: list[np.ndarray] = []
        self.trees_: list[_Node] = []

    def _fit_bin_edges(self, X: np.ndarray) -> None:
        qs = np.linspace(0.0, 1.0, self.n_bins + 1)[1:-1]
        self.bin_edges_ = [np.unique(np.quantile(X[:, j], qs)) for j in range(X.shape[1])]

    def _bin_matrix(self, X: np.ndarray) -> np.ndarray:
        n, p = X.shape
        B = np.empty((n, p), dtype=np.uint8)
        for j in range(p):
            e = self.bin_edges_[j]
            B[:, j] = 0 if e.size == 0 else np.searchsorted(e, X[:, j], side="right").astype(np.uint8)
        return B

    def _build_tree(self, B: np.ndarray, g: np.ndarray, h: np.ndarray, idx: np.ndarray, depth: int) -> _Node:
        G_tot = float(np.sum(g[idx]))
        H_tot = float(np.sum(h[idx]))
        leaf_val = -G_tot / (H_tot + self.reg_lambda)
        if depth >= self.max_depth or idx.size < 2 * self.min_samples_leaf:
            return _Node(is_leaf=True, value=leaf_val)

        base = (G_tot * G_tot) / (H_tot + self.reg_lambda)
        best_gain, best_feat, best_bin = 1e-6, -1, -1
        gs, hs = g[idx], h[idx]
        for j in range(B.shape[1]):
            nb = self.bin_edges_[j].size + 1
            if nb <= 1:
                continue
            bj = B[idx, j]
            gh = np.bincount(bj, weights=gs, minlength=nb)
            hh = np.bincount(bj, weights=hs, minlength=nb)
            ch = np.bincount(bj, minlength=nb)
            gl, hl, cl = np.cumsum(gh)[:-1], np.cumsum(hh)[:-1], np.cumsum(ch)[:-1]
            valid = (cl >= self.min_samples_leaf) & ((idx.size - cl) >= self.min_samples_leaf)
            if not np.any(valid):
                continue
            gr, hr = G_tot - gl, H_tot - hl
            gain = (gl * gl) / (hl + self.reg_lambda) + (gr * gr) / (hr + self.reg_lambda) - base
            gain = np.where(valid, gain, -1.0)
            k = int(np.argmax(gain))
            if float(gain[k]) > best_gain:
                best_gain, best_feat, best_bin = float(gain[k]), j, k
        if best_feat < 0:
            return _Node(is_leaf=True, value=leaf_val)
        mask = B[idx, best_feat] <= best_bin
        li, ri = idx[mask], idx[~mask]
        if li.size < self.min_samples_leaf or ri.size < self.min_samples_leaf:
            return _Node(is_leaf=True, value=leaf_val)
        return _Node(
            is_leaf=False,
            feat=best_feat,
            bin_thresh=best_bin,
            left=self._build_tree(B, g, h, li, depth + 1),
            right=self._build_tree(B, g, h, ri, depth + 1),
        )

    def _predict_tree(self, node: _Node, B: np.ndarray, idx: np.ndarray, out: np.ndarray) -> None:
        if node.is_leaf:
            out[idx] += node.value
            return
        mask = B[idx, node.feat] <= node.bin_thresh
        assert node.left is not None and node.right is not None
        if np.any(mask):
            self._predict_tree(node.left, B, idx[mask], out)
        if np.any(~mask):
            self._predict_tree(node.right, B, idx[~mask], out)

    def fit(self, X: np.ndarray, y: np.ndarray) -> "FastBinnedGBTClassifier":
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n = X.shape[0]
        pm = float(np.clip(np.mean(y), 1e-4, 1.0 - 1e-4))
        self.base_score_ = float(np.log(pm / (1.0 - pm)))
        self._fit_bin_edges(X)
        B = self._bin_matrix(X)
        raw = np.full(n, self.base_score_, dtype=np.float64)
        rng = np.random.default_rng(self.seed)
        all_idx = np.arange(n, dtype=np.int64)
        n_sub = max(int(self.subsample * n), min(n, 256))
        self.trees_ = []
        for _ in range(self.n_estimators):
            p = sigmoid(raw)
            g, h = p - y, np.clip(p * (1.0 - p), 1e-6, 0.25)
            idx = rng.choice(all_idx, size=n_sub, replace=False) if n_sub < n else all_idx
            t = self._build_tree(B, g, h, idx, 0)
            self.trees_.append(t)
            step = np.zeros(n, dtype=np.float64)
            self._predict_tree(t, B, all_idx, step)
            raw += self.learning_rate * step
        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        B = self._bin_matrix(np.asarray(X, dtype=np.float64))
        n = B.shape[0]
        raw = np.full(n, self.base_score_, dtype=np.float64)
        all_idx = np.arange(n, dtype=np.int64)
        for t in self.trees_:
            step = np.zeros(n, dtype=np.float64)
            self._predict_tree(t, B, all_idx, step)
            raw += self.learning_rate * step
        return raw

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return sigmoid(self.decision_function(X))
