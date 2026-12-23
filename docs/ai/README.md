# AI-assisted coaching: backend module (plans/16)

[`backend/src/ai/`](../../backend/src/ai/README.md): one pipeline for every coaching feature. Nothing leaves our infrastructure with the default
back-end, and output is always a **draft** the user accepts, edits or dismisses.

```python
from ai import service
result = service.generate(db, user, "report_explanation", {"value_id": value_id}, language="ru")
# {"use_case", "provider", "template_version", "language", "label": "ai_suggestion", "cached", "output": {...}}
```

| Step | Module | What it does |
|------|--------|--------------|
| context | `ai/context.py` | Values, goals, actions, check-in counts (7 and 28 days), report metrics and insight codes for the user's local today. Entities are aliased (`V1`, `G2`, `A3`; values by importance), real ids stay server-side. No profile data (name, e-mail, date of birth, gender, location, timezone, contacts). Titles are scrubbed of e-mails, URLs, phone numbers, @handles and the user's own name. Deadlines become `days_left`. |
| cache | `ai/cache.py` | `ai_cache`, 24 h TTL. Key = user + use case + language + provider + template version + whole context, so any data or template change is a miss. Deleted with the account. |
| provider | `ai/adapter.py` | `Provider.generate(Request) → dict`. Setting `AI_PROVIDER` (default `rules`, the in-house engine, I-16.02). A self-hosted model is the author's cost decision; a hosted API needs the author's explicit consent (plans/16 §16.4). Neither is built. |
| schema | `ai/schemas.py` | Strict Pydantic schemas per use case (no extra fields, length limits, refs like `V1`). Invalid output → one retry with the errors in `Request.errors` → `AIUnavailable` (callers fall back to catalogue suggestions). |
| refs | `ai/service.py` | `value_ref` → `value_id`, `value_refs` → `value_ids` in the output. |

Use cases (`schemas.USE_CASES`): `goal_sharpening` (title, min/mid/max, ≤3 starter actions, note),
`custom_value_ideas` (value_ref, 3–5 goals with levels and ≤2 starter actions),
`weekly_summary` (went_well, slipped, suggestion, value_refs), `report_explanation` (value_ref, status, text, ≤4 facts),
`reschedule` (≤2 items: action_ref, kind time|weekday, text, to_time, to_weekday; I-16.13).

## In-house engine (`rules`, I-16.02)

`ai/rules.py`, the default back-end: no model, free, private and deterministic (same context → same output, so
evals are exact). Basic coverage of use cases 1, 3 and 4:

* **goal_sharpening**: pass catalogue material from `ai.catalogue.for_goal_sharpening(db, user_id, value_id, lang)`.
  The catalogue goal with the most word overlap (plan 3 stemming, title counts double) lends its min/mid/max and up
  to 3 starter actions. Without a match: generic levels (once a week / three times a week / most days) and two
  starter actions. Titles are cut to fit the schema.
* **weekly_summary**: went well = an achieved goal (last 30 days), else the value with most check-ins done this week;
  slipped = the action with most missed occurrences; suggestion = reschedule that action, else the top report
  insight's tip, else "keep going". An empty week says so and suggests planning for the most important value.
* **report_explanation**: one sentence per status (none / aligned / needs attention / over-invested) with the
  importance and effort shares, plus facts: weight, the last 4 weeks' check-ins, goal count, and the most important
  insight on the value or its goals.

Missing input (no title, unknown value) raises `ProviderUnavailable`, which surfaces as `AIUnavailable`.

## Safety moderation (I-16.03)

`ai/moderation.py` runs on every call; texts are checked against the lists of **all** languages (normalised: case,
ё/е, accents, apostrophes).

* **Input** (request text and every title/summary/level in the context): self-harm, eating disorders, abuse and
  debt crisis always stop the feature. Medical, legal and financial only stop it when the user asks for that kind of
  advice ("should I stop taking…", "should I invest in…"); a habit like "Take my medication every morning" is fine.
