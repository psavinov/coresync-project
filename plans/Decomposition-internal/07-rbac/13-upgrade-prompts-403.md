# I-07.13 · Upgrade prompts and graceful 403 handling

| Field | Value |
|-------|-------|
| **ID** | I-07.13 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-07.12, I-01.11 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.5 Frontend |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `<UpgradePrompt feature>` component
- [x] 2. Global handler for `FEATURE_NOT_AVAILABLE` / `LIMIT_REACHED` with localized messages
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** backend: `Role.rank` (+ seed ranks, admin API field, migration **0033_role_rank**), `rbac/upgrades.py` (lowest-rank billing role that improves the feature), `upgrade` in both 403 bodies (`decorators.py`), `upgrades` map in `/me/entitlements`; tests `backend/test/test_rbac_upgrades.py`. Frontend: `errors:plan.*` in en/ru/es (feature names, limit/period/next-plan sentences, plan names), `planMessage`/`featureName`/`upgradeSentence` in `util/api/errorMessages.js` used by `toUserMessage` (so every API error carries it); `components/common/UpgradePrompt.js` (+ module CSS, role=note, link to new help page `plans` in 3 languages, listed in index). Used in ReportPage (instead of hiding compare) and ValueEditor (at the limit, and on a LIMIT_REACHED save). Tests: `__tests__/components/upgradePrompt.test.js` (incl. axe, ru/es), values and reportPage cases. Docs: rbac.md, error-codes.md (also admin codes). Note: `appShell.test.js` header test is timing-flaky under the full coverage run (passed on rerun). Paid plans can't be bought yet (plan 10): the help page says so.

## Value

Instead of dead buttons, users see "Available on Advanced" with a clear next step.

## Acceptance criteria

- [x] No unhandled 403 reaches the user as a generic error

