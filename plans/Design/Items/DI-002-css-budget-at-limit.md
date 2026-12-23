# DI-002 · App CSS has no headroom for the redesign

| Field | Value |
|-------|-------|
| **ID** | DI-002 |
| **Type** | Design item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Budget |
| **Found in** | DS-03 |
| **Related tasks** | DS-03, I-09.24 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Gap confirmed (evidence: screenshot, measurement or user report)
- [x] 2. Done (code, asset, document or decision)
- [x] 3. Verified in the app (light + dark, mobile + desktop)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Closed by DS-03: 30.9 KB gzip, 4.1 KB free, budget unchanged.

## Gap

On the production image build failed because app CSS was 35 846 B gzip against the 35 840 B budget (fixed by removing a dead rule, commit 677b25c). New component styles in DS-10…DS-14 will exceed it immediately.

## Proposal

DS-03 frees ≥ 4 KB (unused Bootstrap partials and utilities, dead module rules, landing-only CSS into its chunk). If that isn't enough, raise the budget with numbers (e.g. 38 KB) as an explicit owner decision rather than one-byte trims.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Main CSS ≤ 31 KB gzip after DS-03, or a recorded owner decision on a new budget
