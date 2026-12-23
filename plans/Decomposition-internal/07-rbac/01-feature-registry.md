# I-07.01 · Feature registry in code

| Field | Value |
|-------|-------|
| **ID** | I-07.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `rbac/features.py` with the §7.3 registry (type, default, period)
- [x] 2. Unit test: every key well-formed
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `backend/src/rbac/features.py`: the §7.3 registry plus `spec`/`default`, `validate_value`/`validate_features` (role values `{"enabled": bool}` / `{"limit": int|None}`; unknown keys and wrong types rejected — for the admin API, I-07.10) and `registry()` (public view for `GET /admin/features` / `/me/entitlements`). No Flask/pymongo imports (tested in a subprocess).
- Tests: `backend/test/test_rbac_features.py` (every key well-formed, validation, import without DB).

## Value

Lists every gated capability once, so pricing can change without code changes and typos can't grant nothing.

## Acceptance criteria

- [x] Registry importable without DB

