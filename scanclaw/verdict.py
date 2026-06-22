"""Verdict agent — regex and a local model judge the content.

Two passes:
  1. Deterministic detectors over every segment (fast, high precision).
  2. The local model over a bounded excerpt (catches context-dependent PII the
     regex misses, e.g. a name sitting next to a diagnosis).

The result is a :class:`Verdict` that carries only violation *types* and
*locations* — never a raw value. If the model is unavailable, pass 1 still
produces a verdict; the file is never let through unscanned.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from scanclaw import detectors as det
from scanclaw.config import Config
from scanclaw.detectors import Finding
from scanclaw.llm import LLMUnavailable, LocalJudge
from scanclaw.reader import ReadResult

# How much text to hand the model in one shot.
LLM_EXCERPT_CHARS = 6000

# Severity used when the model flags something the regex pass didn't.
_LLM_SEVERITY = "medium"


@dataclass
class Verdict:
    clean: bool
    findings: List[Finding] = field(default_factory=list)
    model_used: bool = False
    model_note: str = ""
    scanned_segments: int = 0

    @property
    def categories(self) -> List[str]:
        # Deduplicated, severity-ordered for display.
        order = {"high": 0, "medium": 1, "low": 2}
        seen = {}
        for f in self.findings:
            seen.setdefault(f.category, f.severity)
        return sorted(seen, key=lambda c: (order.get(seen[c], 3), c))

    @property
    def highest_severity(self) -> Optional[str]:
        order = ["high", "medium", "low"]
        present = {f.severity for f in self.findings}
        for sev in order:
            if sev in present:
                return sev
        return None


def judge(read: ReadResult, config: Config) -> Verdict:
    if not read.readable:
        # Unreadable content can't be cleared; treat as a violation to be safe.
        return Verdict(
            clean=False,
            findings=[Finding("unreadable", "medium", 0, 0, "whole file",
                              "<unreadable>", source="reader", confidence=1.0)],
            model_note=read.note,
            scanned_segments=0,
        )

    findings: List[Finding] = []

    # ---- pass 1: deterministic detectors per segment --------------------
    for seg in read.segments:
        for f in det.scan_text(seg.text):
            # Re-anchor the finding to the segment's real location.
            findings.append(
                Finding(
                    category=f.category,
                    severity=f.severity,
                    line=seg.row or f.line,
                    column=f.column,
                    location=seg.label,
                    preview=f.preview,
                    source="regex",
                    confidence=f.confidence,
                )
            )

    # ---- pass 2: local model over an excerpt ----------------------------
    model_used = False
    model_note = ""
    if config.use_llm:
        excerpt = read.joined_text(limit=LLM_EXCERPT_CHARS)
        if excerpt.strip():
            judge_client = LocalJudge(config.ollama_host, config.model, config.llm_timeout)
            try:
                llm_findings = judge_client.judge(excerpt, config.llm_categories)
                model_used = True
                for lf in llm_findings:
                    if lf.confidence < 0.4:
                        continue
                    findings.append(
                        Finding(
                            category=lf.category,
                            severity=_LLM_SEVERITY,
                            line=0,
                            column=0,
                            location="document body",
                            preview="<flagged by local model>",
                            source="llm",
                            confidence=lf.confidence,
                        )
                    )
            except LLMUnavailable as exc:
                model_note = f"local model skipped: {exc}"
        else:
            model_note = "no text to judge"
    else:
        model_note = "llm disabled"

    return Verdict(
        clean=len(findings) == 0,
        findings=findings,
        model_used=model_used,
        model_note=model_note,
        scanned_segments=len(read.segments),
    )
