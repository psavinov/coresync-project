# I-16.01 · AI module: adapter interface, context builder, output schemas

| Field | Value |
|-------|-------|
| **ID** | I-16.01 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `ai/` package: provider adapter interface, versioned prompt/template files
- [x] 2. Context builder (ids instead of names; no email, DOB, location)
- [x] 3. JSON-schema validation with retry
- [x] 4. 24 h response cache
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/ai/`: `adapter` (Provider/Request, registry, `AI_PROVIDER` default `rules`, built-ins imported lazily), `templates` (`templates/<use_case>.v<N>.json` with `prompt` + en/ru/es strings; highest version or pinned via `ai_template_versions`), `context` (aliases V/G/A by importance, refs kept server-side; no profile fields; titles scrubbed of e-mail/URL/phone/@handle/own name; relative deadlines; 7/28-day counts, metrics, insights), `schemas` (strict Pydantic per use case, InvalidOutput with model-readable errors), `cache` (`ai_cache`, 24 h TTL, key covers user/use case/lang/provider/template version/context; in OWNED_BY_USER_ID), `service.generate` (cache → provider → validate → 1 retry → AIUnavailable; refs → ids; `label: ai_suggestion`).
- Migration 0054 (`AI_CACHE_INDEXES`). Tests `test_ai_module.py` (12) + `ai_fixtures.py`. Docs `docs/ai/README.md`.
- Next migration: 0055. No endpoints yet (I-16.04–16.09).

## Value

One safe architecture for all coaching features, with pseudonymised context and strict output formats.

## Acceptance criteria

- [x] Context builder test proves no PII leaves

