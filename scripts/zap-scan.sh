#!/usr/bin/env bash
# OWASP ZAP scan of our own local stack (plans/11 I-13.16). `make zap`. Needs Docker; not part of `make check`.
#
# Runs against the isolated E2E stack (project coresync-e2e, its own database; rate limiting is off there, so the
# active scan isn't throttled into 429s):
#   1. baseline (passive) scan of the production SPA image (`web`, nginx + CSP), spidered from /;
#   2. authenticated active scan of the API from an OpenAPI document built from the Flask routes
#      (scripts/zap/openapi_spec.py: seeded user, value, goal and action; a Bearer token on every request).
# Reports: build/security/zap/{baseline,api}.{html,json,md}. Accepted findings, each with a reason:
# scripts/zap/rules.tsv. Fails if any High-risk alert remains (acceptance: no high findings open).
#
#   scripts/zap-scan.sh                 # both scans (~10-20 min)
#   ZAP_SCANS=baseline scripts/zap-scan.sh
#   ZAP_SCANS=api ZAP_MAX_MINUTES=5 scripts/zap-scan.sh
set -euo pipefail
cd "$(dirname "$0")/.."

ZAP_IMAGE="${ZAP_IMAGE:-ghcr.io/zaproxy/zaproxy:stable}"
SCANS="${ZAP_SCANS:-baseline api}"
MAX_MINUTES="${ZAP_MAX_MINUTES:-15}"
OUT="build/security/zap"
PY="backend/.venv/bin/python"
compose=(docker compose -p coresync-e2e --env-file frontend/coresync/e2e/e2e.env -f docker-compose.yml --profile web)
network="coresync-e2e_default"
mkdir -p "$OUT"
cp scripts/zap/rules.tsv "$OUT/rules.tsv"

"${compose[@]}" up -d --build --wait mongo redis api events web >/dev/null

ZAP_ENV=()
zap() {   # zap <script> <args...>: ZAP container on the stack's network, reports in $OUT (as /zap/wrk)
  docker run --rm --network "$network" -v "$PWD/$OUT:/zap/wrk:rw" ${ZAP_ENV[@]+"${ZAP_ENV[@]}"} "$ZAP_IMAGE" "$@" || {
    code=$?
    # 1 = FAIL rules, 2 = WARN: our own gate below decides; anything else is a ZAP error.
    [ "$code" -le 2 ] || { echo "✘ ZAP exited with $code" >&2; exit "$code"; }
  }
}

if [[ " $SCANS " == *" baseline "* ]]; then
  echo "▶ baseline scan of the SPA (http://web:8080)"
  zap zap-baseline.py -t http://web:8080 -c rules.tsv -I -T "$MAX_MINUTES" \
    -r baseline.html -J baseline.json -w baseline.md
fi

if [[ " $SCANS " == *" api "* ]]; then
  echo "▶ seeding the scan user and building the OpenAPI document"
  seed=$("${compose[@]}" exec -T -e ZAP_RUN="$(date +%s)" api python - < scripts/zap/openapi_spec.py)
  token=$(printf '%s' "$seed" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["token"])')
  user_id=$(printf '%s' "$seed" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["user_id"])')
  printf '%s' "$seed" | "$PY" -c 'import json,sys; json.dump(json.load(sys.stdin)["spec"], open(sys.argv[1], "w"), indent=1)' \
    "$OUT/openapi.json"
  echo "▶ active API scan (http://api:8000, authenticated as $user_id, ≤ ${MAX_MINUTES} min)"
  # Every request carries the Bearer token (ZAP's auth-header env vars; refresh-cookie endpoints aren't in the spec).
  limits="-config scanner.maxScanDurationInMins=$MAX_MINUTES -config scanner.maxRuleDurationInMins=2"
  ZAP_ENV=(-e ZAP_AUTH_HEADER=Authorization -e "ZAP_AUTH_HEADER_VALUE=Bearer $token" -e ZAP_AUTH_HEADER_SITE=api)
  zap zap-api-scan.py -t /zap/wrk/openapi.json -f openapi -c rules.tsv -I -T "$MAX_MINUTES" \
    -r api.html -J api.json -w api.md -z "$limits"
  ZAP_ENV=()
  "${compose[@]}" exec -T -e ZAP_USER="$user_id" api python -c "import os; from pymongo import MongoClient; \
db = MongoClient(os.environ['MONGO_URI'])[os.environ['DATABASE_NAME']]; u = os.environ['ZAP_USER']; \
[db[c].delete_many({'user_id': u}) for c in db.list_collection_names()]; db.users.delete_one({'_id': u})" || true
fi

# Gate: no High-risk alerts (riskcode 3) left after rules.tsv.
"$PY" - "$OUT" $SCANS <<'EOF'
import json, os, sys
out, scans = sys.argv[1], sys.argv[2:]
high = 0
for scan in scans:
    path = os.path.join(out, f"{scan}.json")
    if not os.path.exists(path):
        print(f"✘ no {scan} report"); sys.exit(1)
    alerts = [a for site in json.load(open(path)).get("site", []) for a in site.get("alerts", [])]
    counts = {}
    for a in alerts:
        counts[a["riskdesc"].split(" ")[0]] = counts.get(a["riskdesc"].split(" ")[0], 0) + 1
        if a["riskcode"] == "3":
            high += 1
            print(f"  HIGH {scan}: {a['name']} ({a['pluginid']}) x{a.get('count')}")
    print(f"{scan}: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "no alerts"))
print(f"reports: {out}/")
sys.exit(1 if high else 0)
EOF
