# SF-023 · Backups use unauthenticated AES-CBC and pass the Mongo password on the command line

| Field | Value |
|-------|-------|
| **ID** | SF-023 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: script change (openssl + HMAC, URI via config file); drill on the local stack |
| **Area** | Ops · backups |
| **Found in** | SR-16 (script review) |
| **Reference** | ASVS V11.3.2, V14.2.4, CWE-353, CWE-214 |
| **Related tasks** | SR-16, I-12.14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 82618ab: `backend/src/scripts/backup_tool.py` — AES-256-GCM STREAM (1 MiB chunks, nonce = prefix|counter|last flag, header as AAD, PBKDF2-SHA256 600k from BACKUP_PASSPHRASE in env); `backup.sh` verifies right after writing, `restore.sh` authenticates the whole file before step 1; legacy `.enc` only with ALLOW_LEGACY_BACKUP=1 + .sha256. Mongo tools get the URI via a 0600 `--config` YAML, the smoke check uses pymongo with env (mongosh with URI in argv removed). Drill (mongod --auth, password with a quote): password seen in `ps` 0× (old script: seen); tampered / truncated / wrong-passphrase files refused with the db untouched; good restore ok. Tests: `test_backup_tool.py` (round trip incl. chunk edges, bit flip, chunk swap, truncation at/inside chunk, appended bytes, salt swap, legacy file, absurd PBKDF2 count). Runbook `backup-restore.md` updated.
- Decision (owner, REPORT.md §3): Fix.
- Small script change; needs a decision on the tool (age vs. openssl + HMAC) and a restore drill afterwards.

## Description

`scripts/backup.sh` encrypts with `openssl enc -aes-256-cbc -pbkdf2` (no MAC) and writes an unkeyed `.sha256` next to the file. `mongodump --uri="$uri"` / `mongoexport --uri=…` put the full URI, including the app user's password, in the process arguments.

## Impact

Integrity: someone who can write to the backup store can swap or truncate a backup; the checksum next to it can be rewritten too, so only gzip's CRC catches random damage (no cryptographic check before `mongorestore --drop`). Confidentiality: on a shared host, `ps` shows the Mongo password to other local users while the dump runs. Low (needs host or backup-store access).

## Steps to reproduce / evidence

`scripts/backup.sh` lines with `openssl enc -aes-256-cbc` and `mongodump --uri="$uri"`; `scripts/restore.sh` decrypts the same way.

## Expected

Authenticated encryption (e.g. `age`, or openssl + a keyed HMAC verified before restore); credentials passed via `--config` file (0600) or env, not argv.

## Analysis

Switch to `age -p`/recipient keys (AEAD, streaming), or keep openssl and add `openssl dgst -sha256 -hmac` with a key derived from the passphrase, checked in `restore.sh` before decrypting. For mongodump use `--config=<yaml with uri>` written with umask 077. Retention and ledger handling are fine (400-day ledger TTL ≥ backup life is documented).

## Acceptance criteria

- [x] A modified backup is refused before restore (drill)
- [x] No password visible in `ps` during backup/restore
