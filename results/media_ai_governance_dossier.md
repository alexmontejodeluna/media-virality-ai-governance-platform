# Dossier de Gobernanza · IA Editorial, Fuga Retrospectiva y Amplificación Algorítmica (DSA)

**Sistema:** Media Virality AI Governance Platform (`media-virality-ai-governance-platform`)  
**Autor / Firma técnica:** Alejandro Montejo de Luna  
**Dataset real:** UCI #332 Online News Popularity (`39,644` artículos reales de Mashable, `38,462` limpios tras poner en cuarentena `1182` errores de scraping, **0 filas sintéticas**).

> **Aviso metodológico:** Mashable `2013–2014` precede a los feeds modernos de vídeo corto. Las columnas `kw_*` y `self_reference_*` contienen agregados retrospectivos capturados en 2015 (**fuga no desplegable en pre-publicación**). Los costes/ingresos de promoción pagada (`€25` boost / `€180` viral / `€15` no viral / `€8` HITL) son **ilustrativos**.

## 1. Integridad Medallion SQLite (8 aserciones SQL)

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

## 2. Escalera de modelos en test cronológico

| Modelo | ROC-AUC | PR-AUC | Brier | ECE | Recall | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Regla Clickbait / Sentimiento | `0.5523` | `0.1919` | `0.1379` | `0.0553` | `24.2%` | `19.4%` |
| IRLS L2 (29 pre-pub limpios) | `0.6701` | `0.2832` | `0.1286` | `0.0181` | `30.9%` | `12.4%` |
| GBT d=3 (29 pre-pub limpios) | `0.6845` | `0.2914` | `0.1276` | `0.0199` | `31.5%` | `12.2%` |
| IRLS L2 (+12 kw_* fuga) | `0.7130` | `0.3261` | `0.1243` | `0.0160` | `33.1%` | `11.5%` |
| GBT d=3 (+12 kw_* fuga) | `0.7316` | `0.3437` | `0.1220` | `0.0082` | `41.1%` | `13.6%` |

## 3. Conformal 90% (Marginal vs Mondrian)

- **Marginal:** global `90.7%` · no viral `100.0%` · viral `y=1` **`42.6%`**.
- **Mondrian:** global `92.4%` · no viral `93.1%` · viral `y=1` **`88.5%`** (`+45.9 pp`) · HITL editorial `62.0%` (`0` vacíos).

## 4. ROI ilustrativo de promoción pagada (test cronológico)

| Estrategia | Boost auto | HITL | Precisión | Beneficio neto (€) | vs Aleatorio |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aleatorio (20%) | `1531` | `0` | `16.1%` | `€25,280` | `€+0` |
| Regla Clickbait Top-20% | `1531` | `0` | `19.5%` | `€34,025` | `€+8,745` |
| IRLS limpio Top-20% | `1531` | `0` | `30.4%` | `€61,415` | `€+36,135` |
| GBT limpio Top-20% | `1531` | `0` | `30.8%` | `€62,405` | `€+37,125` |
| Mondrian 90% + HITL | `683` | `4748` | `33.4%` | `€58,020` | `€+32,740` |
| Fuga kw_* Top-20% (irreal) | `1531` | `0` | `35.5%` | `€74,450` | `€+49,170` |

## 5. Equidad por mesa editorial (7 mesas), deriva y trazabilidad

- **Antes mitigación:** `ΔFPR = 57.42 pp` (`FAIL`), `ΔSel = 60.16 pp`, recall `31.5%`.
- **Después Equal-FPR:** `ΔFPR = 6.55 pp` (`REVIEW_REQUIRED`), recall `30.6%`.
- **Deriva `Hard → Soft News` (`n=7496`):** ROC `0.5733`, ECE `0.0411` → Platt `0.0198` (`-51.8%`).
- **Ledger SQLite SHA-256:** `valid = True` · `65` eventos · `head = d41de680ae4825c484cbe95f...`

---
*Generado automáticamente por `media-ai run` · Código MIT © 2026 Alejandro Montejo de Luna*
