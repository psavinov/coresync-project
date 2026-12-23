# 16. AI-assisted coaching plan (optional, Premium)

**Status:** implemented with the in-house rules engine; a language model stays optional · [tracker](Decomposition-internal/PROGRESS.md) · [external tracker](Decomposition-external/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

**Why consider it:** in 2026 most competing self-development apps offer some AI guidance. CoreSync's structured data (weighted values → goals with three target levels → scheduled actions → check-ins → alignment report) is an unusually good foundation for **grounded, specific** coaching, much better than a generic chatbot. Plan 3 mentions an optional `suggestions.ai` flag; this plan scopes it properly. It's optional: ship it only after check-ins (plan 2) and suggestions (plan 3) prove engagement.

## 16.1 Use cases (ranked by value ÷ risk)

| # | Feature | Example | Risk |
|---|---------|---------|------|
| 1 | **Goal sharpening** | Turns "get healthier" into a goal with measurable minimum / target / stretch levels and 3 starter actions | low |
| 2 | **Personal suggestions** | Goal or action ideas for a *custom* value the catalogue doesn't cover (plan 3 fallback) | low |
| 3 | **Weekly review summary** | 3–4 sentences on the week: what went well, what slipped, one suggestion, based on check-ins and the report (plan 2) | medium |
| 4 | **Report explanations** | "Why is Health 'needs attention'?" in plain language with the user's numbers | low |
| 5 | **Reflection prompts** | One tailored question after a missed week ("What got in the way of your evening walks?") | medium |
| 6 | Free-form coach chat | Open conversation about goals | **high** (scope creep, cost, safety): not in v1 |

## 16.2 Design principles
- **Grounded:** the model only sees a compact, structured context (values, goals, targets, action schedules, completion stats, report insight codes) and must refer to it. No browsing, no memory beyond what's stored.
- **Suggest, never act:** AI output is always a *draft* the user accepts, edits or dismisses. Nothing is created automatically.
- **Short and kind:** strict output schemas (JSON with length limits), the plan 1 tone guide, user language (en/ru/es).
- **Safety:** no medical, financial, legal or crisis advice. Detect sensitive topics (self-harm, eating disorders, debt crises) → respond with a gentle, localized pointer to professional resources and stop. An input/output moderation pass runs on every call.
- **Transparency** (EU AI Act): clearly labelled "AI suggestion", with an explanation of what data is used; opt-in in Settings; easy to turn off.

## 16.3 Architecture
- `ai/` service module in the backend:
  - prompt templates per use case (versioned files);
  - a context builder (pseudonymised: ids instead of names; no email, DOB or location);
  - a provider adapter with three back-ends, **in this order of preference**:
    1. **In-house rule/template engine (default, no model):** deterministic suggestions and summaries built from report insight codes, check-in stats and the suggestion catalogue (plan 3). Free and fully private; covers use cases 1, 3 and 4 at a basic level.
    2. **Self-hosted open-weight model:** a small multilingual instruct model served inside our infrastructure (Ollama / llama.cpp / vLLM), so no data leaves. It needs CPU/GPU capacity (a cost decision for the author).
    3. **Hosted LLM API** (e.g. Anthropic Claude): a last resort, **only with the author's explicit consent**, with EU processing or zero-retention terms;
  - JSON-schema validation of responses, with a retry on invalid output;
  - moderation, a cache (same input, same output for 24 h).
- Calls run as **background jobs** (plan 12) for summaries; interactive ones (goal sharpening) are synchronous with a 10 s timeout and a graceful fallback to catalogue suggestions.
- **Cost control:** per-user daily quota through plan 7 (`ai.requests_per_day`: Premium 20, Advanced 3 for a trial taste, Free 0 or 1 a week), a global monthly budget kill switch (plan 14 flag), small or fast models for simple tasks and larger ones only for weekly summaries. The in-house engine costs nothing to run. A self-hosted model costs only its compute. A hosted API (consent only) is estimated well under €0.05 per active Premium user per month at these quotas (verify with the chosen model's pricing).
- **Evaluation:** an offline eval set (~100 anonymised or synthetic user situations per use case and language) scored for groundedness, measurability of targets, tone and safety; run in CI when prompts or models change. Track acceptance rate and thumbs up/down in production (plan 14 events).

## 16.4 Privacy & compliance
- With the in-house engine or a self-hosted model, no data leaves our infrastructure; disclose the processing in the privacy policy and RoPA. **Only if a hosted API is approved by the author:** explicit opt-in consent ("Use my goals and progress to generate suggestions with an external AI provider"), recorded in `consents` (plans 5/13), a DPA with the provider, and no training on user data (contractual).
- Prompts and responses are stored only as needed for the feature (the accepted draft lives in the user's data); raw logs keep 30 days for debugging, pseudonymised.
- A DPIA addendum (plan 13) because the input can contain special-category data.

## 16.5 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | AI module: adapter interface + **in-house rule/template engine** (default), context builder, schemas, moderation, quotas, kill switch | 3 d |
| 2 | Goal sharpening + custom-value suggestions (FE: "Improve with AI" button in the goal editor) | 3 d |
| 3 | Report explanations + weekly review summary (job + email/in-app, with plans 2 and 11) | 3 d |
| 4 | Eval set + CI evals (3 languages), production feedback loop | 3 d |
| 5 | (Optional, author's decision) self-hosted open-weight model back-end; hosted API back-end only with the author's explicit consent | 2–3 d |
| **Total** | | **≈ 12 dev-days** (+ ongoing model/prompt tuning) |

**Gate:** start only after the plan 2 check-ins and plan 3 suggestions have run for ≥ 1 month with real users, and plan 13 legal items are in place.

**Next:** improvement proposal without standalone model servers in [`16-ai-coach-v2.md`](16-ai-coach-v2.md) (tasks I-16.12–16.16).
