# B-027 · Ids from JSON bodies reach Mongo filters before a type check

| Field | Value |
|-------|-------|
| **ID** | B-027 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Backend · controllers (goal/action create, user batch) |
| **Found in** | I-13.15 ASVS L2 self-assessment |
| **Related tasks** | I-13.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found in the I-13.15 ASVS L2 self-assessment (`docs/security/asvs-l2.md`).
- Fixed. Reproduced with a spy on `find_one`: `value_id: {"$ne": null}` reached `values.find_one` and matched the caller's value before Pydantic refused the body. New `util/http.body_id(body, key, required=True)`: a plain string, 1–64 chars, not starting with `$`, else 400 `VALIDATION_ERROR` with `fields: [{field, rule: required|format}]`. Used for `value_id` / `parent_goal_id` (goal create) and `goal_id` / `value_id` (action create + batch) before any query. Other body ids were already checked (`ids` reorder, `focus_goal_ids`, email tokens).
- Regression: `test/test_body_ids.py` (8 of 10 fail without the fix). ASVS V1.2.4 / V15.3.5 → ✅ (✅ 133 · 🟨 46 · ❌ 2).

## Description

`create_goal` uses `goal_json.get("value_id")` directly in `find_one`; an object like `{"$ne": null}` acts as an operator. Queries are always scoped by `user_id`, so it only matches the caller's own data.

## Steps to reproduce

1. POST `/users/:id/goals` with `value_id: {"$ne": null}` → matches any of the user's values before Pydantic rejects or accepts the body.

## Expected

Non-string ids are rejected with 400 before any query.

## Actual

As described.

## Analysis

Small helper `require_id(body, key)` in `util/http.py`, used by goal/action/batch/user controllers. ASVS V1.2.4, V15.3.5.
