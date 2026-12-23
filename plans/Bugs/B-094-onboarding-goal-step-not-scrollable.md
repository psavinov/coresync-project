# B-094 · Onboarding: a long step can't be scrolled, Next is reachable only with Tab

| Field | Value |
|-------|-------|
| **ID** | B-094 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · canvas layout / onboarding |
| **Found in** | owner report; testplans 04 ONB-013 |
| **Related tasks** | I-04.26, DS-15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reported by the owner; fixed the same day.

## Description

With 4 values that all have suggested goals, the "Pick a goal for each value" step is taller than the window, but the wheel/trackpad doesn't scroll it; Back/Next can only be reached by tabbing.

## Steps to reproduce

1. New account, 1280 × 720. 2. Pick Health, Family, Knowledge, Learning; Next; Next. 3. Scroll with the wheel.

## Expected

The page scrolls to Next.

## Actual

Nothing scrolls; the end of the step is clipped.

## Analysis

The wizard is a `<section>`, and base.css gives every `section` `overflow: hidden`. In the canvas container (a scrolling flex column) a flex item with overflow other than visible has min-height 0, so it shrank to the window and clipped its own end; the container had nothing to scroll.

## Fix

`canvas.module.css`: `.canvas-container > * { flex-shrink: 0; }`: a page never shrinks, the container scrolls. Covers any page built on a `<section>`. ONB-013 spec scrolls with the wheel and checks Next is on screen.

## Acceptance criteria

- [x] ONB-013 passes.
