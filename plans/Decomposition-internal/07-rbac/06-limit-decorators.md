# I-07.06 · `requires_feature` / `check_limit` decorators and usage counters

| Field | Value |
|-------|-------|
| **ID** | I-07.06 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-07.05 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Decorators returning 403 `FEATURE_NOT_AVAILABLE` / `LIMIT_REACHED {limit, resets_at}`
- [x] 2. Atomic `$inc` counters with period reset
- [x] 3. Concurrency test for counters
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `rbac/decorators.py`: `@requires_feature(key)` (bool only, below `@token_required`), `check_limit(key, usage=callable|None, amount=1)` (source-data count via `usage(user_id)`, else atomic counter; raises `Denied`, handled in `app_factory.register_error_handlers`), `@uses_quota(key)` (period features only), `feature_error()` / `limit_error()`. 403 bodies: `FEATURE_NOT_AVAILABLE {feature}`, `LIMIT_REACHED {feature, limit, resets_at}` (`resets_at` null for totals). Security events `feature_denied`, `limit_reached` (info).
- `rbac/usage.py`: UTC calendar periods (day / week from Monday / month), `_id = "<user>:<feature>:<YYYY-MM-DD>"`, `expires_at` = period end + 7 d (TTL from 0030), `consume()` = conditional upsert `{count: {$lte: limit - amount}}` with DuplicateKeyError = full; `increment()`, `usage()`.
- Concurrency: `test_counters_correct_under_parallel_requests` (16 threads × 4, limit 25) on mongomock, plus the same race on a real Mongo when `MONGO_TEST_URI` is set: **passed against the compose Mongo** (`mongodb://coresync:…@localhost:27017/coresync?authSource=admin`; cleans up its counter).
- Error codes in `docs/api/error-codes.md` and `errors.json` (en/ru/es). Docs: `docs/security/rbac.md` "Enforcing in controllers". Tests: `test/test_rbac_enforcement.py` (own `create_app()` with a probe blueprint: the shared test app can't register blueprints after its first request).
- Not done here (by plan): gating existing endpoints is I-07.07, FE upgrade prompts I-07.13. Periods are UTC, not the user's timezone; revisit if users find "resets at 01:00" odd.

## Value

Every gated endpoint enforces tiers consistently with clear 403 codes.

## Acceptance criteria

- [x] Counters correct under parallel requests