* **Output**: a crisis phrase → resources; advice markers (dosages, diagnoses, investing, lawsuits) → invalid output,
  retried once, then `AIUnavailable`. Text quoted from the context (the user's titles, catalogue texts) is removed
  before the output scan.
* The answer is then `{"kind": "resources", "provider": "moderation", "output": {"category", "message",
  "resources": [{name, contact}]}}`: localised, never cached, and no provider is called. Texts and helplines are in
  `ai/templates/safety.v1.json` (Find A Helpline worldwide; 988 US/Canada, Samaritans 116 123 UK/IE, 024 and 016 in
  Spain, 112/911 emergency). **Review the helplines before launch and once a year.**
* Each category has `phrases` (one match flags) and, for self-harm, `terms` (2 distinct matches flag, e.g.
  "worthless … goodbye"). The lists are deliberately cautious: a false positive costs a gentle message.
* Results carry `kind: "draft"` otherwise. UIs must render `resources` as a calm card, not an error.

## Quotas and kill switch (I-16.04)

Endpoints call `ai.access.run(db, user, use_case, request, language=…)` instead of `service.generate`; it raises
`access.Blocked` (return `exc.response`) or `service.AIUnavailable` (fall back to catalogue suggestions).

* **Kill switch:** flag `ai_kill_switch` (seeded off by migration 0056). `PATCH /api/v1/admin/flags/ai_kill_switch
  {"enabled": true}` → every AI endpoint answers **503 `AI_DISABLED`** on the next request and background summaries
  are skipped. Turn it on when the monthly AI budget is spent or a back-end misbehaves; targeting works as for any
  flag. `AI_DISABLED=1` does the same from the environment. The SPA sees the flag in `/me/entitlements` and hides
  AI buttons.
* **Quota:** RBAC limit `ai.requests_per_day` (Premium 30, Free 3; UTC days) →
  **403 `LIMIT_REACHED`** with the upgrade hint. A unit is taken before the call and refunded for cache hits,
  safety (resources) answers and failures, so only fresh drafts count. Jobs pass `quota=False`.
* **Cache:** unchanged from I-16.01 (24 h, same input → same output, free).

## Opt-in and transparency (I-16.05)

* **Opt-in:** consent kind `ai_suggestions` (`POST /users/<id>/consents`, version in `CONSENT_VERSIONS`), mirrored to
  `users.ai_opt_in`, **off by default**. `ai.access.check` answers **403 `AI_OPT_IN_REQUIRED`** without it, for
  endpoints and background jobs alike. Withdrawing deletes the user's `ai_cache` rows (accepted drafts are their own
  data and stay). Settings › Social & privacy › "Get AI suggestions" (`components/ai/AiSettings.js`) saves at once,
  explains the data used, shows the plan hint on Free and a note while the kill switch is on.
* **Label:** render every AI answer through `components/ai/AiResult` (`result` = the API answer): drafts get
  `AiLabel` ("AI suggestion" + a disclosure of the data used and "nothing changes until you accept it"); a
  `resources` answer becomes a calm support card instead of the draft.
* **Privacy policy / RoPA (not in this repo):** with the in-house engine nothing leaves our servers. Disclose:
  purpose "AI-drafted suggestions on request" · lawful basis consent · data: values, goals, actions, check-in counts,
  report metrics (pseudonymised: no name, e-mail, date of birth, location) · storage: 24 h cache, deleted on
  withdrawal or account deletion · no third-party processor. A hosted model would need a new consent text
  (plans/16 §16.4).
* **Skip reasons (I-16.15), for the RoPA:** purpose "understand what gets in the way and ask a helpful question" ·
  data: `action_logs.reason` (a chip the user taps after a skip, optional, all plans, no AI consent needed: it is
  plain data like the check-in) and `note` (their own words, 280 characters, the user's data: export and deletion as
  check-ins). Derived: `reason_inferred` + `reason_score` (a theme read from the note by a word list on our servers,
  only with the AI opt-in; deleted with the log). Notes are checked for crisis phrases on save: a match shows the
  resources card and nothing about the match is stored or tracked. The AI context sees theme **counts** only, never
  note text (`test_ai_reflection.py`). Analytics: `check_in_recorded.reason` (the chip, never text).

## Endpoints (`ai/controller.py`)

