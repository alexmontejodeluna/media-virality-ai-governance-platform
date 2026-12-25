"""Medallion SQLite warehouse for UCI #332 Online News Popularity (39,644 real Mashable articles)."""

from __future__ import annotations

import csv
import hashlib
import io
import sqlite3
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

EXPECTED_ZIP_SHA256 = "dba2ae526f62ccef6f2f8efb53b0268319f4d0d2719bb98d88958cfe31d58a22"
DEFAULT_ZIP_PATH = Path("data/raw/online_news_popularity_uci332.zip")
DEFAULT_DB_PATH = Path("results/media_warehouse.sqlite")
VIRAL_THRESHOLD_SHARES = 3400

# 29 strictly Pre-Publication Clean Features
PREPUBLISH_SPECS: list[dict[str, Any]] = [
    # Structure & Media (10)
    {"col": "n_tokens_title", "group": "Structure & Media", "label_es": "Palabras en el titular", "log_transform": False},
    {"col": "n_tokens_content", "group": "Structure & Media", "label_es": "Palabras en el cuerpo", "log_transform": True},
    {"col": "n_unique_tokens", "group": "Structure & Media", "label_es": "Tasa palabras únicas", "log_transform": False},
    {"col": "n_non_stop_unique_tokens", "group": "Structure & Media", "label_es": "Únicas sin stopwords", "log_transform": False},
    {"col": "num_hrefs", "group": "Structure & Media", "label_es": "Enlaces externos", "log_transform": True},
    {"col": "num_self_hrefs", "group": "Structure & Media", "label_es": "Enlaces internos Mashable", "log_transform": True},
    {"col": "num_imgs", "group": "Structure & Media", "label_es": "Número de imágenes", "log_transform": True},
    {"col": "num_videos", "group": "Structure & Media", "label_es": "Número de vídeos", "log_transform": True},
    {"col": "average_token_length", "group": "Structure & Media", "label_es": "Longitud media palabra", "log_transform": False},
    {"col": "num_keywords", "group": "Structure & Media", "label_es": "Número de keywords", "log_transform": False},
    # NLP Sentiment & Polarity (7)
    {"col": "global_subjectivity", "group": "NLP Sentiment", "label_es": "Subjetividad global texto", "log_transform": False},
    {"col": "global_sentiment_polarity", "group": "NLP Sentiment", "label_es": "Polaridad global texto", "log_transform": False},
    {"col": "global_rate_positive_words", "group": "NLP Sentiment", "label_es": "Tasa palabras positivas", "log_transform": False},
    {"col": "global_rate_negative_words", "group": "NLP Sentiment", "label_es": "Tasa palabras negativas", "log_transform": False},
    {"col": "title_subjectivity", "group": "NLP Sentiment", "label_es": "Subjetividad titular", "log_transform": False},
    {"col": "title_sentiment_polarity", "group": "NLP Sentiment", "label_es": "Polaridad titular", "log_transform": False},
    {"col": "abs_title_sentiment_polarity", "group": "NLP Sentiment", "label_es": "Intensidad polaridad titular", "log_transform": False},
    # LDA Topic Mixture (5)
    {"col": "LDA_00", "group": "LDA Topics", "label_es": "Tópico LDA 0", "log_transform": False},
    {"col": "LDA_01", "group": "LDA Topics", "label_es": "Tópico LDA 1", "log_transform": False},
    {"col": "LDA_02", "group": "LDA Topics", "label_es": "Tópico LDA 2", "log_transform": False},
    {"col": "LDA_03", "group": "LDA Topics", "label_es": "Tópico LDA 3", "log_transform": False},
    {"col": "LDA_04", "group": "LDA Topics", "label_es": "Tópico LDA 4", "log_transform": False},
    # Editorial Desk & Schedule (7)
    {"col": "data_channel_is_lifestyle", "group": "Desk & Schedule", "label_es": "Mesa Lifestyle", "log_transform": False},
    {"col": "data_channel_is_entertainment", "group": "Desk & Schedule", "label_es": "Mesa Entertainment", "log_transform": False},
    {"col": "data_channel_is_bus", "group": "Desk & Schedule", "label_es": "Mesa Business", "log_transform": False},
    {"col": "data_channel_is_socmed", "group": "Desk & Schedule", "label_es": "Mesa Social Media", "log_transform": False},
    {"col": "data_channel_is_tech", "group": "Desk & Schedule", "label_es": "Mesa Tech", "log_transform": False},
    {"col": "data_channel_is_world", "group": "Desk & Schedule", "label_es": "Mesa World", "log_transform": False},
    {"col": "is_weekend", "group": "Desk & Schedule", "label_es": "Publicación fin de semana", "log_transform": False},
]

