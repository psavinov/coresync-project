# SF-043 · Support account lookup writes the looked-up email address into the audit log for two years

| Field | Value |
|-------|-------|
| **ID** | SF-043 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: backend change and a one-off migration in the repo |
| **Area** | Backend · admin / audit |
| **Found in** | Follow-up review (manual code and config review of `main` at 2a9ca34) |
| **Reference** | GDPR Art. 5(1)(c), 5(1)(e), 17; ASVS V16.2.5; CWE-532 |
| **Related tasks** | SR-20, SR-21, SF-001, SF-036, BR-15, BI-014 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Found by code review.
- Fixed in `a4550b7`. `rbac.admin.audit_args` stores `email` query parameters as `[redacted]` in `admin.call` entries; migration 0061 redacts existing entries (the one documented exception in `test_audit_log_is_never_updated_or_deleted`). Tests in `test_support_accounts.py`; `audit.py` docstring and `retention.md` updated.

## Description

`admin_required` records every staff call as `admin.call` with `after={"args": request.args.to_dict()}` (`rbac/admin.py:102-104`). The lookup added takes the address in the query string: `GET /api/v1/admin/accounts?email=<address>&reason=<text>` (`support/accounts_controller.py:74-86`). Each lookup therefore stores the person's email address (and the free-text reason, which often repeats what the person wrote) in `audit_log`.

## Impact

`rbac/audit.py` and `docs/privacy/retention.md` both state that audit entries hold ids, never emails. The entries are kept 2 years (SF-036 TTL), are not touched by account erasure and are returned by `GET /admin/audit`. A deleted user's address stays readable to staff for up to two years, and the lookup of an address that has no account is stored too. Staff-only exposure, small volume: Low.

## Steps to reproduce / evidence

1. As an admin: `GET /api/v1/admin/accounts?email=someone@example.com&reason=ticket T1`.
2. `db.audit_log.find({action: "admin.call"}).sort({at: -1}).limit(1)` → `after.args.email` holds the address in clear.

## Expected

The audit trail shows who looked up which account and why, by user id (the handler already records `account.lookup` with the id and reason); no email address is stored.

## Analysis

Fix idea: in `admin_required`, drop or hash known personal query parameters (`email`) before recording, or move the lookup to `POST` with a JSON body; cap or drop `reason` in the generic `admin.call` entry (the specific entry keeps it). Migration: unset `after.args.email` on existing `admin.call` entries. Similar spot: `note` query parameters in `rbac/admin_controller.py:307,342` are free text typed by staff (keep, but say so in `retention.md`). The edge and SPA access logs don't log query strings (SF-001), so they are not affected.

## Acceptance criteria

- [x] No email address in `audit_log` after a lookup (test); existing entries cleaned by a migration
- [x] `retention.md` and the `audit.py` docstring match what is stored