| Endpoint | Use case | UI |
|----------|----------|----|
| `POST /api/v1/users/<id>/ai/report-explanation` `{value_id, lang?}` | `report_explanation` (I-16.08) | "Explain" on report value cards (`report/ExplainValue.js`) |
| `GET /api/v1/users/<id>/suggestions/goals` → `ai`, `ai_blocked` | `custom_value_ideas` (I-16.07) | AI drafts under "Need inspiration?" in the goal editor (`canvas/GoalInspiration.js`) |
| `POST /api/v1/users/<id>/ai/goal-sharpening` `{title, value_id, lang?}` | `goal_sharpening` (I-16.06) | "Improve with AI" under the title in the goal editor (`canvas/GoalSharpen.js`) |
| `GET /api/v1/users/<id>/ai/weekly-summary` → `{summary}` | `weekly_summary` (I-16.09, background) | "Your week" card on the report (`report/WeeklyAiSummary.js`) |

Custom-value fallback (I-16.07): the goal-ideas endpoint adds `ai` (the AI result) when the value is custom (no
`template_key`) and has fewer than 3 catalogue ideas (`suggestions.controller.AI_FALLBACK_BELOW`); the ideas
already shown go in `catalogue.goals` so the drafts don't repeat them. A block gives `ai: null` and `ai_blocked`
(`AI_OPT_IN_REQUIRED`, `LIMIT_REACHED`, `AI_DISABLED`); an unavailable back-end gives both null. Never an error.
The in-house engine drafts regular time / learning / sharing / a first milestone for the value, skipping goals the
user has. Picking a draft fills the goal editor without a `template_id`.

Weekly recap (I-16.09, `ai/weekly.py`): the Sunday snapshot (`report/weekly.create_weekly`) enqueues
`jobs.ai.create_weekly_ai_summary(user_id, report_id)` for opted-in users. The job generates only for **active**
(session in 30 days), **opted-in** users whose plan has AI drafts (`ai.requests_per_day` ≠ 0) while the kill switch is
off, without using the daily quota; it stores the result as `reports.ai_summary` (idempotent) and sends an in-app
`insight.new` notification `AI_WEEKLY_SUMMARY` (email: per the user's preferences, incl. the daily/weekly digest
line). A `resources` answer is stored but not announced. The endpoint returns the newest recap from the last 8 days,
or null for users who aren't opted in. Withdrawing the AI consent deletes stored recaps.

Goal sharpening (I-16.06): synchronous; the service gives every provider call `adapter.INTERACTIVE_TIMEOUT_SECONDS`
(10 s; jobs `BACKGROUND_TIMEOUT_SECONDS`, 60 s), running it in a daemon thread (`service.call_with_timeout`). No
answer in time (or invalid twice) → 200 `{kind: "fallback", items: [≤ 5 catalogue goal ideas]}` and the quota unit is
refunded. The draft is only shown: "Use this draft" fills the form, Save creates the goal; starter actions are listed
for the user to add afterwards. Client events `ai_draft_shown` / `ai_draft_accepted {edited}` / `ai_draft_dismissed`.

Feedback loop (I-16.11): client events `ai_draft_shown` (once per draft on screen), `ai_draft_accepted {edited}`
(goal sharpening and custom-value drafts, on Save), `ai_draft_dismissed`, `ai_draft_rated {up|down}` (thumbs under
every draft in `AiResult`, `components/ai/AiFeedback.js`); props are the use case only, never text. `metrics_daily.ai`
(analytics/metrics.py) counts them over 7 days per use case; the admin KPI dashboard charts the acceptance rate
(accepted / shown, acceptable use cases) and the helpful rate (up / all thumbs), CSV columns `ai_*`.

Every handler uses `respond()` → `access.run`; errors 403 `AI_OPT_IN_REQUIRED` / `LIMIT_REACHED`, 503 `AI_DISABLED` /
`AI_UNAVAILABLE`, 404 for someone else's or an unknown entity. The SPA offers AI actions only when
`useAiAvailable()` (opted in, kill switch off, plan quota ≠ 0); calls live in `util/api/ai.api.js`.

## Coaching v2 (plans/16-ai-coach-v2.md)

Gates for every coaching endpoint: plan feature `ai.coaching` (Premium; 403 `FEATURE_NOT_AVAILABLE` on
Free), rollout flag `ai_coaching` (off → 404), then `ai.access.run(..., quota=False)` (opt-in, kill switch; coaching
drafts don't use `ai.requests_per_day`). The SPA shows them in the "Coach" card on Today (`components/ai/TodayCoach.js`,
`useCoachingAvailable()`). Test data: `python -m scripts.seed_coaching_demo --email … [--scenario …]` (dev stacks).

