# I-06.20 · Community UI: Discover

| Field | Value |
|-------|-------|
| **ID** | I-06.20 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-06.09, I-04.01 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.7 |
| **Owner** | — |
| **Last updated** | (done, 77927fc) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/app/community` Discover list, chips, Invite (preset picker) / Not interested
- [x] 2. Localized, accessible
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (77927fc). `/app/community` = `CanvasRoute community` (app shell kept; renders `components/community/Discover.js` lazily instead of the canvas, no "+" / micro-survey). Behind the dark `social` rollout flag: off → redirect to `/app`; flags still loading → no redirect yet. Nav item `community` in `navItems.js` carries `flag`; Header and BottomTabBar filter with `useVisibleNav`.
- Discover: `GET /social/matches` via `util/api/social.api.js`; `<ul>` of `<article>` per card titled by alias (h3, page h1 "Community", section h2 "People like you"); badge; "Why you match" chips (values from `labels.values`, goal areas `canvas:category.*`, intents `settings:social_profile.intent.*`); life stage, languages, country · age bracket, bio. "Show more" uses `next_cursor`. 403 → join-first (consent/discoverable) or eligibility reasons + link to `/settings/social`; LIMIT_REACHED → `UpgradePrompt`.
- Not interested → dismiss, polite live-region announcement, focus moves to the next card heading (or the list heading). Invite → `InviteDialog` (DialogShell): first preset preselected (two taps), optional note with counter; 422 CONTENT_BLOCKED → field error by `findings`; 409/404 → closes and removes the card; LIMIT_REACHED → UpgradePrompt in the dialog.
- Texts in `common.community.*` + `nav.community` (en/ru/es; ru/es need native review), `errors:plan.features.social_match_pages_per_day`. Tests: `communityDiscover.test.js` (12, incl. axe), `routing.test.js` Community route (2). City names aren't shown on Discover cards yet (the API returns `city_id` only): country is shown.

## Value

Users browse anonymous cards with "Why you match" chips and invite in two taps.

## Acceptance criteria

- [x] Keyboard and screen-reader usable

