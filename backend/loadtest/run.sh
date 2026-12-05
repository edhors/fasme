#!/usr/bin/env bash
# Usage (from backend/): loadtest/run.sh <label> <output-dir>
# Starts the throwaway stack, seeds it, runs each user level, then removes it.
# LLM=stub (default) | openai (real API calls, costs money) | ollama (local model)
# LEVELS="10 25 50"  DURATION=60s
set -euo pipefail
label=$1; out=$(realpath -m "$2"); mkdir -p "$out"
export LOADTEST_DIR=$(mktemp -d)
source loadtest/env.sh
BIN=.venv/bin
pids=()
cleanup() {
  # Newest first: let the API finish its queued requests before its backends go away.
  for ((i=${#pids[@]}-1; i>=0; i--)); do
    kill "${pids[i]}" 2>/dev/null || true
    wait "${pids[i]}" 2>/dev/null || true
  done
  docker compose -f loadtest/docker-compose.yml down -v >/dev/null 2>&1 || true
  rm -rf "$LOADTEST_DIR"
}
trap cleanup EXIT
wait_for() { for _ in $(seq 120); do curl -sf "$1" >/dev/null && return; read -rt 1 <> <(:) || true; done; return 1; }

docker compose -f loadtest/docker-compose.yml up -d
$BIN/chroma run --path "$LOADTEST_DIR/chroma" --port 8199 >"$LOADTEST_DIR/chroma.log" 2>&1 & pids+=($!)
wait_for http://localhost:8199/api/v2/heartbeat
for _ in $(seq 60); do  # SpiceDB is up once the schema can be written
  $BIN/python loadtest/seed.py 0 0 2>/dev/null && break; read -rt 2 <> <(:) || true
done
$BIN/python loadtest/seed.py "${DOCS:-500}" "${CHUNKS:-10}"
case "${LLM:-stub}" in
  stub) app=(--app-dir loadtest stub_app:app) ;;
  openai) app=(--app-dir src main:app)
    export CHAT_PROVIDER_TYPE=openai CHAT_MODEL=gpt-4o-mini CHAT_FALLBACK_ENABLED=false ;;
  ollama) app=(--app-dir src main:app)  # no API key: the app uses the local model only
    export CHAT_PROVIDER_TYPE=openai CHAT_FALLBACK_ENABLED=true OPENAI_API_KEY= ;;
  *) echo "unknown LLM=$LLM" >&2; exit 2 ;;
esac
$BIN/uvicorn "${app[@]}" --port 8099 --log-level warning >"$out/$label-server.log" 2>&1 & pids+=($!)
wait_for http://localhost:8099/health
for users in ${LEVELS:-10 25 50}; do
  $BIN/locust -f loadtest/locustfile.py --headless -u $users -r 10 -t "${DURATION:-60s}" --stop-timeout 60 \
    --host http://localhost:8099 --csv "$out/$label-${users}u" --only-summary 2>&1 | tail -25 || true
done
