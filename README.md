# Media Virality AI Governance Platform (UCI #332 · DSA & Marketing AI)

![Python 3.11 / 3.12](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Tests: 20/20 passed](https://img.shields.io/badge/pytest-20%2F20%20passed-brightgreen)
![Dataset: UCI #332](https://img.shields.io/badge/Data-UCI%20%23332%20(39%2C644%20articles)-007EC6)
![Zero Synthetic Rows](https://img.shields.io/badge/Synthetic%20rows-0-blueviolet)
![GitHub Pages Studio](https://img.shields.io/badge/Studio-7--Tab%20Offline%20HTML5-orange)

Plataforma educativa e ingeniería de referencia para **predicción editorial pre-publicación**, **auditoría del mito del clickbait y fuga retrospectiva `kw_*`**, **Conformal Mondrian para curación humana (HITL)** y **equidad de amplificación algorítmica en 7 mesas editoriales (DSA)**, construida de extremo a extremo sobre **`39.644` artículos reales de Mashable** (**UCI #332 Online News Popularity**, `DOI: 10.24432/C5NS3V`, **0 filas sintéticas**).

- **Autor:** Alejandro Montejo de Luna
- **Studio interactivo offline (7 pestañas, ES):** https://alexmontejodeluna.github.io/media-virality-ai-governance-platform/
- **Guía docente (16 h):** [`docs/guia_docente_16h.md`](docs/guia_docente_16h.md) · **Arquitectura Medallion:** [`docs/arquitectura_medallion_media.md`](docs/arquitectura_medallion_media.md) · **Rúbrica:** [`docs/rubrica_ia_marketing_medios.md`](docs/rubrica_ia_marketing_medios.md)
- **Dossier DSA generado:** [`results/media_ai_governance_dossier.md`](results/media_ai_governance_dossier.md)

> **Aviso metodológico:** Mashable `2013–2014` refleja periodismo web previo a los feeds modernos de vídeo corto. Las `12` columnas `kw_*` y `self_reference_*` son **agregados retrospectivos capturados en 2015** (**fuga no desplegable en pre-publicación**). Los parámetros económicos de promoción pagada (`€25` boost / `€180` viral / `€15` no viral / `€8` HITL editorial) son **ilustrativos**.

---

## Resumen ejecutivo en cifras verificadas (`results/metrics.json`, `seed=2026`)

| Hallazgo | Valor exacto reproducido | Qué enseña en marketing / redacción |
| --- | --- | --- |
| **Cuarentena y cronología estricta** | `39.644` Bronze → **`1.182` errores de scraping** (`1.181` con `0` palabras + `1` corrupto) → `38.462` Silver (`train > 272 d`, `cal 140–272 d`, `test < 140 d`) | Garantiza cero fuga temporal y cero artículos rotos en el warehouse |
| **Mito del clickbait vs ML limpio** | Regla subjetividad/polaridad: **`0.5523` ROC / `0.1919` PR** → IRLS limpio `0.6701 / 0.2832` → **GBT d=3 limpio `0.6845` ROC / `0.2914` PR** (`ECE 0.0433 → 0.0199` Platt) | El titular sensacionalista apenas supera el azar (`0.55`) |
| **Fuga retrospectiva `kw_*` (`41` cols)** | `GBT + 12 kw_*` salta a **`0.7316` ROC / `0.3437` PR (`+0.0471` ROC / `+0.0523` PR)**; **`kw_avg_avg`** solo aporta `+0.0472` ROC / `+0.0591` PR | Mezclar estadísticas del archivo de 2015 infla de forma irreal cualquier PoC editorial |
| **Split aleatorio vs cronológico** | `PR-AUC` inflada **`+0.0285`** (limpio) y **`+0.0309`** (`kw_*`), mientras `ROC` subió en cronológico (`−0.0171` / `−0.0158`) | Hallazgo honesto: mezclar fechas distorsiona `PR-AUC` y oculta la deriva de tasa base |
| **Backtest expansivo 4-fold** | Clickbait `0.5524 ± 0.0059` · IRLS `0.6621 ± 0.0266` · **GBT limpio `0.6750 ± 0.0235`** · `kw_*` fuga `0.7162 ± 0.0220` | Estabilidad temporal verificada en 4 ventanas crecientes |
| **Conformal 90% (Marginal vs Mondrian)** | Marginal cubrió solo **`42.6%`** de virales (`y=1`) → **Mondrian cubrió `88.5%` (`+45.9 pp`, `0` vacíos, `62.0%` HITL editorial)** | Un techo real de `0.6845` ROC exige revisar manualmente las piezas ambiguas |
| **ROI ilustrativo (`€25`/`€180`/`€15`/`€8`)** | Aleatorio `€25.280` → Clickbait `€34.025` → **GBT limpio Top-20% `€62.405` (`+€37.125`)** · Mondrian+HITL `€58.020` (`33.4%` precisión vs `30.8%`) | Revisar `4.748` piezas a `€8` mejora precisión pero reduce margen neto frente al Top-20% |
| **Equidad DSA en 7 mesas editoriales** | Antes: **`ΔFPR 57.42 pp FAIL`** (`World 2.25%` vs `Other 59.67%`, `ΔSel 60.16 pp`) → **Equal-FPR `ΔFPR 6.55 pp REVIEW_REQUIRED` (`ΔSel 5.27 pp`)** | Un umbral global silencia `World` y sobre-amplifica `Social Media`/`Other` |
| **Deriva `Hard → Soft News` (`n=7.496`)** | Modelo congelado `ROC 0.5733`, `ECE 0.0411` → **Platt recalibrado `ECE 0.0198` (`−51.8%`)** | Recalibrar corrige sesgos de tasa base al cambiar de sección editorial |
| **Recurso editorial y trazabilidad** | **`47.1%`** de artículos frontera accionables (`1.545` en 1 paso, `528` en 2 pasos, `2.327` techo de contenido); **ledger SHA-256 `65` filas (`valid=True`)** | Permite recomendaciones pre-publicación mutables sin tocar la mesa editorial |

---

## English Executive Summary

**Media Virality AI Governance Platform** is an open-source, reproducible marketing AI & **DSA algorithmic amplification audit** built on **`39,644` real Mashable articles** (**UCI #332**, `DOI: 10.24432/C5NS3V`, **`0` synthetic rows**, strict chronological split oldest → newest):

- **Clickbait Myth vs Clean ML vs `kw_*` Leakage:** A naive subjectivity/polarity rule scores just **`0.5523` ROC / `0.1919` PR**. Clean 29-feature pure-NumPy **`GBT d=3`** reaches **`0.6845` ROC / `0.2914` PR** (`0.6750 ± 0.0235` 4-fold expanding backtest, Platt `ECE 0.0199`). Adding the 12 retrospective archive columns jumps artificially to **`0.7316` ROC / `0.3437` PR (`+0.0471` ROC / `+0.0523` PR)**, with `kw_avg_avg` alone driving `+0.0472` ROC drop.
- **Mondrian 90% & Illustrative Paid-Promotion ROI:** Marginal Conformal covered only **`42.6%`** of viral hits (`y=1`); **Mondrian** lifted it to **`88.5%` (`+45.9 pp`, `62.0%` Editorial HITL, `0` empty sets)**. On illustrative unit economics (`€25` boost / `€180` viral / `€15` non-viral / `€8` HITL), **Clean GBT Top-20%** nets **`€62,405`** (`+€37,125` vs Random `€25,280`, vs Clickbait `€34,025`); Mondrian+HITL hits higher precision (`33.4%`) at slightly lower net (`€58,020`) due to review volume.
- **7-Desk Amplification Equity (DSA):** Global thresholding hit **`ΔFPR 57.42 pp FAIL`** (`World 2.25%` vs `Other 59.67%`, `ΔSel 60.16 pp`); `Equal-FPR` cut `ΔFPR` to **`6.55 pp REVIEW_REQUIRED`** (`ΔSel 5.27 pp`, recall `31.5% → 30.6%`). Hard→Soft News shift Platt cut ECE **`−51.8%`**.
- **Full Stack:** Medallion SQLite (`8/8` SQL assertions, `1,182` scrape errors quarantined), **15-endpoint Dockerized FastAPI**, **8-command CLI (`media-ai`)**, SHA-256 ledger (`65` rows), **20/20 pytest** (CI `3.11`/`3.12`), 3 × 4-panel 180-dpi dashboards, **16h Spanish curriculum + rubric**, and a **7-tab offline HTML5 Studio**.

---

## Visualizaciones verificadas (180 dpi × 4 paneles)

### 1. Mito clickbait, fuga `kw_*`, backtest expansivo y deriva `Hard → Soft News`
![Leakage and Expanding Backtest](assets/media_leakage_and_backtest.png)

### 2. Rescate Conformal Mondrian 90%, ROI ilustrativo y curva de presupuesto `5%–50%`
![Conformal Rescue and Media ROI](assets/media_conformal_and_roi.png)

### 3. Equidad en 7 mesas editoriales (DSA), drivers limpios y recurso editorial
![Editorial Desk Equity and Explainability](assets/media_desks_and_explain.png)

---

## Integridad Medallion SQLite (`8/8` aserciones `PASS`)

| Aserción SQL | Estado | Valor observado |
| --- | --- | --- |
| `bronze_rows_39644` | `PASS` | `39644` |
| `quarantine_scrape_errors_gt_1180` | `PASS` | `1182` |
| `silver_plus_quarantine_equals_bronze` | `PASS` | `38462+1182=39644` |
| `zero_duplicate_urls` | `PASS` | `0` |
| `chronological_train_older_than_cal` | `PASS` | `273.0>272.0` |
| `chronological_cal_older_than_test` | `PASS` | `140.0>139.0` |
| `seven_editorial_desks_populated` | `PASS` | `7` |
| `viral_threshold_3400_exact` | `PASS` | `0` |

**Digest SHA-256 oficial (`data/raw/online_news_popularity_uci332.zip`):**  
`dba2ae526f62ccef6f2f8efb53b0268319f4d0d2719bb98d88958cfe31d58a22` (`7.476.401` bytes)

---

## Reproducibilidad local, CLI (`media-ai`) y API (`FastAPI`)

```bash
python -m venv .venv
python -m pip install -e ".[dev]"

# Pipeline completo (~43 s en CPU): SQLite Medallion + 5 modelos + 4-fold backtest + 3 PNG + dossier + ledger + Studio
media-ai run

# Verificar SHA-256 del ZIP oficial, métricas, 3 PNGs, dossier y cadena SQLite SHA-256
media-ai verify-saved

# Tests (20/20 en ~1.1 s)
python -m pytest -v
```

- **CLI (`8` comandos):** `run` · `verify-saved` · `score-json` · `explain-json` · `recourse-json` · `audit-csv` · `verify-ledger` · `serve`
- **API REST (`15` endpoints):** `/health` · `/api/v1/score` · `/api/v1/explain` · `/api/v1/recourse` · `/api/v1/benchmark/summary` · `/api/v1/backtest/expanding` · `/api/v1/leakage/audit` · `/api/v1/conformal/summary` · `/api/v1/media/roi` · `/api/v1/desks/audit` · `/api/v1/ledger/verify` · `/api/v1/dossier.md` · `/api/v1/charts/{leakage,conformal,explain}.png`

---

## Licencia y atribución

- **Código y material docente:** Licencia MIT © 2026 **Alejandro Montejo de Luna**.
- **Dataset:** Fernandes, K., Vinagre, P., & Cortez, P. (2015), *Online News Popularity*, UCI Machine Learning Repository `#332` (`DOI: 10.24432/C5NS3V`).
