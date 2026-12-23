# I-15.06 · ETags and `If-Match` for updates

| Field | Value |
|-------|-------|
| **ID** | I-15.06 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. ETag from version/updated_at; `If-Match` mismatch → 412
- [x] 2. FE handles 412 with a reload prompt
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. ETag from a `version` counter (not `updated_at`: same-millisecond writes and clock skew). Values/goals/actions models get `version` (default 0, missing = 0, protected on create); `util/concurrency.guarded_update` does compare-and-set + `$inc` in one `find_one_and_update`; 412 `PRECONDITION_FAILED` with the current `ETag`. No `If-Match` = last write wins (old clients). Goal achieved cascade bumps children; archive/restore/reorder don't. CORS allows `If-Match`, exposes `ETag`; OpenAPI lists the header + 412.
- FE: `versionTag(item)`, `ifMatch` request option, CanvasContext sends it on updates; 412 → rollback + confirm "Reload" (`errors:conflict.*` en/ru/es). Overlapping own edits of one item skip If-Match (no false conflicts from a slider).
- Tests: `backend/test/test_concurrency.py` (15, incl. two-device 412), `canvasOptimistic.test.js` (+3). Docs: `docs/api/concurrency.md`, error-codes.md.

## Value

Edits from two devices don't silently overwrite each other.

## Acceptance criteria

- [x] Concurrent edit test returns 412

