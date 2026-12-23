# BI-009 · Social API ignored the `social` rollout flag

| Field | Value |
|-------|-------|
| **ID** | BI-009 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Backend · social / Frontend · settings |
| **Found in** | BR-17 |
| **Related tasks** | BR-17, BR-19, SR-12, E-13.06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Gap

The `social` flag hid Community in the SPA only. With it dark, anyone could still call Discover, invites, contacts and chat directly, and the Settings › Social & privacy tab still let people opt in to matching on their values (special-category data) for a feature nobody could see.

## Proposal

Done: `social/rollout.py` `@social_rollout` on all 14 Discover/invite/contact/chat routes → 404 `SOCIAL_OFF` (translated) while the flag is off for the user; blocking and reporting stay open. The matching section of Settings › Social & privacy shows only while the flag is on. 0.25 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] `test_social_rollout.py` (off, cohort, on); `settingsTabs.test.js`
- [x] E2E (plan 15) still runs with the flag on via global setup
