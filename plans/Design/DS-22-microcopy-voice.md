# DS-22 · Microcopy and voice pass

| Field | Value |
|-------|-------|
| **ID** | DS-22 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P4 · UX and hints |
| **Estimate** | 1 d |
| **Depends on** | DS-19 |
| **Related tasks** | I-01, B-079 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Scope confirmed against the code, `Design-System.md` / `UX-Hints.md` and the DS-01 screenshots
- [x] 2. Implemented
- [x] 3. Tests added (unit, contrast check, visual snapshots light + dark, axe as relevant)
- [x] 4. Verified in the running app on the full matrix (light + dark × 375 / 768 / 1280 px, see `Design-System.md` §10); budgets green
- [x] 5. Docs updated (`docs/design-system.md`, gallery), task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, commit 3da87b7. Decisions: (1) Glossary lives in docs/design-system.md (new; the visual side stays in the gallery); es/ru keep their existing level and score terms (Esperado/Máximo, Норма/Максимум, Equilibrio/Баланс): one term per concept per locale rather than a retranslation. (2) 'log in' / 'login' everywhere in en (was mixed with 'sign in'); the passkey button became 'Use a passkey' so it doesn't read as a second 'Log in'. (3) 'Missed actions' → 'Not checked in yet'. (4) After a password reset the button is 'Log in' and opens the login dialog (was 'OK' that only closed). (5) The confirm dialog's default label is 'Continue' (every caller passes its own verb anyway). (6) Habits → actions, '(habits)' kept once in the import text for people coming from habit apps.

## Objective

Make labels, empty states, errors and confirmations self-explaining so fewer tips are needed: verbs on buttons, glossary nouns, kind wording for skipped/missed.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** N/A: copy only.
- **Mobile + desktop:** Button labels fit at 375 px in all three languages (no truncation of verbs); empty-state sentences ≤ 2 lines on mobile.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Glossary (value, goal, target levels, action, check-in, report, alignment) in `docs/design-system.md`; enforce in en, align ru/es — _docs/design-system.md: voice rules + glossary with es/ru columns; en enforced by src/__tests__/locales/voice.test.js_
- [x] Replace generic labels (OK, Submit, Yes/No) with verbs — _common action.ok removed (PasswordReset → 'Log in', ConfirmDialog default → 'Continue'); guard test_
- [x] Errors say what happened and what to do; no codes as the only text — _17 error messages in en/es/ru gained the next step; the HTTP fallback is a sentence with the code in brackets; guard test_
- [x] Empty-state sentences for every list — _audited: values, goals, today, report cards, history, inbox, community lists, review steps, goal ladder levels, chat start note all have one; passkeys use the section's info line_

## Outputs

- Locale updates (en, ru, es)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

The words now carry more of the explaining. A voice and glossary page (`docs/design-system.md`) is backed by a test on the English copy: no OK/Submit/Yes/No, 'action' not habit/task, 'log in' not sign in, no 'missed'. Errors say what to do next (en/es/ru). Kinder check-in wording. The DS-19 copy findings are closed: shorter email banner (F3), DOB reason (F7), 'What will you do?' with shorter reminder help (F12), 'Hide' with the existing undo (F14), and the 'skip is honest' line on Today. The en copy diff is saved in `audit/ds22/en-copy-diff.txt`.

## Acceptance criteria

- [x] No `OK`/`Submit` button labels in `src/locales/en` — _voice.test.js_
- [x] UX findings tagged "copy" in DS-19 all closed — _F3, F7, F12, F14, today.swipe note (audit/ux-findings.md)_
