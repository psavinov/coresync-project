# RI-004 · Check-in notes are stored but can't be written or read anywhere

| Field | Value |
|-------|-------|
| **ID** | RI-004 |
| **Type** | Report item |
| **Status** | 🟨 In progress |
| **Priority** | Could |
| **Area** | UI |
| **Found in** | RP-03 |
| **Related tasks** | RP-03, RP-05, I-02.04, SR-21 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Gap confirmed (evidence: file and line, or a screenshot)
- [ ] 2. Done (code, document or decision)
- [ ] 3. Verified (test, or in the running app)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Partly built since (I-16.15): after Skip, Today offers quick reasons and a note of up to 280 characters (`canvas/SkipReason.js`). Left: a note after Done, and showing notes in the day detail, the review and the recap.

## Gap

The check-in API accepts a short note (`POST /users/{id}/actions/{aid}/logs {date, status, note?}`, stored by `util/action_logs.record_check_in`), as plan 02 §2.4 designed. No screen sends one: the frontend's check-in calls pass only the date and status, and nothing displays notes. So the report can say *that* an action was skipped four times and never *why*, which is the part a person would want to read back in a weekly recap or in the review's "missed" step.

## Proposal

Optional, one tap deep, never required: after Skip (and on long-press / "add a note" after Done) offer a 280-character note with three quick reasons as chips (no time · no energy · not relevant any more). Show notes in the rhythm day detail (RP-03), in the review's missed step, and the most frequent skip reason per action in the "never done" suggestion. Notes are free text about a person's life: keep them out of analytics, logs, AI prompts (unless the AI opt-in covers them, to be decided) and snapshots; confirm they're in the data export and erased with the account (SR-21). ≈ 1.5 d. Could become a sixth feature if RP-03 shows people want the "why".

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [ ] A note can be added when skipping, read back in the report's day detail, edited and removed
- [ ] Notes appear in the data export and nowhere else outside the user's own screens
