# I-06.15 · Block and unblock

| Field | Value |
|-------|-------|
| **ID** | I-06.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-06.03, I-06.08 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.1 #8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /social/blocks {user_ref}`, `GET`, `DELETE` (unblock + 90-day cooldown)
- [x] 2. Closes contact and conversation; purges candidates
- [x] 3. Integration test of the full guarantee
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/blocking.py` (`block`, `unblock`, `blocks_of`) + endpoints in `social/controller.py`: `POST /social/blocks {user_ref}` (candidate or user ref; bad/foreign/self/unknown → 404; idempotent 201/200; 60/hour), `GET /social/blocks` (items `{id, created_at, label, was_contact}`: the handle only if they were once a contact, else the alias the blocker would have seen; never a raw id), `DELETE /social/blocks/<id>` (blocker only, 204; 90-day `unblocked` cooldown, contact not restored). Block = row → match rows purged both ways → pending invites `blocked` → active contact closed (`removed_by` blocker) and its conversation `closed`. Not told: no notification; rules answer BLOCKED both ways so endpoints 404. Tests `backend/test/test_social_blocks.py` (full guarantee incl. the job never re-matching).

## Value

Users are protected: a blocked person never appears again and can't contact them.

## Acceptance criteria

- [x] Blocked user isn't told
- [x] Pair never re-matched

