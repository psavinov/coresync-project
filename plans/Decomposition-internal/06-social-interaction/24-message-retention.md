# I-06.24 · Message retention purge

| Field | Value |
|-------|-------|
| **ID** | I-06.24 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-06.16, I-12.08 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.3 Retention |
| **Owner** | — |
| **Last updated** | (done, 4dbc5e6) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Purge job; keeps messages referenced by open abuse reports
- [x] 2. Tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (4dbc5e6). `backend/src/social/retention.py`: `purge_closed_conversations(db)` deletes messages of conversations whose contact ended (`removed_at`) ≥ 90 days ago, sets `purged_at`, drops the preview; held while an `open`/`reviewing` abuse report exists between the two (either direction) — choice: any open report between the pair holds the whole conversation. Contact/conversation docs stay. Job `jobs.matching.purge_social_messages` daily 04:30 UTC.
- Data export now has `social_contacts` (other side by handle only), `social_messages_sent` (only the user's own words), `social_invites_sent` via `social_export`, reading live data, so purged messages can't reappear (tested through `build_zip`). New model field `Conversation.purged_at`. `docs/privacy/retention.md` updated (chat + invites/cooldowns rows, export paragraph).
- Tests: `test_social_retention.py` (4), `test_data_export.py` file list.

## Value

Messages of removed/blocked contacts are hidden at once and purged after 90 days (unless under an open report).

## Acceptance criteria

- [x] No purged message reappears in exports

