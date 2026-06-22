"""Scanclaw command-line interface.

This is the surface the OpenClaw skill drives. Commands:

    scanclaw init        configure the watched + quarantine folders
    scanclaw watch       always-on: gatekeep the watched folder
    scanclaw scan PATH   one-shot scan of a file or directory
    scanclaw status      health + recent verdicts
    scanclaw quarantine  list / restore quarantined files
    scanclaw ledger      print the audit trail

Every command supports `--json` for machine-readable output (the skill uses
this), and decisions never include raw sensitive values.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from scanclaw import __version__
from scanclaw.config import Config
from scanclaw.llm import LocalJudge
from scanclaw.pipeline import process
from scanclaw.report import ScanRecord, asdict, read_ledger

# ---------------------------------------------------------------------------
# Pretty output
# ---------------------------------------------------------------------------

GREEN, RED, YELLOW, DIM, BOLD, RESET = (
    "\033[92m", "\033[91m", "\033[93m", "\033[2m", "\033[1m", "\033[0m"
)


def _color(enabled: bool):
    if enabled:
        return GREEN, RED, YELLOW, DIM, BOLD, RESET
    return ("", "", "", "", "", "")


def _emit_record(rec: ScanRecord, use_json: bool, color: bool) -> None:
    if use_json:
        print(json.dumps(asdict(rec), ensure_ascii=False))
        return
    g, r, y, d, b, x = _color(color)
    name = Path(rec.file).name
    if rec.decision == "clean":
        print(f"{g}✓ CLEAN{x}  {b}{name}{x}  {d}({rec.scanned_segments} segments, {rec.duration_ms}ms){x}")
    else:
        head = "QUARANTINED" if rec.decision == "quarantined" else "FLAGGED"
        col = r if rec.decision == "quarantined" else y
        cats = ", ".join(sorted({f.category for f in rec.findings}))
        print(f"{col}✗ {head}{x}  {b}{name}{x}  {d}({rec.duration_ms}ms){x}")
        print(f"    violations: {col}{cats}{x}")
        for f in rec.findings[:12]:
            print(f"      {d}-{x} {f.category} @ {f.location}  {d}{f.preview}{x}")
        if len(rec.findings) > 12:
            print(f"      {d}... and {len(rec.findings) - 12} more{x}")
        if rec.quarantine_path:
            print(f"    {d}-> {rec.quarantine_path}{x}")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_init(args: argparse.Namespace) -> int:
    overrides = {}
    if args.watch_dir:
        overrides["watch_dir"] = args.watch_dir
    if args.quarantine_dir:
        overrides["quarantine_dir"] = args.quarantine_dir
    if args.model:
        overrides["model"] = args.model
    cfg = Config.load(overrides)
    cfg.ensure_dirs()
    path = cfg.save()
    if args.json:
        print(json.dumps({"config": cfg.to_dict(), "saved_to": str(path)}, indent=2))
    else:
        print(f"Scanclaw configured. Settings: {path}")
        print(f"  watched folder : {cfg.watch_dir}")
        print(f"  quarantine     : {cfg.quarantine_dir}")
        print(f"  local model    : {cfg.model} via {cfg.ollama_host}")
        print("\nStart the gatekeeper with:  scanclaw watch")
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    from scanclaw.watcher import watch  # local import: optional watchdog

    cfg = _load(args)
    cfg.ensure_dirs()
    color = sys.stdout.isatty() and not args.json
    g, r, y, d, b, x = _color(color)
    if not args.json:
        print(f"{b}Scanclaw{x} {d}v{__version__}{x} — gatekeeping {b}{cfg.watch_dir}{x}")
        print(f"  quarantine -> {cfg.quarantine_dir}")
        print(f"  model      -> {cfg.model} ({'on' if cfg.use_llm else 'regex-only'})")
        print(f"{d}  watching... (Ctrl-C to stop){x}\n")

    def sink(rec: ScanRecord) -> None:
        _emit_record(rec, args.json, color)

    watch(cfg, sink=sink, once=args.once)
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    cfg = _load(args)
    color = sys.stdout.isatty() and not args.json
    targets = _expand_targets([Path(p) for p in args.paths], cfg)
    if not targets:
        print("no files to scan", file=sys.stderr)
        return 1
    enforce = not args.report_only
    records: List[ScanRecord] = []
    for path in targets:
        rec = process(path, cfg, enforce=enforce)
        records.append(rec)
        if not args.json:
            _emit_record(rec, False, color)
    if args.json:
        print(json.dumps([asdict(r) for r in records], ensure_ascii=False, indent=2))
    violations = sum(1 for r in records if r.decision != "clean")
    if not args.json:
        g, r, y, d, b, x = _color(color)
        print(f"\n{b}{len(records)}{x} scanned, "
              f"{(r if violations else g)}{violations}{x} with violations")
    return 2 if violations else 0


def cmd_status(args: argparse.Namespace) -> int:
    cfg = _load(args)
    judge = LocalJudge(cfg.ollama_host, cfg.model, cfg.llm_timeout)
    model_up = judge.available()
    has_model = judge.has_model() if model_up else False
    recent = read_ledger(cfg.ledger_path, limit=args.limit)
    total = len(read_ledger(cfg.ledger_path))
    quarantined = sum(1 for r in read_ledger(cfg.ledger_path) if r.get("decision") == "quarantined")

    if args.json:
        print(json.dumps({
            "version": __version__,
            "watch_dir": str(cfg.watch_dir),
            "quarantine_dir": str(cfg.quarantine_dir),
            "model": cfg.model,
            "ollama_host": cfg.ollama_host,
            "ollama_reachable": model_up,
            "model_present": has_model,
            "use_llm": cfg.use_llm,
            "total_scanned": total,
            "total_quarantined": quarantined,
            "recent": recent,
        }, indent=2))
        return 0

    color = sys.stdout.isatty()
    g, r, y, d, b, x = _color(color)
    print(f"{b}Scanclaw v{__version__}{x}")
    print(f"  watched folder   : {cfg.watch_dir}")
    print(f"  quarantine       : {cfg.quarantine_dir}")
    ok = f"{g}reachable{x}" if model_up else f"{r}unreachable (regex-only){x}"
    print(f"  ollama           : {ok}  {d}{cfg.ollama_host}{x}")
    mp = f"{g}present{x}" if has_model else f"{y}missing{x}"
    print(f"  model '{cfg.model}'    : {mp}")
    print(f"  scanned total    : {total}")
    print(f"  quarantined      : {(r if quarantined else g)}{quarantined}{x}")
    if recent:
        print(f"\n{b}recent verdicts:{x}")
        for rec in recent:
            mark = f"{g}clean{x}" if rec.get("decision") == "clean" else f"{r}{rec.get('decision')}{x}"
            cats = ", ".join(sorted({f["category"] for f in rec.get("findings", [])})) or "-"
            print(f"  {mark:>20}  {Path(rec.get('file','')).name}  {d}{cats}{x}")
    return 0


def cmd_quarantine(args: argparse.Namespace) -> int:
    from scanclaw import enforcer

    cfg = _load(args)
    if args.action == "list":
        items = []
        if cfg.quarantine_dir.is_dir():
            for p in sorted(cfg.quarantine_dir.iterdir()):
                if p.is_file() and not p.name.endswith(".verdict.json"):
                    sidecar = p.with_suffix(p.suffix + ".verdict.json")
                    verdict = json.loads(sidecar.read_text()) if sidecar.is_file() else {}
                    items.append({
                        "name": p.name,
                        "cats": sorted({f["category"] for f in verdict.get("findings", [])}),
                        "at": verdict.get("timestamp", ""),
                    })
        if args.json:
            print(json.dumps(items, indent=2))
        elif not items:
            print("quarantine is empty")
        else:
            for it in items:
                print(f"  {it['name']}  [{', '.join(it['cats'])}]  {it['at']}")
        return 0

    if args.action == "restore":
        if not args.name:
            print("restore requires a file name", file=sys.stderr)
            return 1
        dest = enforcer.restore(args.name, cfg, Path(args.to) if args.to else None)
        out = {"restored": args.name, "to": str(dest)}
        print(json.dumps(out) if args.json else f"restored -> {dest}")
        return 0
    return 1


def cmd_ledger(args: argparse.Namespace) -> int:
    cfg = _load(args)
    records = read_ledger(cfg.ledger_path, limit=args.limit)
    if args.json:
        print(json.dumps(records, indent=2))
    else:
        for rec in records:
            print(rec.get("timestamp", ""), rec.get("decision", ""),
                  Path(rec.get("file", "")).name,
                  ",".join(sorted({f["category"] for f in rec.get("findings", [])})))
    return 0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load(args: argparse.Namespace) -> Config:
    overrides = {}
    if getattr(args, "watch_dir", None):
        overrides["watch_dir"] = args.watch_dir
    if getattr(args, "quarantine_dir", None):
        overrides["quarantine_dir"] = args.quarantine_dir
    if getattr(args, "model", None):
        overrides["model"] = args.model
    if getattr(args, "no_llm", False):
        overrides["use_llm"] = False
    if getattr(args, "dry_run", False):
        overrides["dry_run"] = True
    return Config.load(overrides)


def _expand_targets(paths: List[Path], cfg: Config) -> List[Path]:
    out: List[Path] = []
    for p in paths:
        if p.is_dir():
            out.extend(sorted(f for f in p.rglob("*") if f.is_file()))
        elif p.is_file():
            out.append(p)
    return out


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="scanclaw",
        description="Local AI compliance gatekeeper — detect exposed sensitive "
                    "data on-device, with zero cloud dependency.",
    )
    p.add_argument("--version", action="version", version=f"scanclaw {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--watch-dir", dest="watch_dir")
        sp.add_argument("--quarantine-dir", dest="quarantine_dir")
        sp.add_argument("--model")
        sp.add_argument("--no-llm", action="store_true", help="regex-only verdict")
        sp.add_argument("--json", action="store_true", help="machine-readable output")

    sp = sub.add_parser("init", help="configure folders + model")
    common(sp)
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser("watch", help="always-on: gatekeep the watched folder")
    common(sp)
    sp.add_argument("--once", action="store_true", help="drain existing files then exit")
    sp.set_defaults(func=cmd_watch)

    sp = sub.add_parser("scan", help="one-shot scan of file(s) or folder(s)")
    common(sp)
    sp.add_argument("paths", nargs="+")
    sp.add_argument("--report-only", action="store_true",
                    help="decide but do not quarantine")
    sp.add_argument("--dry-run", action="store_true",
                    help="quarantine decision without moving files")
    sp.set_defaults(func=cmd_scan)

    sp = sub.add_parser("status", help="health + recent verdicts")
    common(sp)
    sp.add_argument("--limit", type=int, default=10)
    sp.set_defaults(func=cmd_status)

    sp = sub.add_parser("quarantine", help="list or restore quarantined files")
    common(sp)
    sp.add_argument("action", choices=["list", "restore"])
    sp.add_argument("name", nargs="?")
    sp.add_argument("--to", help="restore destination dir")
    sp.set_defaults(func=cmd_quarantine)

    sp = sub.add_parser("ledger", help="print the audit trail")
    common(sp)
    sp.add_argument("--limit", type=int, default=50)
    sp.set_defaults(func=cmd_ledger)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
