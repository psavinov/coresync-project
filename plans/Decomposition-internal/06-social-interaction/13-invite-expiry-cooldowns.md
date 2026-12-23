# I-06.13 · Invite expiry and cooldowns

| Field | Value |
|-------|-------|
| **ID** | I-06.13 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-06.12, I-12.08 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.1 #6–7 |
| **Owner** | — |
| **Last updated** | (done, b6288b1) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Expiry job → `expired` + cooldown
- [x] 2. Cooldowns on decline/remove/unblock with TTL
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (b6288b1). `backend/src/social/cooldowns.py`: `start_cooldown(db, a, b, cause, now, days=90)` is the only writer of `cooldowns` (one row per pair, latest end wins, TTL index on `until`); decline (invites), dismiss (discover, 30 days) and unblock (blocking) now use it. **I-06.14 contact removal must call `start_cooldown(..., "removed")` and `purge_pair`.**
- `expire_invites(db)`: pending invites past `expires_at` → `expired` (atomic per invite) + `expired` cooldown, no notice; batches of 500. Job `jobs.matching.expire_social_invites`, every 15 minutes (`*/15`).
- Re-invite within a cooldown → 404 NOT_FOUND both ways (`can_invite` → COOLDOWN). Tests: `test_social_cooldowns.py` (5).

## Value

Unanswered invites expire after 14 days and pairs can't be spammed again for 90 days.

## Acceptance criteria

- [x] Re-invite within cooldown rejected

