#!/usr/bin/env bash
# Restore an encrypted backup and re-apply the deletion ledger (I-12.14, plans/12 §12.7).
#
#   BACKUP_PASSPHRASE=… scripts/restore.sh backups/coresync-noname_1-20261127T020000Z.archive.gz.enc [--yes]
#
# Env: MONGO_URI (default mongodb://localhost:27017), DATABASE_NAME (target, default noname_1), SOURCE_DB (the db name
# inside the dump, default DATABASE_NAME), SECRET_KEY (for the erasure of analytics/error data, as the API uses it),
# CORESYNC_PYTHON (default backend/.venv/bin/python), LEDGER_FILE (a newer ledger export, e.g. the latest
# coresync-*.ledger.json from backup.sh; needed when restoring into a fresh container, where there is no live ledger).
#
# Steps: check the .sha256; save the live `deletion_ledger` (an older dump holds an older ledger); decrypt and
# `mongorestore --drop` into DATABASE_NAME; merge the saved ledger back; erase every restored account that is in the
# ledger; run pending migrations (an old dump may be behind the code); print collection counts as a smoke check.
set -euo pipefail

file="${1:?usage: scripts/restore.sh <backup.archive.gz.enc> [--yes]}"
: "${BACKUP_PASSPHRASE:?set BACKUP_PASSPHRASE (from the secret store)}"
uri="${MONGO_URI:-mongodb://localhost:27017}"
db="${DATABASE_NAME:-noname_1}"
source_db="${SOURCE_DB:-$db}"
iter="${BACKUP_PBKDF2_ITER:-200000}"
root="$(cd "$(dirname "$0")/.." && pwd)"
python="${CORESYNC_PYTHON:-$root/backend/.venv/bin/python}"

if [[ "${2:-}" != "--yes" ]]; then
  read -r -p "This replaces database '$db' at $uri. Type the database name to continue: " answer
  [[ "$answer" == "$db" ]] || { echo "Aborted."; exit 1; }
fi

if [[ -f "$file.sha256" ]]; then
  (cd "$(dirname "$file")" && shasum -a 256 -c "$(basename "$file").sha256" >/dev/null) || { echo "Checksum mismatch: $file" >&2; exit 1; }
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
start=$SECONDS

echo "1/5 saving the live deletion ledger"
mongoexport --uri="$uri" --db="$db" --collection=deletion_ledger --out="$work/ledger.json" --quiet || : > "$work/ledger.json"

echo "2/5 restoring $file into $db"
openssl enc -d -aes-256-cbc -pbkdf2 -iter "$iter" -pass env:BACKUP_PASSPHRASE -in "$file" \
  | mongorestore --uri="$uri" --archive --gzip --drop --quiet \
      --nsInclude="$source_db.*" --nsFrom="$source_db.*" --nsTo="$db.*"

echo "3/5 merging the saved ledger back"
for ledger in "$work/ledger.json" "${LEDGER_FILE:-}"; do
  if [[ -n "$ledger" && -s "$ledger" ]]; then
    mongoimport --uri="$uri" --db="$db" --collection=deletion_ledger --mode=upsert --file="$ledger" --quiet
  fi
done

echo "4/5 re-applying the deletion ledger and pending migrations"
(cd "$root/backend/src" && MONGO_URI="$uri" DATABASE_NAME="$db" "$python" -m util.deletion_ledger reapply \
  && MONGO_URI="$uri" DATABASE_NAME="$db" "$python" -m migrations upgrade)

echo "5/5 smoke check"
mongosh_eval='db.getCollectionNames().sort().forEach(c => print(c.padEnd(28) + db[c].estimatedDocumentCount()))'
if command -v mongosh >/dev/null; then
  mongosh --quiet "$uri" --eval "db = db.getSiblingDB('$db'); $mongosh_eval"   # $uri may carry ?authSource=… (B-028)
fi
echo "Restored $db in $((SECONDS - start)) s."
