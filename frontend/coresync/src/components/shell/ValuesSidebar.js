import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Icon from '../common/Icon';
import { useTheme } from '../../theme/ThemeContext';
import { valueColorVars } from '../../theme/valuePalette';
import styles from './Shell.module.css';
import { useTranslation } from 'react-i18next';
import EmptyState from '../common/EmptyState';

export const SIDEBAR_KEY = 'coresync.sidebar';
/** Rail and expanded widths in px; CanvasRoute reserves this much of the canvas on desktop. */
export const SIDEBAR_WIDTH = { open: 240, closed: 56 };

export function readSidebarOpen() {
  try { return localStorage.getItem(SIDEBAR_KEY) !== 'closed'; } catch { return true; }
}

export function storeSidebarOpen(open) {
  try { localStorage.setItem(SIDEBAR_KEY, open ? 'open' : 'closed'); } catch { /* private mode: keep it in memory */ }
}

/** Goals of a value as a tree (roots first, sub-goals under their parent), each with its depth. */
export function goalOutline(goals, valueId) {
  const mine = goals.filter((goal) => goal.value_id === valueId);
  const ids = new Set(mine.map((goal) => goal._id));
  const out = [];
  const walk = (parentId, depth) => {
    mine.filter((goal) => (parentId ? goal.parent_goal_id === parentId : !goal.parent_goal_id || !ids.has(goal.parent_goal_id)))
      .forEach((goal) => { out.push({ goal, depth }); if (depth < 6) walk(goal._id, depth + 1); });
  };
  walk(null, 0);
  return out;
}

/**
 * Desktop left sidebar (I-04.02): the user's values as colour dots for quick switching. Collapses to a rail of
 * dots; the choice is remembered on this device. Hidden below the `lg` breakpoint (the tab bar takes over).
 * B-005: each value shows its goal count and expands (disclosure button) to its goals, sub-goals indented, each a
 * link to the goal page; the open goal is marked. The value you're on starts expanded.
 */
export default function ValuesSidebar({ values, goals = [], activeValueId, activeGoalId, open, onToggle }) {
  const { resolved: theme } = useTheme();
  const { t } = useTranslation('common');
  const [expanded, setExpanded] = useState(() => new Set(activeValueId ? [activeValueId] : []));
  useEffect(() => {
    if (activeValueId) setExpanded((prev) => (prev.has(activeValueId) ? prev : new Set([...prev, activeValueId])));
  }, [activeValueId]);
  const toggle = (id) => setExpanded((prev) => {
    const next = new Set(prev);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });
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
          const active = value._id === activeValueId;   // on a goal page its value stays marked (aria-current="true")
          const outline = goalOutline(goals, value._id);
          const count = outline.length;
          const isOpen = open && expanded.has(value._id);
          const listId = `sidebar-goals-${value._id}`;
          return (
            <li key={value._id} style={valueColorVars(value.color, theme)}>
              <div className={styles.sidebarRow}>
                <Link to={`/app/values/${value._id}`} className={`${styles.sidebarLink} ${active ? styles.sidebarLinkActive : ''}`}
                  aria-current={active ? (activeGoalId ? 'true' : 'page') : undefined}
                  title={open ? undefined : t('sidebar.rail_title', { title: value.title, count })}>
                  <span className={styles.dot} aria-hidden="true" />
                  <span className={open ? styles.sidebarLabel : 'visually-hidden'}>{value.title}</span>
                </Link>
                {open && <span className={styles.sidebarCount}>{t('sidebar.goals_count', { count })}</span>}
                {open && count > 0 && (
                  <button type="button" className={styles.sidebarDisclosure} aria-expanded={isOpen} aria-controls={listId}
                    aria-label={t(isOpen ? 'sidebar.hide_goals' : 'sidebar.show_goals', { title: value.title })}
                    onClick={() => toggle(value._id)}>
                    <Icon name={isOpen ? 'chevron-up' : 'chevron-down'} />
                  </button>
                )}
              </div>
              {isOpen && (
                <ul id={listId} className={styles.sidebarGoals}>
                  {outline.map(({ goal, depth }) => {
                    const current = goal._id === activeGoalId;
                    return (
                      <li key={goal._id}>
                        <Link to={`/app/goals/${goal._id}`} aria-current={current ? 'page' : undefined}
                          className={`${styles.sidebarGoal} ${current ? styles.sidebarLinkActive : ''}`}
                          style={{ paddingInlineStart: `calc(${depth} * var(--cs-space-3) + var(--cs-space-4))` }}>
                          {goal.achieved && <Icon name="check" className={styles.sidebarGoalDone} aria-hidden="true" />}
                          <span className={styles.sidebarLabel}>{goal.title}</span>
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              )}
            </li>
          );
        })}
      </ul>
      {open && !values.length && <EmptyState compact className={styles.sidebarEmpty}>{t('sidebar.empty')}</EmptyState>}
    </nav>
  );
}
