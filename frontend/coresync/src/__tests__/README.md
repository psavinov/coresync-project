# Frontend tests

Vitest with React Testing Library. The folders mirror the source: tests for [`frontend/coresync/src/canvas/`](../canvas/README.md) are in the folder of
the same name here, and so on.

```sh
cd frontend/coresync
npm test                                        # watch mode
npm run test:ci                                 # once
npx vitest run src/__tests__/report             # one folder
```

- Find elements by role and label, as a user would.
- Shared helpers and the accessibility check are in [`frontend/coresync/src/test-utils/`](../test-utils/README.md).
- Some tests check rules instead of features: every text has a translation, the English texts follow the tone guide,
  images exist, and no page shows an untranslated string.
- Whole journeys in a real browser: [`frontend/coresync/e2e/`](../../e2e/README.md) and [`testplans/specs/`](../../../../testplans/specs/README.md).
