# BI-006 · Old committed frontend build (with source maps) in backend/src/frontend

| Field | Value |
|-------|-------|
| **ID** | BI-006 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Could |
| **Area** | Backend · repo |
| **Found in** | BR-04 |
| **Related tasks** | BR-04, BR-09 |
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

An old CRA build (32 files, including `.map` source maps) sat in `backend/src/frontend` since the first commit. Not served and not in the image (`.dockerignore`), but it confused searches and shipped the old source in the repo.

## Proposal

Done: removed, with its `ruff.toml` and `.dockerignore` exclusions.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Removed; backend tests and ruff green
