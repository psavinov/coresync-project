#!/usr/bin/env bash
# SSE load test (I-08.20) on the isolated E2E stack (project coresync-e2e, see frontend/coresync/e2e/README.md).
#   scripts/load/run_sse_load.sh                       # 10k streams on 2 events containers (defaults)
#   EVENTS_SCALE=1 scripts/load/run_sse_load.sh --streams 1000 --burst-rounds 1
# Extra arguments go to sse_load.py (--help). Results: scripts/load/results/sse-*.json. The events service is put
# back to one container with its normal port afterwards.
set -euo pipefail
cd "$(dirname "$0")/../.."
SCALE="${EVENTS_SCALE:-2}"
export EVENTS_WORKER_CONNECTIONS="${EVENTS_WORKER_CONNECTIONS:-6000}"
base=(docker compose -p coresync-e2e --env-file frontend/coresync/e2e/e2e.env -f docker-compose.yml)
load=("${base[@]}" -f scripts/load/docker-compose.sse-load.yml)

restore() {
  echo "restoring the events service (1 container, port 18001)"
  EVENTS_WORKER_CONNECTIONS=2000 "${base[@]}" up -d --scale events=1 --wait events >/dev/null
}
trap restore EXIT

"${load[@]}" up -d --build --wait mongo redis api worker
"${load[@]}" up -d --wait --force-recreate --scale "events=$SCALE" events
running=$("${load[@]}" ps -q events | wc -l | tr -d ' ')
[ "$running" = "$SCALE" ] || { echo "expected $SCALE events containers, found $running" >&2; exit 1; }
# --no-deps: `run` would otherwise reconcile its dependencies back to one events container
"${load[@]}" run --rm --no-deps loadtest python /load/sse_load.py "$@"
