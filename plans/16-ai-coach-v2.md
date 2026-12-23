# 16 v2. AI features: analysis and improvement proposal (no standalone model servers)

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Constraint:** no standalone AI tools (Ollama, llama.cpp server, vLLM, hosted LLM APIs). Everything below runs
> **in-process** with our own code and pip libraries: the existing `rules` engine, numpy, the local MiniLM embedding
> model already shipped in the worker (I-03.18), and at most two small new runtime libraries (`onnxruntime`,
> `tokenizers`) for the API. Same principles as plan 16 §16.2: grounded, suggest-never-act, short and kind, safe,
> transparent. Every feature goes through `ai.access.run` (opt-in, kill switch, quota, cache, moderation, labels).
>
> Written after the 11 plan-16 tasks (I-16.01–16.11) were done.

## 1. What exists today (deep dive)

### 1.1 Pipeline (`backend/src/ai/`, docs `docs/ai/README.md`)

| Layer | State | Assessment |
|-------|-------|------------|
| Context builder (`context.py`) | Pseudonymised aliases (V/G/A), scrubbed titles, 7/28-day counts, report metrics, insight codes, wins | **Strong.** Clean boundary; nothing from profiles. Does **not** include rhythm (weekday pattern, streak), comparison with last week, or check-in notes. |
| Provider adapter (`adapter.py`) | Registry, `rules` only; `Request.schema`, `Request.errors` and template `prompt` exist for model back-ends | Model-ready plumbing that the `rules` engine ignores. Fine to keep. |
| In-house engine (`rules.py`, 170 lines) | 4 use cases, deterministic | The weak spot: see 1.2. |
| Schemas, retry, refs → ids (`schemas.py`, `service.py`) | Strict Pydantic, one retry, timeout thread | **Strong.** |
| Moderation (`moderation.py`) | Regex phrase lists + 2-term classifier, 3 languages, input + output | Good and conservative, but **lexical only**: paraphrases ("I can't see any way forward", "everyone would be fine without me") pass unless two listed terms co-occur. |
| Access (`access.py`) | Opt-in consent, kill switch, `ai.requests_per_day`, refunds | **Strong.** |
| Cache | 24 h, key = whole context | Fine (any data change = miss). |
| Evals (`evals/`) | 1 200 synthetic cases, 6 rubric dimensions, baseline 1.0 except RU custom-value measurability 0.92 | Good regression net, but it scores **form** (valid, grounded, measurable, tone), not **usefulness** or **relevance** of the match. |
| Feedback loop (I-16.11) | shown / accepted / dismissed / thumbs → `metrics_daily.ai` | Good; the only usefulness signal we have. |

### 1.2 Use cases and their quality

| Use case | How the `rules` engine does it | Gaps |
|----------|-------------------------------|------|
| `goal_sharpening` (I-16.06) | Catalogue goal with the most **word overlap** (English-suffix stemmer) lends its levels and starter actions; else generic "once / three times a week / most days" | Misses synonyms and every RU/ES inflection the stemmer can't fold ("пробежки" vs "бегать"). The worker already has multilingual embeddings and stored `goal_vectors` for every template, but the API can't use them. |
| `custom_value_ideas` (I-16.07) | Four fixed patterns: routine / learn / share / first milestone with the value name pasted in | Generic, same four for every value; not grounded in the nearest catalogue content (the value's `embedding_map` already lists the nearest templates). |
| `weekly_summary` (I-16.09) | Rule chain: achieved goal → best value → most-missed action → "reschedule it" / top insight / "keep going" | The suggestion is generic ("move it to a time that suits you better") although we know when the user actually checks in and which weekdays work. Same wording every week for the same pattern. |
| `report_explanation` (I-16.08) | One sentence per status + 3–4 facts | Good enough; numbers are exact. |
| Use case 5 "reflection prompts" (plan 16 §16.1) | **Not built** | — |

### 1.3 Data we have but don't use

* **Check-in timestamps** (`action_logs.created_at`) vs the action's scheduled local time (`actions.start_date`,
  `reminder_schedule.local_time`): when people *actually* act, per action and weekday.
