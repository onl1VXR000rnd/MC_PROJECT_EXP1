"""CLI mclab (PRD-M1 FR-M1-21/22/24): run, validate-config, gate, bench.

Gagal selalu keluar dengan pesan dan state FAILED di journal (NFR-04);
tidak ada error yang ditelan diam-diam.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from mclab import __version__
from mclab.config import load_schema, validate_config
from mclab.report.journal import JobJournal
from mclab.report.writer import report_text_summary, write_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mclab",
        description=(
            "Monte Carlo Lab: risk estimation over MT5 deal history (research only; no trading connectivity)."
        ),
    )
    parser.add_argument("--version", action="version", version=f"mclab {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="run the Monte Carlo pipeline and write a report.json")
    p_run.add_argument("config", help="path to config.json")
    p_run.add_argument("--deals", default=None, help="path to deals.csv (opsional; default connector.source = mt5_api)")
    p_run.add_argument("--bars", default=None, help="path to bars.csv (optional; needed for floating estimate_m15)")
    p_run.add_argument("--schema", default=None, help="path to param_schema.json (default: schemas/param_schema.json)")
    p_run.add_argument("--out", required=True, help="path to output report.json")
    p_run.add_argument("--paths", type=int, default=None, help="override simulation.n_paths_total")
    p_run.add_argument(
        "--balance-now", type=float, default=None, help="live account balance for reference-capital hint"
    )
    p_run.add_argument("--journal", default=None, help="path to journal.jsonl (default: <out dir>/journal.jsonl)")

    p_val = sub.add_parser("validate-config", help="validate config.json against mc-params schema")
    p_val.add_argument("config", help="path to config.json")
    p_val.add_argument("--schema", default=None, help="path to param_schema.json")

    p_gate = sub.add_parser("gate", help="evaluate the gate decision for a report.json")
    p_gate.add_argument("report", help="path to report.json")
    p_gate.add_argument("--live", required=True, help="path to live.json (live account state)")
    p_gate.add_argument("--rules", default="v0.3", choices=["v0.3", "v0.4"], help="gate rule set (default v0.3)")

    p_bench = sub.add_parser("bench", help="run the performance benchmark suite")
    p_bench.add_argument("--quick", action="store_true", help="smaller path count for quick checks")

    p_web = sub.add_parser("webui", help="serve the local WebUI control panel on 127.0.0.1")
    p_web.add_argument("--deals", default=None, help="path to deals.csv for WebUI jobs")
    p_web.add_argument("--bars", default=None, help="path to bars.csv for WebUI jobs")
    p_web.add_argument("--port", type=int, default=None, help="port to bind (default: first free in 8008..8018)")
    p_web.add_argument("--runs", default="runs", help="directory for WebUI reports and journal (default: runs)")
    p_web.add_argument("--schema", default=None, help="path to param_schema.json (default: schemas/param_schema.json)")
    p_web.add_argument("--no-open", action="store_true", help="do not open the default browser automatically")

    return parser


def _load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cmd_run(args) -> int:
    from mclab.data.source import load_inputs
    from mclab.pipeline import run_ledger_pipeline

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cfg = _load_json(args.config)
    schema = _load_json(args.schema) if args.schema else load_schema()

    v = validate_config(cfg, schema)
    cfg_hash = symbol = eff = None
    if v["ok"]:
        eff = dict(v["effective"])
        if args.paths:
            eff["simulation"]["n_paths_total"] = args.paths
        cfg_hash, symbol = eff.get("config_hash"), eff["symbol"]

    jr = JobJournal(args.journal or (out_path.parent / "journal.jsonl"), config_hash=cfg_hash, symbol=symbol)
    try:
        if not v["ok"]:
            raise ValueError(f"config tidak valid: {json.dumps(v['errors'])}")
        loaded = load_inputs(eff, deals_path=args.deals, bars_path=args.bars, balance_now=args.balance_now)
        n_paths = args.paths or eff["simulation"]["n_paths_total"]
        rep = run_ledger_pipeline(
            loaded["deals"],
            loaded["bars"],
            cfg,
            schema,
            n_paths=n_paths,
            balance_now=loaded["balance_now"],
        )
        write_report(rep, out_path)
        print(report_text_summary(rep))
        jr.done(msg=f"report -> {out_path}")
        return 0
    except BaseException as exc:
        jr.failed(f"{type(exc).__name__}: {exc}")
        raise


def cmd_validate_config(args) -> int:
    cfg = _load_json(args.config)
    schema = _load_json(args.schema) if args.schema else load_schema()
    v = validate_config(cfg, schema)
    print(json.dumps({"ok": v["ok"], "errors": v["errors"], "warnings": v["warnings"]}, ensure_ascii=False, indent=2))
    if not v["ok"]:
        print("error: config tidak valid", file=sys.stderr)
        return 1
    return 0


def cmd_gate(args) -> int:
    rep = _load_json(args.report)
    live = _load_json(args.live)
    if args.rules == "v0.4":
        from mclab.gate.v04 import evaluate_gate_v04

        res = evaluate_gate_v04(rep, live)
    else:
        from mclab.gate.v03 import evaluate_gate

        res = evaluate_gate(rep, live)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_bench(args) -> int:
    from mclab.tools.bench import run_bench

    run_bench(quick=args.quick)
    return 0


def cmd_webui(args) -> int:
    from mclab.webui.server import run_webui

    schema = _load_json(args.schema) if args.schema else load_schema()
    run_webui(
        schema,
        deals_path=args.deals,
        bars_path=args.bars,
        port=args.port,
        runs_dir=args.runs,
        open_browser=not args.no_open,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    commands = {
        "run": cmd_run,
        "validate-config": cmd_validate_config,
        "gate": cmd_gate,
        "bench": cmd_bench,
        "webui": cmd_webui,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
