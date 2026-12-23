# I-01.16 · Spanish translation of the UI catalogue

| Field | Value |
|-------|-------|
| **ID** | I-01.16 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-01.02, I-01.14 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Translate all namespaces (informal «tú», no vosotros, "Meta" for goal)
- [x] 2. Check fit rules from §1.4
- [x] 3. Native-speaker review; settle the gender-neutral greeting decision
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- First draft of all 7 namespaces in `frontend/coresync/src/locales/es/` (neutral international Spanish, tú, no vosotros, "meta"; one/many/other plurals). Owner decisions: greeting "Bienvenido a CoreSync" (option a), gendered forms rephrased neutrally where possible (glossary §4 updated). `i18n:check` passes.
- **Left:** step 2 (fit check by eye) and step 3 (native review by the owner).
- **Owner reviewed and approved all ES translations** (sign-off; greeting decision "Bienvenido a CoreSync" stands). Fit check done by the I-01.19 layout walk at 375 px in es.

## Value

Spanish-speaking users in Spain and Latin America can use the whole app in neutral Spanish.

## Acceptance criteria

- [x] `i18n:check` passes for `es`
- [x] Reviewer sign-off recorded