* **Rhythm** (`report/rhythm.py`, RP-03): per-weekday done rates, most reliable / most missed action, streak.
* **What-if** (`report/whatif.py`, RP-04): exact score effect of pausing an action or adding one.
* **Check-in notes** (`action_logs.note`, 280 chars): accepted by the API, **no SPA input and no consumer**.
* **Suggestion events** (shown / accepted / dismissed per template): only a global Bayesian popularity today.
* **Local embeddings** (MiniLM multilingual, worker only): used for custom-value → template mapping and nothing else.

## 2. Direction

Stay model-free for text generation (templates are safe, exact, cheap, evaluable) and invest in the **understanding**
and **prediction** around them:

1. **Meaning, not words:** reuse the multilingual embedding model in the API (ONNX, int8) for matching and for a
   semantic safety net.
2. **Learn each person's rhythm:** small, explainable statistics (Beta-Bernoulli with recency decay, medians,
   shrinkage toward global priors) over their own check-ins. No cross-user training; global priors are
   aggregate counts only.
3. **Close the loop:** turn insights into one-tap drafts (new reminder time, smaller action, new weekday) that the
   user accepts, edits or dismisses, through the existing `AiResult` + feedback events.
4. **Collect better signal cheaply:** structured skip reasons beat free-text mining; mine free text only as a
   complement.
5. **Measure:** each feature adds labelled or back-tested evals to `make ai-evals` (accuracy, calibration, false
   positives), not only form checks.

## 3. Candidate features (scored)

Value 1–5 (user benefit, retention), Effort in dev-days, Risk 1–5 (privacy, safety, wrong-output harm).

