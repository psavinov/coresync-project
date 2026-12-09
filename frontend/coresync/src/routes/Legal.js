import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { LEGAL_VERSIONS, loadLegalPage } from '../legal/pages';
import { useRouterLinks } from './Help';
import NotFound from './NotFound';
import styles from './Accessibility.module.css';

/**
 * /privacy, /terms and /cookies (SF-039): public, localized, rendered from build-time HTML like the help center.
 * The version shown is the one sign-up and re-consent record.
 */
export default function Legal({ doc }) {
  const { t, i18n } = useTranslation('common');
  const [page, setPage] = useState(undefined);   // undefined = loading, null = unknown
  const bodyRef = useRef(null);

  useEffect(() => {
    let live = true;
    setPage(undefined);
    loadLegalPage(doc, i18n.language).then((loaded) => { if (live) setPage(loaded || null); }, () => live && setPage(null));
    return () => { live = false; };
  }, [doc, i18n.language]);

  useRouterLinks(bodyRef, page);

  if (page === null) return <NotFound />;
  if (page === undefined) return <div className={styles.page} aria-busy="true" />;

  return (
    <article className={styles.page} aria-labelledby="legal-title">
      <h1 id="legal-title" className="h2">{page.title}</h1>
      <p className="small text-muted">{t('legal.version', { version: LEGAL_VERSIONS[doc] })}</p>
      {/* eslint-disable-next-line react/no-danger -- build-time HTML from our own Markdown, escaped in scripts/markdown.mjs */}
      <div ref={bodyRef} dangerouslySetInnerHTML={{ __html: page.html }} />
    </article>
  );
}
