# B-096 · Top-level page headers (Today, Values, Community) aren't centred over their content

| Field | Value |
|-------|-------|
| **ID** | B-096 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · page header / layout |
| **Found in** | owner report; /app, /app/values, /app/community |
| **Related tasks** | DS-15, E-10.12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reported by the owner; fixed the same day. Owner decisions: Report keeps its left-aligned header;
  Values is centred (recommended: a top-level tab whose card grid is already centred).
- (re-check): owner still saw Today and Community start-aligned. Cause: the local `web` container
  (:8080) was built at 17:33, before the fix; rebuilt with `docker compose --profile web up -d --build web`.
  Measured in a fresh build at 375/768/1280: title centre within 1 px of the content centre on Today, Values and
  Community. Added `e2e/visual/headers.spec.js` (part of `npm run test:visual`), since Today and Community aren't in
  the screenshot baselines.

## Description

The title and purpose line of the top-level tabs ("Community / People you share the journey with.", "Today /
What's due today, and how your week is going.", Values) sat at the start of a 1120 px box while the content under
them is centred, and the pages padded the header differently, so the headers looked misaligned.

## Steps to reproduce

1. Sign in and switch between Today, Values and Community at 1280 px.

## Expected

Title, purpose and the page's actions centred over the content on Today, Values and Community.

## Actual

Start-aligned title and purpose, actions pushed to the right edge; different left offsets per page.

## Analysis

`components/layout/PageHeader.module.css` (DS-15) laid every header out start-aligned with `space-between` actions.
Fix: a `centered` option on `PageHeader` (title, purpose capped at 40rem, actions centred under them), used by
`TodayView`, `ValuesGrid` and `Community`; Report and screens with a back link keep the start alignment
(Design-System §5 updated).

While re-baselining the visual suite, its one-primary-per-screen check flagged the E-10.12 header Upgrade button and
the upgrade prompts' button as second primaries: both now use the Dawn accent (`btn-dawn`). The landing, settings
and value-page baselines were stale from earlier commits (plan 10 pricing copy, B-095 top bar, Subscription tab).

## Acceptance criteria

- [x] Today, Values and Community headers centred at 375/768/1280, light and dark (visual suite rebaselined, 48 pass)
- [x] Report, history, review, goal and value detail headers unchanged
- [x] Regression tests: `__tests__/components/pageHeader.test.js` and `e2e/visual/headers.spec.js` (measured at 375/768/1280, Community with the `social` flag on)
- [x] One primary button per screen still holds (visual suite check)
