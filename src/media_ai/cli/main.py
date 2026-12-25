"""8-command CLI (`media-ai`) for media-virality-ai-governance-platform."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from ..api.app import ArticlePayload, explain_article, recourse_article, score_article
from ..governance.ledger import AuditLedger
from ..pipeline import LEDGER_PATH, SAMPLE_CSV_PATH, run_full_pipeline, verify_saved_artifacts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="media-ai", description="Media Virality AI Governance CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    sub.add_parser("verify-saved")
    for n in ("score-json", "explain-json", "recourse-json"):
        p = sub.add_parser(n)
        p.add_argument("path", type=str)
    pa = sub.add_parser("audit-csv")
    pa.add_argument("--path", type=str, default=str(SAMPLE_CSV_PATH))
    sub.add_parser("verify-ledger")
    ps = sub.add_parser("serve")
    ps.add_argument("--host", default="127.0.0.1")
    ps.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    if args.cmd == "run":
        m = run_full_pipeline()
        print(json.dumps({"ok": True, "runtime_s": m["runtime_seconds"], "n_bronze": m["n_bronze_rows"], "n_silver": m["n_silver_clean"], "ledger_rows": m["sqlite_ledger_rows"], "ledger_valid": m["sqlite_ledger_valid"]}, indent=2))
        return 0
    if args.cmd == "verify-saved":
        res = verify_saved_artifacts()
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd in ("score-json", "explain-json", "recourse-json"):
        data = json.loads(Path(args.path).read_text(encoding="utf-8"))
        payload = ArticlePayload(features=data.get("features", data))
        fn = {"score-json": score_article, "explain-json": explain_article, "recourse-json": recourse_article}[args.cmd]
        print(json.dumps(fn(payload), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "audit-csv":
        with Path(args.path).open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        print(json.dumps({"rows": len(rows), "viral_count": sum(1 for r in rows if int(r["is_viral"]) == 1)}, indent=2))
        return 0
    if args.cmd == "verify-ledger":
        res = AuditLedger(LEDGER_PATH).verify()
        print(json.dumps(res, indent=2))
        return 0 if res["valid"] else 1
    if args.cmd == "serve":
        import uvicorn
        uvicorn.run("media_ai.api.app:app", host=args.host, port=args.port, reload=False)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
