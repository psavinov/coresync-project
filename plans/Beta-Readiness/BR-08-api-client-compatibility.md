# BR-08 · API stability and client compatibility

| Field | Value |
|-------|-------|
| **ID** | BR-08 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P1 · Code readiness |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Related tasks** | plan 15 |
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

Deploying during the beta doesn't break clients that are already open or installed.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] API versioning and deprecation policy written; breaking changes forbidden in v1 during beta — _`docs/api/versioning.md` (I-15.01) + new section "During the private beta": no breaking v1 changes; `make api-diff` (oasdiff) green (1 additive enum warning); CHANGELOG Unreleased updated with today's additions_
- [x] Backwards-compatible responses: additive changes only; tolerant readers in the SPA — _additive only; SPA reads tolerantly (`toUserMessage` falls back to `errors.generic`; every user-facing code translated, BI-004)_
- [x] Old SPA bundle against new API (open tab across a deploy) still works or prompts reload — _API changes additive; old unprefixed paths still aliased; a stale tab reloads on a missing chunk (BI-003)_
- [x] Mobile/integration clients: minimum supported version and a forced-upgrade signal — _`GET /api/v1/app-config` `min_supported_version`/`latest_version` per platform (I-15.11, `docs/api/app-config.md`)_
- [x] Feature flags evaluated consistently server and client side — _one evaluator (`flags.service`), sent to the SPA in `/me/entitlements`; the `social` flag now also gates the API (BI-009); billing: one env flag read by both through `/billing/plans` `available` (E-10)_

## Outputs

- Items filed

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-003](Items/BI-003-stale-tab-after-deploy.md) | A tab opened before a deploy breaks on the next lazy-loaded view | Must | ✅ Done |
| [BI-009](Items/BI-009-social-api-flag.md) | Social API ignored the `social` rollout flag | Must | ✅ Done |

## Summary

Already in good shape (v1 prefix, oasdiff gate, changelog, contract tests, app-config versions). Added the beta rule (no breaking v1 changes, tolerant readers) and logged today's additive changes. Gaps found here were fixed under BI-003 and BI-009.

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
