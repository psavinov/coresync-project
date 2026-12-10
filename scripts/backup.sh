#!/usr/bin/env bash
# Encrypted MongoDB backup (I-12.14, plans/12 §12.7; SF-023 authenticated encryption, SF-036 pruning).
#
#   BACKUP_PASSPHRASE=… scripts/backup.sh
#
# Env: MONGO_URI (default mongodb://localhost:27017), DATABASE_NAME (default noname_1), BACKUP_DIR (default ./backups),
# CORESYNC_PYTHON (default backend/.venv/bin/python), BACKUP_KEEP_DAYS (35) / BACKUP_KEEP_MONTHLY_DAYS (365).
# Writes <BACKUP_DIR>/coresync-<db>-<UTC time>.archive.gz.gcm: the mongodump archive (gzip), encrypted and
# authenticated with AES-256-GCM in chunks (key: PBKDF2 from BACKUP_PASSPHRASE; scripts.backup_tool), plus
# coresync-<db>-<UTC time>.ledger.json: the deletion ledger alone (hashes only, no user data), so a restore of an
# *older* dump into a fresh container can pass the newest ledger as LEDGER_FILE. Then prunes old runs: every run of the
# last BACKUP_KEEP_DAYS days, the first of each month until BACKUP_KEEP_MONTHLY_DAYS, never 400 days or more (the
# deletion-ledger TTL). Restore with scripts/restore.sh. Keep the passphrase in the secret store, never next to the
# backups. The URI (with the database password) goes to the Mongo tools in a 0600 config file, never on the command
# line, so other users of the host can't read it with `ps`.
#
# OB-19: with GRAFANA_VOLUME set (the Docker volume of Grafana's data, e.g. coresync_grafana-data) the same run also
# writes coresync-grafana-<UTC time>.archive.gz.gcm: a consistent copy of Grafana's SQLite (users, teams, preferences;
# dashboards and data sources are in git) taken with SQLite's online backup API in a throwaway container of the API
# image (GRAFANA_BACKUP_IMAGE), gzip, same encryption, pruned with the database runs. Restore: scripts/restore_grafana.sh.
set -euo pipefail

: "${BACKUP_PASSPHRASE:?set BACKUP_PASSPHRASE (from the secret store)}"
export BACKUP_PASSPHRASE
uri="${MONGO_URI:-mongodb://localhost:27017}"
db="${DATABASE_NAME:-noname_1}"
dir="${BACKUP_DIR:-./backups}"
root="$(cd "$(dirname "$0")/.." && pwd)"
python="${CORESYNC_PYTHON:-$root/backend/.venv/bin/python}"
tool() { (cd "$root/backend/src" && "$python" -m scripts.backup_tool "$@"); }

# OB-09: node_exporter textfile metrics (NODE_TEXTFILE_DIR): last success + size, or last failure.
# shellcheck source=scripts/textfile_metrics.sh
. "$root/scripts/textfile_metrics.sh"
backup_failed() {
  local code=$?
  textfile_write coresync_backup_failure \
    "# TYPE coresync_backup_last_failure_timestamp_seconds gauge" \
    "coresync_backup_last_failure_timestamp_seconds $(date +%s)"
  return "$code"
}
trap backup_failed ERR

umask 077
mkdir -p "$dir"
dir="$(cd "$dir" && pwd)"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
file="$dir/coresync-$db-$stamp.archive.gz.gcm"
gfile="$dir/coresync-grafana-$stamp.archive.gz.gcm"
work="$(mktemp -d)"
trap 'rm -rf "$work" "$file.part" "$gfile.part"' EXIT      # the ERR trap above stays: it only writes the failure metric
q="'"; printf "uri: '%s'\n" "${uri//$q/$q$q}" > "$work/mongo.yaml"     # SF-023: not in argv (YAML-quoted)

mongodump --config="$work/mongo.yaml" --db="$db" --archive --gzip --quiet | tool encrypt > "$file.part"
tool verify < "$file.part"
mv "$file.part" "$file"

mongoexport --config="$work/mongo.yaml" --db="$db" --collection=deletion_ledger \
  --out="$dir/coresync-$db-$stamp.ledger.json" --quiet
if [ -n "${GRAFANA_VOLUME:-}" ]; then
  docker run --rm --network none --user 472:0 -v "$GRAFANA_VOLUME:/v" --entrypoint python \
    "${GRAFANA_BACKUP_IMAGE:-coresync-api:${IMAGE_TAG:-latest}}" -c '
import sqlite3, sys
src, dst = sqlite3.connect("/v/grafana.db"), sqlite3.connect("/tmp/grafana.db")
src.backup(dst)
dst.close()
sys.stdout.buffer.write(open("/tmp/grafana.db", "rb").read())' | gzip | tool encrypt > "$gfile.part"
  tool verify < "$gfile.part"
  mv "$gfile.part" "$gfile"
  echo "$gfile"
fi
tool prune "$dir"
size="$(wc -c < "$file" | tr -d ' ')"
textfile_write coresync_backup_success \
  "# TYPE coresync_backup_last_success_timestamp_seconds gauge" \
  "coresync_backup_last_success_timestamp_seconds $(date +%s)" \
  "# TYPE coresync_backup_size_bytes gauge" \
  "coresync_backup_size_bytes $size"
echo "$file"
