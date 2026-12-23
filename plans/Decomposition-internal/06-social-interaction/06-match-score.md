# I-06.06 · Match score, explanation and versioned weights

| Field | Value |
|-------|-------|
| **ID** | I-06.06 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.2 Score |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pure function per §6.2 formula; weights in versioned config
- [x] 2. Explanation from top contributors
- [x] 3. Unit tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/scoring.py` (pure): `MatchProfile` (values {key: weight}, goals = goal template ids + "cat:<category>", intents, country, city_id, utc_offset_hours, life_stage, days_inactive, streak_days) → `score(u, c, version=None)` = `{score, algo_version, components, contributions, shared, explanation, badge}`. Weights and constants in `social/match_weights.json` (`current` + `versions`; add a version rather than editing one in use). **Interpretations (tunable, not in §6.2):** intent "partial" (0.5) = both have intents but only same-role (mentor/mentor) or "just browsing" overlap; activity = 0.7·recency (1 up to 3 days inactive → 0 at 30) + 0.3·min(streak/7, 1); badges very_similar ≥ 0.7, similar ≥ 0.5. Explanation = ordered parts by contribution (`values` top 3 shared keys by product of weights, `intent`, `goal_categories` ≤ 2, `proximity`, `life_stage`) for the SPA to word. Tests `backend/test/test_social_scoring.py`.

## Value

Ranks candidates by shared values, goals, intents and proximity, and explains why ("Family, Health · both want an accountability partner").

## Acceptance criteria

- [x] Mentor↔mentee complement scores 1

