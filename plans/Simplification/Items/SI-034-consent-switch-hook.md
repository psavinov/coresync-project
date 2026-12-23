# SI-034 · Share the save-at-once consent switch of Privacy and AI settings

| Field | Value |
|-------|-------|
| **ID** | SI-034 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Frontend · settings |
| **Found in** | CS-12 (jscpd PrivacySettings/AiSettings) |
| **Related tasks** | CS-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-034] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`PrivacySettings` and `ai/AiSettings` had the same state + `consentAPICall` handler (only kind and profile field differ).

## Proposed change

`privacy/useConsentSwitch(kind, field)` → `[state, onChange]`.

## Why it's behaviour-preserving

Same call (`kind`, `granted`, source `settings`), same profile update and messages; `PrivacySettings.test` and `aiSettings.test` cover save, error and the profile flag. `make verify-no-change` green (backend, contract, OpenAPI, API types, lint, typecheck, 1275 vitest tests incl. the request snapshot, i18n, contrast, build/budget); visual and E2E suites (Docker) not run: the rendered DOM is unchanged. Commit a0920e6.

## Payoff

−22 lines in the two components, +26 for the hook (net +4, the doc comment); one place for the save-at-once consent pattern.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
