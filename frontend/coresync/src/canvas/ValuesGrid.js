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

const ValueGridCard = memo(function ValueGridCard({ value, goalsCount, followThrough, onEdit, onDelete }) {
  const { t } = useTranslation('canvas');
  const { resolved: theme } = useTheme();
  return (
    <li className={styles.card} style={valueColorVars(value.color, theme)}>
      <div className={styles.header}>
        <h2 className={styles.title} title={value.title}>
          <Link className={styles.titleLink} to={`/app/values/${value._id}`}>{value.title}</Link>
        </h2>
        <Dropdown className={styles.menu} align="end">
          <Dropdown.Toggle variant="link" size="sm" className="p-1 text-reset" bsPrefix="btn"
            aria-label={t('grid.menu', { title: value.title })}>
            <Icon name="more" />
          </Dropdown.Toggle>
          <Dropdown.Menu>
            <Dropdown.Item as={Link} to={`/app/values/${value._id}`}>{t('grid.open')}</Dropdown.Item>
            <Dropdown.Item as="button" onClick={() => onEdit(value)}>{t('value.card.edit')}</Dropdown.Item>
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
 * /app/values (I-04.07): every value as a card in a responsive grid (one column on phones), sorted by importance.
 * Cards show importance, goal count and this week's follow-through; the ⋯ menu is always visible (no hover-only
 * controls). Opening a card goes to the value's page.
 */
const ValuesGrid = memo(function ValuesGrid({ values, goals, updateValue, deleteValue, onAddValue }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const [editing, setEditing] = useState(null);
  const [followThrough, setFollowThrough] = useState({});
  const userId = profile?._id;
  const token = profile?.token;
  const valuesKey = values.map((v) => v._id).join(',');

  useEffect(() => {
    if (!userId || !valuesKey) return;
    getFollowThroughAPICall(userId, 7, token, (data) => setFollowThrough(data?.values || {}), () => setFollowThrough({}));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, valuesKey]);

  const handleDelete = useCallback((value) => {
    deleteValue(userId, value._id, token, (response, undo) => toast.undoable(t('value.deleted', { title: value.title }), undo),
      (error) => toast.error(error, t('value.delete_failed')));
  }, [deleteValue, userId, token, toast, t]);

  if (!values.length) {
    return (
      <div className={styles.empty}>
        <p>{t('value.empty')}</p>
        <Button variant="primary" onClick={onAddValue}><Icon name="plus" className="me-1" />{t('value.empty_cta')}</Button>
      </div>
    );
  }

  return (
    <>
      <div className="d-flex justify-content-end px-3 pt-3">
        <Button variant="primary" size="sm" onClick={onAddValue}><Icon name="plus" className="me-1" />{t('value.empty_cta')}</Button>
      </div>
      <ul className={styles.grid} aria-label={t('value.count', { count: values.length })}>
        {values.map((value) => (
          <ValueGridCard key={value._id} value={value} onEdit={setEditing} onDelete={handleDelete}
            goalsCount={goals.filter((goal) => goal.value_id === value._id).length}
            followThrough={followThrough[value._id]} />
        ))}
      </ul>
      {editing && (
        <ValueEditor setOpen={() => setEditing(null)} selectedValue={editing} updateValue={updateValue}
          currentValues={[]} setSelectedValue={() => {}} />
      )}
    </>
  );
});

export default ValuesGrid;
