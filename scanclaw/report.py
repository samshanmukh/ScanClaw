"""Privacy-safe verdict records and the append-only ledger.

A record is everything Scanclaw is allowed to remember about a file: the
decision, the violation types, and where they were — never the raw value. The
ledger is the audit trail a compliance officer reads after the fact.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from scanclaw.verdict import Verdict


@dataclass
class FindingRecord:
    category: str
    severity: str
    location: str
    preview: str       # shape-only redaction, safe to store
    source: str
    confidence: float


@dataclass
class ScanRecord:
    timestamp: str
    file: str
    sha256: str
    decision: str            # "clean" | "quarantined" | "flagged"
    filetype: str
    bytes_read: int
    scanned_segments: int
    model_used: bool
    model_note: str
    duration_ms: int
    findings: List[FindingRecord] = field(default_factory=list)
    quarantine_path: Optional[str] = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_record(
    *,
    file: Path,
    sha256: str,
    decision: str,
    verdict: Verdict,
    filetype: str,
    bytes_read: int,
    duration_ms: int,
    quarantine_path: Optional[Path] = None,
    timestamp: Optional[str] = None,
) -> ScanRecord:
    return ScanRecord(
        timestamp=timestamp or now_iso(),
        file=str(file),
        sha256=sha256,
        decision=decision,
        filetype=filetype,
        bytes_read=bytes_read,
        scanned_segments=verdict.scanned_segments,
        model_used=verdict.model_used,
        model_note=verdict.model_note,
        duration_ms=duration_ms,
        findings=[
            FindingRecord(
                category=f.category,
                severity=f.severity,
                location=f.location,
                preview=f.preview,
                source=f.source,
                confidence=round(f.confidence, 3),
            )
            for f in verdict.findings
        ],
        quarantine_path=str(quarantine_path) if quarantine_path else None,
    )


def append_ledger(ledger_path: Path, record: ScanRecord) -> None:
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("a", encoding="utf-8") as fh:
        fh.write(record.to_json() + "\n")


def read_ledger(ledger_path: Path, limit: Optional[int] = None) -> List[Dict]:
    if not ledger_path.is_file():
        return []
    lines = ledger_path.read_text(encoding="utf-8").splitlines()
    if limit:
        lines = lines[-limit:]
    out = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out