# 12 Retrospective Archive-Leakage Features (strictly excluded from clean Gold view!)
RETRO_LEAK_SPECS: list[dict[str, Any]] = [
    {"col": "kw_min_min", "label_es": "KW shares mín-mín (hist.)", "log_transform": True},
    {"col": "kw_max_min", "label_es": "KW shares máx-mín (hist.)", "log_transform": True},
    {"col": "kw_avg_min", "label_es": "KW shares media-mín (hist.)", "log_transform": True},
    {"col": "kw_min_max", "label_es": "KW shares mín-máx (hist.)", "log_transform": True},
    {"col": "kw_max_max", "label_es": "KW shares máx-máx (hist.)", "log_transform": True},
    {"col": "kw_avg_max", "label_es": "KW shares media-máx (hist.)", "log_transform": True},
    {"col": "kw_min_avg", "label_es": "KW shares mín-media (hist.)", "log_transform": True},
    {"col": "kw_max_avg", "label_es": "KW shares máx-media (hist.)", "log_transform": True},
    {"col": "kw_avg_avg", "label_es": "KW shares media-media (fuga)", "log_transform": True},
    {"col": "self_reference_min_shares", "label_es": "Auto-enlace mín shares (hist.)", "log_transform": True},
    {"col": "self_reference_max_shares", "label_es": "Auto-enlace máx shares (hist.)", "log_transform": True},
    {"col": "self_reference_avg_sharess", "label_es": "Auto-enlace media shares (fuga)", "log_transform": True},
]

CLEAN_COLS: list[str] = [s["col"] for s in PREPUBLISH_SPECS]
CLEAN_LABELS_ES: list[str] = [s["label_es"] for s in PREPUBLISH_SPECS]
CLEAN_GROUPS: list[str] = [s["group"] for s in PREPUBLISH_SPECS]
CLEAN_LOG_MASK: np.ndarray = np.array([bool(s["log_transform"]) for s in PREPUBLISH_SPECS], dtype=bool)

RETRO_COLS: list[str] = [s["col"] for s in RETRO_LEAK_SPECS]
RETRO_LABELS_ES: list[str] = [s["label_es"] for s in RETRO_LEAK_SPECS]
RETRO_LOG_MASK: np.ndarray = np.array([bool(s["log_transform"]) for s in RETRO_LEAK_SPECS], dtype=bool)

FULL_COLS: list[str] = CLEAN_COLS + RETRO_COLS
FULL_LABELS_ES: list[str] = CLEAN_LABELS_ES + RETRO_LABELS_ES
FULL_LOG_MASK: np.ndarray = np.concatenate([CLEAN_LOG_MASK, RETRO_LOG_MASK])

DESK_NAMES: tuple[str, ...] = ("Lifestyle", "Entertainment", "Business", "Social Media", "Tech", "World", "Other")
HARD_NEWS_DESKS: tuple[str, ...] = ("World", "Business", "Tech")
SOFT_NEWS_DESKS: tuple[str, ...] = ("Lifestyle", "Entertainment", "Social Media")


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _editorial_desk(row: list[str], idx: dict[str, int]) -> str:
    mapping = [
        ("data_channel_is_lifestyle", "Lifestyle"),
        ("data_channel_is_entertainment", "Entertainment"),
        ("data_channel_is_bus", "Business"),
        ("data_channel_is_socmed", "Social Media"),
        ("data_channel_is_tech", "Tech"),
        ("data_channel_is_world", "World"),
    ]
    for col, label in mapping:
        if float(row[idx[col]]) == 1.0:
            return label
    return "Other"


