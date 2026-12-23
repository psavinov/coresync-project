# BI-003 · A tab opened before a deploy breaks on the next lazy-loaded view

| Field | Value |
|-------|-------|
| **ID** | BI-003 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Frontend · shell |
| **Found in** | BR-05 |
| **Related tasks** | BR-05, BR-08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; check across a real deploy in BR-10.

## Gap

Views are lazy chunks with hashed names. After a deploy the old chunks are gone, so an open tab failed to load Help, Report, Pricing… (blank, unhandled rejection).

## Proposal

Done: `util/staleBuild.js` reloads once on `vite:preloadError` (at most once a minute, no loop); if that doesn't help, the error boundary shows "CoreSync has been updated · Reload". The service worker already serves navigations network-first. 0.1 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Unit tests for the reload guard and the "updated" fallback
- [ ] Checked on staging across a real deploy (BR-10)
