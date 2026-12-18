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
    p_run.add_argument(
        "--generator",
        default="fhs",
        choices=["fhs", "shuffle", "iid", "stationary_bootstrap"],
        help="Mode P return generator",
    )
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

    p_init = sub.add_parser("init-config", help="generate config.json from deals/account data (VETO V-03)")
    p_init.add_argument("--deals", default=None, help="path to deals.csv")
    p_init.add_argument("--bars", default=None, help="path to bars.csv")
    p_init.add_argument("--symbol", default=None, help="symbol (default: most frequent in deals)")
    p_init.add_argument("--source", default=None, choices=["mt5_api", "file_import"], help="connector.source")
    p_init.add_argument("--balance-now", type=float, default=None, help="live account balance")
    p_init.add_argument("--schema", default=None, help="path to param_schema.json")
    p_init.add_argument("--out", required=True, help="path to write config.json")
    p_init.add_argument("--force", action="store_true", help="overwrite existing config")
    p_init.add_argument("--json", action="store_true", dest="as_json", help="print machine-readable result")

    p_frz = sub.add_parser("freeze-thresholds", help="freeze a thresholds proposal into thresholds/frozen-vN.json")
    p_frz.add_argument("--proposal", default=None, help="path to proposal JSON (default: thresholds/proposal-v1.json)")
    p_frz.add_argument("--out-dir", default=None, help="output directory (default: thresholds/)")
    p_frz.add_argument("--dry-run", action="store_true", help="show diff without writing")
    p_frz.add_argument("--new-version", action="store_true", help="write frozen-v(N+1) when target exists")
    p_frz.add_argument("--date", default=None, help="override date_utc (ISO-8601)")

    import importlib

    for modname in _OPTIONAL_COMMANDS:
        try:
            mod = importlib.import_module(modname)
        except ImportError:
            continue
        mod.add_parser(sub)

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
        if eff["engine"]["mode"] == "price":
            from mclab.pipeline_price import run_price_pipeline

            rep = run_price_pipeline(
                loaded["deals"],
                loaded["bars"],
                cfg,
                schema,
                n_paths=n_paths,
                balance_now=loaded["balance_now"],
                generator=getattr(args, "generator", "fhs"),
            )
        else:
            rep = run_ledger_pipeline(
                loaded["deals"],
                loaded["bars"],
                cfg,
                schema,
                n_paths=n_paths,
                balance_now=loaded["balance_now"],
                recorder=loaded.get("recorder"),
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
    from mclab.thresholds import load_thresholds

    rep = _load_json(args.report)
    live = _load_json(args.live)
    thr = load_thresholds()  # hash/kedaluwarsa salah => gagal keras
    if args.rules == "v0.4":
        from mclab.gate.v04 import evaluate_gate_v04

        res = evaluate_gate_v04(rep, live, rules_f=thr["values"]["gate_v04"], risk_rules=thr["values"]["gate_v03"])
    else:
        from mclab.gate.v03 import evaluate_gate

        res = evaluate_gate(rep, live, thr["values"]["gate_v03"])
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


def cmd_init_config(args) -> int:
    from mclab.config.autofill import autofill_config
    from mclab.data.source import load_inputs

    out = Path(args.out)
    if out.exists() and not args.force:
        print(f"error: {out} sudah ada (pakai --force untuk menimpa)", file=sys.stderr)
        return 1
    schema = _load_json(args.schema) if args.schema else load_schema()
    probe_cfg = {"symbol": args.symbol, "connector": {"source": args.source or "mt5_api"}}
    loaded = load_inputs(probe_cfg, deals_path=args.deals, bars_path=args.bars, balance_now=args.balance_now)
    account = offset = None
    if loaded["source"] == "mt5_api":
        from mclab.data.connectors.mt5_api import MT5Connector

        conn = MT5Connector(symbol=args.symbol or probe_cfg["symbol"])
        try:
            account = conn.account_info()
        except Exception as exc:  # akun opsional: catat, jangan tebak
            print(f"peringatan: account_info tidak tersedia: {exc}", file=sys.stderr)
        try:
            clock = conn.server_clock()
            raw = (clock["server_tick_epoch"] - clock["utc_epoch"]) / 3600.0
            offset = round(raw * 4) / 4.0
        except Exception as exc:
            print(f"peringatan: server_clock tidak tersedia: {exc}", file=sys.stderr)
    cfg, origins = autofill_config(
        schema,
        loaded["deals"],
        loaded["bars"],
        symbol=args.symbol,
        balance_now=loaded["balance_now"],
        account=account,
        server_offset_hours=offset,
        source=loaded["source"],
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    origins_path = out.with_suffix(out.suffix + ".origins.json")
    origins_path.write_text(json.dumps(origins, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.as_json:
        print(json.dumps({"config": str(out), "origins": str(origins_path), "values": origins}, ensure_ascii=False))
    else:
        print(f"config -> {out}")
        print(f"origins -> {origins_path}")
        for key, item in origins.items():
            print(f"  {key} = {item['value']!r}  <- {item['origin']}")
    return 0


def cmd_freeze_thresholds(args) -> int:
    from mclab.thresholds.freeze import freeze_thresholds

    summary = freeze_thresholds(
        args.proposal,
        args.out_dir,
        dry_run=args.dry_run,
        new_version=args.new_version,
        date_utc=args.date,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    commands = {
        "run": cmd_run,
        "validate-config": cmd_validate_config,
        "gate": cmd_gate,
        "bench": cmd_bench,
        "webui": cmd_webui,
        "init-config": cmd_init_config,
        "freeze-thresholds": cmd_freeze_thresholds,
    }
    handler = commands.get(args.command) or getattr(args, "func", None)
    if handler is None:
        print(f"error: command {args.command!r} tidak dikenal", file=sys.stderr)
        return 2
    try:
        return int(handler(args) or 0)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


_OPTIONAL_COMMANDS = (
    "mclab.tools.verify_windows",
    "mclab.tools.audit_mt5",
    "mclab.tools.reconcile",
    "mclab.validation.cli",
    "mclab.experiments.cli",
    "mclab.forecast.cli",
)


if __name__ == "__main__":
    sys.exit(main())