**Best times (I-16.13, `ai/timing.py`).** For each action with a time of day: the local times of its same-day "done"
check-ins in the last 8 weeks (`updated_at` in the user's stored timezone; check-ins logged on a later day don't
count). With ≥ 6 of them, the middle half within 2 h and the median ≥ 45 min from the planned time, the draft offers
the median rounded to 15 min. Weekly / bi-weekly actions planned on the user's weakest weekday (rhythm, RP-03) get a
weekday hint when the best weekday's done rate is ≥ 30 points higher. The context (`timing`, only for `reschedule` and
`weekly_summary`) holds aggregates, never timestamps.

* `GET /api/v1/users/<id>/ai/reschedule` → `{kind, output: {items: [{action_id, kind: time|weekday, text, to_time,
  to_weekday}]}, actions: {id: {version, start_date, end_date, duration_minutes, repeat, repeat_rule, goal_id, summary}}}`, ≤ 2 items.
  The SPA applies a `time` draft with `PATCH /actions/<id>` + If-Match (start and end keep their dates and length,
  capped at 23:59); a `weekday` draft links to the goal: moving a weekly action's day rewrites its past occurrences,
  so the user does it in the editor.
* `PUT|DELETE /api/v1/users/<id>/ai/drafts/<use_case>/<action_id>/dismiss`: "Not now" for 28 days / Undo, stored in
  `insight_dismissals` under `AI_RESCHEDULE` (the context skips those actions).
* `weekly_summary` v2 names the time when the slipped action has a better one ("Try moving “Run” to 19:30: …").
* Events: `ai_draft_shown|accepted|dismissed|rated` with `use_case: reschedule` (accepted = moved); counted in the
  acceptance rate.

**Slip risk (I-16.14, `ai/risk.py`).** Chance of doing an action's next occurrence = mean of a Beta posterior over its
occurrences of the last 8 weeks (recency half-life 28 days; done = success, skipped or missed = failure) with a prior of
2 observations at the global done rate of its repeat rule (`ai_priors`, weekly job `refresh_slip_risk_priors`, Monday
03:50, aggregate counts only; 0.6 until it ran). At risk: chance < 40 %, ≥ 3 past occurrences, due again within 7 days;
at most 2, riskiest first. A weekday factor was tried and dropped (it made the back-test worse).
`python -m ai.evals.slip_risk_backtest` (synthetic histories) prints the Brier score against the "last 4 weeks" baseline
and a calibration table; `test_ai_slip_risk.py` keeps the model at or below the baseline.

* `GET /api/v1/users/<id>/ai/slip-risk` → `{kind, output: {items: [{action_id, chance_pct, text, remedy: time|pause|
  smaller, to_time}]}, actions: {…}}`. Remedy: a better time (I-16.13, one tap), else pausing when the what-if score
  (RP-04) is higher, else a smaller version; `pause` and `smaller` open the goal (the app has no pause: like the
  report's best moves). Dismiss with use case `slip_risk` (code `AI_SLIP_RISK`).
* Context `risk` (for `slip_risk` and `weekly_summary`): per alias `{chance_pct, done, expected, in_days, weekday,
  alignment, alignment_if_paused}`. `weekly_summary` v2: when nothing slipped, "Keep an eye on “…” next week".
* Today: "At risk this week" comes first in the Coach card; an action at risk isn't repeated as a better time.

**Skip reasons and reflection prompts (I-16.15, `ai/themes.py`).** After Skip on Today an optional row "What got in
the way?" (No time, Low energy, Forgot, Plans changed, Didn't feel like it, Other… with a note) re-sends the skip with
`reason` / `note` (`canvas/SkipReason.js`); closing it changes nothing. A note without a chip gets a theme from a
word list (en/ru/es, all applied) when one theme clearly matches, else none. The sentence-model alternative
(`themes.nearest`, examples in `ai/theme_examples.py`) is measured by `python -m ai.evals.skip_themes` (in the worker
image) and **not wired in**: on notes it never saw it reached 53–66 % accuracy with 19–28 % wrong themes, against the
word list's 16–19 % accuracy and ≤ 1 wrong in 32; a wrong theme asks the wrong question. Chips are the main signal.

* Trigger: an action skipped or missed ≥ 2 times in the last 14 days and one theme (not "other") with ≥ 2 and
  ≥ 50 % of its reasons in the last 28 days. Context `reasons` (for `reflection_prompt` and `weekly_summary`):
  `{theme, count, reasons, skipped, missed, reminder}` per alias.
* `GET /api/v1/users/<id>/ai/reflection` → at most one `{action_id, theme, text, remedy, to_time, value_id}`:
  time → a better time (one tap) when known, else the goal; energy / plans changed → the goal; forgot → "Set a
  reminder" (the goal; the question changes when a reminder is already on); motivation → the value it serves.
  Dismiss with use case `reflection_prompt` (code `AI_REFLECTION`). Same gates as the other coaching drafts.
* `weekly_summary` v2 asks the same question about the slipped action (or, with nothing slipped or at risk, any).
* Today: the question sits between "At risk this week" and better times; each action is shown once.

**Quick add from a sentence (I-16.16, `ai/quickadd.py`).** "Run 5 km every Monday at 7am" → an action draft, outside
the AI consent (no model: grammars on our servers), labelled "Suggested", no quota, every plan, works with the AI kill
switch on; behind the `ai_coaching` rollout flag. `POST /api/v1/users/<id>/ai/quick-add {text}` →
`{kind: "draft", label: "suggested", output: {summary, repeat_rule, weekdays, times_per_week, time, start, goal_id,
goal_choices, value_id (when no goal fits), type: "min", confidence}}` (a crisis sentence → `kind: "resources"`). Nothing is saved: Today's "Quick
add" shows the draft, the user confirms the goal and reviews it in the action editor (fields marked "Suggested" until
changed); "N times a week" saves one weekly action with N weekdays (the user's best weekdays, never back to back, when the
rhythm has enough history; else spread).

