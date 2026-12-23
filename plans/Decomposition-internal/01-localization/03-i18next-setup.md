# I-01.03 · Set up react-i18next with lazy namespaces and language detection

| Field | Value |
|-------|-------|
| **ID** | I-01.03 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-01.02 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add `i18next`, `react-i18next`, `i18next-resources-to-backend`; init in `src/i18n.js` with namespaces and Vite dynamic `import()`
- [x] 2. Detection order: profile language (later) → `localStorage['coresync.lang']` → `navigator.languages` (en|ru|es) → `en`
- [x] 3. Update `<html lang>` and `document.title` on language change
- [x] 4. Suspense fallback while a namespace loads; unit tests for detection order
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/i18n.js`: i18next 27 + react-i18next 18 + `i18next-resources-to-backend` over `import.meta.glob('./locales/*/*.json')` (lazy chunk per file; tests load eagerly and init synchronously). `detectLanguage({profileLanguage, storage, navigatorLanguages})`, `setLanguage(lang)` (stores `coresync.lang`), `loadNamespace`, `LANGUAGES`, `NAMESPACES`. `languageChanged` → `<html lang>`. Default namespace `common`; components ask for theirs via `useTranslation('canvas')`.
- `App` imports `./i18n` first and wraps the router in `<Suspense fallback={<LoadingScreen/>}>`. Page titles (`routes/routeTitles.js`) now use catalogue keys and the caller's `t`, so `document.title` follows a language change.
- Profile language as the first source is wired by I-01.06 (pass `profileLanguage` / call `setLanguage` after login). `setupTests` resets the language to `en` after each test.
- Tests: `src/__tests__/i18n/i18nSetup.test.js`.

## Value

Gives the app a working translation layer, so any string can be shown in EN, RU or ES and only the active language is downloaded.

## Acceptance criteria

- [x] Switching `i18n.changeLanguage('ru')` re-renders without reload and sets `<html lang="ru">`
- [x] Network panel shows only the active locale's JSON being fetched (build emits one chunk per language/namespace, none inlined in `index`; EN fallback chunks also load while a translation is incomplete)
- [x] Detection order covered by Vitest

