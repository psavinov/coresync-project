# SI-015 · Use util.time_util.utcnow instead of 6 private copies and 11 inline expressions

| Field | Value |
|-------|-------|
| **ID** | SI-015 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Merge |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Backend · util/auth/analytics/jobs |
| **Found in** | CS-07 (CONVENTIONS time row + grep) |
| **Related tasks** | CS-07, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-015] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

Private `_now()` = `datetime.now(timezone.utc).replace(tzinfo=None)` in `util/csp_reports.py`, `util/error_tracking.py`, `auth/security_alerts.py`, `auth/email_tokens.py`, `analytics/tracking.py`; a second `utcnow` in `jobs/schedules.py`; the same expression inline in `analytics/metrics.py` (3), `migrations/runner.py` (2), `auth/email_change.py`, `jobs/__init__.py`, `jobs/maintenance.py`, `util/bot_protection.py`; `dt.datetime.utcnow()` ×2 in `social/load_test.py`.

## Proposed change

All call `util.time_util.utcnow()`; `jobs.schedules` imports `UTC, utcnow` from time_util (still importable from `jobs.schedules`, which `jobs/digests.py` does). Left alone: `bot_protection._now` (epoch seconds, patched by tests) and the `_now_text` email-date helpers (B-037).

## Why it's behaviour-preserving

Identical value (naive UTC). Only test reference was `tracking._now()` used as a clock value in `test_analytics_tracking.py`, switched to `utcnow()`; no test patched the removed names. freezegun patches `datetime.datetime` globally, so frozen tests see the same time. time_util only imports flask: no new cycle. Gate green. Commit 35c3e59.

## Payoff

6 helper copies and 11 inline expressions gone; one clock to patch.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
