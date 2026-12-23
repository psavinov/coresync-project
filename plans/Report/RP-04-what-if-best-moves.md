# RP-04 · What-if: the three moves that raise the score most, and a simulator to try your own

| Field | Value |
|-------|-------|
| **ID** | RP-04 |
| **Type** | Report feature |
| **Status** | 🟨 In progress |
| **Phase** | P3 · Act on it |
| **Estimate** | 3 d |
| **Depends on** | RP-02 (points per value) |
| **Related tasks** | I-02.06, I-02.07, plan 03 (suggestions engine), I-16.08, BR-18 (sensitive-domain safety) |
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

- Implemented. Step 4 open: owner's manual check on :8080. E2E REP-048/049/050 written, not run.
- Kept simple (scope at step 1): two move kinds only, *plan one more weekly action* and *pause the biggest recurring
  action*. Left out: "check in the planned actions" (it doesn't change the plan, so the number would mostly repeat
  follow-through) and "lower the importance" (BR-18: nudging people to care less is the wrong default; the
  simulator lets them try it themselves). Moves precede Next steps (they don't replace them: hygiene still matters).
- `remove_action` became `pause_action` (no more occurrences from today; past check-ins still count), which is what
  "pause" means in the app; `assume_done_rate` left out (no control uses it).
- Simulator controls: importance 1–5 and 0–2 extra weekly actions per value (native selects in a table, stacked at
  375 px). No "actions per week −n" control: pausing is a move with a named action, not a number.
- Moves aren't dismissable: they're recomputed from the plan each time, so they go away when the plan changes.
- Cost: `whatif.Base` computes the done side once and re-adds the planned side per candidate: 4 ms for 60 actions ×
  84 days (a full engine run per candidate would be ~6 ms each). Inline in `GET /report`, no lazy request needed.
- Entitlement (RI-002 ✅): free and paid, behind the `report_simulator` rollout flag; `reports.simulator` entitlement on every plan.

## Why (what's there today)

- **Next steps are hygiene, not leverage.** The top three come from `insights.build`: goals without targets, overdue goals, goals without actions, ranked by `severity × value importance`. Adding targets to a goal doesn't change the alignment score at all (targets aren't an engine input), so a user can do all three steps and watch the score stay where it was.
- **The value card's advice is generic**: "Needs attention → Plan an action". It doesn't say how much would be enough, or that the cheaper fix may be to plan less somewhere else or to admit the value matters less than the user said.
- **The engine is a pure function** (`engine.compute(values, goals, actions, logs, today)`), so answering "what would the score be if…" is a second call with edited inputs. Nothing uses that.

## Proposal

1. **"Biggest moves"**: the backend tries a small, fixed set of candidate changes on the user's current inputs, re-runs the engine for each, and returns the best three with their effect:
   - *plan one more weekly action* for value V (each under-invested value);
   - *check in the planned actions* of value V for the next two weeks (when planned effort is fine but done effort lags);
   - *move importance of V by one step* up or down (when effort has been stable and far from the stated importance for 4+ weeks: maybe the plan is right and the number is wrong);
   - *pause or thin out one recurring action* of an over-invested value.
   Each move is shown as a sentence with a number and a button: **"Plan one weekly action for Health: 72 → 79"** → opens the action editor on Health's most important open goal, pre-filled as weekly. Moves below +2 points aren't shown; when nothing helps, the card says the plan and the effort already match.
2. **Simulator** ("Try it yourself", collapsed by default, a sheet on phones): per value, steppers for *importance* (1–5) and *actions per week* (current plan ± n). The score dial, the points bar (RP-02) and the status chips update as the user plays; nothing is saved. A footer shows "This would make it 81 (now 72)" and **Apply…**, which lists the real edits it stands for and links to the editors (no bulk write from the simulator in this version).
3. **Honest about what the score is**: the simulator shows that effort is a *share*, so more for one value means relatively less for the others; and a fixed line under the card: "The score shows balance between what you say matters and where your effort goes. It isn't a grade."

