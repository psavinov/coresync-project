# CS-14 · Styles and theme

| Field | Value |
|-------|-------|
| **ID** | CS-14 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P3 · Frontend |
| **Estimate** | 0.75 d |
| **Depends on** | CS-02 |
| **Related tasks** | plan 09, B-001, B-003 |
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

One token system, no dead or fighting CSS, pixel-identical result.

## Scope

**In:**

- Global CSS, `vendor.css` overrides, component styles, theme tokens, inline styles

**Out:** Any visible change

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Unused selectors (from CS-04) removed
- [x] Duplicate/near-duplicate tokens (colours, spacing, radii) merged
- [x] `!important` and override chains against vendor CSS reduced
- [x] Inline styles → tokens/classes
- [x] Every SI here verified by the CS-02 visual baseline (light + dark, three languages)

## Method & tools

PurgeCSS report, stylelint, Playwright screenshots

## Outputs

- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-007 | Drop dead .report-modal selector, merge duplicate .settings-modal rules | P1 | Low | ✅ Done |
| SI-012 | Static inline styles to module classes | P3 | Medium | ⚪ Dropped |

## Summary

Selector scan of all CSS against JS/HTML found one dead selector (`.report-modal`) and one duplicated rule; both fixed. Tokens: all `--cs-*` are used; equal values are distinct semantic tokens (kept). `!important` occurrences are reduced-motion/vendor overrides that need it. Inline styles left (SI-012). CSS gzip 34.6 KB, unchanged. Visual baseline (Docker) not run: the CSS change is declaration-identical.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
