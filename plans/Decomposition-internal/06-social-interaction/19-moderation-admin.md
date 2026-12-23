# I-06.19 · Moderation endpoints

| Field | Value |
|-------|-------|
| **ID** | I-06.19 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-06.18, I-07.10 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.4, §6.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET/PATCH /admin/social/reports…`, `POST /admin/users/{id}/suspend` under `moderation.access`
- [x] 2. Audit log entries
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/moderation_controller.py`, gate `admin_required("moderation.access")` (moderators + admins; MFA, recent login, rate limit, `admin.call` audit). `GET /api/v1/admin/social/reports` (status/target_user/reporter filters, `before` paging), `GET …/<id>` (report + target's other reports in 90 d without notes + standing), `PATCH …/<id> {status: reviewing|actioned|dismissed}` (handled_by/at), `POST /api/v1/admin/users/<id>/suspend {action: warn|suspend|ban|lift, days 1–365, reason, report_id?}`. Suspend/ban → `social_suspended_until` (ban = 9999-12-31) + match lists purged; lift unsets; warn appends `users.social_warnings`. The user gets an inbox `system.notice` (codes SOCIAL_WARNING / SOCIAL_SUSPENDED {until} / SOCIAL_BANNED / SOCIAL_RESTORED, texts in `common.inbox.codes` en/ru/es), never who reported. Audit: `report.view`, `report.lookup`, `report.update`, `social.warn|suspend|ban|lift` with before/after; notes never copied. Moderators can't sanction themselves. **Choice:** dismissing reports doesn't auto-lift an auto-suspension; a moderator lifts it explicitly. No staff UI yet (API only). Tests `backend/test/test_social_moderation.py`, `test_rbac_admin_users.py::test_moderation_matrix`.

## Value

Moderators can review reports and warn, suspend or ban, with every action audited.

## Acceptance criteria

- [x] Non-moderators get 403

