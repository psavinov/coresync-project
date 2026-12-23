# I-06.14 · Contacts list and remove

| Field | Value |
|-------|-------|
| **ID** | I-06.14 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-06.12 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.1 #7, §6.4 |
| **Owner** | — |
| **Last updated** | (done, eef5236) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /social/contacts`, `DELETE /social/contacts/{id}` (closes chat for both, cooldown)
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (eef5236). `backend/src/social/contacts.py` (blueprint `social_contacts`): `GET /social/contacts` → `{items: [{id, created_at, person: contact_view, user_ref, conversation_id, last_message_at, last_message_preview}]}`, sorted by last activity; `DELETE /social/contacts/<id>` → 204.
- `remove_contact(db, contact, by)`: atomic active→false (removed_at/by), conversation `closed`, `start_cooldown(..., "removed")`, `purge_pair`; no notification. Non-participant or second removal → 404. Only `@token_required` (no `social.enabled` gate) so people who lost Community access can still remove someone.
- Chat (I-06.16) should fill `last_message_at` / `last_message_preview` on the conversation. Tests: `test_social_contacts.py` (2).

## Value

Users see their accountability contacts and can quietly remove one.

## Acceptance criteria

- [x] Removed contact disappears for both, no notification

