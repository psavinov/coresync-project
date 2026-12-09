import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import { legalPath } from '../legal/pages';
import {
  COOKIE_CATEGORIES, OPEN_SETTINGS_EVENT, getCookieConsent, setCookieConsent, useCookieConsent,
} from '../privacy/cookieConsent';
import styles from './CookieConsent.module.css';

/**
 * Cookie notice and choice (SF-039, LSSI art. 22.2). Shown until the visitor chooses, and again from "Cookie
 * settings" in the footer or the cookie notice. Accept and Reject have equal weight; nothing optional is on by default
 * or before a choice. A non-modal region, so the page stays usable (and readable) while it's open.
 */
export default function CookieConsent() {
  const { t } = useTranslation('common');
  const consent = useCookieConsent();
  const [open, setOpen] = useState(false);
  const [customize, setCustomize] = useState(false);
  const [draft, setDraft] = useState({});
  const regionRef = useRef(null);

  useEffect(() => {
    const show = () => {
      const current = getCookieConsent() || {};
      setDraft(Object.fromEntries(COOKIE_CATEGORIES.map((c) => [c, current[c] === true])));
      setCustomize(true);
      setOpen(true);
      setTimeout(() => regionRef.current?.focus(), 0);
    };
    window.addEventListener(OPEN_SETTINGS_EVENT, show);
    return () => window.removeEventListener(OPEN_SETTINGS_EVENT, show);
  }, []);

  if (consent && !open) return null;

  const choose = (choice) => {
    setCookieConsent(choice);
    setOpen(false);
    setCustomize(false);
  };
  const all = (value) => Object.fromEntries(COOKIE_CATEGORIES.map((c) => [c, value]));

  return (
    <section ref={regionRef} tabIndex={-1} className={`${styles.banner} d-print-none`} aria-labelledby="cookie-title">
      <h2 id="cookie-title" className="h6 mb-1">{t('cookies.title')}</h2>
      <p className="small mb-2">
        {t('cookies.body')} <Link to={legalPath('cookies')}>{t('cookies.learn_more')}</Link>
      </p>
      {customize && (
        <fieldset className="mb-2">
          <legend className="visually-hidden">{t('cookies.categories')}</legend>
          <Form.Check type="switch" id="cookie-necessary" checked disabled className="small"
            label={`${t('cookies.necessary')}: ${t('cookies.necessary_help')}`} />
          {COOKIE_CATEGORIES.map((category) => (
            <Form.Check key={category} type="switch" id={`cookie-${category}`} className="small"
              checked={draft[category] === true}
              onChange={(event) => setDraft({ ...draft, [category]: event.target.checked })}
              label={`${t(`cookies.${category}`)}: ${t(`cookies.${category}_help`)}`} />
          ))}
        </fieldset>
      )}
      <div className={styles.actions}>
        <Button size="sm" variant="primary" onClick={() => choose(all(false))}>{t('cookies.reject_all')}</Button>
        <Button size="sm" variant="primary" onClick={() => choose(all(true))}>{t('cookies.accept_all')}</Button>
        {customize
          ? <Button size="sm" variant="outline-primary" onClick={() => choose(draft)}>{t('cookies.save')}</Button>
          : <Button size="sm" variant="outline-primary" onClick={() => { setDraft(all(false)); setCustomize(true); }}>{t('cookies.customize')}</Button>}
      </div>
    </section>
  );
}
