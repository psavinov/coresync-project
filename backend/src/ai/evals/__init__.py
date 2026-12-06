"""Offline evals for the AI module (I-16.10, plans/16 §16.3 "Evaluation").

* `situations` — ~100 synthetic user situations per use case × language (deterministic, seeded), each a
  pseudonymised context exactly like `ai.context.build` produces, about 10 % of them with a sensitive topic.
* `rubric`     — scores one output: valid, safety, grounded, measurable, tone, language.
* `run`        — runs a provider over the set, averages the scores per use case × language and compares them with
  `baseline.json`: `python -m ai.evals.run` (from backend/src), `--update-baseline` after an intended change.

Docs: docs/ai/README.md § Evals.
"""
