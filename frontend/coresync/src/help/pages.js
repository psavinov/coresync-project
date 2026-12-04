/**
 * Help center pages (I-14.14). Markdown in `content/<lang>/<slug>.md`, rendered to HTML at build time by the
 * `help-markdown` Vite plugin (scripts/markdown.mjs). Pages load on demand, one chunk each.
 * `helpPath(slug)` is the only way UI code links to help, so a test can check that every link resolves.
 */
export const HELP_LANGS = ['en', 'ru', 'es'];
export const HELP_PAGES = ['index', 'values', 'goals', 'targets', 'actions', 'report-score', 'plans', 'faq', 'community-safety'];

const loaders = import.meta.glob('./content/*/*.md', { import: 'default' });

export function helpPath(slug = 'index') {
  if (!HELP_PAGES.includes(slug)) throw new Error(`Unknown help page: ${slug}`);
  return slug === 'index' ? '/help' : `/help/${slug}`;
}

/** `{title, html, links}` for the page in `lang` (falls back to English), or null for an unknown slug. */
export async function loadHelpPage(slug, lang) {
  if (!HELP_PAGES.includes(slug)) return null;
  const base = (lang || 'en').split('-')[0];
  const load = loaders[`./content/${HELP_LANGS.includes(base) ? base : 'en'}/${slug}.md`]
    || loaders[`./content/en/${slug}.md`];
  return load ? load() : null;
}
