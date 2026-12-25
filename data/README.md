# Dataset real: Online News Popularity (UCI ML Repository #332)

- **Fuente canónica:** Fernandes, K., Vinagre, P., & Cortez, P. (2015). *A Proactive Intelligent Decision Support System for Predicting the Popularity of Online News*, Portuguese Conference on Artificial Intelligence (EPIA 2015). UCI Machine Learning Repository `#332` (`DOI: 10.24432/C5NS3V`).
- **Archivo intacto:** `data/raw/online_news_popularity_uci332.zip` (`7.476.401` bytes)
- **SHA-256 verificado:** `dba2ae526f62ccef6f2f8efb53b0268319f4d0d2719bb98d88958cfe31d58a22`
- **Filas sintéticas:** **`0`** (`39.644` artículos reales de Mashable, `2013–2014`, `61` columnas; **`1.182` errores de scraping/parser** puestos en cuarentena — `1.181` con `n_tokens_content == 0` y `1` con `n_unique_tokens > 1` → **`38.462` artículos limpios en Silver**; `0` URLs duplicadas).
- **Variable objetivo:** `is_viral = 1` si `shares >= 3.400` (percentil 80 real).

> **Advertencia crítica de fuga retrospectiva (`kw_*` y `self_reference_*`):** Las columnas `kw_*` y `self_reference_*` resumen compartidos históricos de palabras clave y enlaces propios agregados en el momento de la captura (`2015`). Esta plataforma **separa estrictamente** los **`29` atributos pre-publicación limpios** de las **`12` columnas retrospectivas**, demostrando de forma reproducible cuánto inflan las métricas.

> **Aviso de realismo:** Mashable `2013–2014` refleja el ecosistema editorial web previo a los feeds algorítmicos actuales de vídeo corto. Los parámetros económicos de promoción pagada (`€25` boost / `€180` ingreso viral / `€15` no viral / `€8` HITL editorial) son **ilustrativos**.
