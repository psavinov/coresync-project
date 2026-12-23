# Backup and restore (I-12.14)

`scripts/backup.sh` writes an encrypted dump; `scripts/restore.sh` restores it and makes sure accounts deleted
since the dump stay deleted. Managed point-in-time recovery and off-site copies are out of scope here (E-12).

## Backup

```sh
BACKUP_PASSPHRASE=… MONGO_URI=mongodb://localhost:27017 DATABASE_NAME=noname_1 BACKUP_DIR=./backups scripts/backup.sh
```

Against the compose stack MongoDB needs credentials (B-028): `MONGO_URI='mongodb://coresync:<MONGO_APP_PASSWORD>@localhost:27017/?authSource=admin'`
(the app user's `readWrite` covers dump, `--drop` restore and the ledger import).

Needs `mongodump`/`mongoexport` and the backend's Python (`CORESYNC_PYTHON`, default `backend/.venv/bin/python`) for
the encryption. Writes two files (all `0600`, `backups/` is git-ignored):

| File | What |
|------|------|
| `coresync-<db>-<UTC>.archive.gz.gcm` | `mongodump --archive --gzip`, encrypted **and authenticated** with AES-256-GCM in 1 MiB chunks (key: PBKDF2-SHA256 from `BACKUP_PASSPHRASE`, 600 000 rounds; `backend/src/scripts/backup_tool.py`, SF-023). A changed, reordered or truncated file fails the check |
| `coresync-<db>-<UTC>.ledger.json` | the deletion ledger alone: hashes and dates, no user data |

The file is checked right after writing (`backup ok`). The URI with the database password reaches the Mongo tools in
a temporary `0600` config file (`--config`), never on the command line, so other users of the host can't see it in
`ps`; the passphrase is read from the environment.

**Pruning (SF-036).** Each run then deletes old backups in `BACKUP_DIR`: it keeps every run of the last
`BACKUP_KEEP_DAYS` (35) days and the first run of each month until `BACKUP_KEEP_MONTHLY_DAYS` (365); nothing reaches
400 days (the tool refuses such settings), because the deletion ledger forgets erased accounts after 400 days. Copies
made elsewhere (off-site) must follow the same limits. Preview: `cd backend/src && python -m scripts.backup_tool prune
<dir> --dry-run`.

The passphrase lives in the secret store, never next to the backups. Losing it makes the backups unreadable.

**Older** backups were `….archive.gz.enc` (AES-256-CBC, not authenticated) with a `.sha256` next to them.
`restore.sh` still reads them with `ALLOW_LEGACY_BACKUP=1` (checksum required); pruning removes them after a year.

## Restore

```sh
BACKUP_PASSPHRASE=… MONGO_URI=… DATABASE_NAME=noname_1 SECRET_KEY=… scripts/restore.sh backups/coresync-noname_1-<UTC>.archive.gz.gcm
```

It asks you to type the database name (or pass `--yes`), then:

1. authenticates the **whole** file before touching the database (wrong passphrase, a changed byte or a truncated
   file → "Refusing to restore", exit 1);
2. saves the **live** `deletion_ledger` (the dump holds an older one);
3. decrypts and runs `mongorestore --drop` into `DATABASE_NAME` (`SOURCE_DB` if the dump came from another db name);
4. merges the saved ledger back, plus `LEDGER_FILE` if given;
5. runs `python -m util.deletion_ledger reapply`: every restored account whose id is in the ledger is erased again
   (same cascade as a user's own deletion), then `python -m migrations upgrade` (an old dump may be behind the code);
6. prints document counts per collection.

**Fresh container (no live database):** there is no live ledger to save, so pass the newest ledger file:
`LEDGER_FILE=backups/<newest>.ledger.json`. Without it, accounts deleted after that dump would come back.

Use `SECRET_KEY` (and `SECRET_KEY_PREVIOUS` while rotating) as the API does, so analytics and error data of
re-erased accounts are found. `CORESYNC_PYTHON` overrides the Python used (default `backend/.venv/bin/python`).

## Deletion ledger

Every account erasure (`DELETE /users/<id>` and the 24-month retention job) records
`{_id: sha256("deletion-ledger:" + user_id), deleted_at, reason}` in `deletion_ledger` (`util/deletion_ledger.py`).
Only the hash is kept, so the ledger itself holds no user id. Entries expire after 400 days (TTL, migration 0025):
keep no backup longer than that, or the ledger can't protect it (`backup.sh` prunes below that, see above).

## Restore drill (timed, local)

Run quarterly and after any change to the scripts. Last run ****, local `mongod` 7, 2 users / 100 values:

| Step | Result | Time |
|------|--------|------|
| Seed `alice` and `bob`, `scripts/backup.sh` | 13 KB encrypted dump + checksum + empty ledger | 1 s |
| Delete `bob` through the normal erasure | ledger: 1 entry | — |
| A: `scripts/restore.sh <dump> --yes` into the same db | `bob` back from the dump, erased again by the ledger; `alice` intact | 4 s |
| B: new backup's ledger only, old dump into an **empty** db (`DATABASE_NAME=fresh SOURCE_DB=drill LEDGER_FILE=…`) | users `["alice"]`, no `bob` data | 4 s |
| Smoke: app against the restored db | `/health/live` 200, `/health/ready` 200 (mongo ok, migrations ok), suggestions API 200 | — |

**(SF-023)**, local `mongod` 8 with `--auth`, 2 users / 800 values, password containing a quote:

| Step | Result |
|------|--------|
| `scripts/backup.sh` while polling `ps -axww` every 10 ms | 864 KB `.gcm` + ledger, `backup ok`; password seen in `ps` **0** times (old script: seen) |
| restore a copy with one byte changed / cut at 400 KB / with a wrong passphrase | each refused before step 1, exit 1, database untouched |
| restore the good file | users 2, values 800, ledger re-applied, migrations ok, 7 s |

Drill commands: start `mongod --dbpath <tmp> --port 27099 --fork --logpath <tmp>/mongod.log`, export
`MONGO_URI=mongodb://127.0.0.1:27099 DATABASE_NAME=drill`, run `python -m migrations upgrade`, seed, then the steps
above. Found during the first drill: a global `PYTHON` env var made the script use the wrong interpreter; it now
reads `CORESYNC_PYTHON` only.
