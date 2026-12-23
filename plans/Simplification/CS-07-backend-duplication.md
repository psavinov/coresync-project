# CS-07 · Backend duplication: shared patterns

| Field | Value |
|-------|-------|
| **ID** | CS-07 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P2 · Backend |
| **Estimate** | 1 d |
| **Depends on** | CS-03, CS-06 |
| **Related tasks** | — |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; nothing pending. SI-022 done in the CS-19 wrap-up (feb52fb).

## Objective

Collapse copy-pasted logic into the canonical helpers from CONVENTIONS.md.

## Scope

**In:**

- Validation, auth checks, ownership checks, pagination, serialization, error responses, Mongo query helpers, email building

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] jscpd clones in Python: 6 baseline clones; 3 merged (SI-016, SI-019, SI-021), 1 filed (SI-022), the rest look-alike (SI-023)
- [x] Ownership/permission checks: done by decorators and `{_id, user_id}` queries already; no inline copies found
- [x] Pagination/sorting/filter parsing: offset parsing merged (SI-019); cursor lists already use `util.pagination`
- [x] Response serialization: 9 `_dump` copies → `util.http.dumps` (SI-014)
- [x] Error response builders: already `error()` / `not_found()`; N/A
- [x] Repeated Mongo queries/projections: action cascade (SI-022); `UserFacts` build (SI-021)
- [x] Guard against over-DRY: SI-023 dropped under guardrail 6

## Method & tools

jscpd, Semgrep pattern search

## Outputs

- SI items filed (kind: Merge / Extract)

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-014 | Replace 9 private JSON success helpers with one util.http.dumps | P1 | Low | ✅ Done |
| SI-015 | Use util.time_util.utcnow instead of 6 private copies and 11 inline expressions | P1 | Low | ✅ Done |
| SI-021 | Build social UserFacts in one helper shared by load_user and load_users | P2 | Low | ✅ Done |
| SI-022 | Extract the action cascade delete shared by goal and value deletion | P2 | Low | ✅ Done |
| SI-023 | Remaining backend jscpd clones that only look alike | P3 | Low | ⚪ Dropped |

## Summary

Two convention rows closed: JSON success responses (9 copies → `util.http.dumps`, SI-014) and time (6 private `now` helpers + 11 inline expressions → `utcnow`, SI-015). jscpd clones handled: `jobs/inspect` (SI-016, CS-09), admin paging parse (SI-019, CS-10), social `UserFacts` (SI-021). Goal/value action cascade: done in the CS-19 wrap-up (SI-022, `util.actions.delete_actions`). Dropped: look-alike clones (SI-023). Metrics: backend jscpd clones (≥ 60 tokens, CS-01 settings) 5 → 3 from 4ed706a to HEAD: left are goal/value (SI-022, open) and two look-alikes (SI-023); the social/rules clone (SI-021) was below this jscpd version's threshold but in the CS-01 report.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
