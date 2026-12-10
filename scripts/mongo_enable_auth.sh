#!/usr/bin/env bash
# B-028: turn on MongoDB authentication for a data volume created before 2026-12-02 (fresh volumes get their users
# from mongo/initdb automatically). Run once after pulling the change; safe to run again.
#
#   scripts/mongo_enable_auth.sh          # the everyday stack (compose project `coresync`)
#   scripts/mongo_enable_auth.sh e2e      # the isolated E2E stack (`coresync-e2e`); or just `npm run e2e:reset`
#
# How: the mongo container now starts with --auth. An old volume has no users, so MongoDB's localhost exception lets
# a client *inside* the container create the first (root) user; the script then signs in as root and creates the
# least-privilege app user with the same file the image runs on a fresh volume.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "${1:-}" == "e2e" ]]; then
  compose=(docker compose -p coresync-e2e --env-file frontend/coresync/e2e/e2e.env -f docker-compose.yml)
else
  compose=(docker compose -f docker-compose.yml)
fi

"${compose[@]}" up -d --force-recreate --wait mongo >/dev/null   # picks up --auth and the credentials

# Root user via the localhost exception. The exception allows only `createUser` (no reads), and only while there are
# no users at all, so just try: on a volume that already has users it fails with Unauthorized, which is fine.
"${compose[@]}" exec -T mongo sh -c '
  mongosh --quiet admin --eval "
    try {
      db.createUser({user: process.env.MONGO_INITDB_ROOT_USERNAME, pwd: process.env.MONGO_INITDB_ROOT_PASSWORD, roles: [\"root\"]});
      print(\"created MongoDB root user \" + process.env.MONGO_INITDB_ROOT_USERNAME);
    } catch (e) { print(\"root user not created (\" + e.codeName + \"): users already exist\"); }"'

"${compose[@]}" exec -T mongo sh -c '
  mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
    "${DATABASE_NAME:-coresync}" /docker-entrypoint-initdb.d/10-app-user.js'

"${compose[@]}" exec -T mongo sh -c '
  mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
    admin /docker-entrypoint-initdb.d/20-monitor-user.js'      # OB-05: monitoring-only user for mongodb_exporter

"${compose[@]}" exec -T mongo sh -c '
  mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
    admin /docker-entrypoint-initdb.d/30-metrics-user.js'      # OB-12: business exporter user (aggregates, views)

echo "MongoDB auth is on. Restart the stack: ${compose[*]} up -d"
