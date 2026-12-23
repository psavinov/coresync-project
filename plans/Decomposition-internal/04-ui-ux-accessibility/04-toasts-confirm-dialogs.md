# I-04.04 · Toasts and in-app confirm dialogs (no alert/confirm)

| Field | Value |
|-------|-------|
| **ID** | I-04.04 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-04.02 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `ToastProvider` (own lightweight toasts instead of react-bootstrap Toasts: no extra Bootstrap partial, pausable timers) with `aria-live` region and request-id display for errors
- [x] 2. `useConfirm()` dialog component with focus management
- [x] 3. Replace every `window.alert/confirm` usage
- [x] 4. Tests
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/components/feedback/FeedbackProvider.js` (rendered in `App` around the router) exports `useToast()` (`info/success/warning/error(errorOrMsg, fallback)/show/dismiss`, optional `action: {label, onClick}` — ready for I-04.06 Undo), `useConfirm()` (`await confirm({ title, message, confirmLabel, cancelLabel, danger })` → boolean) and `errorDetails()`. Toasts live in a "Messages" region with always-present `aria-live` regions (errors assertive and sticky, with "Error ID" from `ApiError.requestId`; others polite, 5–8 s, paused on hover/focus). Confirm: react-bootstrap Modal, Cancel focused first, focus returns to the trigger, Esc/close = false, a new question cancels the open one.
- Replaced: value/goal/action delete confirms, notification "stop", child-goal cascade (now "Yes, all of them" / "Only this goal"), delete/update error alerts, Google Calendar result alerts.
- ESLint: `no-restricted-properties` (window.alert/confirm/prompt) and `no-restricted-globals` (CRA list + alert/prompt); a local `confirm` from the hook is allowed.
- Tests: `__tests__/components/feedback.test.js`; component tests that delete or toast render with `FEEDBACK` from `test-utils/feedback.js` (not in `test-utils/index.js`, which some `vi.mock` factories `require()`). CSS now 34.5 KB gzip.
- Hooks used outside the provider throw when called (not on render), so standalone component tests that never confirm still work.

## Value

Errors and confirmations look native, are accessible and don't block the page like `window.alert`.

## Acceptance criteria

- [x] `grep window.alert|window.confirm` returns nothing (in `src/`, outside tests; ESLint now blocks them)

