# I-14.10 · Experiments module

| Field | Value |
|-------|-------|
| **ID** | I-14.10 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-14.08, I-14.02 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.3 Experiments |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Variant assignment through flags; exposure events
- [x] 2. Analysis: two-proportion z-test and Bayesian beta; pre-registered sample size
- [x] 3. Admin endpoint with results
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/experiments/`: `stats.py` (stdlib only: `sample_size` two-proportion z-test with Bonferroni, `z_test`, seeded Monte Carlo `prob_better` with Beta(1,1), `analyse` → verdict collecting / no_difference / winner; no winner before every arm reaches the pre-registered sample), `models.py` (Experiment: flag, control, metric, baseline, mde, alpha, power, min_sample_per_arm, status), `service.py` (`expose(key, user)` → arm via new `flags.service.assignment` (None outside the audience, never the default) + `experiment_exposed` event; `results`: users by first exposure via linked analytics actors, multi-arm users excluded, conversions after first exposure in window; consenting users only), `controller.py` (admin CRUD, start (fixes min sample, one running per flag) / stop, results, PATCH locks pre-registered fields after start (409 EXPERIMENT_LOCKED), drafts-only delete; `POST /api/v1/me/experiments/<key>/exposure` for the SPA). Migration **0036_experiments** (collection + partial index on exposure events). Tests `backend/test/test_experiments.py` incl. simulated A/A (400 runs ≤ α + 2 %) and peeking → collecting. Docs `docs/analytics/experiments.md`. No admin UI; no SPA hook yet (call the exposure endpoint where the variant is shown).

## Value

Onboarding, trial and pricing ideas are tested with real statistics instead of guesses.

## Acceptance criteria

- [x] Simulated A/A test shows no false winner at the chosen alpha

