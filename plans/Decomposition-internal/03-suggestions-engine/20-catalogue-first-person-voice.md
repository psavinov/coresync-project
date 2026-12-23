# I-03.20 · Catalogue audit: first-person voice for goal and action ideas (EN/RU/ES)

| Field | Value |
|-------|-------|
| **ID** | I-03.20 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d content |
| **Depends on** | I-03.17 |
| **Source** | Catalogue audit requested by the owner: ≥ 5 goal ideas per value, ≥ 3 action ideas per goal |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Audit coverage: goals per value, actions per goal, levels, languages, length limits
- [x] 2. Audit quality: voice, duplicate titles across values, wording vs repeat rule
- [x] 3. Rewrite second-person goal targets and action summaries in the first person, EN/RU/ES, gender-neutral where touched
- [x] 4. Content test guarding the voice; importer validation; local compose re-imported
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Coverage already exceeds the ask: all 120 values have 10 goals (≥ 5) and every goal has 5 actions (≥ 3) covering min/mid/max, in en/ru/es, within length limits (`test_every_value_has_ten_goals_with_five_actions_covering_all_levels`). No new goals or actions were needed.
- **Finding 1 (fixed): mixed voice.** Goal titles say "my/I" ("Plan my career path"), but 1,244 of 6,000 action ideas (plus 9 goal targets) addressed the user as "you/your" ("Work on your biggest skill gap"), and 29 values mixed both. Accepted ideas become the user's own goal and action texts (Today, reminders, report), so they now read in the first person everywhere: EN "my/I" (and "we/our" for couple and group actions); RU formal «вы/ваш» and verb forms replaced by first person or impersonal wording; ES «tu/te/ti» and tú verbs (and a few vosotros forms) replaced by first person. 1,593 rows touched (≈ 3,000 strings, 80 files); ids, levels, repeat rules unchanged.
- **Gender (glossary §4 decision 2):** where a converted string would have gained a gendered form (RU past tense «я пережил», ES «listo», «seguro», «orgulloso», «cansado»), it was rephrased neutrally («удалось пережить», «cuando llegue el momento», «que me enorgullezca»). Quoted speech kept as is.
- **Method:** rule-based draft (EN subject/object "you", ES verb conjugation incl. preterite/future/conditional, RU formal forms), every changed row reviewed by hand, 273 hand overrides, then whole-corpus scans for leftovers. Guard: `test_goal_and_action_texts_speak_as_the_user` (fails on the old content with 2,193 hits).
- **Finding 2 (kept): 26 goal titles repeat across two related values** (e.g. "Build an emergency fund" under Security and Self-reliance). Left as is: ids differ, the title match in `personal._already_have` hides the twin once one is adopted, and renaming would split one idea into two near-duplicates.
- **Finding 3 (fixed):** three summaries named a quarter but repeat monthly (`success.career-plan.quarterly`, `growth.yearly-goals.quarterly`, `balance.rest-days.long-break`); texts now match the monthly rule (ids kept). Other period words in texts match their rule or describe one-off actions.
- Local compose: content copied into `api` and imported (1,521 templates updated, second run 0 changes); embeddings refresh reported nothing stale.
- **Owner review:** the catalogue was signed off and changed strings need the same review before release (`docs/i18n/glossary.md` §5); RU/ES were rewritten by AI (no native review yet).

## Value

Ideas read as the user's own plans in every language, consistent with goal titles, and the voice can't drift back.

## Acceptance criteria

- [x] Every value has ≥ 5 goal ideas and every goal ≥ 3 action ideas in en/ru/es (10 and 5 today)
- [x] No goal target or action summary addresses the user as "you" (EN), «вы/ты» (RU) or «tú/vosotros» (ES) outside quoted speech; test enforces it
- [x] Full catalogue validates in every language; backend tests pass
