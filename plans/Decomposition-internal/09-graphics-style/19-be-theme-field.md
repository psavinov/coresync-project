# I-09.19 · Backend: `theme` preference on the account

| Field | Value |
|-------|-------|
| **ID** | I-09.19 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `theme: Literal['light','dark','system'] = 'system'` on `User`/`UserUpdate` and sign-up
- [x] 2. Returned in all auth payloads
- [x] 3. Tests: default, enum, null rejected, partial PATCH
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `db/model/types.py` `THEMES`/`Theme = Literal["light","dark","system"]`; `User.theme = "system"`, `UserUpdate.theme` (in `NON_NULLABLE`, so explicit `null` → 400); `theme` added to `SIGNUP_FIELDS`. Google/Facebook sign-ups get the default.
- Every auth payload goes through `User(**doc)` → `user_json_with_flags`, so login, refresh, sign-up and PATCH all return `theme`.
- Tests `test/test_user_theme.py`: default for old docs, sign-up default + choice, invalid values (incl. null) rejected, partial PATCH, login/refresh payloads.
- FE use comes in I-09.20 (ThemeProvider) / I-09.21 (Settings → Appearance).

## Value

The theme choice follows the user to every device.

## Acceptance criteria

- [x] No migration needed (older documents fall back to the model default `system`; tested)

