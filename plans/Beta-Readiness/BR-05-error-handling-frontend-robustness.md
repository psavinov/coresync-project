# BR-05 · Error handling and frontend robustness

| Field | Value |
|-------|-------|
| **ID** | BR-05 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P1 · Code readiness |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Related tasks** | plan 04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [x] 4. All Blocker and Must items closed (or accepted with a reason)
- [x] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Objective

No blank screens and no raw errors: every failure has a clear, translated message and a way forward.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] React error boundaries per route/section with a translated fallback and request id — _BI-002 (none existed): one boundary around the routes (cleared on navigation), translated fallback, reported. No request id on render errors (no request involved); API failures already show "Error ID"_
- [x] Every API error code mapped to a user message in en/ru/es; unknown errors get a generic message — _BI-004: 5 codes added; `errorCodes.test.js` now guards every user-facing code; unknown codes fall back to `errors.generic`/`errors.http`_
- [x] Offline / flaky network: retry affordances, no lost edits (drafts preserved), SSE reconnect indicator — _in place: `useOnline` + `OfflineBanner`, offline queue with idempotency keys for Today check-ins (I-04.24), SW serves Today read-only offline. Retry is the queue's; editors keep their state on a failed save_
- [x] Stale SPA after a deploy: detect new version and prompt reload; service worker update path — _BI-003: reload once on `vite:preloadError`; SW navigations are network-first, `skipWaiting` + `clients.claim`_
- [x] Session expiry mid-edit: re-login without losing input — _BI-005 (⚪ deferred to wave 2): renewal on timer and focus covers normal use; a hard 401 still drops an open editor_
- [x] Double-submit protection on forms and payments — _creates send an `Idempotency-Key` and retry once with it (server replays the stored response; `IDEMPOTENCY_IN_PROGRESS` while the first is running); edits use `If-Match`; buttons disable while saving. Payments: N/A in the beta (BILLING_ENABLED off)_

## Outputs

- Items filed

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-002](Items/BI-002-error-boundary.md) | No error boundary: any render error blanks the whole app | Blocker | ✅ Done |
| [BI-003](Items/BI-003-stale-tab-after-deploy.md) | A tab opened before a deploy breaks on the next lazy-loaded view | Must | ✅ Done |
| [BI-004](Items/BI-004-error-codes-translated.md) | Some user-facing error codes fell back to English text | Should | ✅ Done |
| [BI-005](Items/BI-005-session-end-mid-edit.md) | A session that ends while an editor is open drops the typed text | Should | ⚪ Deferred |

## Summary

One Blocker found and fixed: there was no error boundary, so any render error left a blank page (BI-002). Also fixed: tabs older than a deploy now reload instead of breaking (BI-003) and every user-facing error code is translated, with a test (BI-004). Deferred to wave 2: keeping editor input across a forced logout (BI-005).

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
