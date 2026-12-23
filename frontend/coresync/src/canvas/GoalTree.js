import { memo, useCallback, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Icon from '../components/common/Icon';
import { toDate } from '../util/dates';
import styles from './GoalTree.module.css';
import EmptyState from '../components/common/EmptyState';
import PageHeader from '../components/layout/PageHeader';
import { useAuth } from '../context/AuthContext';
import { compareGoals } from '../context/CanvasContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { useSortableGrid } from './useSortableGrid';
import { moveId } from './ValuesGrid';
import EverydayActions from './EverydayActions';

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

/**
 * B-115: `fullIds` (every active sibling, hidden achieved ones included: the API wants the whole group) after moving
 * the visible item at `from` to `to`; hidden siblings keep their slots.
 */
export function reorderWithHidden(fullIds, visibleIds, from, to) {
  const moved = moveId(visibleIds, from, to);
  const visible = new Set(visibleIds);
  let next = 0;
  return fullIds.map((id) => (visible.has(id) ? moved[next++] : id));
}

/** One group of sibling goals (top level, or one goal's sub-goals), sortable by the grip handle or the arrow keys. */
function GoalList({ goals, siblingsOf, tree, id, className }) {
  const ids = goals.map((goal) => goal._id);
  const onMove = useCallback((from, to) => tree.move(goals, from, to), [tree, goals]);
  const sortable = useSortableGrid(ids, onMove);
  const byId = new Map(goals.map((goal, index) => [goal._id, { goal, index }]));
  return (
    <ul id={id} className={className}>
      {sortable.order.map((goalId) => {
        const { goal, index } = byId.get(goalId);
        return (
          <GoalNode key={goal._id} goal={goal} siblingsOf={siblingsOf} tree={tree} canMove={goals.length > 1}
            cardRef={sortable.itemRef(goal._id)} handleProps={sortable.handleProps(goal._id, index)}
            dragging={sortable.dragging === goal._id} dragStyle={sortable.dragStyle(goal._id)} />
        );
      })}
    </ul>
  );
}

function GoalNode({ goal, siblingsOf, tree, canMove, cardRef, handleProps, dragging, dragStyle }) {
  const { t } = useTranslation('canvas');
  const kids = siblingsOf(goal._id);
  const open = tree.expanded.has(goal._id);
  const listId = `goal-children-${goal._id}`;
  return (
    <li ref={cardRef} className={`${styles.node} ${dragging ? styles.dragging : ''}`} style={dragStyle}>
      <div className={styles.row}>
        {canMove ? (
          <button type="button" className={`btn btn-link text-reset ${styles.handle}`} {...handleProps}
            aria-label={t('tree.drag', { title: goal.title })} aria-describedby="goals-drag-help" title={t('grid.drag_tip')}>
            <Icon name="grip" />
          </button>
        ) : <span className={styles.handleSpacer} />}
        {kids.length ? (
          <button type="button" className={styles.toggle} aria-expanded={open} aria-controls={listId}
            aria-label={t(open ? 'tree.collapse' : 'tree.expand', { title: goal.title })} onClick={() => tree.toggle(goal._id)}>
            <Icon name={open ? 'chevron-up' : 'chevron-down'} />
          </button>
        ) : <span className={styles.spacer} />}
        <Link className={styles.title} to={`/app/goals/${goal._id}`}>{goal.title}</Link>
        <span className="text-muted small">{t('tree.actions', { count: tree.actionsCount(goal._id) })}</span>
        <StatusChip status={goalStatus(goal)} />
      </div>
      {kids.length > 0 && open && (
        <GoalList id={listId} className={styles.children} goals={kids} siblingsOf={siblingsOf} tree={tree} />
      )}
    </li>
  );
}

/**
 * /app/values/:valueId (I-04.08): the value's goals as an indented tree. Sub-goals are behind disclosure buttons
 * (aria-expanded; Enter/Space toggle, so every node works from the keyboard); each row links to the goal page and
 * shows a status chip (icon + text, never colour alone). "Hide achieved goals" filters the whole tree. Under it: the value's everyday actions, which have no goal (I-04.32).
 */
const GoalTree = memo(function GoalTree({ value, goals, actions, onAddGoal, reorderGoals, ...actionCalls }) {
  const { t } = useTranslation('canvas');
  const [hideAchieved, setHideAchieved] = useState(false);
  const [expanded, setExpanded] = useState(() => new Set(goals.map((goal) => goal._id)));
  const visible = useMemo(() => goals.filter((goal) => !hideAchieved || !goal.achieved), [goals, hideAchieved]);
  const ids = useMemo(() => new Set(visible.map((goal) => goal._id)), [visible]);
  const { profile } = useAuth() || {};   // rendered without the provider in isolation (tests, gallery)
  const toast = useToast();
  const [announcement, setAnnouncement] = useState('');
  // B-115: siblings in the user's own order (position), the tree's top level being the goals without a shown parent.
  const roots = visible.filter((goal) => !goal.parent_goal_id || !ids.has(goal.parent_goal_id)).sort(compareGoals);
  const childrenOf = (id) => visible.filter((goal) => goal.parent_goal_id === id).sort(compareGoals);
  const actionsCount = (id) => actions.filter((action) => action.goal_id === id).length;
  const toggle = (id) => setExpanded((prev) => {
    const next = new Set(prev);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });
  const parents = visible.filter((goal) => childrenOf(goal._id).length);
  // Moves within one sibling group; the API gets the whole group (achieved goals hidden by the filter included).
  const move = (siblings, from, to) => {
    if (!reorderGoals || from === to || to < 0 || to >= siblings.length) return;
    const goal = siblings[from];
    const parentId = goal.parent_goal_id || null;
    const fullIds = goals.filter((g) => (g.parent_goal_id || null) === parentId).sort(compareGoals).map((g) => g._id);
    const order = { valueId: value._id, parentId, ids: reorderWithHidden(fullIds, siblings.map((g) => g._id), from, to) };
    reorderGoals(profile?._id, order, profile?.token,
      () => setAnnouncement(t('grid.moved', { title: goal.title, position: to + 1, count: siblings.length })),
      (error) => toast.error(error, t('tree.move_failed')));
  };
  const tree = { expanded, toggle, actionsCount, move };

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
        <GoalList className={styles.tree} goals={roots} siblingsOf={childrenOf} tree={tree} />
      ) : (
        // The toolbar's "Add goal" is the one action (DS-13), so the empty state doesn't repeat it.
        <EmptyState illustration={goals.length ? undefined : 'goals'} compact={goals.length > 0}>
          {goals.length ? t('tree.all_hidden') : t('goal.empty')}
        </EmptyState>
      )}
      </div>
      {actionCalls.addAction && (
        <EverydayActions value={value} actions={actions.filter((action) => !action.goal_id)} {...actionCalls} />
      )}
      <p id="goals-drag-help" className="visually-hidden">{t('tree.drag_help')}</p>
      <p className="visually-hidden" aria-live="polite" role="status">{announcement}</p>
    </section>
  );
});

export default GoalTree;
