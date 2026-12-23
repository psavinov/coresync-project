# BR-07 · Accessibility and i18n code audit

| Field | Value |
|-------|-------|
| **ID** | BR-07 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P1 · Code readiness |
| **Estimate** | 0.5 d |
| **Depends on** | CS-15 |
| **Related tasks** | plans 01, 04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [x] 4. All Blocker and Must items closed (or accepted with a reason)
- [x] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Objective

Automated guards so accessibility and translations don't regress during the beta.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] axe checks in E2E on every critical screen (fail on serious/critical) — _`e2e/axe.js` (fails on serious/critical) in the visual suite on every screen × en/es/ru × light/dark (51 runs) and in plan 20 specs; component tests run axe too (`test-utils/axe`)_
- [x] Keyboard-only run of the critical journeys; focus management in dialogs (B-033) — _plan 20 A11Y-002 (whole app by keyboard) and A11Y-003 (dialogs trap and return focus, B-033) with specs in `20-21.spec.mjs`_
- [x] Pseudo-locale build to catch hard-coded strings and truncation — _`pseudoLocale.test.js` and `longStrings.test.js`; `npm run build` refuses a pseudo-locale bundle (postbuild budget)_
- [x] Plural rules (ru has 3+ forms), dates/numbers/currency via Intl in every language — _i18next plural keys with ru `_one/_few/_many`; `datesNumbers.test.js` checks Intl dates, numbers and currency in all three languages_
- [x] Missing-key detection fails CI/tests, not silently shows keys (B-034) — _`npm run i18n:check` (in `make frontend`) fails on a key missing in any language (1056 keys used). New: `errorCodes.test.js` fails on an untranslated API error code (BI-004). 120 "unused" keys are built dynamically (no action)_
- [x] Email templates rendered and checked in all three languages — _`test_email_templates.py` renders every template in en/ru/es against snapshots_

## Outputs

- Items filed

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

All guards were already in place (CS-15 and earlier work). The only addition is the error-code translation test (BI-004, from BR-05). No new items.

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
