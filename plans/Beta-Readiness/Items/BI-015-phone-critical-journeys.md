# BI-015 · Critical journeys on phone layouts (Pixel, iPhone)

| Field | Value |
|-------|-------|
| **ID** | BI-015 |
| **Type** | Readiness item |
| **Status** | ⬜ Open |
| **Priority** | Should |
| **Area** | Tests |
| **Found in** | BR-06 cross-browser run |
| **Related tasks** | BR-06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [ ] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the beta/staging environment (test, drill or check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Desktop Chromium, Firefox and WebKit pass all critical journeys.

## Gap

The 11 critical journey specs use the desktop header (Log in, Sign up, profile menu); on a phone those sit behind the header menu and the bottom tab bar replaces the nav, so all 22 phone runs fail at the first step.

## Proposal

Phone-aware helpers (open the header menu, use the tab bar) and phone variants of the 11 journeys in projects `android` (Pixel 7) and `iphone` (iPhone 14).

## Decision (only for ⚪ Deferred)

Wave 1 goes ahead with a manual phone check before each wave (specs README); automated phone runs before wave 2.

## Acceptance criteria

All 11 critical journeys pass on both phone projects
