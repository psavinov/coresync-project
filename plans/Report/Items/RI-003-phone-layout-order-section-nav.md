# RI-003 · On a phone the value cards come after the long checklist; no way to jump between sections

| Field | Value |
|-------|-------|
| **ID** | RI-003 |
| **Type** | Report item |
| **Status** | ⚪ Deferred |
| **Priority** | Should |
| **Area** | Mobile |
| **Found in** | RP-01 |
| **Related tasks** | RP-01, RP-05, I-02.09, DS-15, DS-23 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [ ] 1. Gap confirmed (evidence: file and line, or a screenshot)
- [ ] 2. Done (code, document or decision)
- [ ] 3. Verified (test, or in the running app)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Read from the code only; step 1 needs screenshots at 375 px with a realistic account (6 values, 15 goals).

## Gap

The report has no native mobile client; phones get the same page in one column below 992 px (`ReportPage.module.css`). The DOM order is the whole first column, then the whole second one (`ReportPage.js`: `.main` = summary, AI recap, next steps, **goal health checklist**; `.side` = **values**, focus, wins). On a phone the importance-vs-effort cards, which are the point of the report, sit below a checklist that can list every goal with a problem. After that come compare and "How is this calculated?". There are no section links and no "back to top", the three header actions (review, history, save as PDF) wrap as ghost buttons, and the checklist isn't collapsed.

## Proposal

- Phone order: summary → values → next steps → wins → checklist (collapsed to its count per problem type) → focus → the rest. Done with grid areas, so desktop keeps its two columns and the DOM order stays meaningful for screen readers (check the reading order against the visual one).
- A sticky chip row under the header on small screens: Summary · Values · To fix · Wins · History (anchors; `scroll-margin-top` set).
- Header actions collapse into one "More" menu under 576 px.
- Verify at 320 and 375 px, text at 200 %, both themes. ≈ 0.75 d; fits RP-01 (which already splits the page into shared cards) or RP-05.

## Decision (only for ⚪ Deferred)

Why it can wait: RP-05's recap is the phone-first view of the weekly report (one idea per card, large type, swipe),
which is what most phone visits after the notification now open. Re-ordering the full page needs CSS grid areas
across two columns of different heights, which shifts the desktop layout and needs the owner's visual check at
320/375/768/1280 px in both themes; it's a layout change, not a feature, and fits a design pass better than these
tasks. Until: the next design-system pass, or when phone visits to `/app/report` (not the recap) stay above half of
report visits. Accepted by: — (owner to confirm).

## Acceptance criteria

- [ ] At 375 px the first value card is reachable within two screens of scrolling for an account with 15 goals
- [ ] Every section is one tap away from the chip row; keyboard and screen-reader order still make sense
