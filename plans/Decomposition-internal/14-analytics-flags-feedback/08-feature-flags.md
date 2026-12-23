# I-14.08 · In-house feature flags

| Field | Value |
|-------|-------|
| **ID** | I-14.08 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-07.05 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `flags` collection: boolean/multivariate, rollout %, targeting (locale, role, cohort), sticky user-id hash
- [x] 2. Admin API; cached like entitlements
- [x] 3. Tests for bucketing stability
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/flags/`: `models.py` (Flag: bool/variant, enabled, rollout %, variants+default, targeting locales/roles/cohorts, salt), `service.py` (sha256 sticky buckets, independent variant hash, version-keyed process cache reusing `rbac.service._Cache`, request memo; `is_enabled`/`variant`/`evaluate_all`; unknown = off; anonymous only full untargeted), `admin_controller.py` (CRUD, PATCH kill switch, `/evaluate` debug, `PUT /admin/users/<id>/cohorts`; bumps `flag_settings.version`, audited). Migration **0034_flags** (collections `flags`, `flag_settings`). No user ids in flags (cohorts instead), classified in `test_deletion_completeness`. Tests `backend/test/test_flags.py` (pinned bucket values, rollout %, monotonic growth, salt, variant split stable across rollout changes, targeting, kill switch on next request, admin API); admin matrix test covers the flag routes. Docs: `docs/analytics/feature-flags.md`. `GET /me/flags` + `useFlag` left to I-14.09.

## Value

Risky features (new canvas, report v2, SSE, social) roll out gradually and can be switched off instantly.

## Acceptance criteria

- [x] Kill switch takes effect within the cache TTL

