from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_mondrian_rescues_viral_coverage() -> None:
    cf = METRICS["conformal"]
    assert cf["mondrian"]["viral_y1_coverage"] >= 0.85
    assert cf["mondrian"]["viral_y1_coverage"] > cf["marginal"]["viral_y1_coverage"]
    assert cf["mondrian"]["empty_set_count"] == 0


def test_media_economics_clean_beats_clickbait_and_random() -> None:
    pols = {p["policy"]: p for p in METRICS["media_economics"]["policies"]}
    assert pols["gbt_clean_top20"]["net_profit_eur"] > pols["random_20"]["net_profit_eur"]
    assert pols["gbt_clean_top20"]["net_profit_eur"] > pols["clickbait_top20"]["net_profit_eur"]
    assert pols["retro_leak_top20"]["deployable"] is False


def test_budget_sweep_populated() -> None:
    sw = METRICS["media_economics"]["budget_sweep"]
    assert len(sw) == 8
