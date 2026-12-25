"""End-to-end deterministic orchestrator for media-virality-ai-governance-platform."""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from .data.ingest import (
    CLEAN_COLS,
    CLEAN_GROUPS,
    CLEAN_LABELS_ES,
    CLEAN_LOG_MASK,
    DEFAULT_DB_PATH,
    DEFAULT_ZIP_PATH,
    EXPECTED_ZIP_SHA256,
    FULL_COLS,
    FULL_LABELS_ES,
    FULL_LOG_MASK,
    build_warehouse,
    file_sha256,
    load_silver_arrays,
)
from .evaluation.benchmark import (
    clickbait_score,
    evaluate_calibration_methods,
    run_expanding_backtest,
    run_hard_to_soft_news_shift,
    run_random_vs_chrono_mirage,
)
from .evaluation.desk_audit import run_desk_equity_audit
from .evaluation.explain import (
    compute_editorial_recourse,
    compute_permutation_importance,
    pick_viral_article_example,
)
from .evaluation.media_economics import evaluate_media_economics
from .governance.dossier import render_governance_dossier
from .governance.ledger import AuditLedger
from .models.calibration import PlattCalibrator, binary_metrics_dict
from .models.conformal import evaluate_conformal_sets
from .models.gbt import FastBinnedGBTClassifier
from .models.logistic import IRLSLogisticRegression
from .models.preprocessing import RobustMediaScaler
from .reporting.charts import generate_all_charts
from .web.studio_builder import build_offline_studio

SEED = 2026
RESULTS_DIR = Path("results")
ASSETS_DIR = Path("assets")
DOCS_DIR = Path("docs")
METRICS_PATH = RESULTS_DIR / "metrics.json"
LIVE_MODEL_PATH = RESULTS_DIR / "live_model.json"
SAMPLE_CSV_PATH = RESULTS_DIR / "test_scored_sample.csv"
DOSSIER_PATH = RESULTS_DIR / "media_ai_governance_dossier.md"
LEDGER_PATH = RESULTS_DIR / "audit_ledger.sqlite"
STUDIO_PATH = DOCS_DIR / "index.html"


