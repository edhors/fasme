#!/usr/bin/env bash
# Usage (from backend/): eval/run.sh <output-dir> [openai] [ollama]
# Calls the real OpenAI API (answers for "openai", and the judge) with synthetic text only.
set -euo pipefail
out=$(realpath -m "$1"); shift   # SCRIPT=... runs another script on the same stack
export LOADTEST_DIR=$(mktemp -d)
source loadtest/env.sh   # throwaway SpiceDB/Chroma addresses
pids=()
cleanup() {
  for p in "${pids[@]}"; do kill "$p" 2>/dev/null || true; wait "$p" 2>/dev/null || true; done
  docker compose -f loadtest/docker-compose.yml down -v >/dev/null 2>&1 || true
  rm -rf "$LOADTEST_DIR"
}
trap cleanup EXIT
pause() { read -rt "$1" <> <(:) || true; }
docker compose -f loadtest/docker-compose.yml up -d >/dev/null 2>&1
.venv/bin/chroma run --path "$LOADTEST_DIR/chroma" --port 8199 >"$LOADTEST_DIR/chroma.log" 2>&1 & pids+=($!)
for _ in $(seq 60); do curl -sf localhost:8199/api/v2/heartbeat >/dev/null && break; pause 1; done
pause 15  # SpiceDB migration and start-up
if [ -n "${SCRIPT:-}" ]; then .venv/bin/python "$SCRIPT" "$out"
else .venv/bin/python eval/run_eval.py "$out" "${@:-openai}"; fi
