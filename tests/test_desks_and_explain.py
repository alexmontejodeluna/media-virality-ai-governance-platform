from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_seven_desk_equity_audit() -> None:
    da = METRICS["desk_audit"]
    assert len(da["before_mitigation"]["desks"]) == 7
    assert len(da["after_equal_fpr_mitigation"]["desks"]) == 7
    assert da["after_equal_fpr_mitigation"]["delta_fpr_pp"] <= da["before_mitigation"]["delta_fpr_pp"] + 1.0


def test_exact_log_odds_additivity() -> None:
    ex = METRICS["example_article_explanation"]["explanation"]
    total = ex["base_log_odds"] + sum(c["contribution_log_odds"] for c in ex["contributions"])
    assert abs(total - ex["raw_logit"]) < 1e-3


def test_editorial_recourse_counts_sum() -> None:
    rc = METRICS["editorial_recourse"]
    assert rc["n_1step_boostable"] + rc["n_2step_boostable"] + rc["n_content_ceiling"] == rc["n_borderline"]


def test_kw_leak_top_permutation_present() -> None:
    assert len(METRICS["permutation_importance_leak_top5"]) == 5
    assert METRICS["permutation_importance_clean"]["n_eval"] > 1000
