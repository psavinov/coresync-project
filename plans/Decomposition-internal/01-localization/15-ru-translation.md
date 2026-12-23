# I-01.15 · Russian translation of the UI catalogue

| Field | Value |
|-------|-------|
| **ID** | I-01.15 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-01.02, I-01.14 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Translate all namespaces using the §1.4 table and glossary (polite «вы», consistent «ё»)
- [x] 2. Check every string against its fit rule (length/slot) from §1.4
- [x] 3. Native-speaker review and fixes
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- First draft of all 7 namespaces in `frontend/coresync/src/locales/ru/` (written by Claude from the glossary: «вы», «ё», one/few/many/other plurals; field-error templates use "{{field}}: …" so no case agreement is needed). `i18n:check` passes; tests updated for translated labels. Owner decisions: rephrase gendered forms neutrally where possible. Not yet checked for fit in tight slots by eye (long-string CSS safeguards from I-01.19 apply).
- **Left:** step 2 (by-eye fit check at 320 px in RU) and step 3 (native review — owner will do it; export with `npm run i18n:export -- --lang ru`).
- **Owner reviewed and approved all RU translations** (sign-off for step 3). Fit check (step 2) done by the I-01.19 layout walk: `npm run test:layout` at 375 px in ru, no overflow; screens also covered by the I-01.20 baselines.

## Value

Russian-speaking users (a core early market) can use the whole app in their language.

## Acceptance criteria

- [x] `i18n:check` passes for `ru`
- [x] Reviewer sign-off recorded in the resume notes

