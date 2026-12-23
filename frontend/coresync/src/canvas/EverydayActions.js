import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import EmptyState from '../components/common/EmptyState';
import Icon from '../components/common/Icon';
import { endedOn } from '../util/dates';
import ActionEditor from './ActionEditor';
import { ActionMenu, Schedule, useActionCommands } from './ActionItem';
import { RenewButton } from './EndedActions';
import styles from './GoalTree.module.css';

/**
 * A value's actions that belong to no goal (I-04.32): add, edit, pause, delete. `?edit=action[&repeat=weekly]` (the
 * report's "plan one weekly action") opens a new one at once.
 */
export default function EverydayActions({ value, actions, addAction, updateAction, renewAction, pauseAction, resumeAction, deleteAction }) {
  const { t } = useTranslation('canvas');
  const [searchParams, setSearchParams] = useSearchParams();
  const [editor, setEditor] = useState(() => (searchParams.get('edit') === 'action'
    ? { repeatRule: searchParams.get('repeat') === 'weekly' ? 'weekly' : undefined } : null));   // { action?, repeatRule? }
  useEffect(() => {
    if (searchParams.has('edit')) setSearchParams({}, { replace: true });   // a reload doesn't reopen it
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const { pausing, commands } = useActionCommands({ deleteAction, pauseAction, resumeAction });

  return (
    <section aria-labelledby="everyday-title" className={`${styles.card} ${styles.everyday}`}>
      <div className="d-flex flex-wrap align-items-center gap-2">
        <h2 id="everyday-title" className="h6 m-0 me-auto">{t('everyday.title')}</h2>
        <Button size="sm" variant="secondary" onClick={() => setEditor({})}>
          <Icon name="calendar-plus" className="me-1" />{t('goal.card.add_action')}
        </Button>
      </div>
      {actions.length ? (
        <ul className="list-unstyled m-0">
          {actions.map((action) => (
            <li key={action._id} className={styles.everydayItem}>
              <span className="d-flex align-items-start gap-1">
                <span>{action.summary}</span>
                <ActionMenu action={action} {...commands} onEdit={(item) => setEditor({ action: item })} />
              </span>
              <small className="text-muted d-block"><Schedule action={action} /></small>
              {endedOn(action) && renewAction && <RenewButton action={action} renewAction={renewAction} className="mb-1" />}
            </li>
          ))}
        </ul>
      ) : <EmptyState compact>{t('everyday.empty')}</EmptyState>}
      {pausing}
      {editor && (
        <ActionEditor value={value} type={editor.action?.type || 'min'} action={editor.action || null}
          initialRepeatRule={editor.repeatRule} setOpen={(open) => { if (!open) setEditor(null); }}
          addAction={addAction} updateAction={updateAction} />
      )}
    </section>
  );
}