def run_full_pipeline(base_dir: Path | None = None, seed: int = SEED) -> dict[str, Any]:
    t0 = time.perf_counter()
    root = Path(base_dir) if base_dir is not None else Path.cwd()
    zip_path = root / DEFAULT_ZIP_PATH
    db_path = root / DEFAULT_DB_PATH
    results_dir = root / RESULTS_DIR
    assets_dir = root / ASSETS_DIR
    docs_dir = root / DOCS_DIR
    results_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Medallion SQLite warehouse + 8 SQL assertions
    wh = build_warehouse(zip_path=zip_path, db_path=db_path, verify_sha=True)
    data = load_silver_arrays(db_path=db_path)

    sp = data["split"]
    tr_m, ca_m, te_m = sp == "train", sp == "cal", sp == "test"
    y = data["y"]
    y_tr, y_ca, y_te = y[tr_m], y[ca_m], y[te_m]
    desk_ca, desk_te = data["editorial_desk"][ca_m], data["editorial_desk"][te_m]
    sh_te = data["shares"][te_m]
    rid_te = data["row_id"][te_m]

    # 2. Train-only scalers
    scl_c = RobustMediaScaler(CLEAN_LOG_MASK).fit(data["X_clean"][tr_m])
    Xtr_c, Xca_c, Xte_c = scl_c.transform(data["X_clean"][tr_m]), scl_c.transform(data["X_clean"][ca_m]), scl_c.transform(data["X_clean"][te_m])

    scl_f = RobustMediaScaler(FULL_LOG_MASK).fit(data["X_full"][tr_m])
    Xtr_f, Xca_f, Xte_f = scl_f.transform(data["X_full"][tr_m]), scl_f.transform(data["X_full"][ca_m]), scl_f.transform(data["X_full"][te_m])

    # 3. Fit 5 core models
    cb_raw = clickbait_score(data["X_clean"])
    p_cb_te = PlattCalibrator().fit(cb_raw[tr_m], y_tr).transform(cb_raw[te_m])

    irls_c = IRLSLogisticRegression(l2_reg=12.0).fit(Xtr_c, y_tr)
    pl_irls_c = PlattCalibrator().fit(irls_c.decision_function(Xca_c), y_ca)
    p_irls_c_ca = pl_irls_c.transform(irls_c.decision_function(Xca_c))
    p_irls_c_te = pl_irls_c.transform(irls_c.decision_function(Xte_c))

    gbt_c = FastBinnedGBTClassifier(n_estimators=70, max_depth=3, learning_rate=0.08, reg_lambda=5.0, min_samples_leaf=45, n_bins=64, seed=seed).fit(Xtr_c, y_tr)
    gc_log_ca, gc_log_te = gbt_c.decision_function(Xca_c), gbt_c.decision_function(Xte_c)
    pl_tmp = PlattCalibrator().fit(gc_log_ca, y_ca)
    p_gbt_c_ca = pl_tmp.transform(gc_log_ca)
    # Top-20% editorial budget operating cutoff calibrated strictly on cal
    t_op = float(np.quantile(p_gbt_c_ca, 0.80))
    cal_comp, pl_gbt_c, _pava = evaluate_calibration_methods(y_ca, gc_log_ca, y_te, gc_log_te, threshold=t_op)
    p_gbt_c_te = pl_gbt_c.transform(gc_log_te)

    irls_f = IRLSLogisticRegression(l2_reg=12.0).fit(Xtr_f, y_tr)
    pl_irls_f = PlattCalibrator().fit(irls_f.decision_function(Xca_f), y_ca)
    p_irls_f_te = pl_irls_f.transform(irls_f.decision_function(Xte_f))

    gbt_f = FastBinnedGBTClassifier(n_estimators=70, max_depth=3, learning_rate=0.08, reg_lambda=5.0, min_samples_leaf=45, n_bins=64, seed=seed).fit(Xtr_f, y_tr)
    pl_gbt_f = PlattCalibrator().fit(gbt_f.decision_function(Xca_f), y_ca)
    p_gbt_f_te = pl_gbt_f.transform(gbt_f.decision_function(Xte_f))

    models_summary = [
        {"model": "clickbait_sentiment_rule", "label_es": "Regla Clickbait / Sentimiento", **binary_metrics_dict(y_te, p_cb_te, float(np.quantile(PlattCalibrator().fit(cb_raw[tr_m], y_tr).transform(cb_raw[ca_m]), 0.80)))},
        {"model": "prepublish_irls_clean", "label_es": "IRLS L2 (29 pre-pub limpios)", **binary_metrics_dict(y_te, p_irls_c_te, float(np.quantile(p_irls_c_ca, 0.80)))},
        {"model": "prepublish_gbt_clean", "label_es": "GBT d=3 (29 pre-pub limpios)", **binary_metrics_dict(y_te, p_gbt_c_te, t_op)},
        {"model": "retrospective_kw_leak_irls", "label_es": "IRLS L2 (+12 kw_* fuga)", **binary_metrics_dict(y_te, p_irls_f_te, t_op)},
        {"model": "retrospective_kw_leak_gbt", "label_es": "GBT d=3 (+12 kw_* fuga)", **binary_metrics_dict(y_te, p_gbt_f_te, t_op)},
    ]

    delta_roc_kw_leak = round(models_summary[4]["roc_auc"] - models_summary[2]["roc_auc"], 4)
    delta_pr_kw_leak = round(models_summary[4]["pr_auc"] - models_summary[2]["pr_auc"], 4)

    # 4. Random vs Chrono mirage, 4-fold expanding backtest, Hard->Soft News shift
    rand_vs_chrono = run_random_vs_chrono_mirage(data["X_clean"], data["X_full"], y, seed=seed)
    expanding_bt = run_expanding_backtest(data["X_clean"], data["X_full"], y, n_folds=4, seed=seed)
    topic_shift = run_hard_to_soft_news_shift(data["X_clean"], y, data["editorial_desk"], seed=seed)

    # 5. Conformal 90% (Marginal vs Mondrian) + Illustrative Media ROI
    conf_raw = evaluate_conformal_sets(y_ca, p_gbt_c_ca, y_te, p_gbt_c_te, alpha=0.10)
    media_econ = evaluate_media_economics(y_te, p_cb_te, p_irls_c_te, p_gbt_c_te, p_gbt_f_te, conf_raw["mondrian_masks"], seed=seed)
    conformal_json = {k: v for k, v in conf_raw.items() if k != "mondrian_masks"}

    conf_irls = evaluate_conformal_sets(y_ca, p_irls_c_ca, y_te, p_irls_c_te, alpha=0.10)
    q_irls = conf_irls["quantiles_mondrian"]

    # 6. 7-desk algorithmic amplification equity audit
    desk_audit = run_desk_equity_audit(y_ca, p_gbt_c_ca, desk_ca, y_te, p_gbt_c_te, desk_te, global_threshold=t_op)

    # 7. Explainability & editorial recourse
    perm_clean = compute_permutation_importance(gbt_c, Xte_c, y_te, CLEAN_COLS, CLEAN_LABELS_ES, CLEAN_GROUPS, n_repeats=4, max_eval=4500, seed=seed)
    perm_leak = compute_permutation_importance(gbt_f, Xte_f, y_te, FULL_COLS, FULL_LABELS_ES, groups=None, n_repeats=3, max_eval=4000, seed=seed + 1)
    ex_article = pick_viral_article_example(irls_c, data["X_clean"][te_m], Xte_c, y_te, sh_te, desk_te, rid_te, q_irls["q0_nonviral"], q_irls["q1_viral"])
    recourse = compute_editorial_recourse(irls_c, scl_c.transform, data["X_clean"][te_m], target_prob=0.28)

    # 8. Export live linear model JSON
    live_model = {
        "model_name": "prepublish_irls_clean_v1",
        "feature_cols": CLEAN_COLS,
        "feature_labels_es": CLEAN_LABELS_ES,
        "scaler": scl_c.to_dict(),
        "intercept": round(float(irls_c.intercept_), 6),
        "coef": [round(float(c), 6) for c in irls_c.coef_],
        "platt_irls": {"coef": round(pl_irls_c.coef_, 6), "intercept": round(pl_irls_c.intercept_, 6)},
        "mondrian_90_quantiles": q_irls,
        "top20_cutoff": round(t_op, 4),
    }
    (root / LIVE_MODEL_PATH).write_text(json.dumps(live_model, indent=2, ensure_ascii=False), encoding="utf-8")

    # 9. Export 500-row chronological test scored CSV
    sample_n = min(500, len(y_te))
    sample_idx = np.linspace(0, len(y_te) - 1, sample_n, dtype=int)
    with (root / SAMPLE_CSV_PATH).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row_id", "editorial_desk", "shares", "is_viral", "p_clickbait", "p_irls_clean", "p_gbt_clean", "p_gbt_leak"])
        for i in sample_idx:
            w.writerow([int(rid_te[i]), str(desk_te[i]), int(round(sh_te[i])), int(y_te[i]), round(float(p_cb_te[i]), 5), round(float(p_irls_c_te[i]), 5), round(float(p_gbt_c_te[i]), 5), round(float(p_gbt_f_te[i]), 5)])

    # 10. Append-only SHA-256 SQLite audit ledger (60+ events)
    ledger = AuditLedger(root / LEDGER_PATH)
    ledger.reset()
    ledger.append("PIPELINE_START", {"dataset": "UCI #332", "seed": seed, "zip_sha256": wh["zip_sha256"]})
    for a in wh["sql_assertions"]:
        ledger.append("SQL_ASSERTION", a)
    for m in models_summary:
        ledger.append("MODEL_EVAL", {"model": m["model"], "roc": m["roc_auc"], "pr": m["pr_auc"], "ece": m["ece"]})
    for b in expanding_bt:
        ledger.append("BACKTEST_4FOLD", {"model": b["model"], "roc_mean": b["roc_mean"]})
    for p in media_econ["policies"]:
        ledger.append("MEDIA_ROI", {"policy": p["policy"], "net_eur": p["net_profit_eur"]})
    for d in desk_audit["before_mitigation"]["desks"]:
        ledger.append("DESK_BEFORE", {"desk": d["desk"], "fpr_pct": d["fpr_pct"]})
    for d in desk_audit["after_equal_fpr_mitigation"]["desks"]:
        ledger.append("DESK_AFTER", {"desk": d["desk"], "fpr_pct": d["fpr_pct"]})
    for i in range(25):
        si = int(sample_idx[i])
        ledger.append("SCORED_ARTICLE", {"row_id": int(rid_te[si]), "desk": str(desk_te[si]), "p_gbt": round(float(p_gbt_c_te[si]), 4)})
    ledger.append("CONFORMAL_MONDRIAN", conformal_json["mondrian"])
    ledger.append("TOPIC_SHIFT", {"ece_reduction_pct": topic_shift["ece_reduction_pct"]})
    lstate = ledger.verify()

    runtime_s = round(time.perf_counter() - t0, 1)
    metrics: dict[str, Any] = {
        "seed": seed,
        "dataset_name": "UCI #332 Online News Popularity (Fernandes et al., 2015)",
        "dataset_doi": "10.24432/C5NS3V",
        "zip_sha256": wh["zip_sha256"],
        "synthetic_rows": 0,
        "runtime_seconds": runtime_s,
        "n_bronze_rows": wh["n_bronze_rows"],
        "n_quarantined_scrape": wh["n_quarantined_scrape"],
        "n_silver_clean": wh["n_silver_clean"],
        "viral_threshold_shares": wh["viral_threshold_shares"],
        "split_counts": wh["split_counts"],
        "desk_summary": wh["desk_summary"],
        "sql_assertions": wh["sql_assertions"],
        "models_summary": models_summary,
        "delta_roc_kw_leak": delta_roc_kw_leak,
        "delta_pr_kw_leak": delta_pr_kw_leak,
        "calibration_comparison": cal_comp,
        "random_vs_chrono": rand_vs_chrono,
        "expanding_backtest": expanding_bt,
        "hard_to_soft_shift": topic_shift,
        "conformal": conformal_json,
        "media_economics": media_econ,
        "desk_audit": desk_audit,
        "permutation_importance_clean": perm_clean,
        "permutation_importance_leak_top5": perm_leak["features"][:5],
        "example_article_explanation": ex_article,
        "editorial_recourse": recourse,
        "sqlite_ledger_rows": int(lstate["rows"]),
        "sqlite_ledger_valid": bool(lstate["valid"]),
        "sqlite_ledger_head": str(lstate["head_hash"]),
    }

    (root / METRICS_PATH).write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    dossier_md = render_governance_dossier(metrics)
    (root / DOSSIER_PATH).write_text(dossier_md, encoding="utf-8")
    generate_all_charts(metrics, assets_dir=assets_dir)
    build_offline_studio(metrics, live_model, dossier_md, out_path=root / STUDIO_PATH)
    return metrics


