# SF-037 · Withdrawing analytics consent stops new identified events but keeps the ones already linked to the user

| Field | Value |
|-------|-------|
| **ID** | SF-037 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Backend · analytics / Privacy · consent |
| **Found in** | SR-22 (code review) |
| **Reference** | GDPR Art. 7(3), 17(1)(b); LSSI art. 22.2 |
| **Related tasks** | SR-22, I-14.05, I-13.10 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Owner chose **unlink** (keep anonymized). Fixed in the `[SF-037]` commit: `@on_withdraw("analytics")` sets `actor: null` on the user's events for every stored salt; events stay as anonymous counts, `metrics_daily` unchanged, export no longer links them. Privacy policy (en/ru/es) states it. Test `test_withdrawing_analytics_consent_unlinks_past_events` (fails without the hook); backend 2067 passed.
- Decision (owner, REPORT.md §3): Fix (delete vs unlink still to choose).
- Filed, not fixed: deleting past events changes KPI history, so it needs the owner's decision.

## Description

`auth/consents.py` registers withdrawal hooks for `ai_suggestions` (drops drafts and recaps) and `matching_values` (purges candidates), but none for `analytics`. After withdrawal, events recorded under consent keep their HMAC `actor` and stay linkable to the user until the salt expires (rotation 90 days + overlap), and the events themselves stay 13 months.

## Impact

A user who withdraws consent still has a pseudonymous behaviour history tied to them for up to ~3–4 months, with no remaining legal basis (Art. 17(1)(b)). It's also exported with their data, which is consistent but shows the data is still linked. Low: pseudonymous, no identifiers in props.

## Steps to reproduce / evidence

`ON_WITHDRAW` in `backend/src/auth/consents.py`: `@on_withdraw("ai_suggestions")`, `@on_withdraw("matching_values")` only. `util/account_deletion.py` shows the same events can be found per user (`actor_for(user_id, salt)` for every stored salt), so deletion on withdrawal is possible.

## Expected

Withdrawal stops the processing and removes (or irreversibly unlinks) data collected under that consent.

## Analysis

Add `@on_withdraw("analytics")` that deletes (or sets `actor: null` on) `events` whose actor matches any stored salt for the user. Unlinking keeps aggregate counts (`metrics_daily` is already actor-free). Settings help text doesn't promise deletion today, so the policy text must match whichever is chosen.

## Acceptance criteria

- [x] Decision: unlink (owner)
- [x] Hook + test: after withdrawal no event carries an actor derived from the user
