# Arquitectura Medallion SQLite (`media-virality-ai-governance-platform`)

```text
UCI #332 ZIP (7.48 MB, SHA-256 verificado, 0 filas sintéticas)
   ▼
[BRONZE] bronze_articles (39.644 artículos reales Mashable, 61 columnas)
   ├── Etiqueta real is_viral = (shares >= 3.400) [percentil 80]
   ├── Detección de n_tokens_content == 0 (1.181) y n_unique_tokens > 1 (1)
   ▼
   ├──► [QUARANTINE] silver_quarantine_scrape_errors (1.182 filas corruptas)
   └──► [SILVER] silver_articles (38.462 artículos limpios, orden timedelta DESC)
           └── Split cronológico estricto por día (60% train / 20% cal / 20% test)
   ▼
[GOLD VIEWS]
   ├── v_gold_prepublish_clean     (29 atributos pre-publicación — SIN kw_*)
   ├── v_gold_retrospective_leak   (29 + 12 agregados retrospectivos de 2015)
   └── v_gold_desk_summary         (agregado de las 7 mesas editoriales)
```
