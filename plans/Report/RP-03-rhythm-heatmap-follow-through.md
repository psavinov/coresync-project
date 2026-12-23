# RP-03 · Rhythm: a check-in heatmap and follow-through by value, weekday and action

| Field | Value |
|-------|-------|
| **ID** | RP-03 |
| **Type** | Report feature |
| **Status** | 🟨 In progress |
| **Phase** | P2 · Understand the score |
| **Estimate** | 2.5 d |
| **Depends on** | — |
| **Related tasks** | I-02.04, I-02.10, I-02.12, BR-01 (query cost) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Scope confirmed against the code (what exists, what changes) and the open items it depends on
- [x] 2. Backend implemented (engine/store/API) with unit tests; OpenAPI and `schema.d.ts` regenerated
- [x] 3. Frontend implemented, localized (en, es, ru), with vitest and axe checks
- [ ] 4. Verified in the running app: light + dark × 375 / 768 / 1280 px, keyboard and screen reader, print
- [x] 5. E2E and testplan (`testplans/10-report-and-review.md`) updated, help text updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Implemented. Testplan REP-006 updated, REP-046/047 added, Playwright REP-046 written (not run), help
  section "Your rhythm: done, skipped, not checked in". Step 4 open: owner's manual check on :8080.
- Kept simple: the heatmap cell detail is the cell's own text (hover title + screen-reader text), no tap-to-open
  panel and no action names per day (that would need per-day action lists in the payload). The rhythm card is on the
  live report only; a saved report doesn't show one (its packed check-ins cover 31 days; can be added later).
- `ALGORITHM_VERSION` stays 2.0: the new insight changes no number's meaning.
- Cost: 60 actions × 84 days: rhythm 5 ms, engine + insights 9 ms (local, Python 3.12); no k6 run.
- English avoids "missed" (glossary test): "not checked in", "hardest to keep up".

## Why (what's there today)

- **Follow-through is one number**: "64 %, 18 of 28 done" over 28 days (`engine.follow_through`). `occurrences.aggregate` already counts expected, done and skipped per action, goal and value, but the report only sends the total.
- **The per-value sparkline counts done check-ins only** (`ValueCards.weeklyDoneByValue`, computed in the browser from raw logs). Eight done in a week looks the same whether 8 or 20 were planned, so a value with a heavy plan and a value with a light plan can't be compared.
- **Skipped and missed look the same** everywhere in the report, though they mean different things (a decision vs. silence).
- **The streak** in Wins is a single number computed in the browser from the same log download (`TodayView.streakDays`).
- Nothing answers the questions people actually ask: *Which days do I fall off? Which action do I never do? Did last week really go worse?*

## Proposal

A **"Your rhythm"** card on the report (and its stored version on snapshots):

1. **Calendar heatmap, last 12 weeks**: one cell per day, weeks as columns, weekdays as rows (week start from the user's locale). Four states with icon-or-pattern plus colour: nothing planned · all done · partly done · none done; a skipped-only day is marked differently from a missed one. Tap or focus a cell → "Tue 2 Dec: 3 of 4 done, 1 skipped" with the action names. On a phone the heatmap scrolls horizontally with the newest week in view.
2. **Three plain sentences computed by the backend** (codes + params, translated in the frontend like insights):
   - best and weakest weekday ("Mondays: 9 of 10 done. Fridays: 2 of 8.");
   - the action done most reliably and the one missed most often (min. 4 expected occurrences, so one miss doesn't make a headline);
   - this period against the previous one ("Last 4 weeks 64 %, the 4 before 51 %").
3. **Follow-through per value** on each value card: "7 of 12 done" replaces the bare sparkline; the sparkline becomes done ÷ expected per week (a missed week is a visibly empty bar, a week with nothing planned is a dash).
4. **One suggestion when the data says so**: an action with 0 done out of ≥ 4 expected gets a row in next steps: "You planned *Evening run* 6 times and did it 0 times. Change its schedule, make it smaller, or drop it." Linked to the action editor; dismissable like other insights (new code `ACTION_NEVER_DONE`, severity 2).

Backend: a `report/rhythm.py` module (pure functions on the engine's inputs) returns `{days: "…packed…", by_weekday, by_value, top_action, weak_action, previous_period}`; `GET /report` includes it; the live report loads 84 days of logs for it (today it loads 31). Snapshots already store per-day check-ins for 31 days (`store.pack_logs`), so a saved report shows a 4-week heatmap from what it has, with no growth in snapshot size. The browser stops downloading raw logs for the report page (one request less, and streak comes from the same payload).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Per-day expected counts come from `occurrences()` (one pass per action for the whole window); cost measured for 60 actions × 84 days (5 ms; see resume notes; no k6 run)
- [x] All days are the user's local days (same `occurrences()` / `occurrence_date` rule as the engine; DST covered by the existing occurrences tests, nothing new is time-of-day based)
- [x] Actions created mid-window count only from their start date (tested); achieved goals: never named by ACTION_NEVER_DONE (tested); follow-through counts follow the engine
- [x] Thresholds (`RHYTHM_WEEKS`, `MIN_OCCURRENCES_FOR_RANKING`, `RHYTHM_MIN_WEEKS`, `VALUE_SPARK_WEEKS`) in `report/rules.py`; `ALGORITHM_VERSION` stays 2.0
- [x] Heatmap is a real table (weekday row headers, each cell with a text label); state by shape as well as colour; contrast script passes
- [x] Weekday sentence hidden until 3 weeks of plans and when all weekdays are alike; wording "strongest / weakest", "hardest to keep up"
- [x] Free plan sees the same card; nothing gated
- [x] `ValueCards` no longer needs raw logs; `getActionLogsAPICall` removed from `ReportPage` (test asserts it isn't called); streak comes from `rhythm.streak`
- [x] Prints as a compact grid (colours kept)

## Outputs

- `report/rhythm.py` + tests; `rhythm` in the report payload and (derived) in snapshot detail
- Heatmap component, per-value follow-through on value cards, `ACTION_NEVER_DONE` insight with CTA
- Help text: "Done, skipped, missed: what counts"

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [RI-004](Items/RI-004-check-in-notes-unused.md) | Check-in notes are stored but can't be written or read anywhere | Could | ⬜ Open |

## Summary

`report/rhythm.py` (pure): per-day expected/done/skipped for 12 weeks, weekday totals with strongest/weakest, per
value 4-week follow-through and 8 weekly [done, expected] bars, most reliable / hardest action, last 28 vs previous 28
days, streak. `GET /report` loads 84 days of check-ins once and returns `rhythm`; the page drops its own log download.
`ACTION_NEVER_DONE` insight (names the most planned one, counts the rest; "Change the plan" opens its goal). Snapshots
leave action names out (size stays under 20 KB).

## Acceptance criteria

- [ ] The user can see at a glance which days of the last 12 weeks were done, partly done, skipped or missed, and open any day
- [ ] Each value card says how much of that value's plan was done, not only how many check-ins happened
- [ ] An action that was planned repeatedly and never done is named, with a way to change it
- [ ] The report page makes one request less than today and the numbers agree with the Today view
