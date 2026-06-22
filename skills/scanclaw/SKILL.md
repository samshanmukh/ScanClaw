---
name: scanclaw
description: "Local AI compliance gatekeeper — watch a folder, scan files for exposed PII/PHI/financial data and secrets on-device, quarantine violations. Use for DLP, GDPR/HIPAA leak checks, secret scanning."
homepage: https://github.com/runcoach/ScanClaw
metadata:
  {
    "openclaw":
      {
        "emoji": "🛡️",
        "requires": { "bins": ["scanclaw"] },
        "install":
          [
            {
              "id": "pipx",
              "kind": "shell",
              "command": "pipx install /Users/sam/Documents/GitHub/ScanClaw",
              "bins": ["scanclaw"],
              "label": "Install scanclaw (pipx)",
            },
            {
              "id": "pip",
              "kind": "shell",
              "command": "pip install /Users/sam/Documents/GitHub/ScanClaw",
              "bins": ["scanclaw"],
              "label": "Install scanclaw (pip)",
            },
          ],
      },
  }
---

# Scanclaw

Always-on compliance gatekeeper that inspects every file the instant it lands and
detects exposed sensitive data — **entirely on-device, zero cloud calls**. Four
cooperating agents: Watcher → Reader → Verdict → Enforcer. Clean files are
returned untouched; violations are quarantined.

**Privacy by design:** a verdict carries only the violation *type* and *location*
— never the raw value. Safe to print, log, and relay.

## When to use

- Gatekeep a shared/drop folder so leaked PII never sits undiscovered.
- One-shot scan a file/folder before sharing it (SSNs, cards, keys, PHI).
- Audit what was quarantined and why.

## Setup (once)

```bash
scanclaw init                       # creates watched + quarantine folders, saves config
scanclaw init --watch-dir ~/Drop --quarantine-dir ~/Quarantine --model hermes3
scanclaw status                     # check folders + local model reachability
```

The judgment layer is a local Ollama model (pitch target: Hermes 3 on a Dell
GB10). Set with `--model` or `SCANCLAW_MODEL`. If Ollama is unreachable, Scanclaw
still runs **regex-only** — files are never let through unscanned.

## Core commands

```bash
scanclaw scan PATH...        # scan file(s)/folder(s); quarantines violations
scanclaw scan PATH --report-only   # decide but do NOT move anything
scanclaw scan PATH --no-llm        # deterministic regex pass only (fast, offline)
scanclaw watch               # always-on: gatekeep the watched folder (Ctrl-C to stop)
scanclaw watch --once        # drain files already in the folder, then exit
scanclaw status              # health + recent verdicts
scanclaw quarantine list     # what's quarantined and why
scanclaw quarantine restore NAME [--to DIR]   # compliance-officer override
scanclaw ledger --limit 50   # append-only audit trail
```

Add `--json` to any command for machine-readable output (use this when relaying
results). Exit codes: `0` clean, `2` violations found, `1` error.

## How to drive it for the user

1. Confirm/locate the watched folder via `scanclaw status --json`.
2. To check specific files, run `scanclaw scan <paths> --json`.
3. Report decision + categories + locations from the JSON. **Never echo a raw
   sensitive value** — only the redacted `preview` (e.g. `***-**-6789`) and
   `location` are safe.
4. For an always-on demo: start `scanclaw watch`, drop a file with a fake SSN
   into the watched folder, and show it move to quarantine.

## Detected categories

SSN, credit card (Luhn-validated), AWS keys, private keys, JWTs, API tokens
(Stripe/GitHub/Slack), IBAN, passport, email, phone, date of birth — plus
context-dependent PII/PHI surfaced by the local model.

## Notes

- Quarantine writes a `<file>.verdict.json` sidecar (types + locations only).
- Reads csv/tsv/json/jsonl/xlsx (xlsx needs `pip install scanclaw[xlsx]`) and any
  text file. Binary/undecodable files are quarantined as `unreadable`.
- Nothing leaves the box: detectors are local; the model is local Ollama.
