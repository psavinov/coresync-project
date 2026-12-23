/**
 * Legal documents (SF-039, GDPR Art. 12–14, LSSI art. 10 and 22.2): privacy policy, terms of service and cookie
 * notice. Same pipeline as the help center (I-14.14): Markdown in `content/<lang>/<doc>.md`, rendered to escaped HTML
 * at build time by the `help-markdown` Vite plugin, one chunk per page.
 *
 * `LEGAL_VERSIONS` must match the server's `CONSENT_VERSIONS` for `terms` and `privacy` (backend
 * `auth/consents.py`): publishing a new version of either means bumping both, which asks every user to accept it again
 * (ReConsent, I-13.10). The cookie notice's version is the one stored with the browser's cookie choice
 * (`privacy/cookieConsent.js`): bumping it asks every visitor again.
 *
 * The entity's name, address, tax id and email are `{{legal.<key>}}` placeholders in the Markdown, filled in from
 * `entity.json` when the page loads (docs/legal-entity.md).
 */
import { fillLegalPlaceholders } from './entity';

export const LEGAL_LANGS = ['en', 'ru', 'es'];
export const LEGAL_DOCS = ['privacy', 'terms', 'cookies'];
export const LEGAL_VERSIONS = { privacy: '2026-12-23', terms: '2026-12', cookies: '2026-12' };

const loaders = import.meta.glob('./content/*/*.md', { import: 'default' });

/** The only way UI code links to a legal page, so a test can check every link resolves. */
export function legalPath(doc) {
  if (!LEGAL_DOCS.includes(doc)) throw new Error(`Unknown legal document: ${doc}`);
  return `/${doc}`;
}

/** `{title, html, links}` for the document in `lang` (falls back to English), or null for an unknown one. */
export async function loadLegalPage(doc, lang) {
  if (!LEGAL_DOCS.includes(doc)) return null;
  const base = (lang || 'en').split('-')[0];
  const load = loaders[`./content/${LEGAL_LANGS.includes(base) ? base : 'en'}/${doc}.md`]
    || loaders[`./content/en/${doc}.md`];
  if (!load) return null;
  const page = await load();
  return { ...page, title: fillLegalPlaceholders(page.title), html: fillLegalPlaceholders(page.html) };
}
