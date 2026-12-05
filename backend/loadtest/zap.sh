#!/usr/bin/env bash
# OWASP ZAP active API scan of a throwaway instance (stub LLM, admin token).
# Usage (from backend/): loadtest/zap.sh <output-dir>
set -euo pipefail
out=$(realpath -m "$1"); mkdir -p "$out"
export LOADTEST_DIR=$(mktemp -d)
source loadtest/env.sh
work=$(mktemp -d); chmod 777 "$work"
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
pause 15
.venv/bin/python loadtest/seed.py 20 2
(cd src && ../.venv/bin/python -c "
from core.config import settings
from core.spice import build_spice_client
from modules.auth.user_store import UserStore
from modules.permissions.access_guard_writer import AccessGuardWriter
UserStore(settings.auth_db_path).create_user('zap_admin', 'zap-admin-password')
AccessGuardWriter().write_platform_admins(['zap_admin'], build_spice_client(settings))")
.venv/bin/uvicorn --app-dir loadtest stub_app:app --host 127.0.0.1 --port 8099 >"$out/zap-server.log" 2>&1 & pids+=($!)
for _ in $(seq 90); do curl -sf localhost:8099/health >/dev/null && break; pause 1; done
token=$(curl -sf localhost:8099/auth/login -H 'content-type: application/json' \
  -d '{"user_id":"zap_admin","password":"zap-admin-password"}' | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
# Logout is left out: scanning it would revoke the scanner's own token.
curl -sf localhost:8099/openapi.json | .venv/bin/python -c '
import json, sys; spec = json.load(sys.stdin); del spec["paths"]["/auth/logout"]; json.dump(spec, sys.stdout)' >"$work/openapi.json"
replacer="-config replacer.full_list(0).description=auth -config replacer.full_list(0).enabled=true -config replacer.full_list(0).matchtype=REQ_HEADER -config replacer.full_list(0).matchstr=Authorization -config replacer.full_list(0).regex=false -config replacer.full_list(0).replacement=Bearer\ $token"
docker run --rm --network host -v "$work:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
  zap-api-scan.py -t openapi.json -f openapi -O http://localhost:8099 -r zap-report.html -J zap-report.json -z "$replacer" \
  >"$out/zap-console.txt" 2>&1 || echo "zap exit code $?"   # non-zero means it raised warnings
cp "$work"/zap-report.* "$out"/
