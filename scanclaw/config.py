"""Configuration for Scanclaw.

Resolution order (later overrides earlier):
    1. built-in defaults
    2. config file  (~/.scanclaw/config.json, or $SCANCLAW_HOME/config.json)
    3. environment variables (SCANCLAW_*)
    4. explicit kwargs / CLI flags

Everything is local. No setting points at a remote service except the Ollama
endpoint, which defaults to loopback.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------

DEFAULT_HOME = Path(os.environ.get("SCANCLAW_HOME", str(Path.home() / ".scanclaw")))

# Local model that acts as the judgment layer. The pitch targets Hermes 3 on a
# Dell GB10; any Ollama model works. Override with SCANCLAW_MODEL.
DEFAULT_MODEL = "hermes3"
DEFAULT_OLLAMA_HOST = "http://127.0.0.1:11434"

# Categories the model is asked to confirm / discover beyond the regex pass.
DEFAULT_LLM_CATEGORIES = [
    "ssn",
    "credit_card",
    "bank_account",
    "medical_record",
    "passport",
    "drivers_license",
    "person_with_health_info",
]

# Read at most this many bytes from any single file. Keeps a huge drop from
# stalling the gatekeeper; the Reader notes when content was truncated.
DEFAULT_MAX_BYTES = 5_000_000

# File extensions the Reader knows how to extract structured text from.
DEFAULT_READABLE_EXTS = [
    ".txt", ".log", ".md", ".csv", ".tsv", ".json", ".jsonl",
    ".yaml", ".yml", ".ini", ".cfg", ".env", ".xml", ".html", ".xlsx",
]


def _as_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Config:
    """Runtime configuration shared by every agent."""

    home: Path = DEFAULT_HOME
    watch_dir: Path = field(default_factory=lambda: DEFAULT_HOME / "inbox")
    quarantine_dir: Path = field(default_factory=lambda: DEFAULT_HOME / "quarantine")
    log_path: Path = field(default_factory=lambda: DEFAULT_HOME / "scanclaw.log")
    ledger_path: Path = field(default_factory=lambda: DEFAULT_HOME / "ledger.jsonl")

    # Verdict layer
    model: str = DEFAULT_MODEL
    ollama_host: str = DEFAULT_OLLAMA_HOST
    use_llm: bool = True
    llm_timeout: float = 60.0
    llm_categories: List[str] = field(default_factory=lambda: list(DEFAULT_LLM_CATEGORIES))

    # Reader limits
    max_bytes: int = DEFAULT_MAX_BYTES
    readable_exts: List[str] = field(default_factory=lambda: list(DEFAULT_READABLE_EXTS))

    # Enforcer behaviour
    poll_interval: float = 1.0  # seconds, polling fallback when watchdog absent
    settle_seconds: float = 0.5  # wait for a file to stop growing before reading
    dry_run: bool = False  # decide but never move files

    # ---- factories -------------------------------------------------------

    @classmethod
    def load(cls, overrides: Optional[Dict[str, Any]] = None) -> "Config":
        cfg = cls()
        cfg._apply_file()
        cfg._apply_env()
        if overrides:
            cfg._apply(overrides)
        cfg._normalize()
        return cfg

    # ---- internals -------------------------------------------------------

    def _config_file(self) -> Path:
        return self.home / "config.json"

    def _apply_file(self) -> None:
        path = self._config_file()
        if path.is_file():
            try:
                data = json.loads(path.read_text())
            except (json.JSONDecodeError, OSError):
                return
            self._apply(data)

    def _apply_env(self) -> None:
        env = os.environ
        mapping = {
            "SCANCLAW_WATCH_DIR": "watch_dir",
            "SCANCLAW_QUARANTINE_DIR": "quarantine_dir",
            "SCANCLAW_MODEL": "model",
            "SCANCLAW_OLLAMA_HOST": "ollama_host",
            "SCANCLAW_MAX_BYTES": "max_bytes",
            "SCANCLAW_POLL_INTERVAL": "poll_interval",
        }
        data: Dict[str, Any] = {}
        for env_key, attr in mapping.items():
            if env_key in env:
                data[attr] = env[env_key]
        if "SCANCLAW_USE_LLM" in env:
            data["use_llm"] = _as_bool(env["SCANCLAW_USE_LLM"], True)
        if "SCANCLAW_DRY_RUN" in env:
            data["dry_run"] = _as_bool(env["SCANCLAW_DRY_RUN"], False)
        self._apply(data)

    def _apply(self, data: Dict[str, Any]) -> None:
        for key, value in data.items():
            if not hasattr(self, key):
                continue
            current = getattr(self, key)
            if isinstance(current, Path):
                value = Path(value).expanduser()
            elif isinstance(current, bool):
                value = _as_bool(value, current)
            elif isinstance(current, int) and not isinstance(current, bool):
                value = int(value)
            elif isinstance(current, float):
                value = float(value)
            setattr(self, key, value)

    def _normalize(self) -> None:
        self.home = Path(self.home).expanduser()
        # If only home changed, keep derived paths anchored under it unless the
        # user set them explicitly via env/file.
        self.watch_dir = Path(self.watch_dir).expanduser()
        self.quarantine_dir = Path(self.quarantine_dir).expanduser()
        self.log_path = Path(self.log_path).expanduser()
        self.ledger_path = Path(self.ledger_path).expanduser()
        self.readable_exts = [e.lower() for e in self.readable_exts]

    # ---- persistence -----------------------------------------------------

    def ensure_dirs(self) -> None:
        for d in (self.home, self.watch_dir, self.quarantine_dir):
            d.mkdir(parents=True, exist_ok=True)

    def save(self) -> Path:
        self.home.mkdir(parents=True, exist_ok=True)
        path = self._config_file()
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n")
        return path

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        for key, value in d.items():
            if isinstance(value, Path):
                d[key] = str(value)
        return d
