"""15-endpoint FastAPI service for media-virality-ai-governance-platform."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

from ..governance.ledger import AuditLedger

APP_ROOT = Path(__file__).resolve().parents[3]
RESULTS_DIR = APP_ROOT / "results"
ASSETS_DIR = APP_ROOT / "assets"

app = FastAPI(
    title="Media Virality AI Governance API",
    version="1.0.0",
    description="Real-data pre-publication virality & DSA amplification audit API (UCI #332, 0 synthetic rows).",
)


class ArticlePayload(BaseModel):
    features: dict[str, float | None] = Field(default_factory=dict)


def _load(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise HTTPException(status_code=503, detail=f"Missing artifact: {path.name}")
    return json.loads(path.read_text(encoding="utf-8"))


def _score(payload: ArticlePayload) -> dict[str, Any]:
    live = _load(RESULTS_DIR / "live_model.json")
    cols, scl = live["feature_cols"], live["scaler"]
    x_raw = [float(scl["medians"][j]) if payload.features.get(c) is None else float(payload.features[c]) for j, c in enumerate(cols)]
    logit = float(live["intercept"])
    contribs = []
    for j, c in enumerate(cols):
        v = max(float(scl["p01"][j]), min(float(scl["p99"][j]), x_raw[j]))
        if scl["log_mask"][j]:
            v = math.copysign(math.log1p(abs(v)), v)
        contrib = ((v - float(scl["means"][j])) / float(scl["stds"][j])) * float(live["coef"][j])
        logit += contrib
        contribs.append({"feature": c, "label_es": live["feature_labels_es"][j], "raw_value": round(x_raw[j], 4), "contribution_log_odds": round(contrib, 5)})
    cal_l = max(-35.0, min(35.0, float(live["platt_irls"]["coef"]) * logit + float(live["platt_irls"]["intercept"])))
    p = 1.0 / (1.0 + math.exp(-cal_l))
    q0, q1 = float(live["mondrian_90_quantiles"]["q0_nonviral"]), float(live["mondrian_90_quantiles"]["q1_viral"])
    zone = "AUTO_SKIP" if (p <= q0 and (1 - p) > q1) else ("AUTO_BOOST" if ((1 - p) <= q1 and p > q0) else "EDITORIAL_HITL")
    contribs.sort(key=lambda r: abs(r["contribution_log_odds"]), reverse=True)
    return {"viral_probability": round(p, 5), "viral_pct": round(100 * p, 2), "mondrian_zone": zone, "base_log_odds": round(float(live["intercept"]), 5), "raw_logit": round(logit, 5), "top_contributions": contribs[:10]}


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "media-virality-ai-governance-platform", "version": "1.0.0"}


@app.post("/api/v1/score")
def score_article(payload: ArticlePayload) -> dict[str, Any]:
    r = _score(payload)
    return {k: r[k] for k in ("viral_probability", "viral_pct", "mondrian_zone")}


@app.post("/api/v1/explain")
def explain_article(payload: ArticlePayload) -> dict[str, Any]:
    return _score(payload)


@app.post("/api/v1/recourse")
def recourse_article(payload: ArticlePayload) -> dict[str, Any]:
    base = _score(payload)
    levers = [
        ("num_imgs", +3.0, "Añadir 3 imágenes editoriales (+3)"),
        ("num_videos", +1.0, "Incrustar 1 vídeo de apoyo (+1)"),
        ("num_self_hrefs", +2.0, "Añadir 2 enlaces internos (+2)"),
        ("n_tokens_content", +250.0, "Ampliar profundidad (+250 palabras)"),
    ]
    live = _load(RESULTS_DIR / "live_model.json")
    scenarios = []
    for key, delta, desc in levers:
        mod = dict(payload.features)
        j = live["feature_cols"].index(key)
        mod[key] = max(0.0, (float(live["scaler"]["medians"][j]) if mod.get(key) is None else float(mod[key])) + delta)
        aft = _score(ArticlePayload(features=mod))
        scenarios.append({"action": desc, "new_viral_pct": aft["viral_pct"], "delta_pp": round(aft["viral_pct"] - base["viral_pct"], 2), "new_zone": aft["mondrian_zone"]})
    scenarios.sort(key=lambda r: r["new_viral_pct"], reverse=True)
    return {"base_viral_pct": base["viral_pct"], "base_zone": base["mondrian_zone"], "scenarios": scenarios}


@app.get("/api/v1/benchmark/summary")
def benchmark_summary() -> dict[str, Any]:
    m = _load(RESULTS_DIR / "metrics.json")
    return {"models_summary": m["models_summary"], "delta_roc_kw_leak": m["delta_roc_kw_leak"], "delta_pr_kw_leak": m["delta_pr_kw_leak"], "calibration_comparison": m["calibration_comparison"]}


@app.get("/api/v1/backtest/expanding")
def backtest_expanding() -> dict[str, Any]:
    m = _load(RESULTS_DIR / "metrics.json")
    return {"expanding_backtest": m["expanding_backtest"], "hard_to_soft_shift": m["hard_to_soft_shift"]}


@app.get("/api/v1/leakage/audit")
def leakage_audit() -> dict[str, Any]:
    m = _load(RESULTS_DIR / "metrics.json")
    return {"random_vs_chrono": m["random_vs_chrono"], "top_leak_perm": m["permutation_importance_leak_top5"]}


@app.get("/api/v1/conformal/summary")
def conformal_summary() -> dict[str, Any]:
    return _load(RESULTS_DIR / "metrics.json")["conformal"]


@app.get("/api/v1/media/roi")
def media_roi() -> dict[str, Any]:
    return _load(RESULTS_DIR / "metrics.json")["media_economics"]


@app.get("/api/v1/desks/audit")
def desks_audit() -> dict[str, Any]:
    return _load(RESULTS_DIR / "metrics.json")["desk_audit"]


@app.get("/api/v1/ledger/verify")
def ledger_verify() -> dict[str, Any]:
    return AuditLedger(RESULTS_DIR / "audit_ledger.sqlite").verify()


@app.get("/api/v1/dossier.md", response_class=PlainTextResponse)
def dossier_md() -> str:
    p = RESULTS_DIR / "media_ai_governance_dossier.md"
    if not p.exists():
        raise HTTPException(status_code=503, detail="Dossier missing.")
    return p.read_text(encoding="utf-8")


@app.get("/api/v1/charts/leakage.png")
def chart_leakage() -> FileResponse:
    return FileResponse(ASSETS_DIR / "media_leakage_and_backtest.png", media_type="image/png")


@app.get("/api/v1/charts/conformal.png")
def chart_conformal() -> FileResponse:
    return FileResponse(ASSETS_DIR / "media_conformal_and_roi.png", media_type="image/png")


@app.get("/api/v1/charts/explain.png")
def chart_explain() -> FileResponse:
    return FileResponse(ASSETS_DIR / "media_desks_and_explain.png", media_type="image/png")