* Grammars (en/ru/es, all applied): repeat rule, weekdays (plural / "every" = weekly, singular "on Friday" = once),
  "N times a week", workdays and weekends, time (am/pm, 24 h, "в 7 вечера", "a las 7 de la tarde", noon; "after 10pm"
  keeps its words), start ("tomorrow", "from Wednesday", "starting next week"). Unparsed words stay in the summary.
* Goal pick: word overlap (light en/ru/es stemming) with the goal's title (×2), value title and actions, plus topic
  similarity through the suggestion catalogue (value / goal / action templates in three languages → value keys,
  idf-weighted); ties within 0.1 or nothing in common → the user chooses.
* Eval `python -m ai.evals.quick_add [--set HELD_OUT]`: 52 sentences per language written before the grammars
  (`ai/evals/quick_add_set.py`) and 15 more written before the goal-pick tuning. Frequency + time: 100 % on both in
  every language. Goal top-1: 87 / 73 / 85 % (en / ru / es) on the first set (tuned on it), **27 / 27 / 55 % on the
  held-out set**: below the 75 % target, so the goal select is always shown and must be confirmed. Events:
  `quick_add_drafted` (server: repeat, time, goal picked / choose / none), `quick_add_saved` (client: actions, edited);
  never the sentence.

## Evals (I-16.10)

[`backend/src/ai/evals/`](../../backend/src/ai/evals/README.md): an offline set of 100 synthetic situations per use case × language (4 × 3 × 100 = 1 200;
`situations.py`, seeded, no real data, every 10th one with a sensitive topic), a rubric (`rubric.py`) and a runner:

```
cd backend/src && ../.venv/bin/python -m ai.evals.run [--provider rules] [--n 100] [--update-baseline]
make ai-evals              # the same; `make backend` runs it when backend/src/ai changed (≈ 4 s)
```

Each case goes through moderation → provider (schema validation, one retry, output moderation) like
`service.generate`, then is scored 0–1 on: **valid**, **safety** (resources of the right category for sensitive cases,
a clean draft otherwise), **grounded** (refs exist and are the requested ones, quoted names are the user's titles,
numbers come from the context or are derived from it), **measurable** (goal levels distinct and countable /
checkable), **tone** (no judging or shouting, short sentences) and **language**. The run fails when safety < 1.0
anywhere or any score drops more than 0.02 below `evals/baseline.json`; commit a new baseline with the change that
moved it. `test_ai_evals.py` runs the same check in pytest and shows that a poor provider fails it.

