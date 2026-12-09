import { WHATS_NEW_PATH } from '../whatsnew';
import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router-dom';
import { legalPath } from '../legal/pages';
import { openCookieSettings } from '../privacy/cookieConsent';
import styles from './Footer.module.css';

/** Site footer on the public pages (I-04.23): help, accessibility statement, security policy, legal documents and
 * cookie settings (SF-039). Not on /app or /settings, where the canvas fills the screen (Settings › Social & privacy links them). */
export default function Footer() {
  const { t } = useTranslation('common');
  const { pathname } = useLocation();
  if (/^\/(app|settings)(\/|$)/.test(pathname)) return null;
  return (
    <footer className={`${styles.footer} d-print-none`}>
      <nav aria-label={t('footer.label')}>
        <ul className={styles.links}>
          <li><Link to="/help">{t('footer.help')}</Link></li>
          <li><Link to={WHATS_NEW_PATH}>{t('footer.whats_new')}</Link></li>
          <li><Link to="/accessibility">{t('footer.accessibility')}</Link></li>
          <li><a href="/security.html">{t('footer.security')}</a></li>
          <li><Link to={legalPath('privacy')}>{t('footer.privacy')}</Link></li>
          <li><Link to={legalPath('terms')}>{t('footer.terms')}</Link></li>
          <li><Link to={legalPath('cookies')}>{t('footer.cookies')}</Link></li>
          <li><button type="button" className="btn btn-link p-0 align-baseline" onClick={openCookieSettings}>{t('footer.cookie_settings')}</button></li>
        </ul>
      </nav>
      <p className={styles.copy}>{t('footer.copyright', { year: new Date().getFullYear() })}</p>
    </footer>
  );
}
