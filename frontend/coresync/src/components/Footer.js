import { WHATS_NEW_PATH } from '../whatsnew';
import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router-dom';
import styles from './Footer.module.css';

/** Site footer on the public pages (I-04.23): the accessibility statement and the security policy. Not on /app or
 * /settings, where the canvas fills the screen. */
export default function Footer() {
  const { t } = useTranslation();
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
        </ul>
      </nav>
      <p className={styles.copy}>{t('footer.copyright', { year: new Date().getFullYear() })}</p>
    </footer>
  );
}
