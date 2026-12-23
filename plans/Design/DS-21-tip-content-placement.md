# DS-21 · Tip content and placement

| Field | Value |
|-------|-------|
| **ID** | DS-21 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P4 · UX and hints |
| **Estimate** | 0.75 d |
| **Depends on** | DS-20, DS-22 |
| **Related tasks** | I-01 (i18n), I-14.14 (help pages) |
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

- Done in ec45364.

## Objective

Write and place the confirmed tips (≤ 8) in en/ru/es, each linked to a help page where one exists, and fold existing prompts into the shared budget.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Each tip checked in both themes next to its anchor.
- **Mobile + desktop:** Each tip checked at 375 px in en-XA (longest pseudo-locale) and at 1280 px; anchors exist at both widths (or the tip has a mobile anchor).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Copy within limits (title ≤ 40, body ≤ 140), voice from `Design-System.md` §8; translations reviewed — _6 tips, all ≤ 40/140 in en/es/ru (unit test); voice checked against §8 / docs/design-system.md_
- [x] Anchors and triggers wired; retire events emitted by the features — _done in DS-20; DS-21 adds help links (values, targets, community-safety) shown as "Learn more"_
- [x] Install prompt, email banner, upgrade prompts, micro-survey join the budget — _Install, survey, review and insight already shared the slot (DS-20). The email-confirm banner joins first in priority, and its dismissal now lasts the session (F3). It doesn't block tips: it's a status line, and otherwise unverified users would never see a tip. Upgrade prompts: N/A, they answer the user's own action at a plan limit, not a proactive prompt. The undeliverable-email banner is an account problem (critical), so it stays outside the budget_
- [x] E2E: new user sees at most 2 tips in the first session of the core flow — _hints.spec.js "at most 2 tips in one session": map → goal targets → settings, 2 shown, the third held back_

## Outputs

- Tip strings in locales, registry entries

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

The tips catalogue is final at 6 (≤ 8) with copy within limits in all three languages. Three tips link to a help page. The design gallery shows every tip, and the 375 px layout walk checks them in en-XA, ru and es. The email-confirm banner takes the shared banner slot first and stays dismissed for the session. A new E2E proves the 2-tips-per-session budget across the core flow. Decisions: the confirm banner doesn't suppress tips; upgrade prompts and the bounce banner stay outside the budget. Verified: vitest 1475, lint, build, E2E 31, visual 48 (gallery hints rebaselined), layout 9. Artifacts: audit/ds21/.

## Acceptance criteria

- [x] Pseudo-locale overflow green
- [x] Core-flow E2E counts ≤ 2 tips per session
