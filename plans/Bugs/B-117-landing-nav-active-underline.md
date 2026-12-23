# B-117 · Landing top menu doesn't underline the section in view (Home, About, Pricing, Contact)

| Field | Value |
|-------|-------|
| **ID** | B-117 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Cosmetic |
| **Area** | Frontend (`components/Header.module.css`) |
| **Found in** | landing page header, desktop, both themes |
| **Related tasks** | B-002, B-083 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

The landing page's top menu should underline the section currently in view (Home by default, About, Pricing, Contact), and only those links. No link was underlined (only on hover).

## Analysis

Section tracking works: the link in view gets `.active` and `aria-current="page"`. But B-083 added `:not(.btn-top)` to the rule that hides the underline, raising its specificity (3 classes) above the `span.active` rule that shows it (2 classes), so the underline stayed hidden. Hover still worked: same specificity, later in the file.

## Fix

The "shown" rule targets `.cs-section-link.active:not(.btn-top)`: as specific as the hidden rule and later, and only the four section links (no other nav item or button). The mobile sheet still shows no underline (its rule is more specific).

Checked in Chromium, light and dark: Home underlined at the top; About, Pricing, Contact each underlined when scrolled to, only one at a time.

## Acceptance criteria

- [x] The section in view is underlined; others aren't.
- [x] `cssArchitecture.test.js` "[B-117] …".
