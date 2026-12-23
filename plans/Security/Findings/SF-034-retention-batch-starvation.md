# SF-034 · Inactive-account retention job could starve: warned users waiting out their notice filled every daily batch

| Field | Value |
|-------|-------|
| **ID** | SF-034 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Backend · retention / Privacy · storage limitation |
| **Found in** | SR-21 (manual + failing test) |
| **Reference** | GDPR Art. 5(1)(e), ASVS V14.2.4, CWE-400 |
| **Related tasks** | SR-21, I-13.12 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in a4980af (`[SF-034]`); regression test `test_users_waiting_out_the_notice_do_not_fill_the_batch`.

## Description

`util/retention.run` read `users` with `last_active_at < now − 18 months` and `.limit(500)`, with no sort. Users who had already been warned but weren't due yet (18–24 months inactive, or inside the 30-day notice) matched every day and did nothing, but they used up batch slots.

## Impact

Once more than 500 accounts sit in the warned window, the same 500 can come back every day: newer inactive accounts are never warned and due accounts are never deleted, so data is kept past the stated 24 months (privacy policy / `docs/privacy/retention.md`). Only happens at scale; no security impact. Low.

## Steps to reproduce / evidence

New test with `BATCH = 2`: three warned users still waiting, one new 18-month user, one due user. Before the fix: the batch returned only waiting users → `warned == []`, `deleted == []` (test failed). After: `warned == ['new']`, `deleted == ['due']`, waiting users untouched.

## Expected

Each run looks only at users with something to do, oldest first.

## Analysis

The query now selects users not yet warned, or users past 24 months whose warning is at least 30 days old, sorted by `last_active_at`. Behaviour for each selected user is unchanged (same warning email, same erasure cascade); only users who would have been skipped are left out of the batch.

## Acceptance criteria

- [x] Waiting users don't count against the batch (unit test)
- [x] Existing retention tests unchanged and passing
