"""Pipeline — wires the four agents together for a single file.

    Reader -> Verdict -> Enforcer  (+ privacy-safe ledger entry)

The Watcher calls :func:`process` whenever a file lands; the CLI's `scan`
command calls it directly. Returns the :class:`ScanRecord` describing the
decision.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Optional

from scanclaw import enforcer, report
from scanclaw.config import Config
from scanclaw.reader import read_file
from scanclaw.report import ScanRecord
from scanclaw.verdict import judge


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
    except OSError:
        return ""
    return h.hexdigest()


def process(path: Path, config: Config, enforce: bool = True) -> ScanRecord:
    """Run the full pipeline on one file and (optionally) enforce the verdict."""
    path = Path(path)
    started = time.monotonic()

    digest = sha256_of(path)
    read = read_file(path, config)
    verdict = judge(read, config)
    duration_ms = int((time.monotonic() - started) * 1000)

    decision = "clean" if verdict.clean else "quarantined"
    if not enforce and not verdict.clean:
        decision = "flagged"

    quarantine_path: Optional[Path] = None
    record = report.build_record(
        file=path,
        sha256=digest,
        decision=decision,
        verdict=verdict,
        filetype=read.filetype,
        bytes_read=read.bytes_read,
        duration_ms=duration_ms,
    )

    if not verdict.clean and enforce:
        quarantine_path = enforcer.quarantine(path, record, config)
        record.quarantine_path = str(quarantine_path)

    report.append_ledger(config.ledger_path, record)
    return record
