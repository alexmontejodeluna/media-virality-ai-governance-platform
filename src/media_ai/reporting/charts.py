"""3 x 180-dpi 4-panel dashboards for media-virality-ai-governance-platform."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#CBD5E1",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#F8FAFC",
    }
)

NAVY = "#0F172A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
PURPLE = "#7C3AED"
SLATE = "#64748B"


def generate_all_charts(metrics: dict[str, Any], assets_dir: Path) -> list[Path]:
    assets_dir = Path(assets_dir)
    assets_dir.mkdir(parents=True, exist_ok=True)
    return [
        _chart_leakage_and_backtest(metrics, assets_dir / "media_leakage_and_backtest.png"),
        _chart_conformal_and_roi(metrics, assets_dir / "media_conformal_and_roi.png"),
        _chart_desks_and_explain(metrics, assets_dir / "media_desks_and_explain.png"),
    ]


def _chart_leakage_and_backtest(metrics: dict[str, Any], out_path: Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), dpi=180)
    fig.suptitle(
        "UCI #332 (39,644 Real Mashable Articles) · Clickbait Myth, Retrospective Leakage & Topic Shift",
        fontsize=13.3,
        fontweight="bold",
        color=NAVY,
        y=0.975,
    )
    fig.text(
        0.5,
        0.943,
        "0 synthetic rows | Author: Alejandro Montejo de Luna | Strict chronological split (oldest → newest)",
        ha="center",
        fontsize=8.5,
        color=SLATE,
    )

    # Panel A: 5-Model ROC vs PR Leakage Ladder
    ax = axes[0, 0]
    ms = metrics["models_summary"]
    names = ["Clickbait\nRule", "IRLS Clean\n(29 cols)", "GBT Clean\n(29 cols)", "IRLS + kw_*\n(41 leak)", "GBT + kw_*\n(41 leak)"]
    x = np.arange(len(ms))
    w = 0.36
    rocs = [r["roc_auc"] for r in ms]
    prs = [r["pr_auc"] for r in ms]
    b1 = ax.bar(x - w / 2, rocs, width=w, color=BLUE, label="ROC-AUC")
    b2 = ax.bar(x + w / 2, prs, width=w, color=TEAL, label="PR-AUC")
    for b, v in list(zip(b1, rocs)) + list(zip(b2, prs)):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=NAVY)
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=8.0)
    ax.set_ylim(0, 0.96)
    ax.set_ylabel("Chronological Test Score")
    ax.set_title("A. Clickbait Myth vs Clean Pre-Publish vs kw_* Leakage", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper left", ncol=2, fontsize=8.2, frameon=True, facecolor="white", framealpha=0.95)

    # Panel B: 4-Fold Expanding-Window Backtest
    ax = axes[0, 1]
    bt = metrics["expanding_backtest"]
    bn = ["Clickbait\nRule", "IRLS Clean\n(29 cols)", "GBT Clean\n(29 cols)", "GBT + kw_*\n(leakage)"]
    means = [r["roc_mean"] for r in bt]
    stds = [r["roc_std"] for r in bt]
    xp = np.arange(len(bt))
    bars = ax.bar(xp, means, yerr=stds, capsize=5, color=[SLATE, TEAL, BLUE, RED], width=0.58)
    ax.set_ylim(0.45, max(means) + 0.14)
    for b, m, s in zip(bars, means, stds):
        ax.text(b.get_x() + b.get_width() / 2, m + s + 0.008, f"{m:.4f}\n±{s:.4f}", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=NAVY)
    ax.set_xticks(xp)
    ax.set_xticklabels(bn, fontsize=8.5)
    ax.set_ylabel("ROC-AUC (4-fold expanding window)")
    ax.set_title("B. Expanding-Window Temporal Backtest (Oldest → Newest)", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel C: Random vs Chronological Mirage
    ax = axes[1, 0]
    rv = metrics["random_vs_chrono"]
    cats = ["Clean GBT\n(29 pre-pub)", "Retrospective GBT\n(+12 kw_* leak)"]
    xr = np.arange(2)
    r_vals = [rv["prepublish_clean_gbt"]["random_roc"], rv["retrospective_kw_gbt"]["random_roc"]]
    c_vals = [rv["prepublish_clean_gbt"]["chrono_roc"], rv["retrospective_kw_gbt"]["chrono_roc"]]
    b_r = ax.bar(xr - w / 2, r_vals, width=w, color=AMBER, label="Random 80/20 (leaky)")
    b_c = ax.bar(xr + w / 2, c_vals, width=w, color=TEAL, label="Chronological 80/20 (clean)")
    for b, v in list(zip(b_r, r_vals)) + list(zip(b_c, c_vals)):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.006, f"{v:.4f}", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY)
    ax.set_xticks(xr)
    ax.set_xticklabels(cats, fontsize=9.0, fontweight="bold")
    ax.set_ylim(0.55, max(r_vals + c_vals) + 0.09)
    ax.set_ylabel("ROC-AUC")
    ax.set_title("C. Random vs Chronological Split Inflation Audit", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper left", fontsize=8.2, frameon=True, facecolor="white", framealpha=0.95)

    # Panel D: Calibration & Hard->Soft News Shift ECE
    ax = axes[1, 1]
    cal = metrics["calibration_comparison"]
    hs = metrics["hard_to_soft_shift"]
    d_labels = ["GBT Raw\n(Test)", "GBT Platt\n(Test)", "GBT PAVA\n(Test)", "Frozen Hard\n→ Soft News", "Platt Recal.\n→ Soft News"]
    eces = [
        cal["gbt_uncalibrated"]["ece"],
        cal["gbt_platt"]["ece"],
        cal["gbt_pava"]["ece"],
        hs["frozen_model"]["ece"],
        hs["platt_recalibrated"]["ece"],
    ]
    xd = np.arange(len(d_labels))
    bars_d = ax.bar(xd, eces, color=[BLUE, TEAL, PURPLE, AMBER, "#16A34A"], width=0.58)
    ax.set_ylim(0, max(eces) * 1.28)
    for b, v in zip(bars_d, eces):
        ax.text(b.get_x() + b.get_width() / 2, v + max(eces) * 0.03, f"{v:.4f}", ha="center", va="bottom", fontsize=8.1, fontweight="bold", color=NAVY)
    ax.set_xticks(xd)
    ax.set_xticklabels(d_labels, fontsize=7.9)
    ax.set_ylabel("Expected Calibration Error (ECE)")
    ax.set_title(f"D. Topic Shift Hard→Soft News (Platt ΔECE: −{hs['ece_reduction_pct']:.1f}%)", fontweight="bold", fontsize=10.3, color=NAVY)

    fig.tight_layout(rect=[0, 0.01, 1, 0.925])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def _chart_conformal_and_roi(metrics: dict[str, Any], out_path: Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), dpi=180)
    fig.suptitle(
        "Mondrian 90% Viral Coverage Rescue & Illustrative Paid-Promotion ROI (€25 Boost / €180 Viral)",
        fontsize=13.3,
        fontweight="bold",
        color=NAVY,
        y=0.975,
    )
    fig.text(
        0.5,
        0.943,
        "Illustrative media unit economics | Author: Alejandro Montejo de Luna | kw_* leakage shown strictly as un-deployable ceiling",
        ha="center",
        fontsize=8.5,
        color=SLATE,
    )

    # Panel A: Marginal vs Mondrian Coverage
    ax = axes[0, 0]
    cf = metrics["conformal"]
    marg, mond = cf["marginal"], cf["mondrian"]
    xg = np.arange(3)
    w = 0.34
    mv = [100 * marg["global_coverage"], 100 * marg["nonviral_y0_coverage"], 100 * marg["viral_y1_coverage"]]
    cv = [100 * mond["global_coverage"], 100 * mond["nonviral_y0_coverage"], 100 * mond["viral_y1_coverage"]]
    b1 = ax.bar(xg - w / 2, mv, width=w, color=AMBER, label="Marginal Split (α=0.10)")
    b2 = ax.bar(xg + w / 2, cv, width=w, color=TEAL, label="Mondrian Split (α=0.10)")
    ax.axhline(90.0, color=RED, ls="--", lw=1.6, label="Nominal 90% target")
    for b, v in list(zip(b1, mv)) + list(zip(b2, cv)):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY)
    ax.set_xticks(xg)
    ax.set_xticklabels(["Global", "Non-Viral (y=0)", "Viral (y=1)"], fontsize=9.2, fontweight="bold")
    ax.set_ylim(0, 126)
    ax.set_ylabel("Empirical Coverage (%)")
    ax.set_title(f"A. Mondrian Viral Rescue (+{cf['viral_coverage_gain_pp']:.1f} pp on y=1 Viral)", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper center", ncol=3, fontsize=7.6, frameon=True, facecolor="white", framealpha=0.95)

    # Panel B: Mondrian 3-Zone Editorial Allocation
    ax = axes[0, 1]
    zl = ["Auto-Skip\n{0}", "Editorial HITL\n{0,1}", "Auto-Boost\n{1}", "Empty Set\n∅"]
    zc = [mond["auto_skip_count"], mond["editorial_hitl_count"], mond["auto_boost_count"], mond["empty_set_count"]]
    tot = max(sum(zc), 1)
    xz = np.arange(4)
    bz = ax.bar(xz, zc, color=[SLATE, AMBER, "#16A34A", RED], width=0.58)
    ax.set_ylim(0, max(zc) * 1.24)
    for b, v in zip(bz, zc):
        ax.text(b.get_x() + b.get_width() / 2, v + max(zc) * 0.03, f"{v:,}\n({100*v/tot:.1f}%)", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=NAVY)
    ax.set_xticks(xz)
    ax.set_xticklabels(zl, fontsize=8.6)
    ax.set_ylabel("Chronological Test Articles (n)")
    ax.set_title("B. Mondrian 90% Editorial Promotion Triage", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel C: Illustrative Paid-Promotion Net Profit (€k)
    ax = axes[1, 0]
    pols = metrics["media_economics"]["policies"]
    pn = ["Random\n20%", "Clickbait\nTop-20%", "IRLS Clean\nTop-20%", "GBT Clean\nTop-20%", "Mondrian\n+ HITL", "kw_* Leak\n(Irreal)"]
    nets = [p["net_profit_eur"] / 1000.0 for p in pols]
    pcols = [SLATE, AMBER, TEAL, BLUE, PURPLE, RED]
    xp = np.arange(len(pols))
    bp = ax.bar(xp, nets, color=pcols, width=0.60)
    ymax = max(max(nets), 10) * 1.28
    ymin = min(min(nets), 0) * 1.22 if min(nets) < 0 else 0
    ax.set_ylim(ymin, ymax)
    ax.axhline(0, color=NAVY, lw=0.9)
    for b, v in zip(bp, nets):
        off = max(abs(ymax), 10) * 0.025
        va = "bottom" if v >= 0 else "top"
        ax.text(b.get_x() + b.get_width() / 2, v + (off if v >= 0 else -off), f"€{v:,.1f}k", ha="center", va=va, fontsize=7.6, fontweight="bold", color=NAVY)
    ax.set_xticks(xp)
    ax.set_xticklabels(pn, fontsize=7.7)
    ax.set_ylabel("Illustrative Net Profit (€k)")
    ax.set_title("C. Paid-Promotion Net Profit (Chronological Test)", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel D: Budget-Cap Sweep (5%..50%)
    ax = axes[1, 1]
    sw = metrics["media_economics"]["budget_sweep"]
    caps = [r["budget_pct"] for r in sw]
    g_n = [r["gbt_clean_net_eur"] / 1000.0 for r in sw]
    cb_n = [r["clickbait_net_eur"] / 1000.0 for r in sw]
    lk_n = [r["retro_leak_net_eur"] / 1000.0 for r in sw]
    ax.plot(caps, lk_n, "^--", color=RED, lw=1.9, label="kw_* Leak (un-deployable)")
    ax.plot(caps, g_n, "o-", color=BLUE, lw=2.4, label="GBT Clean (29 pre-pub)")
    ax.plot(caps, cb_n, "s--", color=AMBER, lw=1.9, label="Clickbait Rule")
    ax.axhline(0, color=NAVY, lw=0.9, ls=":")
    ax.set_xlabel("Share of Articles Boosted (%)")
    ax.set_ylabel("Illustrative Net Profit (€k)")
    ax.set_title("D. Budget-Cap ROI Curve (5%–50% Promoted)", fontweight="bold", fontsize=10.3, color=NAVY)
    all_y = g_n + cb_n + lk_n
    ax.set_ylim(min(all_y) - 15, max(all_y) + 28)
    ax.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white", framealpha=0.95)

    fig.tight_layout(rect=[0, 0.01, 1, 0.925])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def _chart_desks_and_explain(metrics: dict[str, Any], out_path: Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), dpi=180)
    fig.suptitle(
        "Editorial Desk Equity (7 Desks), Pre-Publish Drivers & Algorithmic Amplification Audit",
        fontsize=13.3,
        fontweight="bold",
        color=NAVY,
        y=0.975,
    )
    fig.text(
        0.5,
        0.943,
        "DSA amplification transparency & marketing AI audit | Author: Alejandro Montejo de Luna | Educational benchmark",
        ha="center",
        fontsize=8.5,
        color=SLATE,
    )

    # Panel A: 7 Editorial Desks FPR Before vs After Equal-FPR
    ax = axes[0, 0]
    da = metrics["desk_audit"]
    bef = da["before_mitigation"]["desks"]
    aft = da["after_equal_fpr_mitigation"]["desks"]
    dnames = [r["desk"].replace("Social Media", "SocMed").replace("Entertainment", "Entertain.") for r in bef]
    xd = np.arange(len(dnames))
    w = 0.36
    vb = [r["fpr_pct"] for r in bef]
    va = [r["fpr_pct"] for r in aft]
    b1 = ax.bar(xd - w / 2, vb, width=w, color=AMBER, label=f"Global t (ΔFPR {da['before_mitigation']['delta_fpr_pp']:.1f} pp)")
    b2 = ax.bar(xd + w / 2, va, width=w, color=TEAL, label=f"Equal-FPR (ΔFPR {da['after_equal_fpr_mitigation']['delta_fpr_pp']:.1f} pp)")
    mx = max(vb + va)
    ax.set_ylim(0, mx * 1.36)
    for b, v in list(zip(b1, vb)) + list(zip(b2, va)):
        ax.text(b.get_x() + b.get_width() / 2, v + mx * 0.025, f"{v:.1f}", ha="center", va="bottom", fontsize=6.7, fontweight="bold", color=NAVY)
    ax.set_xticks(xd)
    ax.set_xticklabels(dnames, fontsize=8.0, rotation=12)
    ax.set_ylabel("False Positive Rate (%)")
    ax.set_title("A. Editorial Desk FPR Before vs After Equal-FPR Mitigation", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper center", ncol=2, fontsize=7.8, frameon=True, facecolor="white", framealpha=0.95)

    # Panel B: Top-10 Clean Permutation Importance
    ax = axes[0, 1]
    top = metrics["permutation_importance_clean"]["features"][:10]
    yp = np.arange(len(top))[::-1]
    vals = [r["roc_drop_mean"] for r in top]
    errs = [r["roc_drop_std"] for r in top]
    ax.barh(yp, vals, xerr=errs, height=0.62, color=BLUE, capsize=3, alpha=0.90)
    ax.set_yticks(yp)
    ax.set_yticklabels([r["label_es"][:28] for r in top], fontsize=7.8)
    max_edge = max(v + e for v, e in zip(vals, errs))
    ax.set_xlim(0, max_edge * 1.30)
    for y_i, v, e in zip(yp, vals, errs):
        ax.text(v + e + max_edge * 0.025, y_i, f"+{v:.4f}", va="center", fontsize=7.6, color=NAVY, fontweight="bold")
    kw_top = metrics["permutation_importance_leak_top5"][0]
    ax.text(
        0.97,
        0.06,
        f"Leakage alert:\n{kw_top['feature']}: +{kw_top['roc_drop_mean']:.4f} ROC",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.6,
        color=RED,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEE2E2", edgecolor=RED, alpha=0.9),
    )
    ax.set_xlabel("Mean ROC-AUC Drop on Permutation")
    ax.set_title("B. Top-10 Pre-Publish Drivers (Clean GBT, No kw_*)", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel C: Real Viral Article Log-Odds Waterfall
    ax = axes[1, 0]
    ex = metrics["example_article_explanation"]
    contribs = ex["explanation"]["contributions"][:8][::-1]
    yc = np.arange(len(contribs))
    cv = [r["contribution_log_odds"] for r in contribs]
    ax.barh(yc, cv, height=0.60, color=[RED if v < 0 else TEAL for v in cv], alpha=0.90)
    ax.axvline(0.0, color=NAVY, lw=1.0)
    ax.set_yticks(yc)
    ax.set_yticklabels([r["label_es"][:28] for r in contribs], fontsize=7.8)
    pad = max(abs(min(cv)), abs(max(cv)), 0.15) * 0.35
    ax.set_xlim(min(cv) - pad, max(cv) + pad)
    for yi, v in zip(yc, cv):
        ha = "left" if v >= 0 else "right"
        off = 0.015 if v >= 0 else -0.015
        ax.text(v + off, yi, f"{v:+.2f}", va="center", ha=ha, fontsize=7.6, color=NAVY, fontweight="bold")
    ax.set_xlabel("Exact Log-Odds Contribution (+ boosts viral prob.)")
    ax.set_title(
        f"C. Real Viral Article #{ex['row_id']} ({ex['actual_shares']:,} shares) · {ex['explanation']['viral_pct']:.1f}% ({ex['explanation']['mondrian_zone']})",
        fontweight="bold",
        fontsize=9.3,
        color=NAVY,
    )

    # Panel D: Pre-Publish Editorial Recourse Breakdown
    ax = axes[1, 1]
    rc = metrics["editorial_recourse"]
    r_lbls = ["1-Step Mutable\nEdit (≥28%)", "2-Step Combined\nEdits (≥28%)", "Content Ceiling\n(Still <28%)"]
    r_vals = [rc["n_1step_boostable"], rc["n_2step_boostable"], rc["n_content_ceiling"]]
    r_pcts = [rc["one_step_pct"], rc["two_step_pct"], rc["ceiling_pct"]]
    xr = np.arange(3)
    br = ax.bar(xr, r_vals, color=["#16A34A", AMBER, SLATE], width=0.56)
    ax.set_ylim(0, max(r_vals) * 1.28)
    for b, v, pct in zip(br, r_vals, r_pcts):
        ax.text(b.get_x() + b.get_width() / 2, v + max(r_vals) * 0.03, f"{v:,}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=NAVY)
    ax.set_xticks(xr)
    ax.set_xticklabels(r_lbls, fontsize=8.6, fontweight="bold")
    ax.set_ylabel(f"Borderline Articles (n = {rc['n_borderline']:,})")
    ax.set_title(f"D. Pre-Publish Editorial Recourse ({rc['boostable_pct']:.1f}% Actionable)", fontweight="bold", fontsize=10.3, color=NAVY)

    fig.tight_layout(rect=[0, 0.01, 1, 0.925])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path
