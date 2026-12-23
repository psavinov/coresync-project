# SPA source

React with plain JavaScript files. [`index.js`](index.js) starts the app, [`App.js`](App.js) holds the providers and routes, and [`i18n.js`](i18n.js) loads
the texts.

**Screens**

| Folder | Contents |
|--------|----------|
| [`routes/`](routes/README.md) | Route components and guards |
| [`canvas/`](canvas/README.md) | The planning screens: Today, values, goals, actions |
| [`report/`](report/README.md) | The report, history, weekly review and recap |
| [`components/`](components/README.md) | Everything else: settings, sign-in, Community, app frame |
| [`landing/`](landing/README.md) | The hero of the public page |
| [`billing/`](billing/README.md) | Plans and checkout |
| [`help/`](help/README.md), [`whatsnew/`](whatsnew/README.md), [`legal/`](legal/README.md) | Help center, changelog, legal pages |

**Shared**

| Folder | Contents |
|--------|----------|
| [`context/`](context/README.md) | Login, planning data, notifications, plan features |
| [`util/`](util/README.md) | Helpers, and the API client in [`util/api/`](util/api/README.md) |
| [`locales/`](locales/README.md) | All texts, per language |
| [`styles/`](styles/README.md), [`theme/`](theme/README.md) | Design tokens, Bootstrap, light and dark |
| [`icons/`](icons/README.md), [`illustrations/`](illustrations/README.md) | Our own icons and drawings |
| [`hints/`](hints/README.md) | Small tips shown at the right moment |
| [`analytics/`](analytics/README.md), [`privacy/`](privacy/README.md) | Usage events, and the visitor's choices about them |
| [`security/`](security/README.md) | Security headers |

**Development only**

| Folder | Contents |
|--------|----------|
| [`__tests__/`](__tests__/README.md), [`test-utils/`](test-utils/README.md) | Tests and their helpers |
| [`design/`](design/README.md) | Gallery of all components |
| [`i18n-dev/`](i18n-dev/README.md) | Pseudo-language for finding untranslated text |

## Conventions

- No text in the code: every visible string comes from [`locales/`](locales/README.md).
- Colours only from the tokens in [`styles/tokens.css`](styles/tokens.css).
- Server calls only through [`util/api/`](util/api/README.md).
- Large screens are loaded on demand, to keep the first load small.
