# Guía docente · IA para Medios, Marketing Digital y Gobernanza Algorítmica (16 horas)

**Nivel:** Escuela de negocios / Máster Marketing & Analytics · Formación ejecutiva · FP Superior en IA y Big Data (`Módulos 5072 y 5075`).  
**Dataset:** UCI #332 Online News Popularity (`39.644` artículos reales de Mashable, **0 filas sintéticas**).

| Sesión | Duración | Objetivo | Artefacto |
| --- | ---: | --- | --- |
| **1. Pipeline editorial Medallion** | `2.5 h` | Limpiar `1.182` errores de scraping y asegurar split cronológico estricto por `timedelta` | `docs/arquitectura_medallion_media.md` |
| **2. El mito del clickbait y fuga `kw_*`** | `3 h` | Contrastar regla de subjetividad vs ML limpio vs fuga retrospectiva `kw_*` | Studio pestañas **1–2** |
| **3. Espejismo aleatorio y deriva** | `2.5 h` | Comparar split aleatorio vs cronológico, backtest 4-fold y deriva `Hard → Soft News` | `media-ai run` |
| **4. Conformal Mondrian y ROI B2B** | `3 h` | Rescatar cobertura de virales (`y=1`) y optimizar presupuesto pagado `5%–50%` | Studio pestaña **3** |
| **5. Amplificación en 7 mesas (DSA)** | `2.5 h` | Auditar `ΔFPR` y `ΔSelection` por mesa editorial y mitigación `Equal-FPR` | Studio pestaña **4** |
| **6. Explicabilidad y micro-defensa** | `2.5 h` | Explicar log-odds, palancas editoriales pre-publicación y dossier DSA | Studio pestañas **5–7** |
