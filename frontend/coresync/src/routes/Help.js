import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { helpPath, loadHelpPage } from '../help/pages';
import NotFound from './NotFound';
import styles from './Accessibility.module.css';

/**
 * Links inside build-time HTML are plain <a>s: route the in-app ones through the router (keyboard Enter fires
 * `click` on a link too). A layout effect, so the listener is there as soon as the content is. Also used by
 * "What's new" (I-14.15).
 */
export function useRouterLinks(ref, content) {
  const navigate = useNavigate();
  useLayoutEffect(() => {
    const body = ref.current;
    if (!body) return undefined;
    const onClick = (event) => {
      const href = event.target.closest('a')?.getAttribute('href');
      if (href && href.startsWith('/') && !event.metaKey && !event.ctrlKey && !event.shiftKey && event.button === 0) {
        event.preventDefault();
        navigate(href);
        window.scrollTo(0, 0);
      }
    };
    body.addEventListener('click', onClick);
    return () => body.removeEventListener('click', onClick);
  }, [ref, content, navigate]);
}

/** A build-time page for `key` in `language`: undefined while it loads, null when there is none or it failed. */
export function useBuiltPage(load, key, language) {
  const [page, setPage] = useState(undefined);
  useEffect(() => {
    let live = true;
    setPage(undefined);
    load(key, language).then((loaded) => { if (live) setPage(loaded || null); }, () => live && setPage(null));
    return () => { live = false; };
  }, [load, key, language]);
  return page;
}

/**
 * /help and /help/:slug (I-14.14): short localized help pages, public (no login). The HTML is generated at build
 * time from Markdown in the repo and escaped there, so it only holds headings, lists, emphasis, code and links.
 * Links to other help pages navigate inside the app.
 */
export default function Help() {
  const { slug = 'index' } = useParams();
  const { t, i18n } = useTranslation('common');
  const page = useBuiltPage(loadHelpPage, slug, i18n.language);   // undefined = loading, null = unknown
  const bodyRef = useRef(null);

  useRouterLinks(bodyRef, page);

  if (page === null) return <NotFound />;
  if (page === undefined) return <div className={styles.page} aria-busy="true" />;

  return (
    <article className={styles.page} aria-labelledby="help-title">
      {slug !== 'index' && (
        <nav aria-label={t('help.breadcrumb')} className="small mb-2"><Link to={helpPath()}>{t('help.home')}</Link></nav>
      )}
      <h1 id="help-title" className="h2">{page.title}</h1>
      {/* eslint-disable-next-line react/no-danger -- build-time HTML from our own Markdown, escaped in scripts/markdown.mjs */}
      <div ref={bodyRef} dangerouslySetInnerHTML={{ __html: page.html }} />
    </article>
  );
}
