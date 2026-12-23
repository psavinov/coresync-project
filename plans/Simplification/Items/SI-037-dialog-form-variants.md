# SI-037 · Remaining dialog, form and formatter variants

| Field | Value |
|-------|-------|
| **ID** | SI-037 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Merge |
| **Priority** | P3 |
| **Risk** | Medium |
| **Area** | Frontend · dialogs, forms |
| **Found in** | CS-12 (CONVENTIONS dialogs/forms rows, grep) |
| **Related tasks** | CS-12, B-033 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-037] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

2 react-bootstrap `<Modal show>` (FeedbackProvider confirm, ReConsent static backdrop); auth/settings forms with their own error state instead of `useFieldErrors`; 4 inline `Intl`/`toLocale*` date formatters (Passkeys, CalendarFeed, Chat, errorMessages); editors' Close/Save footers (3 × 4 lines).

## Proposed change

None.

## Why it's behaviour-preserving

n/a

## Payoff

n/a

## Decision (only for ⚪ Dropped)

CONVENTIONS already lists the 2 modals as exceptions unless focus/Escape/backdrop stay identical (ReConsent must not close on Escape). Moving auth forms to `useFieldErrors` changes DOM, focus order and announced text. The 4 formatters differ in style (date vs date+time) and locale source (`i18n.language` vs `activeLanguage()`), so one helper would change output for someone. The footers are 4 readable lines; a component would hide which button is primary.

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
