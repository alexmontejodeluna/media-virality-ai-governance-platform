"""Spanish DSA / Algorithmic Amplification & Marketing AI governance dossier generator."""

from __future__ import annotations

from typing import Any


def render_governance_dossier(metrics: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Dossier de Gobernanza · IA Editorial, Fuga Retrospectiva y Amplificación Algorítmica (DSA)")
    lines.append("")
    lines.append("**Sistema:** Media Virality AI Governance Platform (`media-virality-ai-governance-platform`)  ")
    lines.append("**Autor / Firma técnica:** Alejandro Montejo de Luna  ")
    lines.append(
        f"**Dataset real:** UCI #332 Online News Popularity (`{metrics['n_bronze_rows']:,}` artículos reales de Mashable, "
        f"`{metrics['n_silver_clean']:,}` limpios tras poner en cuarentena `{metrics['n_quarantined_scrape']}` errores de scraping, "
        f"**{metrics['synthetic_rows']} filas sintéticas**)."
    )
    lines.append("")
    lines.append(
        "> **Aviso metodológico:** Mashable `2013–2014` precede a los feeds modernos de vídeo corto. Las columnas `kw_*` y "
        "`self_reference_*` contienen agregados retrospectivos capturados en 2015 (**fuga no desplegable en pre-publicación**). "
        "Los costes/ingresos de promoción pagada (`€25` boost / `€180` viral / `€15` no viral / `€8` HITL) son **ilustrativos**."
    )
    lines.append("")
    lines.append("## 1. Integridad Medallion SQLite (8 aserciones SQL)")
    lines.append("")
    lines.append("| Aserción SQL | Estado | Valor observado |")
    lines.append("| --- | --- | --- |")
    for a in metrics["sql_assertions"]:
        lines.append(f"| `{a['assertion']}` | `{'PASS' if a['passed'] else 'FAIL'}` | `{a['observed']}` |")

    lines.append("")
    lines.append("## 2. Escalera de modelos en test cronológico")
    lines.append("")
    lines.append("| Modelo | ROC-AUC | PR-AUC | Brier | ECE | Recall | FPR |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for m in metrics["models_summary"]:
        lines.append(
            f"| {m['label_es']} | `{m['roc_auc']:.4f}` | `{m['pr_auc']:.4f}` | `{m['brier']:.4f}` | "
            f"`{m['ece']:.4f}` | `{100*m['recall']:.1f}%` | `{100*m['fpr']:.1f}%` |"
        )

    c = metrics["conformal"]
    lines.append("")
    lines.append("## 3. Conformal 90% (Marginal vs Mondrian)")
    lines.append("")
    lines.append(
        f"- **Marginal:** global `{100*c['marginal']['global_coverage']:.1f}%` · no viral `{100*c['marginal']['nonviral_y0_coverage']:.1f}%` · "
        f"viral `y=1` **`{100*c['marginal']['viral_y1_coverage']:.1f}%`**."
    )
    lines.append(
        f"- **Mondrian:** global `{100*c['mondrian']['global_coverage']:.1f}%` · no viral `{100*c['mondrian']['nonviral_y0_coverage']:.1f}%` · "
        f"viral `y=1` **`{100*c['mondrian']['viral_y1_coverage']:.1f}%`** (`+{c['viral_coverage_gain_pp']:.1f} pp`) · "
        f"HITL editorial `{c['mondrian']['editorial_hitl_pct']:.1f}%` (`{c['mondrian']['empty_set_count']}` vacíos)."
    )

    lines.append("")
    lines.append("## 4. ROI ilustrativo de promoción pagada (test cronológico)")
    lines.append("")
    lines.append("| Estrategia | Boost auto | HITL | Precisión | Beneficio neto (€) | vs Aleatorio |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for p in metrics["media_economics"]["policies"]:
        lines.append(
            f"| {p['label_es']} | `{p['auto_boosted']}` | `{p['hitl_reviewed']}` | `{p['precision_pct']:.1f}%` | "
            f"`€{p['net_profit_eur']:,.0f}` | `€{p['delta_vs_random_eur']:+,.0f}` |"
        )

    da = metrics["desk_audit"]
    hs = metrics["hard_to_soft_shift"]
    lines.append("")
    lines.append("## 5. Equidad por mesa editorial (7 mesas), deriva y trazabilidad")
    lines.append("")
    lines.append(
        f"- **Antes mitigación:** `ΔFPR = {da['before_mitigation']['delta_fpr_pp']:.2f} pp` (`{da['before_mitigation']['verdict']}`), "
        f"`ΔSel = {da['before_mitigation']['delta_selection_pp']:.2f} pp`, recall `{da['before_mitigation']['global_recall_pct']:.1f}%`."
    )
    lines.append(
        f"- **Después Equal-FPR:** `ΔFPR = {da['after_equal_fpr_mitigation']['delta_fpr_pp']:.2f} pp` (`{da['after_equal_fpr_mitigation']['verdict']}`), "
        f"recall `{da['after_equal_fpr_mitigation']['global_recall_pct']:.1f}%`."
    )
    lines.append(
        f"- **Deriva `Hard → Soft News` (`n={hs['n_soft_eval']}`):** ROC `{hs['frozen_model']['roc_auc']:.4f}`, "
        f"ECE `{hs['frozen_model']['ece']:.4f}` → Platt `{hs['platt_recalibrated']['ece']:.4f}` (`-{hs['ece_reduction_pct']:.1f}%`)."
    )
    lines.append(
        f"- **Ledger SQLite SHA-256:** `valid = {metrics['sqlite_ledger_valid']}` · `{metrics['sqlite_ledger_rows']}` eventos · "
        f"`head = {metrics['sqlite_ledger_head'][:24]}...`"
    )
    lines.append("")
    lines.append("---")
    lines.append("*Generado automáticamente por `media-ai run` · Código MIT © 2026 Alejandro Montejo de Luna*")
    return "\n".join(lines) + "\n"
