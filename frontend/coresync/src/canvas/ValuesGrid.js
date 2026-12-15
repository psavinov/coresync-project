import { memo, useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Dropdown from 'react-bootstrap/Dropdown';
import Icon from '../components/common/Icon';
import ValueEditor from './ValueEditor';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';
import { getFollowThroughAPICall } from '../util/api/actionLog.api';
import { formatPercent } from '../util/numbers';
import styles from './ValuesGrid.module.css';
import { FLAGS, useFlag } from '../context/useFlag';
import EmptyState from '../components/common/EmptyState';
import Hint from '../hints/Hint';
import { useHints, useVisitCount } from '../hints/HintsProvider';
import PageHeader from '../components/layout/PageHeader';
import { useSortableGrid } from './useSortableGrid';

const MAX_IMPORTANCE = 5;

function ImportanceDots({ weight }) {
  const { t } = useTranslation('canvas');
  const filled = Math.max(0, Math.min(MAX_IMPORTANCE, Number(weight) || 0));
  return (
    <div className={styles.dots} role="img" aria-label={t('grid.importance', { value: filled, max: MAX_IMPORTANCE })}>
      {Array.from({ length: MAX_IMPORTANCE }, (_, i) => (
        <span key={i} className={`${styles.dot} ${i < filled ? styles.dotOn : ''}`} />
      ))}
    </div>
  );
}

function followThroughText(counts, t) {
  if (!counts || !counts.expected) return t('grid.follow_through_none');
  return t('grid.follow_through', { done: counts.done, expected: counts.expected,
    percent: formatPercent(counts.done / counts.expected) });
}

/** `ids` with the item at `from` moved to `to` (both clamped). */
export function moveId(ids, from, to) {
  const next = [...ids];
  const [item] = next.splice(from, 1);
  next.splice(Math.max(0, Math.min(to, next.length)), 0, item);
  return next;
}

const ValueGridCard = memo(function ValueGridCard({ value, index, count, goalsCount, followThrough, onEdit, onDelete, onMove,
  cardRef, handleProps, dragging, dragStyle }) {
  const { t } = useTranslation('canvas');
  const { resolved: theme } = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);   // B-011: lifts the open menu above the neighbouring cards
  return (
    // B-115: the grip handle drags the card (mouse, touch, pen) or moves it with the arrow keys; Move up / down in the
    // menu stays as the single-tap path (WCAG 2.5.7).
    <li ref={cardRef} className={`${styles.card} ${dragging ? styles.dragging : ''}`}
      style={{ ...valueColorVars(value.color, theme), ...dragStyle }}>
      <div className={styles.header}>
        {count > 1 && (
          <button type="button" className={`btn btn-link text-reset ${styles.handle}`} {...handleProps}
            aria-label={t('grid.drag', { title: value.title })} aria-describedby="values-drag-help" title={t('grid.drag_tip')}>
            <Icon name="grip" />
          </button>
        )}
        <h2 className={styles.title} title={value.title}>
          <Link className={styles.titleLink} to={`/app/values/${value._id}`}>{value.title}</Link>
        </h2>
        <Dropdown className={`${styles.menu} ${menuOpen ? styles.menuOpen : ''}`} align="end" onToggle={setMenuOpen}>
          <Dropdown.Toggle variant="link" size="sm" className="p-1 text-reset" bsPrefix="btn"
            aria-label={t('grid.menu', { title: value.title })}>
            <Icon name="more" />
          </Dropdown.Toggle>
          <Dropdown.Menu>
            <Dropdown.Item as={Link} to={`/app/values/${value._id}`}>{t('grid.open')}</Dropdown.Item>
            <Dropdown.Item as="button" onClick={() => onEdit(value)}>{t('value.card.edit')}</Dropdown.Item>
            {index > 0 && <Dropdown.Item as="button" onClick={() => onMove(index, index - 1)}>{t('grid.move_up')}</Dropdown.Item>}
            {index < count - 1 && <Dropdown.Item as="button" onClick={() => onMove(index, index + 1)}>{t('grid.move_down')}</Dropdown.Item>}
            <Dropdown.Item as="button" className="text-danger" onClick={() => onDelete(value)}>{t('value.card.delete')}</Dropdown.Item>
          </Dropdown.Menu>
        </Dropdown>
      </div>
      <ImportanceDots weight={value.weight} />
      <p className={styles.meta}>{t('value.card.goals', { count: goalsCount })}</p>
      <p className={styles.meta}>{followThroughText(followThrough, t)}</p>
    </li>
  );
});

