# I-07.14 · Wire report, suggestion and social features to RBAC

| Field | Value |
|-------|-------|
| **ID** | I-07.14 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-07.06 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.11 phase 5 |
| **Owner** | — |
| **Last updated** | (done; social/AI wired by their own tasks) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Reports: `history.*`, `auto_weekly`, `compare`
- [x] 2. Suggestions: `goals`, `actions`, `requests_per_day`, `ai`
- [x] 3. Social: `enabled`, `chat`, `invites_per_week`, `max_contacts`
- [x] 4. Tests per feature
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** Reports: `reports.enabled` on GET /report + POST /reports; `reports.compare` on /reports/compare and /reports/why?a=&b= (plain why stays free); `reports.auto_weekly` in `report/weekly.create_weekly` (→ `not_in_plan`, schedule kept); `history.*` was I-02.20. Suggestions: `suggestions.goals` + new registry key `suggestions.goals_shown` (limit; free 5, paid unlimited; seed + migration **0032_seed_goals_shown**), `suggestions.actions`, `requests_per_day` via `@uses_quota` on both endpoints (requires_feature first, so a refusal doesn't use quota). Frontend: ReportPage hides CompareSection and `useActionSuggestions` skips the request when the entitlement is `false`. Tests: `backend/test/test_rbac_wiring.py` (+ vitest cases in reportPage/actionSuggestions); older report/suggestion/weekly tests now run with `default_role(db, 'premium')` (new conftest helper). **Not wired (no code yet):** `social.*` (plan 6, all ⬜) and `suggestions.ai` (plan 16): listed in `docs/security/rbac.md` so those tasks add the checks; `suggestions.values` stays public; `goals.max_per_value` not enforced (default unlimited). Next migration number: 0033.

## Value

Every new feature from plans 2, 3, 6 and 16 respects the tier matrix from day one.

## Acceptance criteria

- [x] Matrix in §7.8 enforced end to end

