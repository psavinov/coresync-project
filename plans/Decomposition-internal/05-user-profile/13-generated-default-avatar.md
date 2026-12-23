# I-05.13 · Generated default avatar

| Field | Value |
|-------|-------|
| **ID** | I-05.13 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-05.01 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Deterministic SVG pattern from user id + top value colour
- [x] 2. Used when no upload exists
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `frontend/coresync/src/components/common/Avatar.js`: `<Avatar seed color imageUrl size label>`; an uploaded `imageUrl` wins, else a 5×5 left–right mirrored pattern from a 32-bit FNV-1a hash of the seed (user id; an opaque reference for other people later), drawn in the theme accent of `color`, falling back to a palette colour picked by the hash. Backend: the session profile (`user_json_with_flags`) carries `avatar_color` = colour of the highest-weight active value (ties: the user's order). Used in the profile menu instead of the user icon. Tests: `avatar.test.js` (determinism, symmetry, upload wins), `backend/test/test_avatar_color.py`. Note: `avatar_color` refreshes with the session (login / token refresh), not instantly after a value edit. The upload flow (`imageUrl`) comes with the avatar upload task.

## Value

Everyone has a pleasant avatar from day one, in their favourite value colour.

## Acceptance criteria

- [x] Same user always gets the same pattern

