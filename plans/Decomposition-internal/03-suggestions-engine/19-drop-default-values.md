# I-03.19 · Drop `default_values` after the alias period

| Field | Value |
|-------|-------|
| **ID** | I-03.19 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-03.07 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.7 step 5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Remove alias endpoint
- [x] 2. Contract migration dropping `default_values`
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Removed `GET /default_values` (`controller/default_value_controller.py` and its blueprint), the docker-compose `seed` service (and the API's dependency on it), the root `default_values.json`, FE `getDefaultValuesAPICall` and every test fixture for it. Contract migration `0024_drop_default_values` drops the collection (down is a no-op: the catalogue lives in `value_templates`). Next migration number: **0025**. Only `content/suggestions/README.md` still names `default_values.json` as the historical source of the catalogue.

## Value

Removes the old English-only catalogue and its endpoint.

## Acceptance criteria

- [x] No code references `default_values`

