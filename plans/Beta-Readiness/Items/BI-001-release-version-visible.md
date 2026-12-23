# BI-001 · Release version not visible in the API or the SPA

| Field | Value |
|-------|-------|
| **ID** | BI-001 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Backend · health / Frontend · footer |
| **Found in** | BR-04 |
| **Related tasks** | BR-04, BR-14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. The deploy still has to pass a real release tag (BR-14 release process).

## Gap

Testers' reports and deploys couldn't be matched to a build: no `/version` endpoint, `APP_VERSION` never set by compose, and the SPA showed its release only inside error reports.

## Proposal

Done: `GET /version` (public) and `version` in `/health/live`, from `APP_VERSION` (compose sets it to `VITE_RELEASE`); the footer shows "· version X" when the build has a release (not in dev or visual tests). 0.1 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] `/version` and `/health/live` name the build; test in `test_health.py`
- [x] Footer shows it in en/es/ru
- [ ] Release tag set by the deploy (BR-14)
