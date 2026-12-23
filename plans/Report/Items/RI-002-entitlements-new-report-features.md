# RI-002 · Decide which of the new report features are free and which are paid

| Field | Value |
|-------|-------|
| **ID** | RI-002 |
| **Type** | Report item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Plans |
| **Found in** | RP-04 |
| **Related tasks** | RP-01, RP-04, RP-05, I-07.14, plan 10 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Gap confirmed (evidence: file and line, or a screenshot)
- [x] 2. Done (code, document or decision)
- [x] 3. Verified (test, or in the running app)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Owner decision needed before RP-04 and RP-05 start (RP-01, RP-02 and RP-03 don't wait for it).
- (RP-04): to not block the work, the simulator has its own feature key `reports.simulator` (bool,
  default off), **on for every plan during the beta** like the other beta features (`rbac/seed.py`, migration
  0065). Best moves are on every plan (no key). The frontend already shows `UpgradePrompt feature="reports.simulator"`
  when the key is off. To make it paid: move `"reports.simulator"` from the beta `_on(...)` list to
  `(_on if paid else _off)(...)` in `seed.py` and add a migration that re-runs `seed(db)`.
- owner's decision: the simulator **and** the recap (with this week's focus) are for **both free and
  paid**, behind rollout flags that are on for everyone by default, with the options documented. Done:
  `report_simulator` and `report_recap` flags (`flags/rollout.py`, migration 0066), checked by the API (404 when
  off; a missing flag counts as on) and the SPA (card / button / strip hidden, recap route → saved report). Options
  (kill switch, paid-only via role targeting, cohort or % rollout, permanent entitlement) in
  `docs/analytics/feature-flags.md`; `docs/beta.md` and `docs/security/rbac.md` updated. The rest of the table
  follows from it: best moves, points and the 12-week rhythm are free for everyone (no `reports.rhythm.weeks`
  limit); visual compare stays paid (`reports.compare`, unchanged).

## Gap

Today's report entitlements (`rbac/features.py`, `rbac/seed.py`): `reports.enabled` (all plans), `reports.auto_weekly` and `reports.compare` (paid), `reports.history.max_snapshots` / `max_age_days` (free: 4 snapshots, 30 days). The five proposals add things that touch these lines and nothing says where they fall:

- A free user has no automatic weekly snapshot, so the weekly recap (RP-05) has nothing to play unless it also runs on review and manual snapshots.
- The visual compare (RP-01) sits behind `reports.compare`; the "what moved the score" waterfall between the latest two reports (RP-02) is the same information for one fixed pair, and `/reports/why` already gives that pair to everyone.
- The simulator (RP-04) is the most "premium" piece; the three best moves are the report's main call to action.
- Personal bests (RP-05) over 4 visible snapshots mean little on the free plan.

## Proposal

Keep the core loop free, sell depth and time:

| Feature | Free | Paid |
|---------|------|------|
| Open a saved report (RP-01) | yes, within retention | yes |
| Visual compare of any two (RP-01) | no (`reports.compare`) | yes |
| Points bar, waterfall for the latest two (RP-02) | yes | yes |
| Rhythm heatmap (RP-03) | 4 weeks | 12 weeks |
| Best moves (RP-04) | yes | yes |
| Simulator (RP-04) | no (new `reports.simulator`) | yes |
| Recap story (RP-05) | after a review or manual report | every week automatically |

New feature keys: `reports.simulator` (bool), `reports.rhythm.weeks` (limit). Decision + seed change + `UpgradePrompt` texts ≈ 0.5 d, spread over the tasks.

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [ ] The table above is accepted or changed by the owner and recorded here
- [ ] Feature keys, seed and the pricing/plan comparison texts agree with it