| # | Feature | Value | Effort | Risk | Libraries | Filed |
|---|---------|-------|--------|------|-----------|-------|
| 1 | **Semantic layer in the API**: ONNX int8 MiniLM; goal sharpening and custom-value ideas by meaning; semantic safety net | 4 | 3 d | 2 | onnxruntime, tokenizers, numpy | **I-16.12** |
| 2 | **Best-time reminders**: learn when each action really gets done; draft a new reminder time or weekday | 5 | 2 d | 1 | stdlib / numpy | **I-16.13** |
| 3 | **Slip-risk forecast**: actions likely to be missed this week, with one-tap remedies (smaller, reschedule, pause) | 4 | 2 d | 2 | stdlib | **I-16.14** |
| 4 | **Skip reasons, obstacle themes and reflection prompts** (plan 16 use case 5) | 4 | 2.5 d | 3 | embeddings (worker) | **I-16.15** |
| 5 | **Quick add from a sentence**: "Call mum every Sunday at 6pm" → prefilled action draft (en/ru/es) | 4 | 2.5 d | 1 | stdlib regex grammars, embeddings via #1 | **I-16.16** |
| 6 | Personalised suggestion ranking (item-item co-acceptance + Thompson sampling over popularity) | 3 | 2 d | 1 | numpy | runner-up |
| 7 | Weekly summary v2 wording: variants per pattern (seeded by week), trend vs last week, streak, best weekday | 3 | 1 d | 1 | — | runner-up (partly covered by #2–#4 feeding it) |
| 8 | Goal pace forecast (deadline goals: on track for min / target / stretch?) | 3 | 2 d | 2 | stdlib | runner-up (levels are free text; needs a level→count mapping first) |
| 9 | Near-duplicate and conflicting goal/action warnings ("You already have 'Run 3×/week' under Health") | 2 | 1 d | 1 | via #1 | runner-up |

Not proposed: free-form chat and any open-ended text generation (needs a generative model, i.e. a standalone server
or a hosted API: out of scope by constraint and plan 16 §16.1 #6).

## 4. The top 5 in short

### 4.1 Semantic layer in the API (I-16.12)
Export the pinned `paraphrase-multilingual-MiniLM-L12-v2` to ONNX at image build time (the worker stage already has
torch), quantise to int8, and load it lazily in the API with `onnxruntime` + `tokenizers` behind the existing
`suggestions/embeddings.py` interface (`EMBEDDINGS_RUNTIME=torch|onnx`). Uses:
* goal sharpening ranks catalogue goals by cosine against the stored `goal_vectors`, blended with word overlap;
* custom-value ideas adapt goals of the value's nearest templates (`embedding_map`) instead of four fixed patterns;
* moderation gets a **second, additive** pass: cosine to crisis prototype phrases (it can add a flag, never clear one).
Budgets to verify first: API image growth, RSS per gunicorn worker, p95 encode time. Fallback if over budget:
synchronous call to the worker over Dramatiq results with a 2 s wait.

### 4.2 Best-time reminders (I-16.13)
Per action: local times of same-day "done" check-ins, done rate by weekday (rhythm). When there are enough
observations and the median completion time is ≥ 45 min from the reminder, or the scheduled weekday is the weakest
by a clear margin, offer a draft: "You usually do *Evening walk* around 19:30. Move the reminder there?" Accept →
`PATCH` the action (If-Match). Weekly summary's "reschedule" suggestion names the concrete time/day.

### 4.3 Slip-risk forecast (I-16.14)
Per action, probability of doing the next occurrence: Beta posterior over recent occurrences with a 3-week half-life,
a shrunk weekday factor, and a prior from global per-`repeat_rule` rates. New insight code `ACTION_AT_RISK`;
Today shows at most two at-risk actions with remedies: move to a smaller target level, reschedule (4.2), or pause,
with the exact score effect from `whatif`. Back-tested for calibration (Brier score) against "last 4 weeks rate".

### 4.4 Skip reasons, obstacle themes, reflection prompts (I-16.15)
Skip gets optional chips ("No time", "Low energy", "Forgot", "Plans changed", "Not feeling it", "Other…"). Free-text
notes are mapped to the same themes by nearest prototype in the worker. Only **theme counts** enter the AI context,
never the note text. New use case `reflection_prompt`: one tailored question plus a matching remedy when an action
keeps slipping for the same reason. Notes are moderated on save; a crisis phrase gets the calm resources card.

### 4.5 Quick add from a sentence (I-16.16)
Deterministic grammars per language for frequency (daily / weekly / every other week / monthly / yearly / weekdays
/ "N times a week"), time of day, and start ("from Monday", "tomorrow"); the rest is the summary. The goal is picked
by meaning among the user's own goals (4.1), keywords as fallback. Output is a prefilled action editor; nothing is
saved until the user presses Save.

## 5. Order, gates and cost

`I-16.12` first (it unlocks the semantic parts of 16.15 and 16.16), then `16.13` → `16.14` (16.14 reuses 16.13's
remedy), `16.15`, `16.16`. Total ≈ **12 dev-days**. No new running services; new pip packages only in I-16.12
(`onnxruntime`, `tokenizers` in the API image; `make lock`). Each task:

* adds its use case to `schemas.USE_CASES`, templates en/ru/es, eval cases and a baseline update;
* adds analytics events to both `events.json` copies and the KPI dashboard (acceptance rate per use case);
* is shipped dark behind a rollout flag (`flags/rollout.py`) and opened by cohort;
* updates `docs/ai/README.md` and the privacy/RoPA notes (new data: completion times and skip reasons are already
  user data; no new processor).

## 6. Decisions (author)

1. I-16.12: measure first; ONNX in the API if the budgets hold, else the worker round trip (recommendation taken).
2. Quick add: outside the `ai_suggestions` consent, labelled "Suggested", no quota (recommendation taken).
3. "3 times a week": N weekly actions on spread weekdays (recommendation taken).
4. Best times and slip risk: **Advanced and Premium** (plan feature `ai.coaching`).

## 6a. Open questions as filed

1. API image growth for I-16.12 (estimate +150–250 MB) vs the worker round-trip fallback.
2. Quick add (I-16.16): outside the `ai_suggestions` consent (it only fills a form from the user's own sentence and
   titles), or behind it like the other AI drafts? Proposal: available to everyone, labelled "Suggested", no quota.
3. "3 times a week": three weekly actions on spread weekdays, or a new `repeat_rule` with weekdays (schema change)?
4. Plans: best-time and slip-risk for Advanced too (cheap, no quota use), or Premium only?
