# I-14.15 · "What's new" changelog page

| Field | Value |
|-------|-------|
| **ID** | I-14.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Markdown changelog; in-app badge after a release; localized summaries
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Changelog in Markdown per language: `frontend/coresync/src/whatsnew/content/{en,ru,es}.md`, one `## YYYY-MM-DD · Title` section per release, newest first; rendered at build time by the help-markdown plugin (I-14.14). Public page `/whats-new` (`routes/WhatsNew.js`, page title, footer link; in-app links go through the router via `useRouterLinks` shared with Help).
- Badge: `whatsnew/index.js` — `LATEST_RELEASE` vs `localStorage["cs-whats-new-seen"]`; a dot on the profile-menu toggle and on the "What's new" menu item while unseen; opening the page marks it seen and clears the dot (also in other tabs via `storage`). First-time visitors don't get a badge (the first check stores the current release).
- Releasing: add the section to all three files and bump `LATEST_RELEASE`; `src/__tests__/whatsNew.test.js` fails if the files and the constant disagree or dates are out of order.
- Seeded with the releases (suggestions, two-step verification, confirm-it's-you, help center).

## Value

Early users see the product improving, which builds trust.

## Acceptance criteria

- [x] Badge clears after viewing

