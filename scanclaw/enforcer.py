"""Enforcer agent — returns a file clean, or quarantines it.

Clean files are left exactly where they landed. Violating files are *moved*
(not copied) into the quarantine directory so the exposure stops spreading, with
a sidecar `.verdict.json` recording why — types and locations only. Nothing ever
leaves the box.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from scanclaw.config import Config
from scanclaw.report import ScanRecord


def quarantine(file: Path, record: ScanRecord, config: Config) -> Path:
    """Move ``file`` into quarantine and drop a privacy-safe sidecar."""
    config.quarantine_dir.mkdir(parents=True, exist_ok=True)
    dest = _unique_dest(config.quarantine_dir / file.name)

    if config.dry_run:
        return dest  # decided, but nothing moved

    shutil.move(str(file), str(dest))
    record.quarantine_path = str(dest)

    sidecar = dest.with_suffix(dest.suffix + ".verdict.json")
    sidecar.write_text(json.dumps(asdict(record), ensure_ascii=False, indent=2))
    return dest


def release(file: Path, config: Config) -> Path:
    """A clean file stays put. Returned for symmetry / logging."""
    return file


def restore(name: str, config: Config, dest_dir: Optional[Path] = None) -> Path:
    """Move a quarantined file back out (compliance officer override)."""
    src = config.quarantine_dir / name
    if not src.is_file():
        raise FileNotFoundError(f"no quarantined file named '{name}'")
    target_dir = dest_dir or config.watch_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = _unique_dest(target_dir / name)
    shutil.move(str(src), str(dest))
    sidecar = src.with_suffix(src.suffix + ".verdict.json")
    if sidecar.is_file():
        sidecar.unlink()
    return dest


def _unique_dest(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    i = 1
    while True:
        candidate = path.with_name(f"{stem}.{i}{suffix}")
        if not candidate.exists():
            return candidate
        i += 1
