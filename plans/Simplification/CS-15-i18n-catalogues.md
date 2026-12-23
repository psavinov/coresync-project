# CS-15 · i18n catalogues and usage

| Field | Value |
|-------|-------|
| **ID** | CS-15 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P3 · Frontend |
| **Estimate** | 0.5 d |
| **Depends on** | CS-04 |
| **Related tasks** | plan 01, B-034 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; nothing pending.

## Objective

Catalogues hold only used keys, organised the same way in en/ru/es, read the same way in code.

## Scope

**In:**

- Translation JSON, namespaces, `useTranslation` usage, backend email strings

**Out:** Wording changes

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Unused and duplicated keys (same text, same meaning) across namespaces
- [x] Same structure and key order in en/ru/es; missing keys reported
- [x] Code follows the single `useTranslation` + `common:` prefix rule everywhere
- [x] Backend vs frontend duplicate strings (emails) — one owner per string
- [x] Resolved-string baseline from CS-02 unchanged

## Method & tools

i18next-parser / custom key scanner

## Outputs

- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-008 | Remove 17 unused catalogue keys (en/ru/es) | P1 | Low | ✅ Done |
| SI-009 | useTranslation('common') instead of the implicit default | P2 | Low | ✅ Done |

## Summary

Removed 17 unreferenced keys ×3 locales (the checker reports 101, most are false positives from array namespaces and dynamic prefixes: worth teaching the checker, not done here). 44 `useTranslation()` calls now name `common`. Parity en/ru/es intact. Backend/email duplicates: not found.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
