#!/usr/bin/env bash
# Usage (from backend/): loadtest/run.sh <label> <output-dir>
# Starts the throwaway stack, seeds it, runs 10/25/50 users for 60 s each, then removes it.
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
$BIN/uvicorn --app-dir loadtest stub_app:app --port 8099 --log-level warning >"$out/$label-server.log" 2>&1 & pids+=($!)
wait_for http://localhost:8099/health
for users in 10 25 50; do
  $BIN/locust -f loadtest/locustfile.py --headless -u $users -r 10 -t 60s \
    --host http://localhost:8099 --csv "$out/$label-${users}u" --only-summary 2>&1 | tail -25 || true
done
