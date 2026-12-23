# I-16.03 · Sensitive-topic detection and safe responses

| Field | Value |
|-------|-------|
| **ID** | I-16.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-16.01 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.2 Safety |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Input/output moderation pass (keyword + classifier lists per language)
- [x] 2. Localized resource messages
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/ai/moderation.py`: categories self_harm, eating_disorder, abuse, debt_crisis (crisis) and medical, legal, financial (advice-seeking only on input); phrase lists + a self-harm term classifier (2 distinct terms) in en/ru/es, all checked for every language after normalisation (casefold, ё→е, accents, apostrophes). Output: crisis → resources; advice markers (mg, diagnosis, invest, lawsuit…) → retry then AIUnavailable; quoted context text removed first. `service.generate` returns `{"kind": "resources", "provider": "moderation", …}` before any provider call, never cached; drafts now carry `kind: "draft"`.
- Localised messages and helplines: `ai/templates/safety.v1.json` (Find A Helpline, 988, Samaritans 116 123, Spain 024/016, 112/911). Review the helplines before launch.
- Tests `test_ai_safety.py` (67): 30 self-harm samples (10 per language) classified; every use case × language returns resources with no provider call and no cache; 15 benign goals pass; other categories; output advice retry/refusal; quoting user text allowed.

## Value

No medical, financial, legal or crisis advice; sensitive topics get a gentle pointer to professional help.

## Acceptance criteria

- [x] Self-harm samples always return the resources response