Backend: `report/whatif.py` (pure: inputs + list of changes → metrics; candidate generation and ranking) and `POST /users/{id}/report/simulate` with a closed change vocabulary (`set_value_weight`, `add_weekly_action`, `remove_action`, `assume_done_rate`), at most 10 changes per request, only the user's own ids, rate-limited, never persisted. `GET /report` includes `moves` (top 3). The simulator can run on the server (debounced) so there is one implementation of the formulas; a client-side port is not planned.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Change vocabulary validated strictly (unknown type, foreign id, out-of-range weight, > 10 changes → 400 with the standard error shape); body size capped; named rate limiter; no write path reachable from the endpoint (test asserts no collection is modified)
- [x] Cost: candidate set bounded (≤ 4 × values, values capped by plan limits); p95 of `GET /report` with moves measured against the k6 baseline; moves computed lazily (separate request) if it adds more than ~30 ms
- [x] Hypothetical actions are synthetic dicts (weekly rule from today), never stored; `add_weekly_action` attaches to the value's highest-weight open goal, or the move becomes "add a goal first" when there is none
- [x] Ranking: by score gain, ties by value importance; never more than one move per value in the top three; a move that only shuffles which value is under-invested (gain < 2) is dropped
- [x] N/A: left out (see resume notes, BR-18). "Lower the importance" is suggested only after 4+ weeks of stable effort and is worded as a question ("Is Career still a 5 for you?"), never for the user's top value; reviewed against BR-18 (no nudging people to plan less health or relationships because it's "cheaper")
- [x] N/A: moves are recomputed from the plan, not dismissable (see resume notes). Moves that an active dismissal covers are hidden; a move can be dismissed for 30 days through the existing dismissal endpoint (codes `MOVE_*` registered)
- [x] Simulator controls are native inputs with labels; result announced through `aria-live="polite"`; reset button; works one-handed at 375 px
- [x] Entitlement decided in RI-002: free and paid, behind the `report_simulator` rollout flag (on); `UpgradePrompt` ready if the entitlement is ever made paid (moves free / simulator paid is the proposed split); `UpgradePrompt` where gated
- [x] Analytics (success metric: needs the owner's dashboard; events are in): `report_move_clicked {type}`, `report_simulator_used` (no ids, no numbers); success metric = share of reports followed by a plan edit within 10 minutes
- [x] Relation to plan 03 (suggestions engine) and the AI coach checked: moves are computed, not generated; the AI "Explain" text may quote a move but may not invent one

## Outputs

- `report/whatif.py`, simulate endpoint, `moves` in the report
- "Biggest moves" card (replaces or precedes Next steps: decide at step 1), simulator sheet
- Tests: engine-equivalence (simulate with no changes = report), validation, ranking, no-write, vitest and Playwright for the simulator

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [RI-002](Items/RI-002-entitlements-new-report-features.md) | Which of the new report features are free and which are paid | Must | ✅ Done |

## Summary

`report/whatif.py` (pure): `Base` (done effort and per-action planned contribution computed once), `simulate(changes)`
through the engine's own functions (a hypothesis test proves it equals `engine.compute` on edited inputs), `moves()`
(add a weekly action for under-invested values, pause the biggest recurring action of over-invested ones; ≥ +2, one
per value, top 3) and `validate()`. `GET /report` returns `moves`; `POST /users/{id}/report/simulate` (≤ 10 changes,
4 KB body, 60/min, own ids only, read-only: test asserts no collection changes, `reports.simulator` feature). Frontend:
"Biggest moves" card above Next steps ("Plan it" opens the action editor pre-set to weekly via
`?edit=action&repeat=weekly`), "Try it yourself" collapsed card with the points bar and statuses updating live.

## Acceptance criteria

- [ ] The report names up to three concrete changes with the score each would lead to, and following one of them changes the score by about that much at the next report
- [ ] The user can try changes and see the score, the points bar and the statuses react, without anything being saved
- [ ] The simulate endpoint can't write, can't read other users' data and can't be used to run unbounded work
