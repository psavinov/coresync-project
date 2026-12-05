/**
 * Translation layer (I-01.03, plans/01 §1.3): i18next + react-i18next with one JSON file per language and
 * namespace (`src/locales/<lang>/<ns>.json`). Each file is its own Vite chunk, loaded on demand through
 * `i18next-resources-to-backend`, so only the active language (plus the English fallback while a translation is
 * incomplete) is downloaded. Tests load the files eagerly so the first render is synchronous.
 *
 * Language: profile `language` (set by I-01.06) → `localStorage['coresync.lang']` → `navigator.languages`
 * (first of en|ru|es) → `en`. On every change `<html lang>` follows.
 */
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import resourcesToBackend from 'i18next-resources-to-backend';

export const LANGUAGES = ['en', 'ru', 'es'];
// Decorative flags shown next to language names (hidden from assistive tech: see FlagLabel). Covers the UI languages
// and the Community chat languages (MATCH_LANGUAGES).
export const LANGUAGE_FLAGS = {
  'en':'🇺🇸',
  'es':'🇪🇸',
  'ru':'🇷🇺',
  'fr':'🇫🇷',
  'de':'🇩🇪',
  'it':'🇮🇹',
  'pt':'🇵🇹',
  'uk':'🇺🇦',
  'pl':'🇵🇱',
  'tr':'🇹🇷',
  'ar':'🇸🇦',
  'he':'🇮🇱',
  'zh':'🇨🇳'
};
export const DEFAULT_LANGUAGE = 'en';
export const NAMESPACES = ['common', 'auth', 'canvas', 'report', 'settings', 'landing', 'errors'];
// Loaded at start-up, before any screen: `common`, and `errors`, which API error messages read through the global
// i18n.t (util/api) outside any component, so no useTranslation/Suspense ever waits for it (B-034).
export const PRELOADED_NAMESPACES = ['common', 'errors'];
export const LANG_KEY = 'coresync.lang';
// I-01.18: the pseudo-locale exists only in `npm start` (never in tests or production builds).
export const PSEUDO_LANGUAGE = 'en-XA';
// Dev server, or a build made with VITE_PSEUDO=1 (the visual/layout suite, I-01.19/20); never in unit tests.
export const PSEUDO_ENABLED = (import.meta.env.DEV || import.meta.env.VITE_PSEUDO === '1') && import.meta.env.MODE !== 'test';
export const SELECTABLE_LANGUAGES = PSEUDO_ENABLED ? [...LANGUAGES, PSEUDO_LANGUAGE] : LANGUAGES;

const supported = (lang) => {
  const base = String(lang || '').toLowerCase().split(/[-_]/)[0];
  return LANGUAGES.includes(base) ? base : null;
};

/** The language to start with. Every source is optional; the first supported one wins. */
export function detectLanguage({ profileLanguage, storage, navigatorLanguages } = {}) {
  const store = storage === undefined ? safeStorage() : storage;
  let stored = null;
  try { stored = store?.getItem(LANG_KEY); } catch { /* private mode */ }
  const browser = navigatorLanguages === undefined
    ? (typeof navigator !== 'undefined' ? navigator.languages || [navigator.language] : [])
    : navigatorLanguages;
  if (PSEUDO_ENABLED && stored === PSEUDO_LANGUAGE) return PSEUDO_LANGUAGE;
  return supported(profileLanguage) || supported(stored) || (browser || []).map(supported).find(Boolean) || DEFAULT_LANGUAGE;
}

function safeStorage() {
  try { return typeof localStorage === 'undefined' ? null : localStorage; } catch { return null; }
}

/** The active language as a supported code (en|ru|es). */
export const activeLanguage = () => supported(i18n.language) || DEFAULT_LANGUAGE;

/** Switch language and remember the choice on this device (the selector, I-01.04, calls this). */
export function setLanguage(lang) {
  const next = PSEUDO_ENABLED && lang === PSEUDO_LANGUAGE ? PSEUDO_LANGUAGE : supported(lang) || DEFAULT_LANGUAGE;
  try { safeStorage()?.setItem(LANG_KEY, next); } catch { /* private mode: this session only */ }
  return i18n.changeLanguage(next);
}

// Lazy: one chunk per language and namespace. Missing files (a language not translated yet) fall back to EN.
const lazyFiles = import.meta.glob('./locales/*/*.json');
export const loadNamespace = (lang, ns) => {
  if (PSEUDO_ENABLED && lang === PSEUDO_LANGUAGE) {
    return Promise.all([import('./i18n-dev/pseudo'), loadNamespace(DEFAULT_LANGUAGE, ns)]).then(([m, bundle]) => m.pseudoBundle(bundle));
  }
  const load = lazyFiles[`./locales/${lang}/${ns}.json`];
  return load ? load().then((mod) => mod.default || mod) : Promise.resolve({});
};

const syncHtmlLang = (lang) => {
  if (typeof document === 'undefined') return;
  document.documentElement.lang = supported(lang) || DEFAULT_LANGUAGE;
  // index.html ships the EN description (build-time default); keep it in the active language (I-01.07).
  const description = document.querySelector('meta[name="description"]');
  const text = i18n.t('app.description', { defaultValue: '' });
  if (description && text) description.setAttribute('content', text);
};
i18n.on('languageChanged', syncHtmlLang);

const options = {
  lng: detectLanguage(),
  fallbackLng: DEFAULT_LANGUAGE,
  supportedLngs: SELECTABLE_LANGUAGES,
  ns: PRELOADED_NAMESPACES,
  defaultNS: 'common',
  interpolation: { escapeValue: false },   // React already escapes
  returnNull: false,
  react: { useSuspense: true },
};

if (import.meta.env.MODE === 'test') {
  // Synchronous in tests: every EN file bundled up front, no Suspense round-trip on first render.
  const eager = import.meta.glob('./locales/*/*.json', { eager: true });
  const resources = {};
  for (const [path, mod] of Object.entries(eager)) {
    const [, lang, ns] = path.match(/\.\/locales\/([^/]+)\/([^/]+)\.json$/);
    (resources[lang] ||= {})[ns] = mod.default || mod;
  }
  i18n.use(initReactI18next).init({ ...options, ns: NAMESPACES, resources, initImmediate: false });
} else {
  i18n.use(resourcesToBackend(loadNamespace)).use(initReactI18next).init(options);
}
syncHtmlLang(i18n.language || options.lng);

export default i18n;
