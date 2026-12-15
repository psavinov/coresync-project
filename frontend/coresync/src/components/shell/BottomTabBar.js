import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../common/Icon';
import { APP_NAV, useVisibleNav } from './navItems';
import { useSocialBadge } from '../../context/useSocialBadge';
import CountBadge from '../community/CountBadge';
import styles from './Shell.module.css';

/** Mobile bottom tab bar (I-04.02): Today · Values · Report · Profile, hidden from the `lg` breakpoint up. */
export default function BottomTabBar() {
  const { pathname } = useLocation();
  const { t } = useTranslation('common');
  const items = useVisibleNav(APP_NAV);
  const badge = useSocialBadge();
  return (
    <nav className={`${styles.tabBar} d-lg-none d-print-none`} aria-label={t('nav.app_sections')}>
      <ul className={styles.tabList}>
        {items.map((item) => {
          const active = item.match(pathname);
          return (
            <li key={item.key} className={styles.tabItem}>
              <Link to={item.to} className={`${styles.tab} position-relative ${active ? styles.tabActive : ''}`} aria-current={active ? 'page' : undefined}>
                <Icon name={item.icon} />
                <span className={styles.tabLabel}>{t(item.tabLabelKey || item.labelKey)}</span>
                {item.key === 'community' && (
                  <CountBadge count={badge.total} label={t('community.badge.total', { count: badge.total })}
                    className="position-absolute top-0 start-50 ms-2" />
                )}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
