# Texts

Every string of the interface: one folder per language (English is the source, then Russian and Spanish), one JSON file per area.

| File | Area |
|------|------|
| `common.json` | Navigation, buttons, shared words |
| `auth.json` | Sign-in and sign-up |
| `canvas.json` | Planning screens |
| `report.json` | Report |
| `settings.json` | Settings |
| `landing.json` | Public pages |
| `errors.json` | Error messages |
| `quotes.json` | Quotes; the sources are in [`content/quotes-sources.md`](../../../../content/quotes-sources.md) |

- Follow the [glossary and tone guide](../../../../docs/i18n/glossary.md).
- Name keys by meaning (`goal.editor.title_new`), not by wording.
- Add a new key in all three languages, then run `npm run i18n:check`.
- Notes for Russian: [`ru/`](ru/README.md).
