# RI-007 · Weekly review progress lives in localStorage, so it doesn't resume on another device

| Field | Value |
|-------|-------|
| **ID** | RI-007 |
| **Type** | Report item |
| **Status** | ⬜ Open |
| **Priority** | Should |
| **Area** | Backend |
| **Found in** | RP-05 |
| **Related tasks** | RP-05, I-02.22 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Gap confirmed (evidence: file and line, or a screenshot)
- [ ] 2. Done (code, document or decision)
- [ ] 3. Verified (test, or in the running app)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Split out of RP-05 (its checklist line "Review progress moves from localStorage to the server") to keep RP-05 to the
  recap and the focus loop. RP-05 already reads last week's focus from the server (`GET /users/{id}/focus`), so the
  part that carries over between weeks works across devices; only a review *in progress* doesn't.

## Gap

`report/reviewState.js` keeps `{step, kept, focus, finished}` under `coresync.review.<user>.<week>` in
`localStorage` (`ReviewPage.js` writes it on every change). A review started on the laptop starts over on the phone,
and clearing site data loses it.

## Proposal

A small `review_progress` doc per user and ISO week (`_id = <user>:<week>`, same four fields, TTL 14 days):
`GET/PUT /users/{id}/review/progress` (own user only, body ≤ 1 KB, validated: step 0–2, ids that are the user's
open goals, focus ≤ 3). `ReviewPage` loads it, falls back to the local copy once and uploads it, then writes through
(debounced). ≈ 0.5 d.

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [ ] A review started on one device continues at the same step with the same picks on another
- [ ] An old local copy is migrated once; nothing is lost on the first load after the change
- [ ] Another user's progress can't be read or written