/**
 * /app/values (I-04.07): every value as a card in a responsive grid (one column on phones), in the user's own order
 * (I-04.10; most important first until they reorder).
 * Cards show importance, goal count and this week's follow-through; the ⋯ menu is always visible (no hover-only
 * controls). Opening a card goes to the value's page.
 */
const ValuesGrid = memo(function ValuesGrid({ values, goals, updateValue, deleteValue, reorderValues, onAddValue }) {
  const { t } = useTranslation('canvas');
  const mapOn = useFlag(FLAGS.CANVAS_MAP, true) !== false;        // I-14.09
  const { profile } = useAuth();
  const toast = useToast();
  const [editing, setEditing] = useState(null);
  const [followThrough, setFollowThrough] = useState({});
  const [announcement, setAnnouncement] = useState('');
  const userId = profile?._id;
  const token = profile?.token;
  const valuesKey = values.map((v) => v._id).join(',');

  useEffect(() => {
    if (!userId || !valuesKey) return;
    getFollowThroughAPICall(userId, 7, token, (data) => setFollowThrough(data?.values || {}), () => setFollowThrough({}));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, valuesKey]);

  const { done: hintDone } = useHints();
  const valuesVisits = useVisitCount('values');

  const handleDelete = useCallback((value) => {
    deleteValue(userId, value._id, token, (response, undo) => toast.undoable(t('value.deleted', { title: value.title }), undo),
      (error) => toast.error(error, t('value.delete_failed')));
  }, [deleteValue, userId, token, toast, t]);

  // I-04.10: Move up / down in each card's menu (WCAG 2.5.7: no dragging needed); B-115: drag by the grip handle with
  // mouse, touch or pen, or the arrow keys on it. The new position is announced; the order is saved for the account.
  const move = useCallback((from, to) => {
    if (!reorderValues || from === to || to < 0 || to >= values.length) return;
    hintDone('values.reorder');   // DS-20: the tip retires once they reorder
    const ids = moveId(values.map((v) => v._id), from, to);
    const moved = values[from];
    reorderValues(userId, ids, token,
      () => setAnnouncement(t('grid.moved', { title: moved.title, position: to + 1, count: values.length })),
      (error) => toast.error(error, t('grid.move_failed')));
  }, [reorderValues, values, hintDone, userId, token, t, toast]);
  const sortable = useSortableGrid(values.map((v) => v._id), move);
  const byId = new Map(values.map((v, index) => [v._id, { value: v, index }]));

  // DS-15: page header with the one primary (desktop; phones use the floating +); the map link is secondary.
  const header = (
    <PageHeader centered title={t('common:nav.values')} purpose={t('common:page_purpose.values')}
      actions={values.length > 0 && (
        <>
          {mapOn && <Link className="btn btn-ghost btn-sm d-none d-lg-inline-flex" to="/app/map">{t('map.link')}</Link>}
          <Button variant="primary" size="sm" className="d-none d-lg-inline-flex" onClick={onAddValue}>
            <Icon name="plus" className="me-1" />{t('value.empty_cta')}
          </Button>
        </>
      )} />
  );

  if (!values.length) {
    return (
      <>
        {header}
        <EmptyState illustration="values"
          action={<Button variant="primary" onClick={onAddValue}><Icon name="plus" className="me-1" />{t('value.empty_cta')}</Button>}>
          {t('value.empty')}
        </EmptyState>
      </>
    );
  }

  return (
    <>
      {header}
      <Hint id="values.reorder" when={values.length >= 2 && valuesVisits >= 2} className="px-3" />
      <ul className={styles.grid} aria-label={t('value.count', { count: values.length })}>
        {sortable.order.map((id) => {
          const { value, index } = byId.get(id);
          return (
          <ValueGridCard key={value._id} value={value} index={index} count={values.length} onMove={move}
            cardRef={sortable.itemRef(id)} handleProps={sortable.handleProps(id, index)}
            dragging={sortable.dragging === id} dragStyle={sortable.dragStyle(id)}
            onEdit={setEditing} onDelete={handleDelete}
            goalsCount={goals.filter((goal) => goal.value_id === value._id).length}
            followThrough={followThrough[value._id]} />
          );
        })}
      </ul>
      <p id="values-drag-help" className="visually-hidden">{t('grid.drag_help')}</p>
      <p className="visually-hidden" aria-live="polite" role="status">{announcement}</p>
      {editing && (
        <ValueEditor setOpen={() => setEditing(null)} selectedValue={editing} updateValue={updateValue}
          currentValues={[]} setSelectedValue={() => {}} />
      )}
    </>
  );
});

export default ValuesGrid;
