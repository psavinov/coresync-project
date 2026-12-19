import { WHATS_NEW_PATH } from '../whatsnew';
import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router-dom';
import { legalPath } from '../legal/pages';
import { LEGAL_ENTITY } from '../legal/entity';
import { openCookieSettings } from '../privacy/cookieConsent';
import styles from './Footer.module.css';

// "Cookie settings" is a button (it opens a panel) that looks like the footer links next to it (B-065).
const LINK_LOOK = { font: 'inherit', color: 'var(--cs-primary)', verticalAlign: 'baseline' };

/** Site footer on the public pages (I-04.23): help, accessibility statement, security policy, legal documents and
 * cookie settings (SF-039). Not on /app or /settings, where the canvas fills the screen (Settings › Social & privacy links them). */
// BR-04: the build testers are on, so a report can name it. Unset in dev and visual tests: nothing is shown.
const RELEASE = import.meta.env.VITE_RELEASE && import.meta.env.VITE_RELEASE !== 'local' ? import.meta.env.VITE_RELEASE : null;

export default function Footer() {
  const { t } = useTranslation('common');
  const { pathname } = useLocation();
  if (/^\/(app|settings)(\/|$)/.test(pathname)) return null;
  return (
    <footer className={`${styles.footer} d-print-none`}>
      {/* B-065: the page's container inset; utilities and an inline style only, the CSS budget is full */}
      <div className="container d-flex flex-wrap align-items-center justify-content-between gap-2">
        <nav aria-label={t('footer.label')}>
          <ul className={styles.links}>
            <li><Link to="/help">{t('footer.help')}</Link></li>
            <li><Link to={WHATS_NEW_PATH}>{t('footer.whats_new')}</Link></li>
            <li><Link to="/accessibility">{t('footer.accessibility')}</Link></li>
            <li><a href="/security.html">{t('footer.security')}</a></li>
            <li><Link to={legalPath('privacy')}>{t('footer.privacy')}</Link></li>
            <li><Link to={legalPath('terms')}>{t('footer.terms')}</Link></li>
            <li><Link to={legalPath('cookies')}>{t('footer.cookies')}</Link></li>
            <li><button type="button" className="btn btn-link p-0 border-0 align-baseline text-decoration-none" style={LINK_LOOK}
              onClick={openCookieSettings}>{t('footer.cookie_settings')}</button></li>
            <li><a href="/third-party-notices.txt">{t('footer.licences')}</a></li>
          </ul>
        </nav>
        <p className={styles.copy}>
          {t('footer.copyright', { year: new Date().getFullYear(), owner: LEGAL_ENTITY.name })}
          {RELEASE && <span>{' '}{t('footer.version', { version: RELEASE })}</span>}
        </p>
      </div>
    </footer>
  );
}
