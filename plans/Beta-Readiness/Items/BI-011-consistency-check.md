# BI-011 · No check for broken references between collections

| Field | Value |
|-------|-------|
| **ID** | BI-011 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Should |
| **Area** | Backend · data |
| **Found in** | BR-03 |
| **Related tasks** | BR-03, BR-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; first run on the beta environment pending (BR-10).

## Gap

Nothing detected rows pointing at a deleted user, value, goal or action, or emails stored un-normalised. Run on the local dev database it found one account's data left behind (values, goals, actions, check-ins, consents, profile): that account was removed outside the app (it isn't in the deletion ledger), so not a product bug, but nothing would have told us.

## Proposal

Done: `util/consistency.py` (user-owned collections from the account-deletion lists, value/goal/action/check-in references, email normalisation and case-insensitive duplicates; ids only), CLI `python -m scripts.consistency_check` (exit 1 on findings), nightly job `check_consistency` 04:50 UTC recording findings as an error group (emails ops the first time). 0.25 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] `test_consistency.py`; job registered (catalogue, metrics lists)
- [ ] Run once on the beta environment after the first deploy (BR-10)
