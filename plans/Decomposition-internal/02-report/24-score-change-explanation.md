# I-02.24 · "Why did my score change?"

| Field | Value |
|-------|-------|
| **ID** | I-02.24 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.23, I-02.17 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Traceability |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Explain deltas between the latest two snapshots using change log + logs summary
- [x] 2. Show on the summary card and in compare view; localized templates
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- BE done — `report/compare.explain(older, newer, changes)` → ranked `{code, params}`: SCORE_CHANGED, TARGETS_ADDED, CHECK_INS_DONE, GOALS_ACHIEVED, GOALS_ADDED, VALUES_ADDED, IMPORTANCE_CHANGED (change log), ITEMS_REMOVED, VALUE_STATUS_CHANGED; `GET /users/<id>/reports/why` (latest two snapshots, or `?a=&b=`). EN templates in `report:why.*` (lower-case code keys).
- Step 2 done — `WhyChanged` (in `src/report/Compare.js`) under the score on the summary card (latest two snapshots; hidden until there are two) and the reasons in the compare view; `reasonText` formats SCORE_CHANGED (signed delta, local date) and maps VALUE_STATUS_CHANGED statuses to the chip labels.
- **Left:** step 3 — the acceptance needs RU/ES `why.*` templates (with I-01.15/16, translators).
- RU/ES `report:why.*` templates approved by the owner (they were in since I-01.15/16).

## Value

Users understand their progress: "Score +8 since Nov 3: you added targets to 2 goals and completed 12 actions."

## Acceptance criteria

- [x] Explanation is generated for fixture deltas in all locales

