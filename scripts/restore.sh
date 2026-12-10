#!/usr/bin/env bash
# Restore an encrypted backup and re-apply the deletion ledger (I-12.14, plans/12 §12.7; SF-023).
#
#   BACKUP_PASSPHRASE=… scripts/restore.sh backups/coresync-noname_1-20261209T020000Z.archive.gz.gcm [--yes]
#
# Env: MONGO_URI (default mongodb://localhost:27017), DATABASE_NAME (target, default noname_1), SOURCE_DB (the db name
# inside the dump, default DATABASE_NAME), SECRET_KEY (for the erasure of analytics/error data, as the API uses it),
# CORESYNC_PYTHON (default backend/.venv/bin/python), LEDGER_FILE (a newer ledger export, e.g. the latest
# coresync-*.ledger.json from backup.sh; needed when restoring into a fresh container, where there is no live ledger).
# ALLOW_LEGACY_BACKUP=1 restores a pre-2026-12-09 `.archive.gz.enc` (AES-CBC, not authenticated: only its .sha256
# guards it).
#
# Steps: authenticate the whole file (AES-GCM; a changed or truncated backup is refused before anything is touched);
# save the live `deletion_ledger` (an older dump holds an older ledger); decrypt and `mongorestore --drop` into
# DATABASE_NAME; merge the saved ledger back; erase every restored account that is in the ledger; run pending
# migrations (an old dump may be behind the code); print collection counts as a smoke check. The URI reaches the Mongo
# tools through a 0600 config file and Python through the environment, never the command line.
set -euo pipefail

file="${1:?usage: scripts/restore.sh <backup.archive.gz.gcm> [--yes]}"
: "${BACKUP_PASSPHRASE:?set BACKUP_PASSPHRASE (from the secret store)}"
export BACKUP_PASSPHRASE
uri="${MONGO_URI:-mongodb://localhost:27017}"
db="${DATABASE_NAME:-noname_1}"
source_db="${SOURCE_DB:-$db}"
iter="${BACKUP_PBKDF2_ITER:-200000}"
root="$(cd "$(dirname "$0")/.." && pwd)"
python="${CORESYNC_PYTHON:-$root/backend/.venv/bin/python}"
tool() { (cd "$root/backend/src" && "$python" -m scripts.backup_tool "$@"); }
case "$(basename "$file")" in
  coresync-grafana-*) echo "A Grafana backup: restore it with scripts/restore_grafana.sh" >&2; exit 1 ;;
esac
case "$file" in
  *.gcm) legacy=0 ;;
  *.enc) [[ "${ALLOW_LEGACY_BACKUP:-}" == "1" ]] || { echo "Legacy unauthenticated backup: set ALLOW_LEGACY_BACKUP=1 to restore it." >&2; exit 1; }
         legacy=1 ;;
  *) echo "Unknown backup format: $file" >&2; exit 1 ;;
esac

if [[ "${2:-}" != "--yes" ]]; then
  read -r -p "This replaces database '$db' at $uri. Type the database name to continue: " answer
  [[ "$answer" == "$db" ]] || { echo "Aborted."; exit 1; }
fi

# shellcheck source=scripts/textfile_metrics.sh
. "$root/scripts/textfile_metrics.sh"      # OB-09: NODE_TEXTFILE_DIR → restore-drill freshness for node_exporter
restore_failed() {
  local code=$?
  textfile_write coresync_restore_drill_failure \
    "# TYPE coresync_restore_drill_last_failure_timestamp_seconds gauge" \
    "coresync_restore_drill_last_failure_timestamp_seconds $(date +%s)"
  return "$code"
}
trap restore_failed ERR
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
umask 077
q="'"; printf "uri: '%s'\n" "${uri//$q/$q$q}" > "$work/mongo.yaml"     # SF-023: not in argv (YAML-quoted)
start=$SECONDS

if [[ $legacy == 1 ]]; then
  [[ -f "$file.sha256" ]] || { echo "Legacy backup without its .sha256: refusing." >&2; exit 1; }
  (cd "$(dirname "$file")" && shasum -a 256 -c "$(basename "$file").sha256" >/dev/null) || { echo "Checksum mismatch: $file" >&2; exit 1; }
  decrypt() { openssl enc -d -aes-256-cbc -pbkdf2 -iter "$iter" -pass env:BACKUP_PASSPHRASE -in "$file"; }
else
  tool verify < "$file" || { echo "Refusing to restore $file: it failed authentication." >&2; exit 1; }
  decrypt() { tool decrypt < "$file"; }
fi

echo "1/5 saving the live deletion ledger"
mongoexport --config="$work/mongo.yaml" --db="$db" --collection=deletion_ledger --out="$work/ledger.json" --quiet \
  || : > "$work/ledger.json"

echo "2/5 restoring $file into $db"
decrypt | mongorestore --config="$work/mongo.yaml" --archive --gzip --drop --quiet \
    --nsInclude="$source_db.*" --nsFrom="$source_db.*" --nsTo="$db.*"

echo "3/5 merging the saved ledger back"
for ledger in "$work/ledger.json" "${LEDGER_FILE:-}"; do
  if [[ -n "$ledger" && -s "$ledger" ]]; then
    mongoimport --config="$work/mongo.yaml" --db="$db" --collection=deletion_ledger --mode=upsert --file="$ledger" --quiet
  fi
done

echo "4/5 re-applying the deletion ledger and pending migrations"
(cd "$root/backend/src" && MONGO_URI="$uri" DATABASE_NAME="$db" "$python" -m util.deletion_ledger reapply \
  && MONGO_URI="$uri" DATABASE_NAME="$db" "$python" -m migrations upgrade)

echo "5/5 smoke check"
MONGO_URI="$uri" DATABASE_NAME="$db" "$python" -c '
import os, pymongo
d = pymongo.MongoClient(os.environ["MONGO_URI"])[os.environ["DATABASE_NAME"]]
for c in sorted(d.list_collection_names()):
    print(c.ljust(28), d[c].estimated_document_count())'
textfile_write coresync_restore_drill_success \
  "# TYPE coresync_restore_drill_last_success_timestamp_seconds gauge" \
  "coresync_restore_drill_last_success_timestamp_seconds $(date +%s)" \
  "# TYPE coresync_restore_drill_duration_seconds gauge" \
  "coresync_restore_drill_duration_seconds $((SECONDS - start))"
echo "Restored $db in $((SECONDS - start)) s."
