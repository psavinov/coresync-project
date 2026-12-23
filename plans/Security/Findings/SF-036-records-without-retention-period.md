# SF-036 · Some personal data has no retention period: audit log, orphan support tickets, backups are never pruned

| Field | Value |
|-------|-------|
| **ID** | SF-036 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: periods proposed in the finding (owner decision REPORT §3); TTL indexes + backup pruning |
| **Area** | Privacy · storage limitation / Ops · backups |
| **Found in** | SR-21 (code + runbook review) |
| **Reference** | GDPR Art. 5(1)(e), 13(2)(a); ASVS V14.2.4 |
| **Related tasks** | SR-21, I-13.12, I-12.14 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commits 82618ab (backup pruning in `backup.sh` via `scripts.backup_tool prune`: every run 35 d, first of month until 365 d, refuses ≥ 400 d) and 2cb6447 (migration 0057: TTL `ttl_audit_log` on `audit_log.at`, 730 d; `apply_retention` purges tickets with `user_id: None` 365 d after `last_message_at`). Periods = the ones proposed in this finding (owner decision REPORT §3). `docs/privacy/retention.md` rows for audit log, orphan tickets, backups; privacy policy en/ru/es 'How long we keep it' updated (clarification only, shorter periods → no consent version bump). Tests: `test_retention.py` (orphan purge, TTL index), `test_backup_tool.py` (prune). Legal hold: documented as 'copy entries out first', no code.
- Decision (owner, REPORT.md §3): Fix.
- Filed. Needs an owner decision on periods; then TTL indexes / a prune step.

## Description

Three stores have no end date: (1) `audit_log` (staff actor and target user ids, hashed IP, before/after of admin changes) has no TTL and isn't in `docs/privacy/retention.md`; (2) support tickets of deleted or unknown senders are kept until staff delete them (retention.md: “no automatic expiry yet”); (3) `scripts/backup.sh` never deletes old backups, while `backup-restore.md` says no backup may outlive the 400-day deletion-ledger TTL.

## Impact

Data about people (including deleted users' ids in the audit trail, and free-text tickets from non-users) is kept indefinitely, which the privacy policy can't truthfully describe. A backup older than 400 days restored after the ledger expired would bring deleted accounts back. Low.

## Steps to reproduce / evidence

1. `backend/src/db/indexes.py` 170–172: `audit_log` indexes `at`, `actor_at`, `target_at`, none with `expireAfterSeconds`.
2. `docs/privacy/retention.md`: support tickets row; no `audit_log` row.
3. `scripts/backup.sh`: writes `coresync-<db>-<time>.archive.gz.enc`, no pruning; `docs/runbooks/backup-restore.md` § Deletion ledger: “keep no backup longer than that”.

## Expected

Each store has a stated period, enforced by code or by a documented, automated job.

## Analysis

Suggested: audit log 2 years (TTL on `at`, kept longer only under legal hold), orphan tickets 1 year after the last message, backups pruned at e.g. 35 days (daily) / 12 months (monthly), always under 400 days, by the backup job itself. Add the rows to `retention.md` and to the privacy policy (SF-039).

## Acceptance criteria

- [x] `audit_log` and orphan tickets have TTLs (or a decision recorded as ⚪)
- [x] Backup job prunes by age < 400 days; retention.md updated
