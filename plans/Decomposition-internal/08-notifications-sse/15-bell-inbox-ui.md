# I-08.15 · Live bell badge and inbox dropdown

| Field | Value |
|-------|-------|
| **ID** | I-08.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-08.13, I-08.04 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.5 UI |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Badge = live unread count; list grouped Today/Earlier with relative times
- [x] 2. Mark all read; deep links per type
- [x] 3. Texts from `i18n.code` + params
- [x] 4. Remove old focus/day-change polling (except fallback)
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. The bell is now the inbox: `components/InboxPopover.js` (Today / Earlier groups, `Intl.RelativeTimeFormat` times, texts from `common:inbox.codes.<code>` + params with a generic fallback, Mark all read, items are links: reminders → `/app`, report → `/app/report`, security → `/settings/security`, notices → `/settings`). Header: badge = live `unread` from NotificationsProvider (own unread-count fetch when no provider value), list loaded when the popover opens, live prepend / read sync via `subscribe`; opening an unread item marks it read. Read in one tab → server `notification.read` → every tab (leader rebroadcast).
- Removed from the bell: the due-today list with Done / Skip / pause / stop (Today has Done / Skip; pause / stop per action belongs in the action editor — not re-added yet), and the focus / day-change polling. Old copy keys and CSS removed.
- RU/ES `inbox.*` strings come with I-01.15/16.
- Tests: layout + fe-fixes Header tests rewritten, leader test covers cross-tab read.

## Value

The bell shows a live unread count and a grouped list where each item opens the right screen.

## Acceptance criteria

- [x] Marking read in one tab updates the others

