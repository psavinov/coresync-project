# Russian texts

Translations of the English files, with the same names and keys. General rules: [`frontend/coresync/src/locales/`](../README.md).

- Russian has more plural forms than English: a counted text needs `_one`, `_few`, `_many` and `_other`.
- Use the terms from the [glossary](../../../../../docs/i18n/glossary.md), also for the form of address.
- Russian text is often longer: check narrow screens.

Work in a spreadsheet instead of JSON:

```sh
cd frontend/coresync
npm run i18n:export -- --lang ru      # writes i18n-ru.csv
npm run i18n:import -- --lang ru      # checks placeholders and writes these files
```
