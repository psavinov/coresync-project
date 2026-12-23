# Report: friendlier, more informative, more helpful: plan

**Status:** implemented; the final checks in the running app are left · **Tracker:** [`Report.md`](Report.md) (generated) · **Builds on:** [`../02-report.md`](../02-report.md) (report v2, implemented)

## Why

Plan 02 turned the report from a modal with a confusing 0–4 score into a page with an alignment score, follow-through, ranked insights, snapshots, history, compare and a weekly review. A read of the code as it stands shows the machinery is ahead of what the user gets to see:

| What exists | What the user sees |
|-------------|--------------------|
| Snapshots stored with inputs, rules and metrics; `GET /reports/{id}`; `store.reproduce()` | No screen opens a saved report. History is two lines and a numbers table; the "report is ready" notification opens today's live report |
| `compare.diff` with per-value importance/effort deltas and status changes | A bullet list in a closed `<details>` at the bottom; the per-value deltas are never drawn |
| A score that decomposes exactly into points per value | One number and a dial; the explanation is a collapsed panel of formulas |
| Expected / done / skipped per action, goal and value (`occurrences.aggregate`) | One follow-through percentage; sparklines that count done check-ins without the plan |
| A pure engine (`engine.compute`) | No "what if"; next steps are hygiene tasks that often don't move the score |
| Focus goals saved by the weekly review (`review.focus_goal_ids`) | Never shown again |
| One responsive page, one column under 992 px | On a phone: a very long scroll with the values below the checklist; a mouse-only history chart |

There is no native mobile app: "mobile" here is the same SPA on a phone (and the notification that leads into it).

## The five proposals

| # | Feature | In one sentence | Friendly | Informative | Helpful |
|---|---------|-----------------|:--------:|:-----------:|:-------:|
| [RP-01](RP-01-open-saved-report-visual-compare.md) | **Time travel** | Open any saved report as it was, and compare two of them as a picture (before → after per value) instead of a list | ● | ●● | ● |
| [RP-02](RP-02-score-breakdown-points.md) | **Where the points go** | Show the score as 100 minus the points each value costs, and the change between two reports as a waterfall per value | ● | ●● | ● |
| [RP-03](RP-03-rhythm-heatmap-follow-through.md) | **Rhythm** | A 12-week check-in heatmap, follow-through per value, best and weakest weekday, and the action that's planned but never done | ●● | ●● | ● |
| [RP-04](RP-04-what-if-best-moves.md) | **What-if** | The three changes that would raise the score most, each with its number, plus a simulator to try your own | ● | ● | ●● |
| [RP-05](RP-05-weekly-recap-focus-loop.md) | **Weekly recap story** | The weekly report as five to seven swipeable cards on the phone, reporting back on last week's focus goals and ending with one next step | ●● | ● | ●● |

## Phases

| Phase | Tasks | Outcome |
|-------|-------|---------|
| **P1 · See the past** | RP-01 | Saved reports are real pages; compare is visual; history works by touch and keyboard |
| **P2 · Understand the score** | RP-02 · RP-03 | The score and follow-through explain themselves |
| **P3 · Act on it** | RP-04 · RP-05 | The report says what to do next and follows up on it a week later |

Order: RP-01 → RP-02 → RP-03 → RP-04 → RP-05. RP-02 and RP-03 are independent of RP-01 and of each other and can go first if a quick win is wanted (RP-02 is the smallest). RP-04 needs RP-02's points; RP-05 needs RP-01's snapshot page and is best last because its cards reuse RP-02, RP-03 and RP-04. Estimate ≈ **14 days**.

## Principles

- **The backend returns codes and numbers; the frontend writes the sentences** (plan 01), as insights and reasons do today. New texts in en, es, ru.
- **One implementation of the formulas**: anything that computes a score runs `report/engine.py` (the simulator calls the server; no JavaScript port).
- **Reproducible**: whatever is shown for a saved report is built from that snapshot alone, so it reads the same a month later. Thresholds go to `report/rules.py`; a rule that changes a number's meaning bumps `ALGORITHM_VERSION`.
- **Numbers add up**: a breakdown sums to the score it explains, a waterfall to the change.
- **Never colour alone, never chart alone**: every chart has a sentence and a numbers table; touch and keyboard work wherever the mouse does; reduced motion is honoured.
- **Kind, not gamified**: the report describes balance, it doesn't grade a person. No shaming for a bad week, no pushing people to plan less of what matters because it's cheaper for the score (BR-18, DS-22).
- **Private by default**: nothing here sends report data outside the account. Sharing is a separate decision (RI-005).
- **Plan first, code later.** This folder is the proposal; implementation starts on the owner's go and after RI-002.

## Relation to other plans

- **Plan 02 (report):** everything here extends §2.5–§2.8; `/app/report/:id` was already promised in §2.8.
- **Plans 07 / 10 (roles, billing):** new entitlements are decided in RI-002; retention (`reports.history.*`) is unchanged.
- **Plan 16 (AI coach):** the AI recap appears as a card in RP-05; the "Explain" prompt gets the points from RP-02. Moves in RP-04 are computed, not generated.
- **Plan 03 (suggestions):** RP-04's "plan an action" move can open the suggestion flow for that value.
- **Design (DS):** page templates (DS-15), illustrations (DS-18), microcopy voice (DS-22), progressive disclosure (DS-23); the verification matrix is light + dark × 375 / 768 / 1280 px.
- **Beta-Readiness:** BR-01 (query cost: RP-03 loads 84 days of logs, RP-04 re-runs the engine), BR-18 (sensitive-domain wording), BR-07 (a11y and i18n).

## Item priorities

| Priority | Meaning |
|----------|---------|
| **Blocker** | A proposal can't start or ship without it |
| **Must** | Decide or fix before the task it's listed under is done |
| **Should** | Worth doing with the related task |
| **Could** | Nice to have; may be ⚪ Deferred |

## Workflow

1. Pick the next task (respect **Depends on**); set **Status** 🟨; fill **Resume notes** when pausing.
2. Walk the checklist. Gaps, decisions or deferrals found on the way → copy `_TEMPLATE-item.md` to `Items/RI-NNN-<slug>.md` and list it in the task's Items table. Defects in shipped behaviour found while testing go to `../Bugs/B-NNN` as usual.
3. Implement in small commits `[RP-NN] <summary>` (CLAUDE.md format; no body, no trailers).
4. Tick the task's progress steps and run `python3 plans/Report/sync-report.py` to rebuild [`Report.md`](Report.md).
5. A task is ✅ only after step 4 of its tracker (verified in the running app on the full matrix) and with `testplans/10-report-and-review.md` updated.

## Layout

```
Report/
  README.md                 this plan
  Report.md                 generated tracker (don't edit)
  sync-report.py            rebuilds the tracker
  _TEMPLATE-task.md  _TEMPLATE-item.md
  RP-NN-<slug>.md           5 feature proposals
  Items/RI-NNN-<slug>.md    gaps, decisions, deferred ideas
```
