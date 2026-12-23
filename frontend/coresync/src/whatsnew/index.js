import { useCallback, useEffect, useState } from 'react';

/**
 * "What's new" (I-14.15). The changelog is Markdown per language in `content/<lang>.md`, rendered at build time by
 * the help-markdown plugin. Each release is a `## YYYY-MM-DD · Title` heading, newest first.
 *
 * Releasing: add the section to all three files and set LATEST_RELEASE to its date (a test checks they agree). Users
 * who saw an older release get a dot on "What's new" until they open the page. First-time visitors don't: the
 * first check stores the current release as seen.
 */
export const LATEST_RELEASE = '2026-12-23';
export const WHATS_NEW_PATH = '/whats-new';
export const SEEN_KEY = 'cs-whats-new-seen';
const LANGS = ['en', 'ru', 'es'];
const EVENT = 'cs-whats-new-seen';

const loaders = import.meta.glob('./content/*.md', { import: 'default' });

/** `{title, html}` for `lang`, falling back to English. */
export function loadChangelog(lang) {
  const base = (lang || 'en').split('-')[0];
  return (loaders[`./content/${LANGS.includes(base) ? base : 'en'}.md`] || loaders['./content/en.md'])();
}

function read() {
  try { return window.localStorage.getItem(SEEN_KEY); } catch { return LATEST_RELEASE; }
}

function write(value) {
  try { window.localStorage.setItem(SEEN_KEY, value); } catch { /* private mode: no badge then */ }
}

/** True when a release came out since the user last opened "What's new". */
export function hasUnseenRelease() {
  const seen = read();
  if (!seen) {
    write(LATEST_RELEASE);
    return false;
  }
  return seen < LATEST_RELEASE;
}

export function markReleaseSeen() {
  write(LATEST_RELEASE);
  window.dispatchEvent(new Event(EVENT));
}

/** `unseen` for the badge, kept in sync when the page is opened (in this tab or another one). */
export function useWhatsNew() {
  const [unseen, setUnseen] = useState(hasUnseenRelease);
  const sync = useCallback(() => setUnseen(hasUnseenRelease()), []);
  useEffect(() => {
    window.addEventListener(EVENT, sync);
    window.addEventListener('storage', sync);
    return () => {
      window.removeEventListener(EVENT, sync);
      window.removeEventListener('storage', sync);
    };
  }, [sync]);
  return { unseen };
}
