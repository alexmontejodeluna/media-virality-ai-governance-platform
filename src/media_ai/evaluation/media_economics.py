"""Illustrative paid-promotion & homepage-slot ROI comparison and budget sensitivity sweep."""

from __future__ import annotations

from typing import Any

import numpy as np

BOOST_COST_EUR = 25.0
REV_VIRAL_EUR = 180.0
REV_NONVIRAL_EUR = 15.0
HITL_CHECK_EUR = 8.0
HITL_CATCH_RATE = 0.55
HITL_FALSE_BOOST_RATE = 0.25


def _roi(
    policy: str,
    label_es: str,
    y_true: np.ndarray,
    boost_mask: np.ndarray,
    hitl_mask: np.ndarray | None = None,
    deployable: bool = True,
) -> dict[str, Any]:
    y = np.asarray(y_true, dtype=np.int64)
    b = np.asarray(boost_mask, dtype=bool)
    h = np.zeros_like(b, dtype=bool) if hitl_mask is None else np.asarray(hitl_mask, dtype=bool)

    auto_n = int(np.sum(b & (~h)))
    auto_pos = int(np.sum(b & (~h) & (y == 1)))
    auto_neg = int(np.sum(b & (~h) & (y == 0)))
    hn = int(np.sum(h))
    h_pos = int(np.sum(h & (y == 1)))
    h_neg = int(np.sum(h & (y == 0)))

    eff_pos = auto_pos + h_pos * HITL_CATCH_RATE
    eff_neg = auto_neg + h_neg * HITL_FALSE_BOOST_RATE
    total_promoted = eff_pos + eff_neg
    rev = eff_pos * REV_VIRAL_EUR + eff_neg * REV_NONVIRAL_EUR
    cost = total_promoted * BOOST_COST_EUR + hn * HITL_CHECK_EUR
    net = rev - cost
    prec = eff_pos / max(total_promoted, 1e-6)
    return {
        "policy": policy,
        "label_es": label_es,
        "deployable": deployable,
        "auto_boosted": auto_n,
        "hitl_reviewed": hn,
        "effective_promoted": round(total_promoted, 1),
        "effective_viral_hits": round(eff_pos, 1),
        "precision_pct": round(100.0 * prec, 1),
        "revenue_eur": round(rev, 0),
        "cost_eur": round(cost, 0),
        "net_profit_eur": round(net, 0),
    }


def _top_k_mask(scores: np.ndarray, frac: float = 0.20) -> np.ndarray:
    k = max(int(round(frac * len(scores))), 1)
    idx = np.argsort(-scores, kind="mergesort")[:k]
    m = np.zeros(len(scores), dtype=bool)
    m[idx] = True
    return m


def evaluate_media_economics(
    y_test: np.ndarray,
    p_clickbait: np.ndarray,
    p_irls_clean: np.ndarray,
    p_gbt_clean: np.ndarray,
    p_gbt_leak: np.ndarray,
    mondrian_masks: dict[str, np.ndarray],
    seed: int = 2026,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    rand_mask = _top_k_mask(rng.random(len(y_test)), 0.20)

    policies = [
        _roi("random_20", "Aleatorio (20%)", y_test, rand_mask),
        _roi("clickbait_top20", "Regla Clickbait Top-20%", y_test, _top_k_mask(p_clickbait, 0.20)),
        _roi("irls_clean_top20", "IRLS limpio Top-20%", y_test, _top_k_mask(p_irls_clean, 0.20)),
        _roi("gbt_clean_top20", "GBT limpio Top-20%", y_test, _top_k_mask(p_gbt_clean, 0.20)),
        _roi(
            "mondrian_hitl_90",
            "Mondrian 90% + HITL",
            y_test,
            mondrian_masks["auto_boost"],
            mondrian_masks["hitl"],
        ),
        _roi("retro_leak_top20", "Fuga kw_* Top-20% (irreal)", y_test, _top_k_mask(p_gbt_leak, 0.20), deployable=False),
    ]
    rand_net = policies[0]["net_profit_eur"]
    for p in policies:
        p["delta_vs_random_eur"] = round(p["net_profit_eur"] - rand_net, 0)

    # Budget-cap sweep (5%..50%) for Chart 2 Panel D
    sweep = []
    for cap in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50):
        r_gbt = _roi("sw", f"{int(cap*100)}%", y_test, _top_k_mask(p_gbt_clean, cap))
        r_cb = _roi("sw", f"{int(cap*100)}%", y_test, _top_k_mask(p_clickbait, cap))
        r_lk = _roi("sw", f"{int(cap*100)}%", y_test, _top_k_mask(p_gbt_leak, cap), deployable=False)
        sweep.append(
            {
                "budget_pct": int(round(cap * 100)),
                "gbt_clean_net_eur": r_gbt["net_profit_eur"],
                "clickbait_net_eur": r_cb["net_profit_eur"],
                "retro_leak_net_eur": r_lk["net_profit_eur"],
            }
        )

    return {
        "n_test_articles": int(len(y_test)),
        "n_viral_test": int(np.sum(y_test == 1)),
        "assumptions": {
            "boost_cost_eur": BOOST_COST_EUR,
            "viral_revenue_eur": REV_VIRAL_EUR,
            "nonviral_revenue_eur": REV_NONVIRAL_EUR,
            "hitl_check_eur": HITL_CHECK_EUR,
            "hitl_catch_rate": HITL_CATCH_RATE,
            "hitl_false_boost_rate": HITL_FALSE_BOOST_RATE,
            "note": "Illustrative paid-promotion unit economics for pedagogical comparison only.",
        },
        "policies": policies,
        "budget_sweep": sweep,
    }
