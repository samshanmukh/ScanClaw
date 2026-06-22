#!/usr/bin/env bash
# Scanclaw live demo — "see it catch a real file".
#
# Drops a clean file and a leaking file into a watched folder, runs the
# gatekeeper once, and shows the verdict + quarantine. Everything is local.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEMO="$ROOT/demo"
export SCANCLAW_HOME="$DEMO/.scanclaw"
INBOX="$DEMO/inbox"
QUAR="$DEMO/quarantine"

# Use the local model only if Ollama is up; otherwise regex-only for a reliable demo.
LLM_FLAG="--no-llm"
if curl -s -m 2 "${SCANCLAW_OLLAMA_HOST:-http://127.0.0.1:11434}/api/tags" >/dev/null 2>&1; then
  LLM_FLAG=""
fi

run() { python3 -m scanclaw "$@"; }

echo "==> Reset demo workspace"
rm -rf "$SCANCLAW_HOME" "$INBOX" "$QUAR"
mkdir -p "$INBOX"
run init --watch-dir "$INBOX" --quarantine-dir "$QUAR" >/dev/null
echo

echo "==> Drop a CLEAN sales report"
cp "$ROOT/tests/sample_data/clean_report.csv" "$INBOX/"

echo "==> Drop a LEAKING payroll export (fake SSNs + cards)"
cp "$ROOT/tests/sample_data/payroll_leak.csv" "$INBOX/"
echo

echo "==> Gatekeeper inspects the folder  (model: ${LLM_FLAG:-on})"
run watch --once $LLM_FLAG
echo

echo "==> What's left in the inbox (clean files only):"
ls -1 "$INBOX"
echo
echo "==> Quarantined (with privacy-safe verdict):"
run quarantine list
echo
echo "==> Audit trail:"
run ledger --limit 5
