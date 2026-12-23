# B-074 · Reduce motion doesn't stop smooth scrolling: `[data-motion=reduce] *` misses `<html>`

| Field | Value |
|-------|-------|
| **ID** | B-074 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · `styles/base.css` (I-09.21) |
| **Found in** | Settings › Appearance (APP-003) |
| **Related tasks** | I-09.21, I-04.20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. base.css: `[data-motion="reduce"]` added to the existing reduce-motion selector list (no new rule; CSS budget still OK at 35.0 KB). Testplan APP-003 asserts 'auto' with Reduce motion on and 'smooth' after turning it off; passes.


## Description

With Reduce motion on, `<html data-motion="reduce">` is set and descendant animations stop, but `<html>` keeps Bootstrap's `:root { scroll-behavior: smooth }`, so the skip link and any in-page `#anchor` still scroll smoothly. The OS media query path is fine because it targets `*` including `:root`.

## Steps to reproduce

1. Settings › Appearance › tick Reduce motion.
2. In DevTools: `getComputedStyle(document.documentElement).scrollBehavior`.
3. Use "Skip to content" or an in-page anchor.

## Expected

No smooth scrolling (APP-003).

## Actual

`scrollBehavior` is `smooth`. JS scrolls (`ScrollContext`) do respect the setting.

## Analysis

Add `[data-motion="reduce"] { scroll-behavior: auto !important; }` (the element itself) next to the existing descendant rule.

## Acceptance criteria

- [x] With Reduce motion on, `<html>` computed scroll-behavior is `auto`
- [x] Off: unchanged
