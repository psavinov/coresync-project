# I-11.02 · MJML template pipeline with plain-text versions and dev preview

| Field | Value |
|-------|-------|
| **ID** | I-11.02 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-11.01 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Templates |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `backend/templates/email/<name>/<lang>.mjml` compiled to HTML (+ text) by a script
- [x] 2. Jinja2 params; brand light design
- [x] 3. Dev route `/dev/emails/<name>?lang=ru` (dev mode only)
- [x] 4. Snapshot tests per language
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: MJML project `backend/email-templates/` (mjml 5.4.1, `npm run build` / `npm run check`, partials head/header/footer, brand light styles; note MJML 5 needs `ignoreIncludes:false` + `includePath`). Compiled output committed in `backend/src/email_delivery/compiled/`. Renderer `email_delivery/templates.py` (Jinja2 StrictUndefined, autoescaped HTML, subject from first line of .txt, en fallback, common footer per language).
- Dev preview `/dev/emails` and `/dev/emails/<name>?lang=ru[&format=text]` (registered only in DEV_MODE, sample params in `controller/dev_email_controller.py`). Snapshot tests: `backend/test/test_email_templates.py` + `test/snapshots/email/` (UPDATE_SNAPSHOTS=1 to refresh). Only an `example` template so far; real ones come with I-11.04.

## Value

Emails look good on every client, are localized, and can be previewed in the browser while developing.

## Acceptance criteria

- [x] Compiled output committed or built reproducibly

