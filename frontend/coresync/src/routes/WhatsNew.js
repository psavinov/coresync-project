import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { loadChangelog, markReleaseSeen } from '../whatsnew';
import { useRouterLinks } from './Help';
import styles from './Accessibility.module.css';

/** /whats-new (I-14.15): the localized changelog, public. Opening it clears the "What's new" badge. */
export default function WhatsNew() {
  const { i18n } = useTranslation('common');
  const [page, setPage] = useState(null);
  const bodyRef = useRef(null);

  useEffect(() => { markReleaseSeen(); }, []);
  useEffect(() => {
    let live = true;
    loadChangelog(i18n.language).then((loaded) => { if (live) setPage(loaded); }, () => {});
    return () => { live = false; };
  }, [i18n.language]);
  useRouterLinks(bodyRef, page);

  if (!page) return <div className={styles.page} aria-busy="true" />;
  return (
    <article className={styles.page} aria-labelledby="whats-new-title">
      <h1 id="whats-new-title" className="h2">{page.title}</h1>
      {/* eslint-disable-next-line react/no-danger -- build-time HTML from our own Markdown, escaped in scripts/markdown.mjs */}
      <div ref={bodyRef} dangerouslySetInnerHTML={{ __html: page.html }} />
    </article>
  );
}
