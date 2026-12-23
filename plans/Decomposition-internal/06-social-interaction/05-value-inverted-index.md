# I-06.05 · Inverted index `value_key → discoverable users`

| Field | Value |
|-------|-------|
| **ID** | I-06.05 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-06.01, I-05.20 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.2 Computation |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Maintain index on opt-in/out and value changes
- [x] 2. Query: people sharing ≥ 2 of top-5 values, cap 2,000
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/candidates.py`: `candidate_ids(db, uid)` → [(id, shared)] for discoverable people sharing ≥ 2 of the user's top-5 values, most shared first, cap 2,000. **Design choice:** the inverted index is MongoDB's own partial multikey index `profiles.derived.top_values` where `social.discoverable: true` (`value_index`, migration **0045_value_index**) instead of a separate `value_key → users` collection, so opt-out, consent withdrawal and deletion keep it consistent in the same write (no sync code to get wrong). Value changes flow through the derived-signals job; `PATCH /profile` (opt-in) now marks top values for a recompute (`WATCHED_RULES`; the preview endpoint is excluded). Query uses `$unwind`/`$group` (mongomock lacks `$setIntersection`). Hard filters and scoring stay in `social.rules` / `social.scoring`. Found and fixed on the way: profile PATCH failed after a derived recompute (commit c159e9c). Tests `backend/test/test_social_candidates.py`.

## Value

Makes candidate lookup fast enough for hundreds of thousands of users on MongoDB.

## Acceptance criteria

- [x] Index stays consistent after opt-out (test)

