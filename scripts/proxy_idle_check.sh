#!/usr/bin/env bash
# Reverse proxy check (plans/11 I-08.19): an SSE stream through https://localhost:8443 (HTTP/2, local TLS) stays open
# while idle and still delivers an event afterwards; the API answers through the same proxy.
#
#   docker compose --profile proxy up -d --build      # the everyday stack + proxy
#   scripts/proxy_idle_check.sh                       # 5.5 minutes idle (IDLE_SECONDS=330)
#   IDLE_SECONDS=30 scripts/proxy_idle_check.sh       # quick run
#   E2E=1 scripts/proxy_idle_check.sh                 # against the isolated E2E stack (proxy on :18443)
#
# Seeds a throwaway user straight in Mongo, signs an access token with the API image's code, opens the stream with
# curl, waits, publishes one event on the user's Redis channel (as notify() does) and checks it arrived.
set -euo pipefail
cd "$(dirname "$0")/.."

IDLE="${IDLE_SECONDS:-330}"
if [ "${E2E:-}" = "1" ]; then
  export PROXY_PORT="${PROXY_PORT:-18443}"
  compose=(docker compose -p coresync-e2e --env-file frontend/coresync/e2e/e2e.env -f docker-compose.yml --profile proxy)
else
  export PROXY_PORT="${PROXY_PORT:-8443}"
  compose=(docker compose -f docker-compose.yml --profile proxy)
fi
BASE="https://localhost:${PROXY_PORT}"
out="$(mktemp -d)"
trap 'kill "${curl_pid:-0}" 2>/dev/null || true; rm -rf "$out"' EXIT

"${compose[@]}" up -d --build --wait proxy >/dev/null
for _ in $(seq 1 30); do curl -ks -o /dev/null "$BASE/health/live" && break; sleep 1; done

ready=$(curl -ks --http2 -w ' %{http_version}' "$BASE/health/ready")
echo "API through the proxy: $ready"
case "$ready" in *'"status": "ok"'*' 2'|*'"status":"ok"'*' 2') ;; *) echo "FAIL: /health/ready not ok over HTTP/2" >&2; exit 1 ;; esac

user="proxy-check-$(date +%s)"
token=$("${compose[@]}" exec -T -e CHECK_USER="$user" api python - <<'EOF'
import datetime, os, sys
sys.path.insert(0, "/app/src")
from pymongo import MongoClient
from app_factory import create_app
from auth.tokens import issue_token
now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
user = {"_id": os.environ["CHECK_USER"], "name": "Proxy check", "email": os.environ["CHECK_USER"] + "@example.invalid",
        "source": "CORESYNC", "agreed_with_terms": True, "create_date": now, "last_modified_date": now}
MongoClient(os.environ["MONGO_URI"])[os.environ["DATABASE_NAME"]].users.insert_one(user)
with create_app({"access_token_minutes": 60}, service="events").app_context():
    print(issue_token(user))
EOF
)
cleanup_user() {
  "${compose[@]}" exec -T -e CHECK_USER="$user" api python -c "import os; from pymongo import MongoClient; \
MongoClient(os.environ['MONGO_URI'])[os.environ['DATABASE_NAME']].users.delete_one({'_id': os.environ['CHECK_USER']})" \
    >/dev/null || true
}
trap 'kill "${curl_pid:-0}" 2>/dev/null || true; rm -rf "$out"; cleanup_user' EXIT

curl -ksN --http2 -H "Authorization: Bearer $token" -H "Accept: text/event-stream" \
  -D "$out/headers" -o "$out/stream" "$BASE/events/stream" &
curl_pid=$!
disown "$curl_pid"   # no "Terminated" line when it is stopped at exit
sleep 3
head -1 "$out/headers" | grep -q '^HTTP/2 200' || { echo "FAIL: stream not open over HTTP/2: $(head -1 "$out/headers")" >&2; exit 1; }
echo "stream open over HTTP/2; idle for ${IDLE}s"

sleep "$IDLE"
kill -0 "$curl_pid" 2>/dev/null || { echo "FAIL: the proxy closed the stream while idle" >&2; exit 1; }

"${compose[@]}" exec -T redis redis-cli PUBLISH "user:$user" \
  '{"event": "proxy.ping", "data": {"check": "I-08.19"}, "published_at": 0}' >/dev/null
for _ in $(seq 1 10); do grep -q '^event: proxy.ping' "$out/stream" && break; sleep 1; done
heartbeats=$(grep -c '^: keep-alive' "$out/stream" || true)
grep -q '^event: proxy.ping' "$out/stream" || { echo "FAIL: no event after ${IDLE}s idle" >&2; cat "$out/stream" >&2; exit 1; }
echo "OK: event delivered after ${IDLE}s idle through the proxy ($heartbeats keep-alive comments, no buffering)"
