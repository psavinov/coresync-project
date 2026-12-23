# I-06.07 · Per-pair aliases and k-anonymity

| Field | Value |
|-------|-------|
| **ID** | I-06.07 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | — |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.2 Privacy safeguards |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Alias = dictionary lookup of hash(viewer, candidate, salt)
- [x] 2. Generalise city → country when < 20 discoverable users
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/aliases.py`: `alias_key(viewer, candidate, taken=())` = HMAC-SHA256(HKDF(SECRET_KEY, "alias v1"), pair + attempt) → "<adjective>.<animal>" from `social/alias_words.py` (40 × 40, kind/neutral words; ru adjectives in 3 genders, es in 2, agreed with each noun's gender); `taken` lets the matching job avoid duplicates inside one viewer's list; `render_alias(key, lang)` words it at read time ("Curious Otter" / "Любопытная выдра" / "Nutria curiosa"). k-anonymity: `discoverable_city_counts(db, city_ids)` (one aggregation; index `profiles (city_id, social.discoverable)`, migration **0044_city_k_anonymity**) + `card_location(profile, counts)` shows the city only if `social.show.city` and ≥ 20 discoverable people there, else country only. Only the city is generalised (as §6.2 says); other rare combos aren't handled. Rotating SECRET_KEY reshuffles aliases (invites keep the alias they were sent with). Tests `backend/test/test_social_aliases.py`. **Word lists may want a native-speaker review** before launch (not blocking).

## Value

Anonymous cards can't be used to track a person across lists, and rare attributes don't identify them.

## Acceptance criteria

- [x] Same person gets different aliases for different viewers

