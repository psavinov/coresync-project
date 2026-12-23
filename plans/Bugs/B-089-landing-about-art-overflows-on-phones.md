# B-089 · Landing: the About drawing widens the page past a phone screen before it reveals

| Field | Value |
|-------|-------|
| **ID** | B-089 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · landing |
| **Found in** | testplans 01 PUB-031 (new), 375 px, run |
| **Related tasks** | DS-17 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed in the same pass as the test-plan update (the owner was told). Regression: PUB-031.

## Description

At 375 px the About drawing (DS-17) starts 1.5 rem to the right (`data-reveal="fade-left"`) and sticks out 24 px past
the screen until it scrolls into view.

## Steps to reproduce

1. Open `/` at 375 px wide; measure `[class*="about-art"]` before scrolling to About.

## Expected

Nothing wider than the screen.

## Actual

The column's right edge at 399 px.

## Analysis

`styles/base.css` `[data-reveal="fade-left"] { transform: translateX(1.5rem) }`. Fix: on ≤ 768 px a not-yet-revealed
fade-left element rises instead (`translateY`).

## Acceptance criteria

- [x] PUB-031: no horizontal overflow at 375 px.
