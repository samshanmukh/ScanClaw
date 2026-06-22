"""End-to-end pipeline tests (regex-only, no model required)."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scanclaw.config import Config
from scanclaw.pipeline import process
from scanclaw.reader import read_file


def _config(tmp_path):
    return Config.load({
        "home": str(tmp_path),
        "watch_dir": str(tmp_path / "inbox"),
        "quarantine_dir": str(tmp_path / "quarantine"),
        "ledger_path": str(tmp_path / "ledger.jsonl"),
        "use_llm": False,
    })


def test_clean_file_is_released(tmp_path):
    cfg = _config(tmp_path)
    cfg.ensure_dirs()
    f = cfg.watch_dir / "report.csv"
    f.write_text("region,units\nNorth,1240\nSouth,980\n")
    rec = process(f, cfg)
    assert rec.decision == "clean"
    assert f.exists()  # left in place


def test_leak_file_is_quarantined(tmp_path):
    cfg = _config(tmp_path)
    cfg.ensure_dirs()
    f = cfg.watch_dir / "payroll.csv"
    f.write_text("name,ssn\nJane,123-45-6789\n")
    rec = process(f, cfg)
    assert rec.decision == "quarantined"
    assert not f.exists()                       # moved out of the inbox
    moved = cfg.quarantine_dir / "payroll.csv"
    assert moved.exists()
    sidecar = cfg.quarantine_dir / "payroll.csv.verdict.json"
    assert sidecar.exists()
    data = json.loads(sidecar.read_text())
    assert any(v["category"] == "ssn" for v in data["findings"])


def test_ledger_is_appended(tmp_path):
    cfg = _config(tmp_path)
    cfg.ensure_dirs()
    f = cfg.watch_dir / "a.csv"
    f.write_text("name,ssn\nJane,123-45-6789\n")
    process(f, cfg)
    lines = cfg.ledger_path.read_text().strip().splitlines()
    assert len(lines) == 1
    rec = json.loads(lines[0])
    assert rec["decision"] == "quarantined"


def test_ledger_carries_no_raw_value(tmp_path):
    cfg = _config(tmp_path)
    cfg.ensure_dirs()
    f = cfg.watch_dir / "a.csv"
    f.write_text("name,ssn\nJane,123-45-6789\n")
    process(f, cfg)
    assert "123-45-6789" not in cfg.ledger_path.read_text()


def test_dry_run_does_not_move(tmp_path):
    cfg = _config(tmp_path)
    cfg.dry_run = True
    cfg.ensure_dirs()
    f = cfg.watch_dir / "a.csv"
    f.write_text("name,ssn\nJane,123-45-6789\n")
    rec = process(f, cfg)
    assert rec.decision == "quarantined"
    assert f.exists()  # not actually moved


def test_csv_reader_locates_cells(tmp_path):
    cfg = _config(tmp_path)
    f = tmp_path / "p.csv"
    f.write_text("name,ssn\nJane,123-45-6789\n")
    read = read_file(f, cfg)
    labels = [s.label for s in read.segments]
    assert any("col 'ssn'" in lbl for lbl in labels)
