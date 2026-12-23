# I-16.15 · Skip reasons, obstacle themes and reflection prompts

| Field | Value |
|-------|-------|
| **ID** | I-16.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2.5 d |
| **Depends on** | I-02.03, I-03.18, I-16.03, I-16.09 |
| **Source** | [`16-ai-coach-v2.md`](../../16-ai-coach-v2.md) §3 #4, §4.4; [`16-ai-coach.md`](../../16-ai-coach.md) §16.1 #5 |
| **Owner** | — |
| **Last updated** | (done; theme accuracy target not met, see notes) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `ActionLog.reason` (optional enum: `time`, `energy`, `forgot`, `plans_changed`, `motivation`, `other`); check-in API accepts it with the existing `note`; `make api-types`; migration only if an index is needed
- [x] 2. SPA: after Skip (Today, bell) an optional, dismissible chip row "What got in the way?" + "Other…" (note, 280 chars); never blocks the skip; a11y labels; en/ru/es
- [x] 3. Notes are moderated on save (`moderation.classify`); a crisis match returns a `support` hint the SPA renders as the calm resources card (no storage of the match, no event payload)
- [x] 4. Free-text notes without a chip → `reason_inferred` + score by a word list (sync, AI opt-in only); the embedding classifier was built and measured but not wired (see notes)
- [x] 5. Context gains per-action theme **counts** (28 days), never note text; new use case `reflection_prompt` (one question + one remedy per dominant theme: time → reschedule draft, energy → smaller step or morning slot, forgot → turn on reminder, motivation → link to the value); shown once in the weekly summary and on Today
- [x] 6. Tests, eval cases (theme accuracy on a labelled note set ≥ 50 per language), events, docs, privacy/RoPA note
- [x] 7. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the AI v2 proposal. Note: `action_logs.note` exists in the model and API but the SPA never sends it today.
- Done, with one acceptance criterion **not met** (theme accuracy):
  * Theme eval protocol: 165 labelled notes written first (`ai/theme_examples.py` EXAMPLES), lexicon written next;
    66 more as a held-out set (after seeing it, they joined the bank as MORE); then a fresh 96-note test set
    (`ai/evals/skip_notes.py`, 32 per language, never used for tuning), scored once.
  * Results on the fresh set: word list alone 16–19 % accuracy, wrong theme ≤ 1/32 (rest unclassified); word list +
    nearest examples with the worker's paraphrase-multilingual-MiniLM (top 2, min 0.5, picked by leave-one-out on
    the bank) 53–66 % accuracy but 6–9/32 wrong themes. Leave-one-out on the bank said 90 %: inflated by
    near-translations across languages.
  * Decision: precision over recall (a wrong theme asks the wrong question). Inference = word list, synchronous in
    the check-in (no worker job); `themes.nearest` + `python -m ai.evals.skip_themes` stay for re-measuring when
    the bank grows (e.g. from real chip+note pairs). Chips are the main signal. Pytest guards ≤ 1 wrong per language.
  * Inference only with `ai_opt_in`; crisis notes are never classified; nothing about a crisis match is stored or
    tracked (`support` is only in the answer).
- Other changes from the plan: reasons are asked on Today only (the bell has no Skip in the SPA; review page keeps
  one-tap). Reason counted on the existing server event `check_in_recorded.reason` (no new client event).
  Reflection remedies: `time` (one-tap move when I-16.13 knows a time, else the goal), `goal` (energy, plans
  changed), `reminder` (opens the goal; question differs when a reminder is on), `value` (motivation).
  Trigger: ≥ 2 skips/misses in 14 days and one theme with ≥ 2 and ≥ 50 % of the 28-day reasons. Weekly summary v2
  asks the same question (for the slipped action, else when nothing slipped or is at risk).
- Files: `ai/themes.py`, `ai/theme_examples.py`, `ai/evals/skip_notes.py`, `ai/evals/skip_themes.py`, ActionLog
  `reason`/`reason_inferred`/`reason_score`, `record_check_in`, check-in controller (moderation + inference),
  context `reasons`, schema `ReflectionPrompt`, rules `_reflection_prompt` + weekly, template
  `reflection_prompt.v1` + weekly v2 `reflect_*`, endpoint `GET …/ai/reflection` (`AI_REFLECTION` dismiss), evals
  + rubric (refactored into per-use-case checks), SPA `canvas/SkipReason.js`, TodayCoach third block, locales.
- Tests: `test_ai_reflection.py` (19), todayView (+2), todayCoach (+2). Demo scenario `reasons`. Test plans TOD-027…031;
  specs `05-17-skip-reason.spec.mjs`, coach TOD-031. RoPA paragraph in docs/ai/README.md (no docs/compliance yet).

## Value

We learn *why* things slip, which no amount of counting tells us, and answer with the right remedy instead of
always "reschedule". Builds the plan-16 reflection prompts (use case 5) without a generative model.

## Design notes

* Chips first: structured, language-independent, no ML. Embeddings only complement free text.
* Trigger for a reflection prompt: the same action skipped or missed ≥ 2 times in 14 days with one theme ≥ 50 %
  of its reasons. At most one prompt a week; dismiss = 4-week snooze for that action.
* Notes stay the user's data (export, deletion as today); `reason_inferred` is derived data deleted with the log.
* Tone: questions, not judgements ("Evenings look full lately. Would a morning slot work for *Walk*?").

## Acceptance criteria

- [x] Skipping without choosing a reason works exactly as before (one tap)
- [x] No note text reaches the AI context or cache (test like the I-16.01 PII test)
- [ ] Theme accuracy ≥ 75 % on the labelled notes in every language — **not met** on unseen notes (see notes); crisis notes always get the resources card ✅
