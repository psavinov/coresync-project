# DI-005 · New values default to importance 1, the lowest

| Field | Value |
|-------|-------|
| **ID** | DI-005 |
| **Type** | Design item |
| **Status** | ✅ Done |
| **Priority** | Should |
| **Area** | UX |
| **Found in** | DS-01 |
| **Related tasks** | DS-23, DS-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Gap confirmed (evidence: screenshot, measurement or user report)
- [x] 2. Done (code, asset, document or decision)
- [x] 3. Verified in the app (light + dark, mobile + desktop)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Owner asked for the recommendation and to apply it. Decision: default 3 (middle of 1–5), as onboarding already does; applied to the goal editor too (same default of 1). Commit 08d8474; values.test / goals.test assert weight 3 for an untouched slider.

## Gap

`ValueEditor.js:31` starts `weight` at 1. A value the user just chose as important starts as "matters a little", so the report underweights it unless the user notices the slider (seen in the DS-01 value-editor screenshots: "Importance: 1").

## Proposal

Default to 3 (middle) per `UX-Hints.md` §2.4, in DS-23; check the onboarding wizard's importance step uses the same default.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] A new value without slider interaction is saved with weight 3 — _and a new goal (values.test, goals.test)_
