"""Local model client — the judgment layer.

Talks to Ollama over loopback HTTP using only the standard library, so Scanclaw
has zero third-party runtime dependencies. Every byte of inference happens on
the device; disconnect the network and this still runs (against a local Ollama).

The client is deliberately defensive: if Ollama is unreachable or the model
returns something unparseable, the caller falls back to the regex verdict rather
than letting a file through unscanned.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional


class LLMUnavailable(RuntimeError):
    """Raised when the local model cannot be reached or used."""


@dataclass
class LLMFinding:
    category: str
    confidence: float
    rationale: str  # short, value-free explanation


# The model is instructed to return ONLY locations/types, never raw values —
# this preserves the "verdict carries no raw value" guarantee even for the
# LLM pass.
SYSTEM_PROMPT = (
    "You are Scanclaw's local compliance judge running fully on-device. "
    "You inspect a document excerpt and decide whether it exposes sensitive or "
    "regulated personal data (PII/PHI/financial). "
    "CRITICAL PRIVACY RULE: never repeat, quote, or reconstruct any sensitive "
    "value you find. Report only the category and a brief, value-free reason. "
    "Respond with strict JSON only, no prose, matching this schema:\n"
    '{"sensitive": <bool>, "findings": [{"category": <string>, '
    '"confidence": <0..1 float>, "rationale": <short string, NO raw values>}]}'
)


class LocalJudge:
    def __init__(self, host: str, model: str, timeout: float = 60.0) -> None:
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout

    # -- health ------------------------------------------------------------

    def available(self) -> bool:
        try:
            self._get("/api/tags", timeout=min(self.timeout, 5.0))
            return True
        except LLMUnavailable:
            return False

    def has_model(self) -> bool:
        try:
            data = self._get("/api/tags", timeout=min(self.timeout, 5.0))
        except LLMUnavailable:
            return False
        names = {m.get("name", "") for m in data.get("models", [])}
        # Ollama tags include the :tag suffix; match with or without it.
        return any(n == self.model or n.split(":")[0] == self.model for n in names)

    # -- judgment ----------------------------------------------------------

    def judge(self, excerpt: str, categories: List[str]) -> List[LLMFinding]:
        """Ask the local model whether ``excerpt`` exposes sensitive data."""
        prompt = (
            "Categories of interest: " + ", ".join(categories) + ".\n\n"
            "Document excerpt (between <doc> tags):\n"
            "<doc>\n" + excerpt + "\n</doc>\n\n"
            "Return the JSON verdict now."
        )
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": SYSTEM_PROMPT,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0},
        }
        data = self._post("/api/generate", payload)
        raw = data.get("response", "")
        return self._parse(raw)

    @staticmethod
    def _parse(raw: str) -> List[LLMFinding]:
        raw = (raw or "").strip()
        if not raw:
            return []
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            # Some models wrap JSON in fences or stray text; salvage the object.
            start, end = raw.find("{"), raw.rfind("}")
            if start == -1 or end == -1 or end <= start:
                return []
            try:
                obj = json.loads(raw[start : end + 1])
            except json.JSONDecodeError:
                return []
        findings: List[LLMFinding] = []
        for item in obj.get("findings", []) or []:
            cat = str(item.get("category", "")).strip() or "unspecified"
            try:
                conf = float(item.get("confidence", 0.0))
            except (TypeError, ValueError):
                conf = 0.0
            rationale = str(item.get("rationale", "")).strip()[:200]
            findings.append(LLMFinding(cat, max(0.0, min(1.0, conf)), rationale))
        # If the model said sensitive=true but gave no findings, surface one.
        if not findings and obj.get("sensitive") is True:
            findings.append(LLMFinding("unspecified", 0.5, "model flagged content"))
        return findings

    # -- transport ---------------------------------------------------------

    def _get(self, path: str, timeout: Optional[float] = None) -> Dict:
        req = urllib.request.Request(self.host + path, method="GET")
        return self._send(req, timeout)

    def _post(self, path: str, payload: Dict, timeout: Optional[float] = None) -> Dict:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.host + path,
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        return self._send(req, timeout)

    def _send(self, req: urllib.request.Request, timeout: Optional[float]) -> Dict:
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMUnavailable(f"local model unreachable at {self.host}: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise LLMUnavailable(f"local model returned invalid JSON: {exc}") from exc
