# I-06.12 · Received/sent invites: accept, decline, withdraw

| Field | Value |
|-------|-------|
| **ID** | I-06.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-06.11 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.1 #4–6 |
| **Owner** | — |
| **Last updated** | (done, 595b24d) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /social/invites?box=`; accept creates contact + conversation and reveals profiles
- [x] 2. Decline silent (sender sees "No response yet"); withdraw
- [x] 3. Tests for reveal rules
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (595b24d), in `backend/src/social/invites.py` (lower half): `GET /social/invites?box=received|sent`, `POST /social/invites/<id>/accept|decline|withdraw`; `accept(db, doc)` is reusable.
- Reveal rule: received = pending, unexpired invites with the sender's `anonymous_card` (alias_from, `card_id` = a `user` ref that Block/Report accept); sent = alias_to only, `contact_view` (name, handle, avatar) only once accepted. The accept response carries the sender's `contact_view`, `contact_id`, `conversation_id`.
- Accept: recipient eligibility (403 reasons), `social.max_contacts` via `check_limit(usage=active contacts)` for the accepter only (choice: the sender isn't checked), atomic pending→accepted (double click = one contact), Contact + Conversation (upsert on contact_id), `purge_pair`, `invite.accepted` / INVITE_ACCEPTED to the sender.
- Decline: silent, 90-day `declined` cooldown (never shortens a longer one). Sent box shows `no_response` for pending/declined/blocked, `expired` after `expires_at`. Withdraw: pending → withdrawn, no cooldown (choice); a declined/blocked invite gets `withdrawn_at` only (the response looks the same and the cooldown stays). New model field `Invite.withdrawn_at`. Someone else's or unknown invite → 404. Sent box covers 30 days, max 50 items.
- Tests: `test_social_invites.py` (8 more, 24 total). Notice texts en/ru/es in `common.inbox.codes.invite_accepted`.

## Value

Accepting reveals both profiles and opens a chat; declining is silent and kind.

## Acceptance criteria

- [x] Handles/names visible only after accept

