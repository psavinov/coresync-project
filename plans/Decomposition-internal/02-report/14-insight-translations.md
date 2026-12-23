# I-02.14 · Translate insight codes (en/ru/es)

| Field | Value |
|-------|-------|
| **ID** | I-02.14 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-02.07, I-01.03 |
| **Source** | [`02-report.md`](../../02-report.md) §2.8, 01 §1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `report.json` keys for every code, chip and CTA with plurals and params
- [x] 2. Replace the long research-style paragraphs with 1–2 sentences each
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- `report:code.*` now uses the engine's params with plurals: `{{count}}` for every code, `{{days}}` for GOALS_DUE_SOON / GOALS_STALE / WINS (en `_one/_other`, ru `_one/_few/_many/_other`, es `_one/_many/_other`). One helper `src/report/insightText.js` (`insightText(t, insight)`; count falls back to the number of entities, unknown codes show the code) used by the report's Next steps and the Today insight banner. CTA, checklist, FOCUS advice (`insight.*`) were already keys with 1–2 sentence texts. The v2 endpoint returns only codes, params and user titles (checked `report/*.py`). Tests: `__tests__/report/insightText.test.js` (en/ru/es plurals), report + Today tests updated.
- **Left:** native review of the RU/ES `report:code.*` drafts (with I-01.15/16), then ✅.
- RU/ES `report:code.*` approved by the owner.

## Value

The report reads naturally in every language because the server sends codes and parameters, not English prose.

## Acceptance criteria

- [x] `i18n:check` passes
- [x] No server-rendered text on the report page