def build_warehouse(
    zip_path: Path = DEFAULT_ZIP_PATH,
    db_path: Path = DEFAULT_DB_PATH,
    verify_sha: bool = True,
) -> dict[str, Any]:
    """Ingest UCI #332 into Bronze/Silver/Gold SQLite with strict chronological splits."""
    zip_path = Path(zip_path)
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    sha = file_sha256(zip_path)
    if verify_sha and sha != EXPECTED_ZIP_SHA256:
        raise ValueError(f"UCI #332 SHA-256 mismatch: {sha} != {EXPECTED_ZIP_SHA256}")

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    feat_defs = ",\n".join(f"    {c} REAL NOT NULL" for c in FULL_COLS)
    cur.execute(
        f"""
        CREATE TABLE bronze_articles (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            timedelta REAL NOT NULL,
            editorial_desk TEXT NOT NULL,
            shares REAL NOT NULL,
            is_viral INTEGER NOT NULL,
            is_zero_token INTEGER NOT NULL,
            is_corrupt_proportion INTEGER NOT NULL,
        {feat_defs}
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE silver_quarantine_scrape_errors (
            row_id INTEGER PRIMARY KEY,
            url TEXT NOT NULL,
            timedelta REAL NOT NULL,
            reason TEXT NOT NULL
        )
        """
    )
    cur.execute(
        f"""
        CREATE TABLE silver_articles (
            row_id INTEGER PRIMARY KEY,
            url TEXT NOT NULL UNIQUE,
            timedelta REAL NOT NULL,
            editorial_desk TEXT NOT NULL,
            shares REAL NOT NULL,
            is_viral INTEGER NOT NULL,
            split TEXT NOT NULL,
        {feat_defs}
        )
        """
    )

    with zipfile.ZipFile(zip_path, "r") as zf:
        csv_name = next(i.filename for i in zf.infolist() if i.filename.endswith(".csv"))
        txt = zf.read(csv_name).decode("utf-8", errors="replace")

    reader = csv.reader(io.StringIO(txt))
    header = [h.strip() for h in next(reader)]
    idx = {h: i for i, h in enumerate(header)}

    bronze_rows: list[tuple[Any, ...]] = []
    for r in reader:
        if not r:
            continue
        url = r[idx["url"]].strip()
        td = float(r[idx["timedelta"]])
        sh = float(r[idx["shares"]])
        is_viral = 1 if sh >= VIRAL_THRESHOLD_SHARES else 0
        desk = _editorial_desk(r, idx)
        ntok = float(r[idx["n_tokens_content"]])
        nuniq = float(r[idx["n_unique_tokens"]])
        is_zero = 1 if ntok <= 0.0 else 0
        is_corrupt = 1 if (nuniq > 1.0 or nuniq < 0.0) else 0
        vals = tuple(float(r[idx[c]]) for c in FULL_COLS)
        bronze_rows.append((url, td, desk, sh, is_viral, is_zero, is_corrupt, *vals))

    ph = ",".join(["?"] * (7 + len(FULL_COLS)))
    cur.executemany(
        f"""
        INSERT INTO bronze_articles (
            url, timedelta, editorial_desk, shares, is_viral,
            is_zero_token, is_corrupt_proportion, {", ".join(FULL_COLS)}
        ) VALUES ({ph})
        """,
        bronze_rows,
    )

    # Quarantine scrape errors -> clean Silver sorted strictly oldest -> newest (timedelta DESC)
    all_b = cur.execute(
        f"""
        SELECT row_id, url, timedelta, editorial_desk, shares, is_viral,
               is_zero_token, is_corrupt_proportion, {", ".join(FULL_COLS)}
        FROM bronze_articles
        ORDER BY timedelta DESC, row_id ASC
        """
    ).fetchall()

    clean_rows: list[tuple[Any, ...]] = []
    quar_rows: list[tuple[Any, ...]] = []
    for row in all_b:
        rid, url, td, desk, sh, y, iz, ic = row[:8]
        if iz == 1 or ic == 1:
            reason = "zero_token_content" if iz == 1 else "corrupt_unique_token_proportion"
            quar_rows.append((rid, url, td, reason))
        else:
            clean_rows.append(row)

    cur.executemany(
        "INSERT INTO silver_quarantine_scrape_errors (row_id, url, timedelta, reason) VALUES (?, ?, ?, ?)",
        quar_rows,
    )

    # Strict chronological day-boundary cuts (60% train / 20% cal / 20% test)
    n_clean = len(clean_rows)
    train_cut_td = float(clean_rows[int(0.60 * n_clean)][2])
    cal_cut_td = float(clean_rows[int(0.80 * n_clean)][2])

    silver_rows: list[tuple[Any, ...]] = []
    for row in clean_rows:
        rid, url, td, desk, sh, y = row[0], row[1], float(row[2]), row[3], row[4], row[5]
        if td >= train_cut_td:
            sp = "train"
        elif td >= cal_cut_td:
            sp = "cal"
        else:
            sp = "test"
        silver_rows.append((rid, url, td, desk, sh, y, sp, *row[8:]))

    sph = ",".join(["?"] * (7 + len(FULL_COLS)))
    cur.executemany(
        f"""
        INSERT INTO silver_articles (
            row_id, url, timedelta, editorial_desk, shares, is_viral, split, {", ".join(FULL_COLS)}
        ) VALUES ({sph})
        """,
        silver_rows,
    )

    cur.execute(
        f"""
        CREATE VIEW v_gold_prepublish_clean AS
        SELECT row_id, timedelta, editorial_desk, split, shares, is_viral, {", ".join(CLEAN_COLS)}
        FROM silver_articles
        """
    )
    cur.execute(
        f"""
        CREATE VIEW v_gold_retrospective_leak AS
        SELECT row_id, timedelta, editorial_desk, split, shares, is_viral, {", ".join(FULL_COLS)}
        FROM silver_articles
        """
    )
    cur.execute(
        """
        CREATE VIEW v_gold_desk_summary AS
        SELECT editorial_desk,
               COUNT(*) AS n_articles,
               SUM(is_viral) AS n_viral,
               ROUND(100.0 * AVG(is_viral), 2) AS viral_rate_pct,
               ROUND(AVG(shares), 1) AS avg_shares
        FROM silver_articles
        GROUP BY editorial_desk
        ORDER BY n_articles DESC
        """
    )
    conn.commit()

    # 8 mandatory SQL assertions
    b_cnt = int(cur.execute("SELECT COUNT(*) FROM bronze_articles").fetchone()[0])
    q_cnt = int(cur.execute("SELECT COUNT(*) FROM silver_quarantine_scrape_errors").fetchone()[0])
    s_cnt = int(cur.execute("SELECT COUNT(*) FROM silver_articles").fetchone()[0])
    dup_urls = int(cur.execute("SELECT COUNT(*) FROM (SELECT url FROM bronze_articles GROUP BY url HAVING COUNT(*) > 1)").fetchone()[0])
    min_tr_td = float(cur.execute("SELECT MIN(timedelta) FROM silver_articles WHERE split='train'").fetchone()[0])
    max_ca_td = float(cur.execute("SELECT MAX(timedelta) FROM silver_articles WHERE split='cal'").fetchone()[0])
    min_ca_td = float(cur.execute("SELECT MIN(timedelta) FROM silver_articles WHERE split='cal'").fetchone()[0])
    max_te_td = float(cur.execute("SELECT MAX(timedelta) FROM silver_articles WHERE split='test'").fetchone()[0])
    n_desks = int(cur.execute("SELECT COUNT(DISTINCT editorial_desk) FROM silver_articles").fetchone()[0])
    viral_mismatch = int(
        cur.execute(
            f"SELECT COUNT(*) FROM bronze_articles WHERE (shares >= {VIRAL_THRESHOLD_SHARES} AND is_viral != 1) OR (shares < {VIRAL_THRESHOLD_SHARES} AND is_viral != 0)"
        ).fetchone()[0]
    )

    desk_summary = [
        {"editorial_desk": str(r[0]), "n_articles": int(r[1]), "n_viral": int(r[2]), "viral_rate_pct": float(r[3]), "avg_shares": float(r[4])}
        for r in cur.execute("SELECT * FROM v_gold_desk_summary").fetchall()
    ]
    split_counts = {
        str(r[0]): {"n": int(r[1]), "n_viral": int(r[2]), "viral_rate_pct": round(100.0 * int(r[2]) / max(int(r[1]), 1), 2)}
        for r in cur.execute("SELECT split, COUNT(*), SUM(is_viral) FROM silver_articles GROUP BY split").fetchall()
    }
    conn.close()

    sql_assertions = [
        {"assertion": "bronze_rows_39644", "passed": b_cnt == 39644, "observed": b_cnt},
        {"assertion": "quarantine_scrape_errors_gt_1180", "passed": q_cnt > 1180, "observed": q_cnt},
        {"assertion": "silver_plus_quarantine_equals_bronze", "passed": (s_cnt + q_cnt) == b_cnt, "observed": f"{s_cnt}+{q_cnt}={b_cnt}"},
        {"assertion": "zero_duplicate_urls", "passed": dup_urls == 0, "observed": dup_urls},
        {"assertion": "chronological_train_older_than_cal", "passed": min_tr_td > max_ca_td, "observed": f"{min_tr_td}>{max_ca_td}"},
        {"assertion": "chronological_cal_older_than_test", "passed": min_ca_td > max_te_td, "observed": f"{min_ca_td}>{max_te_td}"},
        {"assertion": "seven_editorial_desks_populated", "passed": n_desks == 7, "observed": n_desks},
        {"assertion": "viral_threshold_3400_exact", "passed": viral_mismatch == 0, "observed": viral_mismatch},
    ]
    if not all(a["passed"] for a in sql_assertions):
        raise RuntimeError(f"SQL assertion failure: {sql_assertions}")

    return {
        "zip_sha256": sha,
        "zip_size_bytes": int(zip_path.stat().st_size),
        "n_bronze_rows": b_cnt,
        "n_quarantined_scrape": q_cnt,
        "n_silver_clean": s_cnt,
        "viral_threshold_shares": VIRAL_THRESHOLD_SHARES,
        "train_cut_timedelta": train_cut_td,
        "cal_cut_timedelta": cal_cut_td,
        "split_counts": split_counts,
        "desk_summary": desk_summary,
        "sql_assertions": sql_assertions,
    }


