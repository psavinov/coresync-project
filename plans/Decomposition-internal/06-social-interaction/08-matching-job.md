# I-06.08 · Matching job

| Field | Value |
|-------|-------|
| **ID** | I-06.08 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-06.05, I-06.06, I-06.03, I-12.08 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.2 When |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Recompute on opt-in, debounced profile/value changes (10 min) and nightly for active users
- [x] 2. Store top 50 in `match_candidates`; update affected rows of others
- [x] 3. Synchronous purge on block, remove, consent withdrawal, deletion
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/matching.py` (`recompute_for`, `purge_user`, `purge_pair`, `mark_due`, `load_match_profiles`) + `jobs/matching.py` (`recompute_due_matches` every minute, `recompute_active_matches` 03:40 for discoverable users active ≤ 30 d). Run = candidates (I-06.05) → bulk rules (`social.rules.load_users` / `load_pairs`, new, property-tested against the single loaders) → `scoring.score` → top 50 with unique aliases; then rows "X sees U" are rescored or dropped, and U is inserted into a top candidate's list when it beats X's weakest (trimmed to 50). Triggers: derived-signals recompute → `mark_due` (no list yet → now, i.e. opt-in; else +10 min, first time in a burst stands). `profiles.matching_due_at` / `matched_at` in the model; index `matching_due` (migration **0047_matching_due**). Synchronous purges: opt-out (profile PATCH), consent withdrawal (existing hook), report (pair), suspension, deletion (erasure); **block and contact removal must call `purge_pair`** when their endpoints land (I-06.12/15). Match profile: values vector = template_key → weight; goals = goal template ids + `cat:<category of the goal's value>`; activity from `users.last_active_at` and `derived.streak_days`. Tests `backend/test/test_matching_job.py`.

- **Bug fixed (f4d4bca):** `jobs.matching` was never imported in `jobs/registry.py`, so the worker dropped every matching message (`recompute_due_matches`, nightly, `expire_social_invites`, `purge_social_messages`) into the DLQ (`ActorNotFound`); the unit tests call `.fn()` directly and didn't notice. Found by running the Community walkthrough on the compose stack. Now registered; `test_registry_imports_every_module_that_defines_a_job` guards it.

## Value

Keeps everyone's top-50 "People like you" fresh, and removes blocked pairs instantly.

## Acceptance criteria

- [x] Blocked pair removed from both sides immediately

