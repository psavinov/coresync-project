# RP-05 · Weekly recap as a story, with the focus goals loop closed

| Field | Value |
|-------|-------|
| **ID** | RP-05 |
| **Type** | Report feature |
| **Status** | 🟨 In progress |
| **Phase** | P3 · Act on it |
| **Estimate** | 3 d |
| **Depends on** | RP-01 (saved report page and deep links); better with RP-02 (biggest mover) and RP-03 (rhythm) |
| **Related tasks** | I-02.21, I-02.22, I-08.18, I-11.08, I-16.09, DS-18, DS-22 |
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

- Implemented. Step 4 open: owner's manual check on :8080. E2E REP-051/052 written, not run.
- Kept simple: five card kinds (Your week, Biggest mover, Last week's focus, Wins, One next step). The rhythm strip
  and the AI recap cards are left out: the rhythm is on the live report only (RP-03), and the AI recap already sits
  on the saved report. No illustrations or motion: static badge for a personal best, which also covers reduced motion.
- Pins on focus goals in the values view: left out; the Today strip and the review pre-fill close the loop.
- Notification: the in-app line says the numbers ("Your week: 72 out of 100, 18 of 24 done"); the e-mail digest
  line stays "Your weekly report is ready" (policy: no scores in mail; the link carries them). A weekly
  notification opens the recap; review/manual snapshots keep the saved-report link.
- Server-side review progress → RI-007 (Should). Phone order of the full page → RI-003 deferred (reason there).
- RI-002 ✅: recap and focus for free and paid, behind the `report_recap` rollout flag (on by default).

## Why (what's there today)

- **The weekly report arrives as one line**: "Your weekly report is ready" (`producers.report_ready`; the numbers are in the notification's params but the text doesn't use them), and it opens a dense two-column page that becomes one very long column on a phone: summary, AI recap, next steps, the whole checklist, and only then the values (RI-003).
- **The focus goals go nowhere.** The weekly review ends with "pick up to 3 goals for next week"; they're saved on the snapshot (`reports.review.focus_goal_ids`) and never read again: not on Today, not in the next report, not in the next review. The one commitment the user makes in the product is forgotten by the product.
- **The review's progress lives in `localStorage`** (`reviewState.js`), so a review started on the laptop isn't there on the phone.
- **Wins are a quiet list** at the bottom of the second column; an achieved goal or a best-ever score gets the same visual weight as "no wins yet".

## Proposal

1. **Recap story** (`/app/report/:id/recap`, opened by the weekly notification, the digest e-mail and a "Play recap" button on any saved report): five to seven full-screen cards, swipe or tap on a phone, arrow keys and buttons on desktop, a progress bar on top, each card one idea in large type with the motif illustrations (DS-18):
   1. **Your week**: score with the change ("72, up 8") and follow-through.
   2. **Biggest mover**: the value that gained or lost the most points and why (RP-02), or "steady week" when nothing moved by more than 2.
   3. **Last week's focus**: each focus goal with what happened: check-ins done of expected on its actions, targets added, achieved or not. "2 of 3 moved."
   4. **Wins**: goals achieved, streak, a personal best when there is one (highest score, best follow-through, longest streak so far).
   5. **Your rhythm**: the week's strip from the heatmap and the best day (RP-03).
   6. **The AI recap**, when the user opted in and one exists for this snapshot (I-16.09).
   7. **One next step**: the top move (RP-04) or the top insight, with its button, and "Start the weekly review".
   Cards with nothing to say are left out; a first-ever recap has its own two-card version. "Open the full report" is on every card.
2. **Focus goals become visible during the week**: a "This week's focus" strip on Today and a pin mark on those goals in the values view, read from the latest review snapshot; the review's last step starts from last week's picks ("keep, swap or drop").
3. **The notification says something**: "Your week: 72 (+8), 18 of 24 done" in the app; the e-mail digest line (`notifications/digests.py`, today also just "Your weekly report is ready") gets the same numbers only if the owner accepts scores in mail (decide at step 1: numbers in the body, or only behind the link).
4. **Celebrations with restraint**: a personal best or an achieved focus goal gets a one-time highlight on its card (static badge; motion only when `prefers-reduced-motion` allows, no sound, no confetti storms).

Backend: `store.summary()` and the snapshot detail expose `review.focus_goal_ids`; a `report/recap.py` builds the card list (codes + params) from one snapshot and its predecessor, including the focus follow-up (per focus goal: done/expected from the snapshot's packed logs, achieved, targets added via `compare.diff`) and personal bests (over the snapshots the plan keeps visible); `GET /users/{id}/reports/{rid}/recap`. `GET /users/{id}/focus` returns the current focus goals for Today.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Recap is built only from stored snapshots (reproducible; same cards a month later); hidden/expired snapshot → the "no longer available" state from RP-01
- [x] Focus goals that were archived or deleted since are skipped; a focus goal with no actions says so and offers "plan an action"
- [x] Personal bests need at least 4 snapshots and compare within the same `algorithm_version`
- [x] Story component (one card at a time, region + heading focus; 200 % / 320 px left to step 4): a list of sections for assistive tech (each card a labelled region, focus moves to the card heading), Esc closes, no auto-advance timer, swipe has button equivalents, text scales to 200 % without clipping, works at 320 px width
- [x] Reduced motion honoured (no motion at all; no illustrations, so the contrast script covers it); no flashing; contrast script passes on illustrated backgrounds in both themes
- [x] Tone (DS-22): a worse week is stated plainly and followed by one small step, never by blame; no streak-loss guilt
- [x] Weekly notification text uses its params (in-app; digest unchanged by policy, see resume notes) in en, es, ru; digest line updated (`notifications/digests.py`); e-mail number policy recorded
- [ ] → RI-007. Review progress moves from `localStorage` to the server (small `reviews` doc per user and week, or on the user document) so it resumes across devices; old local state is read once and migrated
- [x] Users without the automatic weekly report (free plan) get the recap from their review or manual snapshot; entitlement per RI-002
- [x] Analytics (success metric needs the owner's dashboard): `recap_opened {source}`, `recap_completed`, `recap_cta_clicked`; success metric = weekly report open rate and review completion rate before/after
- [x] Not built here: sharing a recap card as an image (RI-005)

## Outputs

- `report/recap.py`, recap and focus endpoints, focus ids in snapshot summary/detail
- Story component, Today focus strip, review step pre-filled from last week
- Tests: recap builder (first week, steady week, worse week, missing focus goals), vitest and Playwright for the story (touch, keyboard, reduced motion), visual baselines

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [RI-002](Items/RI-002-entitlements-new-report-features.md) | Which of the new report features are free and which are paid | Must | ✅ Done |
| [RI-003](Items/RI-003-phone-layout-order-section-nav.md) | On a phone the value cards come after the long checklist; no way to jump between sections | Should | ⚪ Deferred |
| [RI-007](Items/RI-007-review-progress-on-server.md) | Weekly review progress lives in localStorage, so it doesn't resume on another device | Should | ⬜ Open |

## Summary

`report/recap.py` builds the cards from the stored snapshot, the one before it, the latest earlier review (its focus
goals, followed up from the snapshot's packed check-ins) and the visible history (personal bests);
`GET /users/{id}/reports/{rid}/recap` (404 like the report) and `GET /users/{id}/focus` (latest review within 14
days, goals that still exist). Weekly notification carries done/expected; inbox line says the numbers and opens the
recap. Frontend: recap page (buttons, ← →, swipe, Esc, focus on heading, no timer), "Play recap" on saved reports,
"This week's focus" on Today, the review's focus step pre-filled from last week.

## Acceptance criteria

- [ ] Tapping the weekly notification on a phone opens a recap that can be read in under a minute and ends with one thing to do
- [ ] The goals picked in the weekly review are visible during the week and are reported back the following week
- [ ] A review started on one device continues on another
- [ ] The recap is fully usable with a keyboard and a screen reader, and with reduced motion
