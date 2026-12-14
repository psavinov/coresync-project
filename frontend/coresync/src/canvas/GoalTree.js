import { memo, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Icon from '../components/common/Icon';
import { toDate } from '../util/dates';
import styles from './GoalTree.module.css';
import EmptyState from '../components/common/EmptyState';
import PageHeader from '../components/layout/PageHeader';

const STATUS_ICON = { achieved: 'check', overdue: 'warning', on_track: 'flag' };

/** achieved · overdue (deadline before today) · on_track. */
export function goalStatus(goal, today = new Date()) {
  if (goal.achieved) return 'achieved';
  const deadline = toDate(goal.deadline);
  const startOfToday = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  return deadline && deadline < startOfToday ? 'overdue' : 'on_track';
}

function StatusChip({ status }) {
  const { t } = useTranslation('canvas');
  return (
    <span className={`${styles.chip} ${styles[status] || ''}`}>
      <Icon name={STATUS_ICON[status]} aria-hidden="true" />{t(`tree.status.${status}`)}
    </span>
  );
}

function GoalNode({ goal, childrenOf, expanded, onToggle, actionsCount }) {
  const { t } = useTranslation('canvas');
  const kids = childrenOf(goal._id);
  const open = expanded.has(goal._id);
  const listId = `goal-children-${goal._id}`;
  return (
    <li>
      <div className={styles.row}>
        {kids.length ? (
          <button type="button" className={styles.toggle} aria-expanded={open} aria-controls={listId}
            aria-label={t(open ? 'tree.collapse' : 'tree.expand', { title: goal.title })} onClick={() => onToggle(goal._id)}>
            <Icon name={open ? 'chevron-up' : 'chevron-down'} />
          </button>
        ) : <span className={styles.spacer} />}
        <Link className={styles.title} to={`/app/goals/${goal._id}`}>{goal.title}</Link>
        <span className="text-muted small">{t('tree.actions', { count: actionsCount(goal._id) })}</span>
        <StatusChip status={goalStatus(goal)} />
      </div>
      {kids.length > 0 && open && (
        <ul id={listId} className={styles.children}>
          {kids.map((child) => (
            <GoalNode key={child._id} goal={child} childrenOf={childrenOf} expanded={expanded} onToggle={onToggle}
              actionsCount={actionsCount} />
          ))}
        </ul>
      )}
    </li>
  );
}

/**
 * /app/values/:valueId (I-04.08): the value's goals as an indented tree. Sub-goals are behind disclosure buttons
 * (aria-expanded; Enter/Space toggle, so every node works from the keyboard); each row links to the goal page and
 * shows a status chip (icon + text, never colour alone). "Hide achieved goals" filters the whole tree.
 */
const GoalTree = memo(function GoalTree({ value, goals, actions, onAddGoal }) {
  const { t } = useTranslation('canvas');
  const [hideAchieved, setHideAchieved] = useState(false);
  const [expanded, setExpanded] = useState(() => new Set(goals.map((goal) => goal._id)));
  const visible = useMemo(() => goals.filter((goal) => !hideAchieved || !goal.achieved), [goals, hideAchieved]);
  const ids = useMemo(() => new Set(visible.map((goal) => goal._id)), [visible]);
  const roots = visible.filter((goal) => !goal.parent_goal_id || !ids.has(goal.parent_goal_id));
  const childrenOf = (id) => visible.filter((goal) => goal.parent_goal_id === id);
  const actionsCount = (id) => actions.filter((action) => action.goal_id === id).length;
  const toggle = (id) => setExpanded((prev) => {
    const next = new Set(prev);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });
  const parents = visible.filter((goal) => childrenOf(goal._id).length);

  return (
    <section aria-label={t('tree.title', { title: value.title })} className={styles.page}>
      {/* B-006 / DS-15: the page header (value, goal count, the one primary) clearly apart from the goals card below */}
      <PageHeader title={value.title} purpose={t('goal.count', { count: goals.length })}
        back={{ to: '/app/values', label: t('common:nav.values') }}
        actions={(
          <>
            {parents.length > 0 && (
              <>
                <Button size="sm" variant="ghost" onClick={() => setExpanded(new Set(goals.map((g) => g._id)))}>{t('tree.expand_all')}</Button>
                <Button size="sm" variant="ghost" onClick={() => setExpanded(new Set())}>{t('tree.collapse_all')}</Button>
              </>
            )}
            <Button size="sm" variant="primary" className="d-none d-lg-inline-flex" onClick={onAddGoal}>
              <Icon name="plus" className="me-1" />{t('tree.add_goal')}
            </Button>
          </>
        )} />
      <div className={styles.card}>
      <Form.Check type="switch" id="hide-achieved-switch" className={styles.filter} checked={hideAchieved}
        label={t('goal.hide_achieved')} onChange={(event) => setHideAchieved(event.target.checked)} />
      {roots.length ? (
        <ul className={styles.tree}>
          {roots.map((goal) => (
            <GoalNode key={goal._id} goal={goal} childrenOf={childrenOf} expanded={expanded} onToggle={toggle}
              actionsCount={actionsCount} />
          ))}
        </ul>
      ) : (
        // The toolbar's "Add goal" is the one action (DS-13), so the empty state doesn't repeat it.
        <EmptyState illustration={goals.length ? undefined : 'goals'} compact={goals.length > 0}>
          {goals.length ? t('tree.all_hidden') : t('goal.empty')}
        </EmptyState>
      )}
      </div>
    </section>
  );
});

export default GoalTree;
