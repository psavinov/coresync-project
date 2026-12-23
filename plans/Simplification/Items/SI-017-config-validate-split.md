# SI-017 · Split config._validate (CC 34) into ordered per-concern steps

| Field | Value |
|-------|-------|
| **ID** | SI-017 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Restructure |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Backend · config |
| **Found in** | CS-08 (radon, hotspot #1) |
| **Related tasks** | CS-08, CS-17 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-017] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`config._validate` checked every setting in one function, radon CC 34 (E), the top backend hotspot.

## Proposed change

`_validate` calls `_validate_encryption_keys`, `_validate_secret_key`, `_validate_cors_and_cookies`, `_validate_data_stores`, `_validate_storage`, `_validate_timezone` in the original order; the two one-line checks in between (WEBHOOKS_ALLOW_HTTP, METRICS/DEBUG) stay inline so the order is exact.

## Why it's behaviour-preserving

The new body was produced by cutting the original into contiguous blocks; reassembling the blocks was asserted to equal the old function before writing. Same checks, messages, warnings, the same order (so the first error raised for a bad config is the same) and the same `config` mutations (ephemeral secret key, default timezone). `test_config.py`, `test_app_config.py`, `test_webhooks.py` call it. Gate green. Commit 136860c.

## Payoff

Radon: `_validate` E (34) → B (9); largest new step B (10).

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
