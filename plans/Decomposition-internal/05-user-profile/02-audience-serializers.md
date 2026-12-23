# I-05.02 · One serializer per audience (self, contact, anonymous card, admin)

| Field | Value |
|-------|-------|
| **ID** | I-05.02 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-05.01 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Serializers with explicit allow-lists honouring `show{}` visibility
- [x] 2. Tests asserting each projection's exact key set
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/db/serializers.py`: `self_view`, `contact_view`, `anonymous_card(profile, card_id)` (no id, name, handle, avatar or pronouns), `admin_view` (no matching signals). Each copies an explicit allow-list; `social.show` gates bio, life_stage, country+city_id, age_bracket, top_values (values), focus_areas (goals_categories; override wins). Shared signals always on cards/contacts: intents, languages, streak_days, goals_achieved, member_since (YYYY-MM).
- Tests: `backend/test/test_profile_serializers.py` (exact key sets per audience, visibility toggles, unknown fields never exposed). I-05.04 uses `self_view`; plan 6 uses contact/card.

## Value

Makes it structurally impossible to expose a field to the wrong audience.

## Acceptance criteria

- [x] Adding a field to the model doesn't expose it anywhere by default

