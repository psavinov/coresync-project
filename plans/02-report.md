# 2. Report improvement plan

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md) · continued in [Report](Report/README.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

## 2.1 What the report does today

Backend `GET /users/{id}/report` (`report_controller.py`) returns raw lists plus flags. The frontend (`ReportDisplay.js`) turns them into prose:

| Insight | Rule today |
|---------|-----------|
| Value "score" | `|value.weight − mean(goal.weight for the value's goals)|`, shown as `0.00` (green) … ≥ 3 (red); "N/A" if the value has no goals |
| Values without goals | value has 0 goals |
| Values with too many ongoing goals | > 5 goals without a deadline |
| Low-priority values | > 70 % of values have importance ≤ 2 |
| Overdue goals | deadline < now (user timezone) |
| Goals missing targets | min / mid / max empty |
| High-priority goals | > 50 % of goals have importance ≥ 4 |
| Low-priority goals | > 70 % of goals have importance ≤ 2 |

Output: one long full-screen modal (table plus text sections) and an image-based PDF made with html2canvas.

## 2.2 What makes sense (keep)

- **Importance vs. investment** (are you putting effort where your values are?) is the core idea, and the product's differentiator.
- **Goal hygiene checks**: missing targets, overdue deadlines, too many open-ended goals. Cheap to compute and genuinely useful.
- **Focus warnings** (everything is high priority means nothing is).
- Being able to **export or share** a report (with a coach, partner or therapist).

## 2.3 What's wrong

1. **The score measures the wrong thing.** It compares *importance numbers*, not effort. A value with one importance-5 goal and no actions scores "perfect". The number of goals, actions, completions and time aren't considered.
2. **No execution data.** Actions can't be marked done, so the report can only judge the *plan*, never *follow-through*: the very problem the product claims to solve.
3. **"Score" is confusing.** Lower is better, there's no legend, and 0–4 isn't intuitive.
4. **Thresholds are arbitrary and invisible** (70 %, 50 %, > 5) and never explained to the user.
5. **Not actionable.** Paragraphs of generic advice, and no way to fix an issue from the report.
6. **No history.** Each report is gone once closed; the user can't see progress.
7. **Hard to read.** Long text, a 3-column table, colour-only status, and a modal; poor on mobile.
8. **Not localizable.** Explanations are hard-coded English strings.
9. **PDF is a screenshot.** Not selectable or accessible, and awkwardly paginated.
10. **Overlapping sections**: three separate "priority distribution" warnings say nearly the same thing.

## 2.4 Prerequisite: execution tracking (new, small)

Without it the report can't become meaningful. Add **check-ins** for action occurrences:

```
action_logs: { _id, user_id, action_id, goal_id, value_id,
               occurrence_date (user-local date), status: "done" | "skipped",
               note?: str(≤280), created_at }
unique (action_id, occurrence_date)
```
- API: `POST /users/{id}/actions/{aid}/logs {date, status, note?}`, `DELETE …/logs/{date}`, `GET /users/{id}/action-logs?from=&to=`.
- UX: "Done ✓ / Skip" buttons in the Today view (plan 4) and in the notifications bell, which is the most natural check-in moment.
- `date_util.matches_recurrence` already knows the expected occurrences, so **expected vs. done** per period is computable.

## 2.5 The new report

### Structure (top to bottom)

1. **Summary card**
   - **Alignment score 0–100** (higher is better), with a trend arrow and Δ against the previous snapshot ("72 ▲ +8 since Nov 3").
   - **Follow-through %** over the last 4 weeks (done ÷ expected occurrences).
   - **Top 3 next steps**: the highest-priority insights, each with a button.
2. **Values**: one card per value, sorted by importance:
   - two horizontal bars: **Importance share** vs. **Effort share** (see the formulas below);
   - a status chip: *Aligned* / *Needs attention* (under-invested) / *Over-invested* / *No goals*, shown with icon + text + colour, never colour alone;
   - a mini follow-through sparkline (weekly, last 8 weeks);
   - CTA: *Add goal* / *Plan an action* / *Review importance*.
3. **Goal health checklist**: each row is one problem with a **Fix** button that deep-links to the editor:
   - goals without clear targets (min / target / stretch);
   - overdue goals → *Update deadline* or *Mark achieved*;
   - **goals with no actions planned** (new);
   - **stale goals**: no check-ins in 30 days (new, needs §2.4);
   - **due soon**: deadlines in the next 14 days (new).
4. **Focus**: one section replacing the three priority warnings: a small distribution chart of goal importance (1–5) plus the count of ongoing goals per value, with one sentence of advice if the distribution is extreme.
5. **Wins**: goals achieved and streaks since the last report. Positive reinforcement drives retention.
6. **"How is this calculated?"**: collapsible; explains the formulas and thresholds in plain language with the user's actual numbers.

### Metrics (simple, explainable)

```
Importance share   I_v = w_v / Σ w            (w = value importance 1–5)
Planned effort     P_v = Σ over the value's active actions of expected occurrences in the next 30 days
                         × goal importance factor (goal.weight / 3)
Done effort        D_v = Σ done occurrences in the last 30 days (same weighting)
Effort share       E_v = 0.5·P_v/ΣP + 0.5·D_v/ΣD    (if no logs yet: E_v = P_v/ΣP; if no actions: goals count share)
Alignment score    A   = round(100 · (1 − ½ Σ_v |I_v − E_v|))        # 100 = effort exactly matches values
Value status       |I_v − E_v| < 0.05 → Aligned;  E_v < I_v → Needs attention;  E_v > I_v → Over-invested; no goals → No goals
Follow-through     done / expected occurrences (last 28 days)
```
All thresholds live in one config (`report_rules.py`) with a version number, so they can be tuned without changing the API.

### Actionability
- Every insight carries a **CTA** that opens the right editor, already filled in.
- **Ranking**: `priority = severity (1–3) × value importance`. The top 3 appear in the summary.
- **Dismiss / snooze** an insight ("I know, it's intentional") for 30 days. Stored per user, so the report stops nagging.
- Optional **weekly review** (5 minutes): a guided screen every Sunday walks through overdue goals, missed actions and next week's top 3. It generates a snapshot (see §2.7).

### Traceability
- Insights reference entities by id (`entity_ids`) and link to them.
- Each number has a **"why"**: the inputs used (e.g. "Health: importance 5 of 17 total = 29 %; effort 3 of 21 planned actions = 14 %").
- Snapshots store **inputs + algorithm version** (§2.7), so any historical report can be reproduced and explained even after the user edits their data.
- A light **change log** (`entity_changes`: user_id, entity_type, entity_id, field, old, new, at; written by the update endpoints, retained 1 year) lets the report explain deltas: "Score +8 since Nov 3: you added targets to 2 goals and completed 12 actions."

## 2.6 Simplify / remove

| Remove or change | Why |
|------------------|-----|
| Raw "Score" table with `0.00 … 4.00` | Replaced by importance-vs-effort bars and a 0–100 alignment score |
| Three separate priority-distribution sections | Merged into one "Focus" section |
| Long generic paragraphs | One sentence per insight, details behind "How is this calculated?" |
| html2canvas PDF | Replaced by a print stylesheet ("Save as PDF" uses the browser print dialog: selectable text, proper pages). Server-side PDF (WeasyPrint) only if users ask for emailed reports |
| Values/goals arrays duplicated in the report payload | The report returns insights + metrics; the FE already has entities in CanvasContext |

## 2.7 Versioning / history: yes, recommended

Showing progress over time is the strongest retention lever, and it's the only way to link **plan quality** with **follow-through**.

```
reports: {
  _id, user_id, created_at, trigger: "manual" | "weekly" | "review",
  algorithm_version: "2.0",
  period: { from, to },                       # e.g. last 28 days for execution metrics
  inputs: {                                    # compact, enough to reproduce
    values: [{id, title, weight}], goals: [{id, value_id, weight, deadline, achieved, has_min, has_mid, has_max}],
    actions: [{id, goal_id, expected_30d}], logs_summary: {done, skipped, expected, by_value:{…}}
  },
  metrics: { alignment: 72, follow_through: 0.64, by_value: {v1: {I:.29, E:.14, status:"needs_attention"}} },
  insights: [{ code: "GOAL_NO_TARGETS", severity: 2, entity_ids: ["g1"], params: {count: 2} }, …]
}
index (user_id, created_at desc); size ≈ 5–20 KB per snapshot (~1 MB per user per year at weekly cadence)
```

- **When snapshots are created**: weekly automatically (worker job, Sunday 18:00 in the user's timezone, only for active users), after a weekly review, and on demand (rate-limited: 5 a day).
- **Retention by role** (plan 7): free keeps the last 4 snapshots, advanced 12 months, premium unlimited. Older ones are pruned by a job; the change log is kept 1 year.
- **History view**: a line chart of alignment and follow-through over time (per value toggle); markers for "goal achieved" and "value added".
- **Compare**: pick two snapshots and see a diff (values or goals added/removed, status changes, score delta per value, completion delta).
- **Association with action completeness**: each snapshot's `logs_summary` holds completion per value for its period, so the history chart can overlay "follow-through %" and the report can say "When you completed > 70 % of Health actions, your alignment for Health stayed above 80."

## 2.8 Readability: desktop and mobile

- **Report becomes a page, not a modal**: route `/app/report` (plan 4), plus `/app/report/:snapshotId` for history. Shareable, the back button works, printable.
- **Layout**: CSS grid; desktop is 2 columns (summary + next steps | values), mobile is a single column with cards; no wide tables; progressive disclosure (details collapsed by default).
- **Typography**: max ~70 characters per line, clear section headings (h2/h3), numbers large and tabular.
- **Charts**: lightweight (Recharts or plain SVG) with text alternatives (`<figcaption>`, data table in a `<details>`), and colour-blind-safe palette plus patterns/labels.
- **Print stylesheet**: hides navigation and buttons, keeps charts, avoids breaking cards across pages.
- Fully localized through insight codes (plan 1).

## 2.9 API changes

| Endpoint | Purpose |
|----------|---------|
| `GET /users/{id}/report?preview=true` | Compute the current report without saving it |
| `POST /users/{id}/reports` | Create a snapshot (manual or review) |
| `GET /users/{id}/reports?limit=&before=` | List snapshots (role-limited) |
| `GET /users/{id}/reports/{rid}` | One snapshot |
| `GET /users/{id}/reports/compare?a=&b=` | Diff |
| `PUT /users/{id}/insights/{code}/{entity_id}/dismiss {until}` | Snooze an insight |
| action log endpoints (§2.4) | Check-ins |

Backend structure: `report/engine.py` (pure functions: inputs → metrics + insights, fully unit-tested), `report/rules.py` (thresholds + version), `report/store.py` (snapshots, retention), and a worker job `report/weekly.py`.

## 2.10 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Action check-ins (BE + bell/Today buttons) | 3 d |
| 2 | Report engine v2 (metrics, insight codes, rules config) + tests | 3 d |
| 3 | New report page (summary, value cards, health checklist, focus, wins, "how it's calculated"), localized, responsive, print CSS | 5 d |
| 4 | Snapshots, history chart, compare view, retention by role | 4 d |
| 5 | Weekly snapshot job + optional weekly review flow | 3 d |
| 6 | Change log + "why did my score change" explanations | 2 d |
| **Total** | | **≈ 20 dev-days** |

Dependencies: plan 1 (insight codes are translated), plan 4 (routing, Today view), plan 7 (history retention limits), worker infrastructure (plan 0 §5).

**Success metrics**: a share of users opening the report weekly; follow-through % trending up for users who see it; CTA click-through from insights; fewer goals without targets after the first report.
