# I-03.14 · Admin API for suggestion catalogue

| Field | Value |
|-------|-------|
| **ID** | I-03.14 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-03.03, I-07.09 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET/POST/PUT/DELETE /admin/suggestions/...` with the same validation as the importer
- [x] 2. Import trigger endpoint
- [x] 3. Audit-logged; tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/suggestions/admin_controller.py`: `GET/POST /api/v1/admin/suggestions/<values|goals|actions>` (list: active, q on id, limit/skip), `GET/PUT/DELETE …/<kind>/<id>` (PUT replaces content, version+1, `active: true` reactivates; DELETE deactivates, never deletes), `POST …/suggestions/import` (`dry_run`; runs `run_import`, 400 on refusal). Validation = importer's: the edited template is validated inside the whole catalogue with `validate_catalogue` (schema, en/ru/es, references, unique ids/titles); managed fields (popularity, acceptance, embedding, order, version, updated_at) rejected; stored normalised like the importer. Audited `suggestion.create/update/deactivate/import` (before/after content). Repository cache picks changes up via `updated_at`. Decision: content files stay the source of truth (next import reverts API edits); documented in `content/suggestions/README.md`. Tests `backend/test/test_suggestions_admin.py` (typo fix reaches /suggestions/values, validation parity, create/deactivate/reactivate, import trigger, 403 for user and moderator); admin matrix covers the routes.

## Value

Staff can fix a typo or deactivate a bad suggestion without a deploy.

## Acceptance criteria

- [x] Unauthorised users get 403

