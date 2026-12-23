# SI-008 · Remove 17 unused catalogue keys from en/ru/es

| Field | Value |
|-------|-------|
| **ID** | SI-008 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Remove |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Frontend |
| **Found in** | CS-15 (checker output filtered for array namespaces and dynamic prefixes, then grep over src, e2e, backend, docs) |
| **Related tasks** | CS-15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-008] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

The i18n checker lists 101 "unused" en keys, but most are false positives (multi-namespace `useTranslation([...])`, dynamic prefixes). After filtering, 17 keys are referenced nowhere (canvas: value.card.select/show_goals/edit_named/delete_named, value.editor.catalog_placeholder/catalog_failed, value.catalogue.selected, today.title; common: app.name, action.add, action.back, nav.my_coresync, nav.breadcrumb, language.en/ru/es, form.optional). `signup.google` and `value.editor.colour_choose` are pinned by `enCatalogue.test.js`, so they stay.

## Proposed change

Delete those keys in en, ru and es (51 entries). JSON formatting unchanged.

## Why it's behaviour-preserving

No code, test, email or backend path reads them; i18n parity and the vitest suite are green. Commit a5e47ed.

## Payoff

Smaller catalogues, fewer strings for translators.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
