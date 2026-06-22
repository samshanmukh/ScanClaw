"""Deterministic detectors — the fast first pass.

Regular expressions plus a couple of checksum validators catch the obvious,
high-confidence leaks (SSNs, credit cards, keys) without any model call. The
local model then handles the fuzzy, context-dependent cases.

Privacy rule: a :class:`Finding` records the category and *where* it was found,
plus a redacted preview that reveals shape but not value. The raw matched string
is never stored or emitted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Pattern


@dataclass(frozen=True)
class Finding:
    category: str          # e.g. "ssn", "credit_card"
    severity: str          # "high" | "medium" | "low"
    line: int              # 1-based line number within the read text
    column: int            # 1-based column of the match start
    location: str          # human label, e.g. "row 4, col 'ssn'" or "line 12"
    preview: str           # redacted, shape-only (e.g. "***-**-1234")
    source: str = "regex"  # "regex" | "llm"
    confidence: float = 1.0


# ---------------------------------------------------------------------------
# Redaction helpers — keep shape, drop value
# ---------------------------------------------------------------------------

def redact(value: str, keep_last: int = 0) -> str:
    """Replace every alphanumeric char with '*', optionally revealing a tail."""
    chars = list(value)
    n = len(chars)
    for i, ch in enumerate(chars):
        if ch.isalnum():
            if keep_last and i >= n - keep_last:
                continue
            chars[i] = "*"
    return "".join(chars)


# ---------------------------------------------------------------------------
# Checksum validators (reduce false positives)
# ---------------------------------------------------------------------------

def luhn_valid(number: str) -> bool:
    digits = [int(c) for c in number if c.isdigit()]
    if len(digits) < 12:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def ssn_plausible(match: str) -> bool:
    digits = re.sub(r"\D", "", match)
    if len(digits) != 9:
        return False
    area, group, serial = digits[:3], digits[3:5], digits[5:]
    if area in {"000", "666"} or area[0] == "9":
        return False
    if group == "00" or serial == "0000":
        return False
    return True


# ---------------------------------------------------------------------------
# Detector registry
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Detector:
    category: str
    severity: str
    pattern: Pattern
    keep_last: int = 0
    validate: Optional[Callable[[str], bool]] = None


def _c(p: str) -> Pattern:
    return re.compile(p)


DETECTORS: List[Detector] = [
    Detector(
        "ssn", "high",
        _c(r"\b\d{3}-\d{2}-\d{4}\b|\b\d{3}\s\d{2}\s\d{4}\b"),
        keep_last=4, validate=ssn_plausible,
    ),
    Detector(
        "credit_card", "high",
        _c(r"\b(?:\d[ -]?){13,19}\b"),
        keep_last=4, validate=luhn_valid,
    ),
    Detector(
        "aws_access_key", "high",
        _c(r"\b(?:AKIA|ASIA|AGPA|AIDA)[A-Z0-9]{16}\b"),
        keep_last=4,
    ),
    Detector(
        "private_key", "high",
        _c(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"),
    ),
    Detector(
        "jwt", "medium",
        _c(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    ),
    Detector(
        "api_token", "high",
        _c(r"\b(?:(?:sk|pk|rk)(?:[-_](?:live|test))?|ghp|gho|ghs|github_pat|"
           r"xox[baprs])[-_][A-Za-z0-9]{16,}\b"),
        keep_last=4,
    ),
    Detector(
        "iban", "high",
        _c(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"),
        keep_last=4,
    ),
    Detector(
        "passport", "high",
        _c(r"(?i)\bpassport(?:\s*(?:no|number|#))?\b\s*[:#-]?\s*([A-Z0-9]{6,9})\b"),
        keep_last=2,
    ),
    Detector(
        "email", "low",
        _c(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ),
    Detector(
        "phone", "low",
        _c(r"\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b"),
    ),
    Detector(
        "date_of_birth", "medium",
        _c(r"(?i)\b(?:dob|date of birth|d\.o\.b\.?)\b\s*[:#-]?\s*"
           r"\d{1,4}[/-]\d{1,2}[/-]\d{1,4}"),
    ),
]


def scan_text(text: str, detectors: Optional[List[Detector]] = None) -> List[Finding]:
    """Run every detector over multi-line ``text`` and return Findings."""
    detectors = detectors if detectors is not None else DETECTORS
    findings: List[Finding] = []
    lines = text.splitlines()
    for lineno, line in enumerate(lines, start=1):
        for det in detectors:
            for m in det.pattern.finditer(line):
                value = m.group(0)
                if det.validate and not det.validate(value):
                    continue
                col = m.start() + 1
                findings.append(
                    Finding(
                        category=det.category,
                        severity=det.severity,
                        line=lineno,
                        column=col,
                        location=f"line {lineno}, col {col}",
                        preview=redact(value, keep_last=det.keep_last),
                        source="regex",
                        confidence=1.0,
                    )
                )
    return findings
