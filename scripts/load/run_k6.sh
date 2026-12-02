#!/usr/bin/env bash
# k6 API baseline (I-12.18) on the isolated E2E stack (project coresync-e2e, see frontend/coresync/e2e/README.md).
#   scripts/load/run_k6.sh                         # 200 req/s for 60 s, 20 users (defaults)
#   RATE=100 DURATION=30s K6_USERS=10 scripts/load/run_k6.sh
# Results: scripts/load/results/k6-*.json (summary printed at the end); record them in docs/performance-baseline.md
# for each release candidate. Exits non-zero when a budget (thresholds in k6/baseline.js) is missed.
set -euo pipefail
cd "$(dirname "$0")/../.."
compose=(docker compose -p coresync-e2e --env-file frontend/coresync/e2e/e2e.env -f docker-compose.yml -f scripts/load/docker-compose.k6.yml)

"${compose[@]}" up -d --build --wait mongo redis api
mkdir -p scripts/load/results
"${compose[@]}" run --rm --no-deps -T seed python /load/k6/seed_users.py --users "${K6_USERS:-20}" > scripts/load/results/.k6-users.json
trap 'rm -f scripts/load/results/.k6-users.json' EXIT
"${compose[@]}" run --rm --no-deps -T -e RATE="${RATE:-200}" -e DURATION="${DURATION:-60s}" k6 run --quiet /load/k6/baseline.js