def verify_saved_artifacts(base_dir: Path | None = None) -> dict[str, Any]:
    root = Path(base_dir) if base_dir is not None else Path.cwd()
    sha = file_sha256(root / DEFAULT_ZIP_PATH)
    metrics = json.loads((root / METRICS_PATH).read_text(encoding="utf-8"))
    live = json.loads((root / LIVE_MODEL_PATH).read_text(encoding="utf-8"))
    pngs = [
        root / ASSETS_DIR / "media_leakage_and_backtest.png",
        root / ASSETS_DIR / "media_conformal_and_roi.png",
        root / ASSETS_DIR / "media_desks_and_explain.png",
    ]
    led = AuditLedger(root / LEDGER_PATH).verify()
    checks = {
        "zip_sha256_ok": sha == EXPECTED_ZIP_SHA256,
        "metrics_loaded": metrics["n_bronze_rows"] == 39644 and metrics["synthetic_rows"] == 0,
        "sql_assertions_all_pass": all(a["passed"] for a in metrics["sql_assertions"]),
        "live_model_ok": len(live["coef"]) == len(CLEAN_COLS),
        "charts_ok": all(p.exists() and p.stat().st_size > 20_000 for p in pngs),
        "dossier_ok": (root / DOSSIER_PATH).exists() and (root / DOSSIER_PATH).stat().st_size > 1_000,
        "studio_ok": (root / STUDIO_PATH).exists() and (root / STUDIO_PATH).stat().st_size > 10_000,
        "sample_csv_ok": (root / SAMPLE_CSV_PATH).exists() and (root / SAMPLE_CSV_PATH).stat().st_size > 5_000,
        "ledger_valid": bool(led["valid"]) and int(led["rows"]) >= 60,
    }
    return {"ok": all(checks.values()), "checks": checks, "ledger": led, "zip_sha256": sha}
