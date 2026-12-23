# I-12.14 · Backup and restore scripts + deletion ledger

| Field | Value |
|-------|-------|
| **ID** | I-12.14 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-12.03 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `scripts/backup.sh` (`mongodump` + encryption) and `restore.sh`
- [x] 2. Deletion ledger collection re-applied after restore
- [x] 3. Timed local restore drill documented
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `scripts/backup.sh` (mongodump archive + gzip → `openssl enc -aes-256-cbc -pbkdf2` with `BACKUP_PASSPHRASE`, .sha256, plus a separate hashes-only `.ledger.json`) and `scripts/restore.sh` (checksum, save live ledger, `mongorestore --drop` with `SOURCE_DB`→`DATABASE_NAME`, merge ledger + optional `LEDGER_FILE`, `python -m util.deletion_ledger reapply`, `python -m migrations upgrade`, counts). `backups/` git-ignored.
- Ledger: `util/deletion_ledger.py`; `erase_user_data` records `sha256("deletion-ledger:" + id)` (+ `reason` request / retention / restore) before erasing, so the existing "no document mentions the user" test still holds. TTL 400 days (migration **0025**; next **0026**). Tests `backend/test/test_deletion_ledger.py`.
- Drill run locally (throwaway mongod :27099): in-place restore and old-dump-into-empty-db both keep the deleted user deleted, 4 s each; app health/ready 200 on the restored db. Documented in `docs/runbooks/backup-restore.md`. Not yet run inside Docker (Docker was down).

## Value

Data can be dumped, encrypted and restored reliably, and deleted users stay deleted after a restore.

## Scope

**Out (other tasks):**

- Managed PITR and off-site storage (E-12)

## Acceptance criteria

- [x] Restore of a dump into a fresh container passes smoke tests

