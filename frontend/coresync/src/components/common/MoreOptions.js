import { useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import Icon from './Icon';
import styles from './EditorSurface.module.css';

const KEY = 'coresync.moreOptions';

function readOpen(key) {
  try { return !!JSON.parse(localStorage.getItem(KEY) || '{}')[key]; } catch { return false; }
}

function storeOpen(key, open) {
  try {
    const all = JSON.parse(localStorage.getItem(KEY) || '{}');
    if (open) all[key] = true; else delete all[key];
    localStorage.setItem(KEY, JSON.stringify(all));
  } catch { /* private mode: the choice just isn't remembered */ }
}

/** `[open, setOpen(open, remember = true)]` for a disclosure that stays as the user left it on this device. */
export function useRememberedOpen(name) {
  const { profile } = useAuth() || {};
  const key = `${profile?._id || 'anon'}:${name}`;
  const [open, setState] = useState(() => readOpen(key));
  const setOpen = (next, remember = true) => { setState(next); if (remember) storeOpen(key, next); };
  return [open, setOpen];
}

/**
 * "More options" in editors (DS-23, progressive disclosure): optional fields collapsed under a full-width,
 * touch-sized toggle. Open/closed is remembered per user and editor on this device. `summary` names what's inside
 * and its current values, so nothing hidden is a surprise; `forceOpen` (e.g. a field error inside) opens it.
 */
export default function MoreOptions({ name, summary, forceOpen = false, children }) {
  const { t } = useTranslation('common');
  const [open, setOpen] = useRememberedOpen(name);
  const id = useId();
  const shown = open || forceOpen;
  const toggle = () => setOpen(!shown);
  return (
    <div className={styles.more}>
      <button type="button" className={styles.moreToggle} aria-expanded={shown} aria-controls={id} onClick={toggle}>
        <span className={styles.moreLabel}>{shown ? t('more_options.hide') : t('more_options.show')}</span>
        {summary && !shown && <span className={styles.moreSummary}>{summary}</span>}
        <Icon name={shown ? 'chevron-up' : 'chevron-down'} className="ms-auto" />
      </button>
      <div id={id} hidden={!shown} className={styles.moreBody}>{children}</div>
    </div>
  );
}
