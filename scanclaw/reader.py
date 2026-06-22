"""Reader agent — opens a file and reads every cell.

Produces a list of located *segments*: (label, text) pairs where the label is a
human-meaningful position ("row 4, col 'ssn'" for spreadsheets, "line 12" for
text). The Verdict agent scans each segment, so every finding can name exactly
where the exposure sits — without the Reader ever needing to understand what is
sensitive.

Formats: csv/tsv, json/jsonl, xlsx (if openpyxl present), and any UTF-8/Latin-1
text. Unknown or binary files are reported as unreadable so the Enforcer can
decide policy rather than letting them through silently.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from scanclaw.config import Config


@dataclass
class Segment:
    label: str   # where this text lives, e.g. "row 4, col 'ssn'"
    text: str    # the cell / line content
    row: Optional[int] = None
    col: Optional[str] = None


@dataclass
class ReadResult:
    path: Path
    filetype: str
    segments: List[Segment] = field(default_factory=list)
    bytes_read: int = 0
    truncated: bool = False
    readable: bool = True
    note: str = ""

    def joined_text(self, limit: Optional[int] = None) -> str:
        """Flatten segments into one text blob (for the LLM excerpt)."""
        parts = []
        total = 0
        for seg in self.segments:
            chunk = f"[{seg.label}] {seg.text}" if seg.col else seg.text
            parts.append(chunk)
            total += len(chunk)
            if limit and total >= limit:
                break
        out = "\n".join(parts)
        return out[:limit] if limit else out


def read_file(path: Path, config: Config) -> ReadResult:
    path = Path(path)
    ext = path.suffix.lower()
    try:
        size = path.stat().st_size
    except OSError as exc:
        return ReadResult(path, "missing", readable=False, note=str(exc))

    if ext not in config.readable_exts:
        # Try to read as text anyway if it looks textual; else mark unreadable.
        if _looks_binary(path):
            return ReadResult(
                path, "binary", readable=False,
                note=f"unsupported/binary type '{ext or 'none'}'",
            )

    raw, truncated = _read_bytes(path, config.max_bytes)
    bytes_read = len(raw)

    if ext == ".xlsx":
        result = _read_xlsx(path, config)
        result.bytes_read = bytes_read
        result.truncated = truncated or result.truncated
        return result

    text = _decode(raw)
    if text is None:
        return ReadResult(
            path, "binary", bytes_read=bytes_read, readable=False,
            note="could not decode as text",
        )

    if ext in (".csv", ".tsv"):
        segs = _read_delimited(text, delimiter="\t" if ext == ".tsv" else ",")
        ftype = "tsv" if ext == ".tsv" else "csv"
    elif ext in (".json", ".jsonl"):
        segs = _read_json(text, jsonl=ext == ".jsonl")
        ftype = "json"
    else:
        segs = _read_lines(text)
        ftype = "text"

    return ReadResult(
        path, ftype, segments=segs, bytes_read=bytes_read, truncated=truncated,
    )


# ---------------------------------------------------------------------------
# Format readers
# ---------------------------------------------------------------------------

def _read_lines(text: str) -> List[Segment]:
    segs = []
    for i, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            segs.append(Segment(label=f"line {i}", text=line, row=i))
    return segs


def _read_delimited(text: str, delimiter: str) -> List[Segment]:
    segs: List[Segment] = []
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = list(reader)
    if not rows:
        return segs
    header = rows[0]
    has_header = _looks_like_header(header)
    start = 1 if has_header else 0
    for r_idx, row in enumerate(rows[start:], start=1):
        for c_idx, cell in enumerate(row):
            cell = (cell or "").strip()
            if not cell:
                continue
            if has_header and c_idx < len(header):
                col_name = header[c_idx].strip() or f"col{c_idx + 1}"
            else:
                col_name = f"col{c_idx + 1}"
            segs.append(
                Segment(
                    label=f"row {r_idx}, col '{col_name}'",
                    text=cell, row=r_idx, col=col_name,
                )
            )
    return segs


def _read_json(text: str, jsonl: bool) -> List[Segment]:
    segs: List[Segment] = []

    def walk(node, path: str):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]")
        else:
            val = str(node)
            if val.strip():
                segs.append(Segment(label=f"field '{path}'", text=val, col=path))

    if jsonl:
        for i, line in enumerate(text.splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            try:
                walk(json.loads(line), f"line{i}")
            except json.JSONDecodeError:
                segs.append(Segment(label=f"line {i}", text=line, row=i))
    else:
        try:
            walk(json.loads(text), "")
        except json.JSONDecodeError:
            # Not valid JSON; fall back to line scanning.
            return _read_lines(text)
    return segs


def _read_xlsx(path: Path, config: Config) -> ReadResult:
    try:
        import openpyxl  # type: ignore
    except ImportError:
        return ReadResult(
            path, "xlsx", readable=False,
            note="openpyxl not installed; run `pip install scanclaw[xlsx]`",
        )
    segs: List[Segment] = []
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises many error types
        return ReadResult(path, "xlsx", readable=False, note=f"xlsx read failed: {exc}")
    for ws in wb.worksheets:
        rows = ws.iter_rows(values_only=True)
        header = next(rows, None)
        headers = [str(h).strip() if h is not None else "" for h in (header or [])]
        for r_idx, row in enumerate(rows, start=1):
            for c_idx, cell in enumerate(row):
                if cell is None:
                    continue
                val = str(cell).strip()
                if not val:
                    continue
                col_name = headers[c_idx] if c_idx < len(headers) and headers[c_idx] else f"col{c_idx + 1}"
                sheet = ws.title
                segs.append(
                    Segment(
                        label=f"sheet '{sheet}', row {r_idx}, col '{col_name}'",
                        text=val, row=r_idx, col=col_name,
                    )
                )
    wb.close()
    return ReadResult(path, "xlsx", segments=segs)


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def _read_bytes(path: Path, max_bytes: int) -> tuple[bytes, bool]:
    with path.open("rb") as fh:
        raw = fh.read(max_bytes + 1)
    if len(raw) > max_bytes:
        return raw[:max_bytes], True
    return raw, False


def _decode(raw: bytes) -> Optional[str]:
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def _looks_binary(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            chunk = fh.read(2048)
    except OSError:
        return True
    if b"\x00" in chunk:
        return True
    # High ratio of non-text bytes => binary.
    if not chunk:
        return False
    text_chars = sum(1 for b in chunk if 9 <= b <= 13 or 32 <= b <= 126 or b >= 128)
    return text_chars / len(chunk) < 0.7


def _looks_like_header(row: List[str]) -> bool:
    """Heuristic: header cells are short, non-numeric labels."""
    if not row:
        return False
    non_numeric = 0
    for cell in row:
        cell = (cell or "").strip()
        if not cell:
            continue
        try:
            float(cell.replace(",", ""))
        except ValueError:
            non_numeric += 1
    return non_numeric >= max(1, len(row) // 2)
