import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import { legalPath } from '../legal/pages';
import { useDialogFocus } from './common/DialogShell';
import {
  COOKIE_CATEGORIES, OPEN_SETTINGS_EVENT, getCookieConsent, setCookieConsent, useCookieConsent,
} from '../privacy/cookieConsent';
import styles from './CookieConsent.module.css';

/**
 * Cookie notice and choice (SF-039, LSSI art. 22.2). Shown until the visitor chooses, and again from "Cookie
 * settings" in the footer or the cookie notice. Accept and Reject have equal weight; nothing optional is on by default
 * or before a choice. The first-visit notice is a non-modal region, so the page stays usable (and readable) while it's
 * open. B-043: "Cookie settings" asked for explicitly (footer, Settings › Social & privacy) opens the same choices as a
 * modal dialog above every other layer, so a dialog it was opened from can't cover it.
 */
export default function CookieConsent() {
  const { t } = useTranslation('common');
  const consent = useCookieConsent();
  const [open, setOpen] = useState(false);
  const [customize, setCustomize] = useState(false);
  const [asDialog, setAsDialog] = useState(false);
  const [draft, setDraft] = useState({});
  const regionRef = useRef(null);

  useEffect(() => {
    const show = () => {
      const current = getCookieConsent() || {};
      setDraft(Object.fromEntries(COOKIE_CATEGORIES.map((c) => [c, current[c] === true])));
      setCustomize(true);
      setAsDialog(true);
      setOpen(true);
    };
    window.addEventListener(OPEN_SETTINGS_EVENT, show);
    return () => window.removeEventListener(OPEN_SETTINGS_EVENT, show);
  }, []);

  const showBanner = !(consent && !open) && !asDialog;
  // DI-007: while the non-modal notice is up, publish its footprint so pages pad their bottom by it (base.css, canvas)
  // and the floating "+" sits above it; nothing on the page stays unreachable underneath.
  useEffect(() => {
    const root = document.documentElement;
    const el = regionRef.current;
    if (!showBanner || !el) { root.style.removeProperty('--cs-cookie-space'); return undefined; }
    // The notice's height plus its gap below and above (2 × --cs-space-3); the tab bar is reserved separately.
    const update = () => root.style.setProperty('--cs-cookie-space', `${Math.ceil(el.offsetHeight) + 24}px`);
    update();
    const observer = typeof ResizeObserver === 'function' ? new ResizeObserver(update) : null;
    observer?.observe(el);
    window.addEventListener('resize', update);
    return () => {
      observer?.disconnect();
      window.removeEventListener('resize', update);
      root.style.removeProperty('--cs-cookie-space');
    };
  }, [showBanner, customize]);

  if (consent && !open) return null;

  const choose = (choice) => {
    setCookieConsent(choice);
    setOpen(false);
    setCustomize(false);
    setAsDialog(false);
  };
  const close = () => { setOpen(false); setCustomize(false); setAsDialog(false); };
  const all = (value) => Object.fromEntries(COOKIE_CATEGORIES.map((c) => [c, value]));

  const content = (
    <>
      <h2 id="cookie-title" className="h6 mb-1">{t('cookies.title')}</h2>
      <p className="small mb-2">
        {t('cookies.body')} <Link to={legalPath('cookies')}>{t('cookies.learn_more')}</Link>
      </p>
      {customize && (
        <fieldset className="mb-2">
          <legend className="visually-hidden">{t('cookies.categories')}</legend>
          <Form.Check type="checkbox" id="cookie-necessary" checked disabled className="small"
            label={`${t('cookies.necessary')}: ${t('cookies.necessary_help')}`} />
          {COOKIE_CATEGORIES.map((category) => (
            <Form.Check key={category} type="checkbox" id={`cookie-${category}`} className="small"
              checked={draft[category] === true}
              onChange={(event) => setDraft({ ...draft, [category]: event.target.checked })}
              label={`${t(`cookies.${category}`)}: ${t(`cookies.${category}_help`)}`} />
          ))}
        </fieldset>
      )}
      <div className={styles.actions}>
        <Button size="sm" variant="primary" onClick={() => choose(all(false))}>{t('cookies.reject_all')}</Button>
        <Button size="sm" variant="primary" onClick={() => choose(all(true))}>{t('cookies.accept_all')}</Button>
        {/* B-065: same weight for all three choices (no nudge towards any of them) */}
        {customize
          ? <Button size="sm" variant="primary" onClick={() => choose(draft)}>{t('cookies.save')}</Button>
          : <Button size="sm" variant="primary" onClick={() => { setDraft(all(false)); setCustomize(true); }}>{t('cookies.customize')}</Button>}
      </div>
    </>
  );

  if (asDialog) return <CookieDialog onClose={close}>{content}</CookieDialog>;
  return (
    <section ref={regionRef} tabIndex={-1} className={`${styles.banner} d-print-none`} aria-labelledby="cookie-title">
      {content}
    </section>
  );
}

/** B-043: the explicit "Cookie settings" view: a modal dialog over everything (Escape / backdrop close it unchanged). */
function CookieDialog({ onClose, children }) {
  const { ref, onKeyDown } = useDialogFocus(onClose);
  return createPortal(
    <div className={`${styles.layer} d-print-none`}>
      <div className={styles.backdrop} aria-hidden="true" onClick={onClose} />
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
      <div ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby="cookie-title"
        className={`${styles.banner} ${styles.dialog}`} onKeyDown={onKeyDown}>
        {children}
      </div>
    </div>,
    document.body,
  );
}