def load_silver_arrays(db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        f"""
        SELECT row_id, timedelta, editorial_desk, split, shares, is_viral, {", ".join(FULL_COLS)}
        FROM silver_articles
        ORDER BY timedelta DESC, row_id ASC
        """
    ).fetchall()
    conn.close()

    n = len(rows)
    nc = len(CLEAN_COLS)
    nf = len(FULL_COLS)
    X_full = np.empty((n, nf), dtype=np.float64)
    row_id = np.empty(n, dtype=np.int64)
    timedelta = np.empty(n, dtype=np.float64)
    shares = np.empty(n, dtype=np.float64)
    y = np.empty(n, dtype=np.int64)
    desk = np.empty(n, dtype=object)
    split = np.empty(n, dtype=object)

    for i, r in enumerate(rows):
        row_id[i] = int(r[0])
        timedelta[i] = float(r[1])
        desk[i] = str(r[2])
        split[i] = str(r[3])
        shares[i] = float(r[4])
        y[i] = int(r[5])
        X_full[i, :] = [float(x) for x in r[6:]]

    return {
        "row_id": row_id,
        "timedelta": timedelta,
        "editorial_desk": desk,
        "split": split,
        "shares": shares,
        "y": y,
        "X_clean": X_full[:, :nc].copy(),
        "X_full": X_full,
    }
