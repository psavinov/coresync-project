# SR-21 · GDPR data lifecycle: lawful basis, minimisation, retention, rights

| Field | Value |
|-------|-------|
| **ID** | SR-21 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P5 · Data privacy (GDPR) |
| **Estimate** | 1 d |
| **Depends on** | SR-01 |
| **Standards** | GDPR Art. 5, 6, 9, 12–22, 25, 30, 32; Spanish LOPDGDD |
| **Related tasks** | I-13.10–I-13.13, plan 05, plan 13 §13.2 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-001, SF-021, SF-034, SF-036, SF-039; in progress: SF-033; open: SF-015, SF-035.
- Done. SF-034 fixed (a4980af); SF-035, SF-036 open. Related open: SF-021 (avatar not exported), SF-015, SF-001.

## Objective

Every piece of personal data has a purpose, a legal basis and an end date, and users' rights work completely.

## Scope

**In:**

- All personal-data fields from SR-01; consent records; retention jobs; export; deletion; rectification; objection; restriction

**Out:** see README rules of engagement.

## Review checklist

- [x] Each field: purpose + basis + retention → [`inventory/gdpr-field-table.md`](inventory/gdpr-field-table.md). Without a purpose: legacy `gender`/`age_range`/`location` (purge already tracked, I-05.19/21). Without an end date: `audit_log`, orphan support tickets, backups → **SF-036**. `date_of_birth` kept for the age gate (minimisation option noted)
- [x] Special-category consent → `matching_values` is explicit, off by default, versioned (`CONSENT_VERSIONS`, server-side version, append-only `consents` with time + hashed IP), withdrawable in Settings with one switch; withdrawal hides the profile and purges candidates (`purge_match_candidates`). Free-text values/goals are the user's own notes (contract), but SC can appear in them → just-in-time notice missing (SF-039)
- [x] Retention jobs → `apply_retention` (inactive 18/24 mo, deliveries, job runs), TTLs on every operational collection, report and social retention jobs. **The inactive-account batch could starve → SF-034 (fixed)**. Logs: SF-001/SF-033; backups: SF-036; analytics 13 mo TTL ✅; email provider / AI / Stripe: not used (no AI provider, no Stripe, relay is deployment-specific → DPA E-13.04)
- [x] Deletion cascade → `test_deletion_completeness.py` scans the code and migrations: every collection is classified (owned or `NOT_USER_DATA` with reason) and a seeded doc in each owned collection is gone after `DELETE /users/<id>` (2065 tests pass today). External: S3 prefix erased; no other processor holds account data. Deletion ledger re-applies erasure after restore
- [x] Export → ZIP built from the erasure registry (new collections exported automatically), includes derived data (reports, `ai_summary`, AI cache, analytics events via actor, social), JSON; secrets left out. Gap: avatar bytes (SF-021, already open)
- [x] Rectification (PATCH user/profile, all fields editable; email via confirmed change), objection (marketing: settings switch, one-click `List-Unsubscribe`, complaint → withdrawn; `outbox` checks `subscribed_to_news` for marketing), analytics/AI/matching switches. Restriction (Art. 18): no self-service; handled by support on request — acceptable, must be stated in the policy (SF-039)
- [x] Inactive warning/deletion → `test_warn_at_18_months_then_delete_at_24_after_notice` + new batch test; job runs daily 04:00 UTC (`jobs/retention.py`). Fires only when `last_active_at` is set: sign-up creates a session (touch) and migration 0023 back-filled old users
- [x] Age gate → DOB required, under 16 rejected (`AGE_RESTRICTED`) before anything is written; a rejected sign-up stores nothing (only the per-IP rate-limit counter in Redis)
- [x] RoPA / DPIA → neither exists (`docs/compliance/` missing) while social and AI shipped → **SF-035**

## Method & tools

deletion/export test with a fully populated account, DB diff before/after

## Outputs

- Field → purpose/basis/retention table: [`inventory/gdpr-field-table.md`](inventory/gdpr-field-table.md)
- Findings filed: SF-034 (fixed), SF-035, SF-036

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-034](Findings/SF-034-retention-batch-starvation.md) | Inactive-account retention batch could starve | Low | ✅ Fixed |
| [SF-035](Findings/SF-035-no-dpia-ropa-for-shipped-special-category-processing.md) | Social matching and AI shipped without DPIA; no RoPA | Medium | ⬜ Open |
| [SF-036](Findings/SF-036-records-without-retention-period.md) | Audit log, orphan tickets, backups have no retention period | Low | ⬜ Open |

## Summary

**Covered:** every collection in the SR-01 data map (purpose, basis, retention, erasure, export), consent model and
withdrawal hooks, retention job and TTLs, deletion cascade test, export builder, rectification/objection paths,
age gate, RoPA/DPIA status.

**Solid:** erasure and export share one registry and a completeness test that fails on any unclassified
collection; consent records are append-only with server-side versions; special-category matching is opt-in,
explicit and fully undone on withdrawal; marketing objection is honoured on every channel; rejected sign-ups store
nothing; the deletion ledger survives restores.

**Fixed inline:** SF-034 (retention batch skips users still in their notice period; behaviour per user unchanged).

**Open:** SF-035 (DPIA + RoPA, Medium, legal), SF-036. Uncertain: real-scale behaviour of the retention job (only
unit-tested); Art. 18 restriction relies on a manual support process.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
