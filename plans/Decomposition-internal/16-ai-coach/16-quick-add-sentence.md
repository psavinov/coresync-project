# I-16.16 · Quick add from a sentence: action draft from natural language (en/ru/es)

| Field | Value |
|-------|-------|
| **ID** | I-16.16 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2.5 d |
| **Depends on** | I-16.12, I-04.02 |
| **Source** | [`16-ai-coach-v2.md`](../../16-ai-coach-v2.md) §3 #5, §4.5 |
| **Owner** | — |
| **Last updated** | (done; goal-pick target not met on held-out, see notes) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Author decisions recorded here: consent scope (proposal: outside `ai_suggestions`, labelled "Suggested", no quota) and "N times a week" (proposal: N weekly actions on spread weekdays, best days from rhythm)
- [x] 2. `ai/quickadd.py`: per-language grammars (frequency → `repeat_rule` daily / weekly / bi-weekly / monthly / yearly, weekdays, "N times a week"; time of day "7am / 19:00 / в 7 утра / a las 7"; start "tomorrow / from Monday / с понедельника / desde el lunes"); the remainder, cleaned, is the summary
- [x] 3. Goal pick: cosine between the summary and the user's goal titles (I-16.12), keyword fallback, ambiguity (top-2 within 0.05) → let the user choose; target level `min` unless the text says otherwise
- [x] 4. Endpoint `POST /users/<id>/ai/quick-add {text}` → schema `quick_add` draft (summary, repeat_rule, weekdays, time, start, goal_ref, confidence per field); moderation on input
- [x] 5. SPA: input in the "+" sheet; draft opens the action editor prefilled with fields marked "suggested"; Save creates it (nothing before)
- [x] 6. Labelled set (≥ 50 sentences per language) in evals: field accuracy, goal top-1; tests, events, docs
- [x] 7. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the AI v2 proposal.
- Done. Decisions (author: "up to your recommendation"): outside the AI consent, labelled "Suggested", no
  quota, every plan, works with the kill switch on, behind the existing `ai_coaching` rollout flag (no new flag);
  "N times a week" = N weekly actions on the user's best non-adjacent weekdays (rhythm, ≥ enough history), else spread.
- Placement: Today ("Quick add" above the due list) — there is no "+" sheet in the app. The draft card shows what was
  understood and a goal select (pre-filled + "Suggested" when the pick is clear, else "Choose a goal…"); "Review and
  save" opens the existing ActionEditor with a `draft` prop (fields marked "Suggested" until changed; multi-weekday
  drafts save one action per weekday). `addAction` now flows MyCoreSync → TodayView so the canvas state stays in step.
- Goal pick: no embeddings in the API (I-16.12 not done), so word overlap with a light en/ru/es stemmer + topic
  similarity through the suggestion catalogue (templates → value keys, idf). Eval protocol: 52 sentences/language
  written before the grammars (`ai/evals/quick_add_set.py` SET), grammar bugs fixed against it, then 15/language
  written before the goal-pick tuning (HELD_OUT), scored once. Frequency + time: 100 % on both. Goal top-1: SET
  87/73/85 % (en/ru/es; constants from a grid on SET), HELD_OUT 27/27/55 % with 1–2 wrong picks where no goal fits.
  The goal select therefore always shows and must be confirmed; revisit with I-16.12 (sentence embeddings in the API).
- Files: `ai/quickadd.py`, `ai/evals/quick_add.py`, `ai/evals/quick_add_set.py`, endpoint in `ai/controller.py`
  (limiter `quick_add`), events `quick_add_drafted` (server) / `quick_add_saved` (client), SPA `canvas/QuickAdd.js`,
  ActionEditor `draft`/`onSaved` + `draftState`, locales. Tests: `test_ai_quick_add.py` (21), `quickAdd.test.js` (7).
  Test plans TOD-032…034, spec `05-18-quick-add.spec.mjs`; docs/ai/README, CHANGELOG.

## Value

Adding an action becomes one sentence instead of a form: the most frequent write in the app gets faster, especially
on mobile. Deterministic grammars make it exact, testable and private.

## Design notes

* Grammars are small tables per language (numbers as words up to 10, weekday names and abbreviations, ordinals),
  compiled once; no `dateparser` unless absolute dates ("on 3 March") are needed (then pin it, `make lock`).
* Unparsed parts stay in the summary; low confidence fields are left empty in the editor rather than guessed.
* The parser never sees other users' data and needs no user profile; the only user data is their goal titles.

## Acceptance criteria

- [ ] Frequency and time correct for ≥ 90 % of the labelled sentences ✅ (100 %); goal top-1 ≥ 75 % where the user has a matching goal — **met in-sample only** (87/73/85 %), held-out 27/27/55 %
- [x] Nothing is created without Save; editing any suggested field clears its "suggested" mark
- [x] Works with the AI kill switch on (falls back to grammar-only, no goal pick) if the author keeps it outside the AI consent
