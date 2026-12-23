# B-068 · No way to turn on reminder emails or the morning summary: notification preferences have no UI

| Field | Value |
|-------|-------|
| **ID** | B-068 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · settings (missing Notifications tab); Backend · notification defaults (`notifications/preferences.py`) |
| **Found in** | Action editor "Notify me" (ACT-012), NOT-010 |
| **Related tasks** | I-08.05, I-08.18 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Owner decision: email stays off by default (opt-in). New `components/NotificationSettings.js` as Settings › Notifications (/settings/notifications): per type In the app + Email (off/at once/daily/weekly digest), quiet hours, morning summary; saved on change via new `updateNotificationPreferencesAPICall` (PATCH), reverted on error; security alerts locked. Push not offered (no web push yet). Action editor: help under Notify me pointing to Settings › Notifications. Reminder/digest emails' settings link → /settings/notifications (snapshots updated). Tests: notificationSettings.test.js, settingsTabs.test.js; testplan ACT-012 turns on reminder emails in the UI and gets the email in Mailpit (wait raised: due ≤3 min + 2-min presence window).


## Description

Ticking "Notify me" on an action only ever creates the in-app reminder; the reminder email is never sent because reminder emails default to off and no screen lets the user change notification preferences (email/push per type, quiet hours, morning summary).

## Steps to reproduce

1. Goal page › Add action for Minimum › Summary "Remind me", start time 2 minutes ahead, tick Notify me › Save.
2. Wait 3 minutes; check the bell and Mailpit.
3. Look through Settings for notification options.

## Expected

"Reminder: <action>" in the inbox and a reminder email in Mailpit (ACT-012); a place to turn the morning summary on (NOT-010).

## Actual

Inbox gets REMINDER_DUE; no email within 200 s. `deliveries` row: channel email, status `suppressed`, last_error `off`. `preferences._default()` gives email `"off"` for every type except security alerts. Settings has tabs Profile, Social & privacy, Account, Language, Appearance — no notifications. The only frontend use of `/notification-preferences` is reading quiet hours in `NotificationToasts.js`.

## Analysis

Add a Settings › Notifications tab over `GET/PATCH /users/:id/notification-preferences` (per type: in-app, push, email off/instant/daily/weekly; quiet hours; morning summary). Consider defaulting `reminder.due` email to instant when the action has "Notify me", or explain in the editor that it's an in-app reminder.

## Acceptance criteria

- [x] User can enable reminder emails and the morning summary from Settings
- [x] With email on, an action with Notify me sends the reminder email
- [x] E2E: reminder email arrives in Mailpit
