import { Link } from 'react-router-dom';
import Icon from '../common/Icon';
import { useTheme } from '../../theme/ThemeContext';
import { valueColorVars } from '../../theme/valuePalette';
import styles from './Shell.module.css';
import { useTranslation } from 'react-i18next';

export const SIDEBAR_KEY = 'coresync.sidebar';
/** Rail and expanded widths in px; CanvasRoute reserves this much of the canvas on desktop. */
export const SIDEBAR_WIDTH = { open: 240, closed: 56 };

export function readSidebarOpen() {
  try { return localStorage.getItem(SIDEBAR_KEY) !== 'closed'; } catch { return true; }
}

export function storeSidebarOpen(open) {
  try { localStorage.setItem(SIDEBAR_KEY, open ? 'open' : 'closed'); } catch { /* private mode: keep it in memory */ }
}

/**
 * Desktop left sidebar (I-04.02): the user's values as colour dots for quick switching. Collapses to a rail of
 * dots; the choice is remembered on this device. Hidden below the `lg` breakpoint (the tab bar takes over).
 */
export default function ValuesSidebar({ values, activeValueId, open, onToggle }) {
  const { resolved: theme } = useTheme();
  const { t } = useTranslation();
  const toggleLabel = open ? t('sidebar.collapse') : t('sidebar.expand');
  return (
    <nav id="values-sidebar" className={`${styles.sidebar} ${open ? styles.sidebarOpen : ''} d-none d-lg-flex d-print-none`} aria-label={t('sidebar.label')}>
      <button type="button" className={styles.sidebarToggle} onClick={() => onToggle(!open)}
        aria-expanded={open} aria-controls="values-sidebar-list" aria-label={toggleLabel} title={toggleLabel}>
        <Icon name={open ? 'sidebar-close' : 'sidebar-open'} />
      </button>
      {open && <h2 className={styles.sidebarHeading}>{t('sidebar.heading')}</h2>}
      <ul id="values-sidebar-list" className={styles.sidebarList}>
        {values.map((value) => {
          const active = value._id === activeValueId;
          return (
            <li key={value._id}>
              <Link to={`/app/values/${value._id}`} className={`${styles.sidebarLink} ${active ? styles.sidebarLinkActive : ''}`}
                aria-current={active ? 'page' : undefined} title={open ? undefined : value.title}
                style={valueColorVars(value.color, theme)}>
                <span className={styles.dot} aria-hidden="true" />
                <span className={open ? styles.sidebarLabel : 'visually-hidden'}>{value.title}</span>
              </Link>
            </li>
          );
        })}
      </ul>
      {open && !values.length && <p className={styles.sidebarEmpty}>{t('sidebar.empty')}</p>}
    </nav>
  );
}
