# SI-036 · Convert the 14 untyped API modules to the typed apiCall

| Field | Value |
|-------|-------|
| **ID** | SI-036 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Merge |
| **Priority** | P2 |
| **Risk** | Medium |
| **Area** | Frontend · util/api |
| **Found in** | CS-12 (CONVENTIONS API-modules row) |
| **Related tasks** | CS-12, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-036] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

5 `*.api.js` modules use the typed `apiCall`; 14 (534 lines: avatar, actionLog, inbox, places, calendar, profile, suggestions, passkey, support, notification, social, report, survey, user) still use the untyped `request()`.

## Proposed change

Each of the 14 modules on `// @ts-check` with `apiCall(method, '/api/v1/…', { path, query, body, token, … })`, one commit per module (b12ca42 … 07b6528). Kept on `request()`, with a comment: Basic-auth login, the old-path refresh fallback (`legacy: true`), file downloads (`blob`), ETag polling (social conversations/messages/badge: resolve to `{notModified, etag, data}`), invite responses (the action is a path segment) and the admin metrics (not in the spec). JSDoc only on `request()` and `ApiError` options so tsc accepts the remaining calls.

## Why it's behaviour-preserving

`request()` already sent un-prefixed paths to `/api/v1/…` (`versionedPath`), so the URLs are the same; signatures (parameter names, defaults) unchanged. Query parameters keep their order; optional ones are omitted exactly when the old code omitted them (`x || undefined`, `unread ? 'true' : undefined`); values the old code didn't encode are ids, dates, numbers, language codes and fixed contexts (encoding leaves them as they are). The CS-02 request snapshot (method, URL, headers, body and outcome of all 117 exported calls) is unchanged — checked to fail on a changed path; `places.api.test.js` mocks `request()` and now expects the spec path it receives (same final URL). `make verify-no-change` green. Not identical only for invalid input: a missing (undefined) path id now throws `apiCall: missing path parameter` instead of requesting `/users/undefined/…` (403); every caller passes ids of loaded objects, the one optional caller (`sendSuggestionEvents`) returns early without a user id.

## Payoff

One API style: 19 of 19 modules typed (was 5); `npm run typecheck` checks every path and path parameter against the OpenAPI spec. +197 / −119 lines (JSDoc for destructured options).

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
