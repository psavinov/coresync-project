# CS-10 · Data access, indexes and migrations housekeeping

| Field | Value |
|-------|-------|
| **ID** | CS-10 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P2 · Backend |
| **Estimate** | 0.5 d |
| **Depends on** | CS-07 |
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

- Done; nothing pending.

## Objective

One place to see how each collection is accessed and indexed.

## Scope

**In:**

- Collection access code, index definitions, migrations, seed/fixture data

**Out:** Schema or data changes

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Index definitions: already one registry, `db/indexes.py`, used by migrations; N/A
- [x] Collection name strings: modules own a `COLLECTION` constant; N/A
- [x] Seed/fixture builders: covered by CS-16 (SI-010, SI-013)
- [x] Migration runner: no dead helpers (`batched` is used by 0012 and the README); clock default now `utcnow` (SI-015); history untouched

## Method & tools

Mongo `getIndexes` diff, grep

## Outputs

- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-019 | Parse limit/offset of 3 offset-paged admin lists with one helper | P2 | Low | ✅ Done |
| SI-027 | Convert the offset-paged lists to cursor pagination | P3 | High | ⚪ Dropped |

## Summary

Indexes already live in `db/indexes.py`; no index, schema or data change. Done: the 3 offset-paged admin lists parse `limit`/`offset` through `util.pagination.offset_page`, pinned by a new endpoint test (SI-019). Dropped: moving those lists to cursor pagination (SI-027, changes the API).

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
