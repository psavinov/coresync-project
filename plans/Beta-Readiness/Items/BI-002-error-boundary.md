# BI-002 · No error boundary: any render error blanks the whole app

| Field | Value |
|-------|-------|
| **ID** | BI-002 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Blocker |
| **Area** | Frontend · shell |
| **Found in** | BR-05 |
| **Related tasks** | BR-05, BR-04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Gap

There was no React error boundary anywhere. One exception in any view unmounted the whole tree: a white page with no message and no way forward, for every tester who hit it.

## Proposal

Done: `components/common/ErrorBoundary.js` around the routes: translated fallback (en/es/ru) with Reload and Home, the error reported to `/api/v1/client-errors`, reset on navigation. 0.25 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] A throwing view shows the fallback, is reported, and navigating away recovers (`errorBoundary.test.js`, axe clean)
