# 🛡️ Scanclaw

**Local AI compliance gatekeeper.** An always-on agent that inspects every file
the instant it lands — detecting exposed sensitive data entirely on-device, with
**zero cloud dependency**.

> Dropped a spreadsheet of SSNs into a shared folder? A payroll export saved to
> the wrong drive? Scanclaw catches it the moment it lands, before it sits
> undiscovered until an audit or a breach.

```
File → Verdict in ~seconds   •   0 cloud calls   •   on-device (Ollama)
```

## Why

The organizations that need data-loss prevention most — banks, hospitals, law
firms, defense — often **can't** use cloud DLP, because regulated data legally
can't leave the premises. Manual review only spot-checks a fraction of files.
Scanclaw is automated **and** fully local: it inspects every file as it arrives,
without external calls.

## Architecture — four cooperating agents

| # | Agent | Module | Job |
|---|-------|--------|-----|
| 01 | **Watcher** | [watcher.py](scanclaw/watcher.py) | Detects a new file the moment it appears |
| 02 | **Reader** | [reader.py](scanclaw/reader.py) | Opens it and reads every cell |
| 03 | **Verdict** | [verdict.py](scanclaw/verdict.py) | Regex + a local model judge the content |
| 04 | **Enforcer** | [enforcer.py](scanclaw/enforcer.py) | Returns it clean, or quarantines it |

**Privacy by design:** a verdict carries only the violation *type* and *location*
— never the raw value it found. See [report.py](scanclaw/report.py).

```
drop ─▶ Watcher ─▶ Reader ─▶ Verdict ─┬─ clean ─────▶ left in place
                                       └─ violation ─▶ quarantined + sidecar verdict
```

## Install

```bash
pip install -e .            # core (standard library only)
pip install -e .[all]       # + xlsx reading (openpyxl) + event-driven watch (watchdog)
```

Core has **no third-party dependencies** and talks to Ollama over loopback HTTP
using the standard library. The optional extras only add file-format and
event-watching nicety; Scanclaw degrades gracefully without them.

## Quick start

```bash
scanclaw init                       # create watched + quarantine folders
scanclaw status                     # check folders + local model reachability
scanclaw watch                      # always-on gatekeeper (Ctrl-C to stop)

# one-shot
scanclaw scan ./somefile.csv        # quarantines if it leaks
scanclaw scan ./folder --report-only --json   # decide only, machine-readable
```

Try the live demo (clean file passes, leaking file gets caught):

```bash
bash demo/run_demo.sh
```

## The local model (judgment layer)

The deterministic regex pass catches the obvious leaks (SSN, Luhn-validated
cards, AWS keys, private keys, JWTs, API tokens, IBAN, passport, email, phone,
DOB). A **local Ollama model** then catches context-dependent PII/PHI the regex
misses — e.g. a name sitting next to a diagnosis.

```bash
scanclaw scan note.txt --model hermes3        # pitch target: Hermes 3
export SCANCLAW_MODEL=llama3.1                 # or any local Ollama model
scanclaw scan note.txt --no-llm               # regex-only, fully offline
```

If Ollama is unreachable, Scanclaw still runs regex-only — **files are never let
through unscanned**.

## OpenClaw skill

Scanclaw ships as an [OpenClaw](https://github.com/runcoach/ScanClaw) skill in
[skills/scanclaw/](skills/scanclaw/SKILL.md), so the agent framework can drive it
("scan this folder", "is this file safe to share?"). Install it into your skills
directory:

```bash
ln -s "$PWD/skills/scanclaw" ~/.openclaw/plugin-skills/scanclaw
```

## Configuration

Resolution order: defaults → `~/.scanclaw/config.json` → `SCANCLAW_*` env →
CLI flags. Key env vars:

| Var | Meaning |
|-----|---------|
| `SCANCLAW_HOME` | base dir (default `~/.scanclaw`) |
| `SCANCLAW_WATCH_DIR` | folder to gatekeep |
| `SCANCLAW_QUARANTINE_DIR` | where violations go |
| `SCANCLAW_MODEL` | local Ollama model (default `hermes3`) |
| `SCANCLAW_OLLAMA_HOST` | default `http://127.0.0.1:11434` |
| `SCANCLAW_USE_LLM` | `false` to disable the model pass |

## Tests

```bash
python -m pytest tests/ -q       # or: python -m unittest discover -s tests
```

## Roadmap

Today a folder → next the file-system layer → then email & upload gateways →
full on-device DLP enforcement. *Your data never leaves the room.*

---

Built for the **Dell × NVIDIA Hackathon**. Local-first compliance enforcement on
the Dell GB10.
