# DI-004 · Login dialog reopens when the landing page is reloaded after /?login=1

| Field | Value |
|-------|-------|
| **ID** | DI-004 |
| **Type** | Design item |
| **Status** | ✅ Done |
| **Priority** | Should |
| **Area** | UX |
| **Found in** | DS-01 |
| **Related tasks** | DS-01, B-015 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Gap confirmed (evidence: screenshot, measurement or user report)
- [x] 2. Done (code, asset, document or decision)
- [x] 3. Verified in the app (light + dark, mobile + desktop)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Confirmed by the owner; fixed in commit af85792 (bug record B-086). Header asks App to drop `login` from the history state as soon as the dialog opens (other state kept); covers /?login=1 and the guarded-route redirect. routing.test (fails without the fix) + E2E reload check in mobile-overlays.spec.

## Gap

`LoginLink` turns `/?login=1` into `/` with history state `{login: true}`; closing the dialog doesn't clear that state, so a reload (or `page.goto('/')` in tests) opens the login dialog again. Seen while scripting the DS-01 audit: the mobile menu couldn't be clicked because the dialog had come back.

## Proposal

On close, replace the history entry without the `login` state (`navigate('.', { replace: true, state: null })`); add a unit test (close → reload → no dialog). This is a bug rather than design work: file it as B-NNN in `plans/Bugs/` when it's picked up.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Reloading `/` after closing the login dialog opened via `/?login=1` shows no dialog
