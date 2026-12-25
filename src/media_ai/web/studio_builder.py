"""Self-contained offline 7-tab HTML5 Studio generator (docs/index.html)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_offline_studio(
    metrics: dict[str, Any],
    live_model: dict[str, Any],
    dossier_md: str,
    out_path: Path,
) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    m_json = json.dumps(metrics, ensure_ascii=False)
    l_json = json.dumps(live_model, ensure_ascii=False)
    d_json = json.dumps(dossier_md, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Media Virality AI Governance Studio · UCI #332</title>
<style>
  :root {{ --bg:#f4f7fb; --card:#fff; --ink:#0f172a; --muted:#475569; --accent:#2563eb; --teal:#0d9488; --amber:#d97706; --red:#dc2626; --border:#e2e8f0; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); line-height:1.48; }}
  header {{ background:linear-gradient(120deg,#0f172a,#0d9488); color:#fff; padding:22px 24px; }}
  header h1 {{ margin:0 0 6px; font-size:1.38rem; }}
  header p {{ margin:0; font-size:0.9rem; color:#e2e8f0; }}
  .badge {{ display:inline-block; background:rgba(255,255,255,0.16); padding:3px 9px; border-radius:99px; font-size:0.74rem; margin:6px 6px 0 0; }}
  .warn {{ background:#fef3c7; border-left:4px solid var(--amber); padding:10px 14px; font-size:0.84rem; color:#78350f; margin:14px auto 0; max-width:1180px; border-radius:6px; }}
  nav {{ display:flex; flex-wrap:wrap; gap:6px; max-width:1180px; margin:14px auto 0; padding:0 16px; }}
  nav button {{ border:1px solid var(--border); background:#fff; color:var(--ink); padding:8px 13px; border-radius:8px; cursor:pointer; font-weight:600; font-size:0.82rem; }}
  nav button.active {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
  main {{ max-width:1180px; margin:14px auto 34px; padding:0 16px; }}
  .tab {{ display:none; }}
  .tab.active {{ display:block; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin-bottom:14px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:15px 16px; box-shadow:0 1px 3px rgba(15,23,42,.04); margin-bottom:14px; }}
  .kpi .lbl {{ font-size:0.76rem; color:var(--muted); text-transform:uppercase; letter-spacing:.03em; }}
  .kpi .val {{ font-size:1.45rem; font-weight:800; color:var(--ink); margin-top:4px; }}
  .kpi .sub {{ font-size:0.77rem; color:var(--muted); margin-top:2px; }}
  table {{ width:100%; border-collapse:collapse; font-size:0.84rem; }}
  th,td {{ padding:7px 9px; border-bottom:1px solid var(--border); text-align:left; }}
  th {{ background:#f8fafc; font-weight:700; color:#334155; }}
  td.num,th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:99px; font-size:0.74rem; font-weight:700; }}
  .pass {{ background:#dcfce7; color:#166534; }}
  .rev {{ background:#fef3c7; color:#92400e; }}
  .fail {{ background:#fee2e2; color:#991b1b; }}
  .form-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(195px,1fr)); gap:10px; }}
  label {{ display:block; font-size:0.78rem; font-weight:600; color:#334155; margin-bottom:4px; }}
  input[type=number] {{ width:100%; padding:6px 8px; border:1px solid #cbd5e1; border-radius:6px; font-size:0.86rem; }}
  .bar-row {{ display:grid; grid-template-columns:190px 1fr 70px; align-items:center; gap:8px; margin:5px 0; font-size:0.8rem; }}
  .bar-track {{ background:#e2e8f0; height:12px; border-radius:6px; overflow:hidden; }}
  .bar-fill {{ height:100%; border-radius:6px; }}
  .btn {{ background:var(--accent); color:#fff; border:none; padding:9px 15px; border-radius:8px; font-weight:700; cursor:pointer; font-size:0.84rem; }}
  pre {{ background:#0f172a; color:#e2e8f0; padding:14px; border-radius:10px; overflow:auto; font-size:0.78rem; max-height:430px; white-space:pre-wrap; }}
  footer {{ text-align:center; color:var(--muted); font-size:0.8rem; padding:16px; }}
</style>
</head>
<body>
<header>
  <h1>Media Virality AI Governance Studio · UCI #332</h1>
  <p>IA editorial pre-publicación, mito del clickbait, fuga retrospectiva kw_* y equidad en 7 mesas editoriales (DSA)</p>
  <div>
    <span class="badge">39.644 artículos reales</span>
    <span class="badge">0 filas sintéticas</span>
    <span class="badge">Split cronológico estricto</span>
    <span class="badge">100 % offline</span>
    <span class="badge">Alejandro Montejo de Luna</span>
  </div>
</header>
<div class="warn">
  <strong>Aviso metodológico:</strong> Datos históricos de Mashable (2013–2014). Los atributos <code>kw_*</code> y <code>self_reference_*</code> son agregados retrospectivos de 2015 (<strong>fuga no desplegable</strong>). Los costes/ingresos de promoción pagada (€25 / €180 / €15 / €8) son <strong>ilustrativos</strong>.
</div>
<nav id="tabs">
  <button class="active" data-tab="t1">1. Resumen</button>
  <button data-tab="t2">2. Fuga y Backtest</button>
  <button data-tab="t3">3. Conformal y ROI</button>
  <button data-tab="t4">4. Equidad 7 Mesas</button>
  <button data-tab="t5">5. Simulador en vivo</button>
  <button data-tab="t6">6. Explicabilidad</button>
  <button data-tab="t7">7. Dossier y Ledger</button>
</nav>
<main>
  <section id="t1" class="tab active"></section>
  <section id="t2" class="tab"></section>
  <section id="t3" class="tab"></section>
  <section id="t4" class="tab"></section>
  <section id="t5" class="tab"></section>
  <section id="t6" class="tab"></section>
  <section id="t7" class="tab"></section>
</main>
<footer>Código MIT © 2026 Alejandro Montejo de Luna · Dataset UCI #332 (DOI: 10.24432/C5NS3V)</footer>
<script>
const M = {m_json};
const L = {l_json};
const DOSSIER_MD = {d_json};
const fmtEur = v => (v < 0 ? '-€' : '€') + Math.abs(Math.round(v)).toLocaleString('es-ES');
const badge = v => `<span class="pill ${{v==='PASS'?'pass':(v==='REVIEW_REQUIRED'?'rev':'fail')}}">${{v}}</span>`;

document.querySelectorAll('#tabs button').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#tabs button').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById(btn.dataset.tab).classList.add('active');
}}));

const cb = M.models_summary.find(x => x.model==='clickbait_sentiment_rule');
const gc = M.models_summary.find(x => x.model==='prepublish_gbt_clean');
const gl = M.models_summary.find(x => x.model==='retrospective_kw_leak_gbt');
document.getElementById('t1').innerHTML = `
  <div class="grid">
    <div class="card kpi"><div class="lbl">Artículos reales (Bronze)</div><div class="val">${{M.n_bronze_rows.toLocaleString('es-ES')}}</div><div class="sub">${{M.n_quarantined_scrape}} en cuarentena → ${{M.n_silver_clean.toLocaleString('es-ES')}} limpios</div></div>
    <div class="card kpi"><div class="lbl">Regla Clickbait vs GBT</div><div class="val">${{cb.roc_auc.toFixed(3)}} → ${{gc.roc_auc.toFixed(3)}}</div><div class="sub">PR-AUC: ${{cb.pr_auc.toFixed(3)}} → ${{gc.pr_auc.toFixed(3)}}</div></div>
    <div class="card kpi"><div class="lbl">Inflación fuga kw_*</div><div class="val">+${{M.delta_roc_kw_leak.toFixed(4)}}</div><div class="sub">ROC ${{gl.roc_auc.toFixed(4)}} · PR +${{M.delta_pr_kw_leak.toFixed(4)}}</div></div>
    <div class="card kpi"><div class="lbl">Rescate Mondrian (y=1)</div><div class="val">${{(100*M.conformal.mondrian.viral_y1_coverage).toFixed(1)}}%</div><div class="sub">vs ${{(100*M.conformal.marginal.viral_y1_coverage).toFixed(1)}}% marginal (+${{M.conformal.viral_coverage_gain_pp.toFixed(1)}} pp)</div></div>
  </div>
  <div class="card"><h3>Escalera de 5 modelos (test cronológico, viral ≥ 3.400 shares)</h3>
    <table><thead><tr><th>Modelo</th><th class="num">ROC</th><th class="num">PR</th><th class="num">Brier</th><th class="num">ECE</th><th class="num">Recall</th><th class="num">FPR</th></tr></thead>
    <tbody>${{M.models_summary.map(r => `<tr><td>${{r.label_es}}</td><td class="num">${{r.roc_auc.toFixed(4)}}</td><td class="num">${{r.pr_auc.toFixed(4)}}</td><td class="num">${{r.brier.toFixed(4)}}</td><td class="num">${{r.ece.toFixed(4)}}</td><td class="num">${{(100*r.recall).toFixed(1)}}%</td><td class="num">${{(100*r.fpr).toFixed(1)}}%</td></tr>`).join('')}}</tbody></table>
  </div>
  <div class="card"><h3>8 Aserciones SQL Medallion</h3>
    <table><thead><tr><th>Aserción</th><th>Estado</th><th class="num">Observado</th></tr></thead>
    <tbody>${{M.sql_assertions.map(a => `<tr><td><code>${{a.assertion}}</code></td><td>${{badge(a.passed?'PASS':'FAIL')}}</td><td class="num">${{a.observed}}</td></tr>`).join('')}}</tbody></table>
  </div>`;

document.getElementById('t2').innerHTML = `
  <div class="card"><h3>Backtest expansivo 4-fold (antiguo → reciente)</h3>
    <table><thead><tr><th>Modelo</th><th class="num">ROC media</th><th class="num">± SD</th><th class="num">PR media</th><th class="num">± SD</th></tr></thead>
    <tbody>${{M.expanding_backtest.map(b => `<tr><td>${{b.label_es}}</td><td class="num">${{b.roc_mean.toFixed(4)}}</td><td class="num">${{b.roc_std.toFixed(4)}}</td><td class="num">${{b.pr_mean.toFixed(4)}}</td><td class="num">${{b.pr_std.toFixed(4)}}</td></tr>`).join('')}}</tbody></table>
  </div>
  <div class="card"><h3>Espejismo split aleatorio vs cronológico</h3>
    <table><thead><tr><th>Modelo</th><th class="num">ROC aleatorio</th><th class="num">ROC cronológico</th><th class="num">Inflación</th><th class="num">PR Δ</th></tr></thead>
    <tbody>
      <tr><td>GBT limpio (29 pre-pub)</td><td class="num">${{M.random_vs_chrono.prepublish_clean_gbt.random_roc.toFixed(4)}}</td><td class="num">${{M.random_vs_chrono.prepublish_clean_gbt.chrono_roc.toFixed(4)}}</td><td class="num">+${{M.random_vs_chrono.prepublish_clean_gbt.roc_inflation.toFixed(4)}}</td><td class="num">+${{M.random_vs_chrono.prepublish_clean_gbt.pr_inflation.toFixed(4)}}</td></tr>
      <tr><td>GBT fuga kw_* (41 cols)</td><td class="num">${{M.random_vs_chrono.retrospective_kw_gbt.random_roc.toFixed(4)}}</td><td class="num">${{M.random_vs_chrono.retrospective_kw_gbt.chrono_roc.toFixed(4)}}</td><td class="num">+${{M.random_vs_chrono.retrospective_kw_gbt.roc_inflation.toFixed(4)}}</td><td class="num">+${{M.random_vs_chrono.retrospective_kw_gbt.pr_inflation.toFixed(4)}}</td></tr>
    </tbody></table>
  </div>
  <div class="card"><h3>Deriva Hard News → Soft News (n = ${{M.hard_to_soft_shift.n_soft_eval}})</h3>
    <p>Congelado: ROC <strong>${{M.hard_to_soft_shift.frozen_model.roc_auc.toFixed(4)}}</strong> · ECE <strong>${{M.hard_to_soft_shift.frozen_model.ece.toFixed(4)}}</strong> → Platt: <strong>${{M.hard_to_soft_shift.platt_recalibrated.ece.toFixed(4)}}</strong> (<strong>−${{M.hard_to_soft_shift.ece_reduction_pct.toFixed(1)}}%</strong>).</p>
  </div>`;

document.getElementById('t3').innerHTML = `
  <div class="grid">
    <div class="card kpi"><div class="lbl">Cobertura y=1 Marginal</div><div class="val">${{(100*M.conformal.marginal.viral_y1_coverage).toFixed(1)}}%</div><div class="sub">Global ${{(100*M.conformal.marginal.global_coverage).toFixed(1)}}%</div></div>
    <div class="card kpi"><div class="lbl">Cobertura y=1 Mondrian</div><div class="val">${{(100*M.conformal.mondrian.viral_y1_coverage).toFixed(1)}}%</div><div class="sub">HITL ${{M.conformal.mondrian.editorial_hitl_pct.toFixed(1)}}% · ${{M.conformal.mondrian.empty_set_count}} vacíos</div></div>
  </div>
  <div class="card"><h3>ROI ilustrativo de promoción pagada (€25 boost / €180 viral / €15 no viral / €8 HITL)</h3>
    <table><thead><tr><th>Estrategia</th><th class="num">Auto</th><th class="num">HITL</th><th class="num">Precisión</th><th class="num">Beneficio neto</th><th class="num">vs Aleatorio</th></tr></thead>
    <tbody>${{M.media_economics.policies.map(p => `<tr><td>${{p.label_es}}</td><td class="num">${{p.auto_boosted}}</td><td class="num">${{p.hitl_reviewed}}</td><td class="num">${{p.precision_pct.toFixed(1)}}%</td><td class="num"><strong>${{fmtEur(p.net_profit_eur)}}</strong></td><td class="num">${{fmtEur(p.delta_vs_random_eur)}}</td></tr>`).join('')}}</tbody></table>
  </div>`;

const dTable = rows => `<table><thead><tr><th>Mesa</th><th class="num">n</th><th class="num">% viral</th><th class="num">Umbral</th><th class="num">ROC</th><th class="num">Recall</th><th class="num">FPR</th><th class="num">% sel.</th></tr></thead><tbody>${{rows.map(r => `<tr><td><strong>${{r.desk}}</strong></td><td class="num">${{r.n}}</td><td class="num">${{r.viral_rate_pct.toFixed(1)}}%</td><td class="num">${{r.threshold.toFixed(3)}}</td><td class="num">${{r.roc_auc.toFixed(4)}}</td><td class="num">${{r.recall_pct.toFixed(1)}}%</td><td class="num">${{r.fpr_pct.toFixed(1)}}%</td><td class="num">${{r.selection_rate_pct.toFixed(1)}}%</td></tr>`).join('')}}</tbody></table>`;
document.getElementById('t4').innerHTML = `
  <div class="card"><h3>Antes mitigación · ΔFPR = ${{M.desk_audit.before_mitigation.delta_fpr_pp.toFixed(2)}} pp ${{badge(M.desk_audit.before_mitigation.verdict)}}</h3>${{dTable(M.desk_audit.before_mitigation.desks)}}</div>
  <div class="card"><h3>Después Equal-FPR · ΔFPR = ${{M.desk_audit.after_equal_fpr_mitigation.delta_fpr_pp.toFixed(2)}} pp ${{badge(M.desk_audit.after_equal_fpr_mitigation.verdict)}}</h3>${{dTable(M.desk_audit.after_equal_fpr_mitigation.desks)}}<p style="font-size:0.84rem;color:#475569;">Recall global: ${{M.desk_audit.before_mitigation.global_recall_pct.toFixed(1)}}% → ${{M.desk_audit.after_equal_fpr_mitigation.global_recall_pct.toFixed(1)}}%</p></div>`;

const kIdx = [0,1,4,5,6,7,10,14,16,28];
document.getElementById('t5').innerHTML = `
  <div class="card"><h3>Simulador en vivo · Probabilidad pre-publicación viral (IRLS limpio + Mondrian 90%)</h3>
    <div class="form-grid">${{kIdx.map(j => `<div><label>${{L.feature_labels_es[j]}}</label><input type="number" step="0.1" id="f_${{j}}" value="${{L.scaler.medians[j].toFixed(2)}}" /></div>`).join('')}}</div>
    <div id="sim-out" style="margin-top:14px;"></div>
  </div>`;
function runSim() {{
  const x = L.scaler.medians.slice();
  kIdx.forEach(j => {{ const el = document.getElementById('f_'+j); if (el && el.value !== '') x[j] = parseFloat(el.value); }});
  let logit = L.intercept;
  const cs = [];
  for (let j=0;j<x.length;j++) {{
    let v = Math.max(L.scaler.p01[j], Math.min(L.scaler.p99[j], x[j]));
    if (L.scaler.log_mask[j]) v = Math.sign(v) * Math.log1p(Math.abs(v));
    const c = ((v - L.scaler.means[j]) / L.scaler.stds[j]) * L.coef[j];
    logit += c; cs.push({{lbl: L.feature_labels_es[j], c}});
  }}
  const pd = 1 / (1 + Math.exp(-Math.max(-35, Math.min(35, L.platt_irls.coef * logit + L.platt_irls.intercept))));
  const in0 = pd <= L.mondrian_90_quantiles.q0_nonviral, in1 = (1-pd) <= L.mondrian_90_quantiles.q1_viral;
  const zone = (in0 && !in1) ? 'AUTO_SKIP' : (in1 && !in0) ? 'AUTO_BOOST' : 'EDITORIAL_HITL';
  cs.sort((a,b) => Math.abs(b.c)-Math.abs(a.c));
  const mx = Math.max(...cs.slice(0,6).map(d => Math.abs(d.c)), 0.08);
  document.getElementById('sim-out').innerHTML = `
    <div class="grid">
      <div class="card kpi"><div class="lbl">Prob. viral (≥3.400)</div><div class="val">${{(100*pd).toFixed(2)}}%</div></div>
      <div class="card kpi"><div class="lbl">Zona Mondrian 90%</div><div class="val" style="font-size:1.05rem;">${{zone}}</div></div>
    </div>
    ${{cs.slice(0,6).map(d => `<div class="bar-row"><span>${{d.lbl.slice(0,24)}}</span><div class="bar-track"><div class="bar-fill" style="width:${{(100*Math.abs(d.c)/mx).toFixed(1)}}%;background:${{d.c>=0?'#0d9488':'#dc2626'}}"></div></div><span style="text-align:right;font-weight:700;">${{d.c>=0?'+':''}}${{d.c.toFixed(2)}}</span></div>`).join('')}}`;
}}
kIdx.forEach(j => document.getElementById('f_'+j).addEventListener('input', runSim));
runSim();

const tp = M.permutation_importance_clean.features.slice(0,10);
const mp = Math.max(...tp.map(x => x.roc_drop_mean), 0.01);
const rc = M.editorial_recourse;
document.getElementById('t6').innerHTML = `
  <div class="card"><h3>Top-10 drivers pre-publicación (GBT limpio)</h3>
    ${{tp.map(p => `<div class="bar-row"><span>${{p.label_es.slice(0,25)}}</span><div class="bar-track"><div class="bar-fill" style="width:${{(100*p.roc_drop_mean/mp).toFixed(1)}}%;background:#2563eb"></div></div><span style="text-align:right;font-weight:700;">+${{p.roc_drop_mean.toFixed(4)}}</span></div>`).join('')}}
  </div>
  <div class="card"><h3>Recurso editorial pre-publicación (n = ${{rc.n_borderline}} artículos frontera)</h3>
    <p>1 paso: <strong>${{rc.n_1step_boostable}} (${{rc.one_step_pct}}%)</strong> · 2 pasos: <strong>${{rc.n_2step_boostable}} (${{rc.two_step_pct}}%)</strong> · Techo de contenido: <strong>${{rc.n_content_ceiling}} (${{rc.ceiling_pct}}%)</strong>.</p>
  </div>`;

document.getElementById('t7').innerHTML = `
  <div class="card"><h3>Ledger SQLite SHA-256</h3>
    <p>Estado: ${{badge(M.sqlite_ledger_valid?'PASS':'FAIL')}} · Eventos: <strong>${{M.sqlite_ledger_rows}}</strong> · Head: <code>${{M.sqlite_ledger_head}}</code></p>
    <button class="btn" id="dl-btn">Descargar dossier Markdown (DSA)</button>
  </div>
  <div class="card"><pre id="dp"></pre></div>`;
document.getElementById('dp').textContent = DOSSIER_MD;
document.getElementById('dl-btn').addEventListener('click', () => {{
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([DOSSIER_MD], {{type:'text/markdown;charset=utf-8'}}));
  a.download = 'media_ai_governance_dossier.md'; a.click();
}});
</script>
</body>
</html>"""
    out_path.write_text(html, encoding="utf-8")
    return out_path
