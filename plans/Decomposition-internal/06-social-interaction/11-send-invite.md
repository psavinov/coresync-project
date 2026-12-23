# I-06.11 · Send an invite

| Field | Value |
|-------|-------|
| **ID** | I-06.11 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-06.09, I-06.10, I-07.06 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.1 #3, §6.4 |
| **Owner** | — |
| **Last updated** | (done, 6251f06) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /social/invites {candidate_ref, preset_id?, message?}` (≤ 200 chars, filters)
- [x] 2. Limits `social.invites_per_week`, one pending per pair
- [x] 3. Preset messages localized
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (6251f06). `backend/src/social/invites.py`: `POST /social/invites {candidate_ref, preset_id?, message?}` (blueprint `social_invites`), `send_invite(db, sender, recipient, …)` for reuse.
- Order of checks: sender eligible + discoverable (`discover._gate`) → own `candidate` ref (else 404) → `can_invite`: INVITE_PENDING → 409, any other refusal → 404 (no reason leaked) → content filter (`kind="invite"`) + spam check → 422 CONTENT_BLOCKED `findings` → `check_limit("social.invites_per_week")` → 403 LIMIT_REACHED `resets_at`. The quota is spent only on an invite that is sent.
- Insert race on the partial unique index → 409. On success: fingerprint recorded (spam), `purge_pair`, recipient gets `invite.received` / INVITE_RECEIVED (names nobody, `data.invite_id`). Aliases frozen on the invite: `alias_from` (how the recipient sees the sender), `alias_to` (the alias the sender saw).
- Presets (choice): `PRESETS` = accountability, health_goals, career_goals, share_values, mentor, say_hello; texts in SPA `common.community.invite_presets.<id>` (en/ru/es; ru/es need native review). A backend test checks all three languages have every preset and the notice.
- Response `{id, status, expires_at}` only. Tests: `test_social_invites.py` (16).

## Value

Users can reach out anonymously with a preset or short personal message.

## Acceptance criteria

- [x] Limit reached → 403 `LIMIT_REACHED` with reset time

