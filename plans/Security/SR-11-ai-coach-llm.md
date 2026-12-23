# SR-11 · AI coach / LLM security and privacy

| Field | Value |
|-------|-------|
| **ID** | SR-11 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P3 · Feature deep dives |
| **Estimate** | 1 d |
| **Depends on** | SR-01 |
| **Standards** | OWASP Top 10 for LLM Applications (2025), EU AI Act transparency, GDPR Art. 5/28 |
| **Related tasks** | plan 16, I-16.10, I-16.11 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. No findings: only the in-house rules engine exists, no model or provider receives data.

## Objective

The AI features can't be steered into leaking data, acting for the user without consent, or sending more personal data to the provider than needed.

## Scope

**In:**

- Prompt construction, context/data sent to the model, tool calls if any, output rendering, moderation, feedback/eval data, logs, provider settings

**Out:** see README rules of engagement.

## Review checklist

- [x] Data minimisation → `ai/context.py` is the only input a provider sees: aliases (`V1/G1/A1`) instead of ids, no profile fields (name, email, DOB, location, contacts, messages), titles scrubbed of emails/URLs/phones/@handles/own name, dates relative, check-ins as counts. Values/goal titles (**SC** risk) are included because answers must be grounded. Provider retention/training: N/A, the only back-end is `rules` (`ai/adapter.py`, in-process, deterministic); hosted LLMs need the owner's consent (plans/16 §16.4) and aren't built
- [x] Prompt injection → N/A for the rules engine: no prompt is interpreted; user text is only passed as `str.format` *arguments* into trusted template strings (`rules._fmt`), never as the format string. No tools/actions exist: every endpoint returns a draft, nothing is saved (`controller.py`). Context holds only the caller's own data (no other users', imports or emails), so indirect injection has no channel. Re-check when a model back-end is added (system prompt in `templates/*.json` → `prompt`)
- [x] Cross-user leakage → endpoints are `/users/<id>/ai/*` behind `token_required` (403 for another id); value lookups filter `user_id`; `context.build` loads by `user["_id"]`; cache key = sha256 over user id + use case + language + provider + template version + whole context (`ai/cache.py`), so keys can't collide across users; weekly summary read filters `user_id`
- [x] Output handling → output validated against strict pydantic schemas (unknown/missing fields, length caps) and moderated before use (`service.ask`); aliases mapped back only to the caller's ids (`_resolve`, unknown → None). SPA renders as React text (`AiResult`, `WeeklyAiSummary`, `ExplainValue`, `GoalSharpen`), no HTML/markdown; the only links are the server-side helpline list from `templates/safety.v1.json`
- [x] Moderation (I-16.10) → input and output checked on every call in all three languages (`ai/moderation.py`); crisis topics → resources card, no provider call, not cached, quota refunded; advice markers → retry then refuse. Evals (`ai/evals`) report safety 1.0 on every cell of `baseline.json`
- [x] Cost/DoS → kill switch flag + `AI_DISABLED` env, fail closed if flags unreadable; per-user daily quota `ai.requests_per_day` (atomic counter, refunded for non-fresh answers); 30/min per IP on POST endpoints; 10 s interactive / 60 s background timeout in a daemon thread; context bounded by data limits (`values.max`, title cap 120). No global token budget needed (no paid provider)
- [x] Logs/feedback/eval sets → evals are synthetic and seeded (`ai/evals/situations.py`: "no real user data"); logs carry use case, attempt, provider and schema error locations only (no context/output text); feedback is the analytics event `ai_draft_rated` with enum props only (`analytics/events.json`); `ai_cache` TTL 24 h, erased with the account, exported with the user's data
- [x] AI Act → every result carries `label: "ai_suggestion"`; SPA shows `AiLabel` above every draft; off by default (consent `ai_suggestions`); withdrawing it drops cached drafts and stored weekly recaps (`auth/consents.drop_ai_drafts`); weekly notice has no text ("Your AI weekly recap is ready")
- [x] Provider key scope, region, DPA → N/A: no hosted provider, no key. `adapter.get_provider` only resolves registered names (unknown → `ProviderUnavailable` → fallback), so a config typo can't route data elsewhere. Gate for the future: a hosted back-end needs DPA + region review + RoPA entry (noted for SR-22)

## Method & tools

red-team prompt list (en/ru/es), log inspection

## Outputs

- LLM data-flow sheet: Summary below (user DB → `context.build` (pseudonymise, scrub) → moderation → cache → rules engine → schema + moderation → alias resolution → draft response / `reports.ai_summary`)
- Findings filed: none

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| — | No findings | — | — |

## Summary

**Data flow:** `users/values/goals/actions/action_logs` (caller only) → `ai/context.py` (aliases, scrubbing, counts)
→ `moderation.check_input` (crisis → resources, stop) → `ai_cache` (per-user key, 24 h) → `rules` provider
(in-process, no network) → `schemas.validate` + `moderation.check_output` → `_resolve` aliases → response labelled
`ai_suggestion`, or `reports.ai_summary` for the weekly recap. Nothing leaves the host; the data map's "AI provider:
none" holds.

**Solid:** opt-in by default off with clean withdrawal, kill switch failing closed, atomic quota, schema-validated and
moderated output rendered as text, synthetic evals, no external processor.

**Uncertain / for later:** the whole LLM Top-10 surface (prompt injection via titles, system-prompt leakage, provider
retention, region) becomes real only when a model back-end is added; that change must repeat this review. Values and
goal titles (special-category risk) are in the context by design; a hosted provider would need them pseudonymised
further or a DPA + DPIA update.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
