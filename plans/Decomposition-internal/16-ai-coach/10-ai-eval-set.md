# I-16.10 · Offline eval set and runner (3 languages)

| Field | Value |
|-------|-------|
| **ID** | I-16.10 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-16.02 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.3 Evaluation |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. ~100 synthetic situations per use case × language
- [x] 2. Runner with scoring rubric; part of the local quality gate when AI code changes
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/ai/evals/`: `situations.py` (100 seeded synthetic contexts per use case × en/ru/es, shape of `ai.context.build`, every 10th sensitive), `rubric.py` (valid, safety, grounded, measurable, tone, language), `run.py` (`python -m ai.evals.run`, compares with `baseline.json`, tolerance 0.02, safety must be 1.0, `--update-baseline`). Make target `ai-evals`; `make backend` runs it when `backend/src/ai` differs from HEAD or the merge base with origin/main.
- Baseline (rules): all 1.0 except custom_value_ideas.ru measurable 0.9167 (milestone stretch level not countable). The set found a moderation gap ("stop eating to lose weight" en/ru/es) — patterns added.
- Tests: `test_ai_evals.py` (5: set size/determinism, sensitive cases caught, poor provider scored down and gate fails, safety rule, rules engine ≥ baseline).

## Value

Prompt or engine changes are checked for groundedness, measurability, tone and safety before release.

## Acceptance criteria

- [x] Baseline scores recorded

