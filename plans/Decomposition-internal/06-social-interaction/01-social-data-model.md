# I-06.01 · Social collections and indexes

| Field | Value |
|-------|-------|
| **ID** | I-06.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-12.06 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pydantic models + migration creating collections and indexes from §6.3
- [x] 2. Unique partial index: one pending invite per unordered pair; unique active contact per `pair_key`
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/` (`__init__`: collection names, `pair_key(a, b)` = "<min>:<max>", constants; `models.py`: MatchCandidate, Invite, Contact, Block, Cooldown, Conversation, Message, AbuseReport with derived `pair_key`/sorted `users`, 14-day invite expiry, 90-day cooldown, length limits; `erasure.py`: `erase_social`, wired into account deletion). Indexes `SOCIAL_INDEXES` + migration **0043_social**: unique partial `invites.pair_key` where `status: "pending"`; unique partial `contacts.pair_key` where `active: true`; unique (blocker, blocked); unique cooldown per pair + TTL on `until`; candidates unique per (user, candidate) + TTL 7 d on `computed_at`. **Deviations from §6.3:** invites carry `pair_key`; contacts carry an `active` flag and conversations a `closed` flag (partial indexes can't test `removed_at: null`); cooldowns carry `users` (for erasure) and cause `dismissed` (the 30-day dismiss in §6.4). Erasure: reports *about* an erased user are kept with `target_user: null`. Tests `backend/test/test_social_data_model.py`.

## Value

Creates the storage for matches, invites, contacts, blocks, cooldowns, conversations, messages and reports, with the uniqueness rules that keep the social graph consistent.

## Acceptance criteria

- [x] Duplicate pending invite insert fails at DB level

