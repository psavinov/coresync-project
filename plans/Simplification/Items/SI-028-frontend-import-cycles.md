# SI-028 · Break the 2 frontend import cycles (repeat rules, social card)

| Field | Value |
|-------|-------|
| **ID** | SI-028 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Rename/Move |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Frontend · canvas, profile |
| **Found in** | CS-11 (madge --circular) |
| **Related tasks** | CS-11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-028] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

madge found 2 cycles: `canvas/ActionEditor ↔ canvas/ActionSuggestions` (ActionSuggestions imported `normalizeRepeatRule` from the editor, the editor imports the suggestions hook) and `profile/SocialPrivacySettings ↔ profile/CommunitySetup` (the wizard imported `INTENTS`, `MATCH_LANGUAGES` and `PreviewCard` from the settings tab, which renders the wizard).

## Proposed change

`canvas/repeatRules.js` holds `RECURRENCE_RULES` + `normalizeRepeatRule`; `profile/socialOptions.js` the 4 option lists; `profile/PreviewCard.js` the card (default export, CONVENTIONS naming). Importers and 2 tests point at the new modules.

## Why it's behaviour-preserving

Code moved verbatim. One adjustment: `PreviewCard` read `canvas:` keys through the parent's `t`; the B-034 static check (namespaceLoading.test) requires the file reading a namespace to load it, so the card calls `useTranslation(['settings', 'canvas'])` itself (the same namespaces its parent loads; `CommunitySetup` is only mounted inside that parent, so they are always loaded and nothing suspends). Same keys, same text. `make verify-no-change` green (backend, contract, OpenAPI, API types, lint, typecheck, 1275 vitest tests incl. the request snapshot, i18n, contrast, build/budget); visual and E2E suites (Docker) not run: the rendered DOM is unchanged. Commit b47cad3.

## Payoff

Import cycles 2 → 0 (madge). ActionEditor −15 lines; SocialPrivacySettings −38 lines (net +10 with the 3 new modules).

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
