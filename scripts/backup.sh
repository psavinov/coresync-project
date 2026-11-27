#!/usr/bin/env bash
# Encrypted MongoDB backup (I-12.14, plans/12 §12.7).
#
#   BACKUP_PASSPHRASE=… scripts/backup.sh
#
# Env: MONGO_URI (default mongodb://localhost:27017), DATABASE_NAME (default noname_1), BACKUP_DIR (default ./backups).
# Writes <BACKUP_DIR>/coresync-<db>-<UTC time>.archive.gz.enc (mongodump archive, gzip, AES-256-CBC with a PBKDF2 key
# from BACKUP_PASSPHRASE) and a .sha256 next to it, plus coresync-<db>-<UTC time>.ledger.json: the deletion ledger alone
# (hashes only, no user data), so a restore of an *older* dump into a fresh container can pass the newest ledger as
# LEDGER_FILE. Restore with scripts/restore.sh. Keep the passphrase in the secret store, never next to the backups.
set -euo pipefail

: "${BACKUP_PASSPHRASE:?set BACKUP_PASSPHRASE (from the secret store)}"
uri="${MONGO_URI:-mongodb://localhost:27017}"
db="${DATABASE_NAME:-noname_1}"
dir="${BACKUP_DIR:-./backups}"
iter="${BACKUP_PBKDF2_ITER:-200000}"

mkdir -p "$dir"
umask 077
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
file="$dir/coresync-$db-$stamp.archive.gz.enc"

mongodump --uri="$uri" --db="$db" --archive --gzip --quiet \
  | openssl enc -aes-256-cbc -pbkdf2 -iter "$iter" -salt -pass env:BACKUP_PASSPHRASE -out "$file"

mongoexport --uri="$uri" --db="$db" --collection=deletion_ledger --out="$dir/coresync-$db-$stamp.ledger.json" --quiet
(cd "$dir" && shasum -a 256 "$(basename "$file")" > "$(basename "$file").sha256")
echo "$file"