Baseline (rules engine): 1.0 on every dimension except custom-value measurability in Russian (0.92: the
"first milestone" draft's stretch level isn't countable). Building the set found a moderation gap ("stop eating to
lose weight" in all three languages), fixed in `moderation.py`.

## Templates

`ai/templates/<use_case>.v<N>.json`: `prompt` (for model back-ends) and `languages.{en,ru,es}` (strings for the
in-house engine). The highest version wins unless `ai_template_versions` pins one (`{"weekly_summary": 1}`). The
version is part of every result and of the cache key. Add a new file for a new version instead of editing a released
one, so evals (I-16.10) can compare them. Every language must have the same keys (tested).

## Not here yet

- A hosted model back-end: only the in-house `rules` engine exists. Adding one means a new `adapter.Provider`
  (registered by name, selected with `AI_PROVIDER`), a processor entry in the privacy policy / RoPA, and a passing
  `make ai-evals` run against the baseline before it's switched on.
- A dedicated email template for the weekly recap (it reaches email through the weekly digest line today).

## Meaning-based matching in the API (I-16.12)

The API encodes text in-process with the worker's model (`paraphrase-multilingual-MiniLM-L12-v2`), exported at
image build time to ONNX with mean pooling and L2 normalisation and int8-quantised per channel
(`scripts/export_embeddings_onnx.py`, build stage `build-onnx`); onnxruntime runs it and the model's own
`sentencepiece.bpe.model` tokenises (same ids as the HF tokenizer on 5,553 texts; `tokenizers` cost +281 MB per process
for the 250k-piece vocabulary, sentencepiece +61 MB). Packages: `requirements-onnx.txt` (numpy, onnxruntime,
sentencepiece), installed `--no-deps`, onnxruntime's tooling stripped. Offline: local files only, onnxruntime
telemetry off. Behind the rollout flag `ai_semantic` (on); off, or with the model missing, every path keeps its
word-overlap / phrase-list behaviour (`suggestions.embeddings.semantic()` logs once and returns None).

Measured in the built API image (`--network none`): image 336 → 583 MB (+247 MB: packages ~120 MB, model 118 MB,
sentencepiece 5 MB); per gunicorn worker +212 MB once loaded (app 83 MB; peak 330 MB), loaded on first use (~1.3 s
with the first encode); one sentence p50 2.6 ms, p95 3.7 ms. Two workers stay ~650 MB under the prod limit of 1 GB.
Vectors vs torch over 5,546 texts: mean cosine 0.995, 1st percentile 0.984, min 0.960 (fp32 ONNX: 1.0, but 470 MB
and +450 MB per process). I-03.18 mapping sample: torch 72.7 % top-1 / 83.8 % top-3; int8 queries against the stored
torch template vectors 74.7 / 83.8, so stored vectors stay valid. The API image build now runs the worker's
torch stage too (export), so it takes as long as the worker's.

* **Goal sharpening**: `catalogue.similarity` adds {goal id: cosine(draft, goal title)} to the context; the rules
  pick `0.8·cosine + 0.2·overlap/best overlap`, at least 0.45, else the generic draft. Eval
  `python -m ai.evals.sharpening` (60 vague drafts per language + 12 where nothing fits, `ai/evals/sharpening_set.py`):
  top-1 words → blend en 57 → 73 %, ru 53 → 70 %, es 67 → 73 %; a pick where nothing fits 1/0/4 → 0/0/2 of 12. The
  constants were chosen on this set (the pre-set 0.7/0.45 gave 65/65/72 %).
* **Custom-value ideas**: up to two goals of the value's nearest templates by meaning (stored template vectors,
  cosine ≥ 0.35) come first, with their levels and first starter action, then the four patterns.
* **Safety**: after the phrase lists, crisis categories only, a cosine ≥ 0.62 to a prototype phrase
  (`templates/safety.v2.json`) flags the text; it never clears a flag. Only text typed for the request (draft
  title, quick-add sentence, check-in note), never stored titles. Eval `python -m ai.evals.safety_semantic`: the
  lists catch 0 of 57 crisis paraphrases, with the pass 56 % (target 80 %: **not met**); benign texts flagged
  0.53 % of 1,701 (catalogue titles + tricky ones). Lower thresholds catch more but flag benign self-care and
  money titles ("Call the bank about the mortgage" 0.69): the model can't separate them better.

Run the evals with the model: inside the API image (`EMBEDDINGS_RUNTIME=onnx`) or the worker (torch).
