import { memo, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Dropdown from 'react-bootstrap/Dropdown';
import { differenceInCalendarDays, subDays } from 'date-fns';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useConfirm, useToast } from '../components/feedback/FeedbackProvider';
import { getActionLogsAPICall } from '../util/api/actionLog.api';
import { actionTimes, endedOn, formatDisplayDate, formatDisplayDateTime, formatIsoDay, openPause, toDate } from '../util/dates';
import { setNotificationModeAPICall } from '../util/api/notification.api';
import ActionEditor from './ActionEditor';
import { normalizeRepeatRule } from './repeatRules';
import GoalEditor from './GoalEditor';
import { RenewButton } from './EndedActions';
import PauseDialog, { pauseText } from './PauseForm';
import { LevelSuggestions, groupByLevel, useActionSuggestions } from './ActionSuggestions';
import UpgradePrompt from '../components/common/UpgradePrompt';
import { useEntitlement } from '../context/useEntitlement';
import styles from './GoalDetail.module.css';
import TargetBar from '../components/progress/TargetBar';
import PageHeader from '../components/layout/PageHeader';

export const LEVELS = ['min', 'mid', 'max'];
const WEEKS = 4;
const DOT = ' \u00b7 ';

/** "due_in" / "due_today" / "overdue" / "none" with the day count, for the countdown. */
export function deadlineState(deadline, today = new Date()) {
  const date = toDate(deadline);
  if (!date) return { key: 'none', days: 0 };
  const days = differenceInCalendarDays(date, today);
  if (days > 0) return { key: 'due_in', days };
  if (days === 0) return { key: 'due_today', days };
  return { key: 'overdue', days: -days };
}

/**
 * The editor a deep link asks for (I-02.11, the report's Fix buttons): `?edit=deadline` / `?edit=targets` open the
 * goal editor on its details / targets tab, `?edit=action&level=min|mid|max` a new action for that level
 * (`&repeat=weekly`: pre-set to repeat weekly, RP-04's "plan one weekly action").
 */
export function editorFromSearch(params) {
  const edit = params.get('edit');
  if (edit === 'deadline') return { kind: 'goal', section: 'details' };
  if (edit === 'targets') return { kind: 'goal', section: 'measurements' };
  if (edit === 'action') {
    const editor = { kind: 'action', type: LEVELS.includes(params.get('level')) ? params.get('level') : 'min' };
    return params.get('repeat') === 'weekly' ? { ...editor, repeatRule: 'weekly' } : editor;
  }
  return null;
}

/** Clicking the top reached step steps back down one level; any other step becomes the reached level. */
export function nextReached(current, level) {
  if (current === level) {
    const index = LEVELS.indexOf(level);
    return index > 0 ? LEVELS[index - 1] : null;
  }
  return level;
}

/** Done check-ins per rolling 7-day week, oldest first, for the last WEEKS weeks ending today. */
export function weeklyDone(logs, actionId, today = new Date()) {
  const counts = Array(WEEKS).fill(0);
  for (const log of logs) {
    if (log.action_id !== actionId || log.status !== 'done') continue;
    const ago = differenceInCalendarDays(today, toDate(log.occurrence_date));
    const week = Math.floor(ago / 7);
    if (ago >= 0 && week < WEEKS) counts[WEEKS - 1 - week] += 1;
  }
  return counts;
}

function Schedule({ action }) {
  const { t } = useTranslation('canvas');
  const paused = openPause(action.pauses);
  if (!action.repeat) return <>{[formatDisplayDateTime(action.start_date), paused && pauseText(t, paused)].filter(Boolean).join(DOT)}</>;
  const ended = endedOn(action);       // I-04.28
  const parts = [t(`action.repeat.${normalizeRepeatRule(action.repeat_rule)}`), actionTimes(action),   // B-069
    ended ? t('ended.on', { date: formatDisplayDate(ended) }) : paused && pauseText(t, paused)];
  return <>{parts.filter(Boolean).join(DOT)}</>;
}

/** Per-action menu: edit, delete (with Undo), skip today's reminder, pause / resume (I-04.30). */
function ActionMenu({ action, onEdit, onDelete, onSkipReminder, onPause, onResume, onMove }) {
  const { t } = useTranslation('canvas');
  return (
    <Dropdown align="end" className="d-inline-block ms-auto">
      <Dropdown.Toggle variant="ghost" size="sm" aria-label={t('detail.action_menu', { summary: action.summary })}>
        <Icon name="more" />
      </Dropdown.Toggle>
      <Dropdown.Menu>
        <Dropdown.Item as="button" onClick={() => onEdit(action)}>{t('common:action.edit')}</Dropdown.Item>
        {LEVELS.filter((level) => level !== action.type).map((level) => (
          <Dropdown.Item key={level} as="button" onClick={() => onMove(action, level)}>
            {t('detail.move_to', { level: t(`target.${level}`) })}
          </Dropdown.Item>
        ))}
        {action.notify && <Dropdown.Item as="button" onClick={() => onSkipReminder(action)}>{t('reminder.pause')}</Dropdown.Item>}
        {openPause(action.pauses)
          ? <Dropdown.Item as="button" onClick={() => onResume(action)}>{t('pause.resume')}</Dropdown.Item>
          : action.repeat && !endedOn(action) && <Dropdown.Item as="button" onClick={() => onPause(action)}>{t('pause.action')}</Dropdown.Item>}
        <Dropdown.Item as="button" className="text-danger" onClick={() => onDelete(action)}>{t('common:action.delete')}</Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}

/**
 * Top of /app/goals/:goalId (I-04.09): the targets ladder (Minimum → Target → Stretch, stored as `goal.reached`),
 * a deadline countdown, and each level's actions with their schedule and the last 4 weeks of check-ins.
 * I-04.27 moved the legacy goal card's editing here: edit / achieve / delete the goal, add sub-goals, and add, edit,
 * delete or pause each level's actions. One editor surface at a time (I-04.11).
 */
const GoalDetail = memo(function GoalDetail({
  goal, value, goals = [], actions, updateGoal, addGoal, deleteGoal, addAction, updateAction, renewAction, pauseAction, resumeAction, deleteAction,
  reloadGoals = () => {}, addActions = null,
}) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  // { kind: 'goal' | 'sub', section? } or { kind: 'action', type, action? }; a deep link may open one at once.
  const [editor, setEditor] = useState(() => editorFromSearch(searchParams));
  useEffect(() => {
    if (searchParams.has('edit')) setSearchParams({}, { replace: true });   // a reload doesn't reopen it
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const subGoals = goals.filter((item) => item.parent_goal_id === goal._id);
  const [logs, setLogs] = useState([]);
  const [saving, setSaving] = useState(false);
  const userId = profile?._id;
  const token = profile?.token;
  const reachedIndex = LEVELS.indexOf(goal.reached || '');
  const deadline = deadlineState(goal.deadline);
  const actionIds = useMemo(() => actions.map((a) => a._id).join(','), [actions]);
  // I-03.13: action ideas for this goal, grouped by rung.
  const [ideas, setIdeas] = useActionSuggestions(addActions ? goal._id : null);
  const ideasByLevel = useMemo(() => groupByLevel(ideas || []), [ideas]);
  // B-059: on a plan without action ideas, say where they are instead of leaving them out silently.
  const ideasLocked = useEntitlement('suggestions.actions') === false;
  const removeIdeas = (gone) => {
    const ids = new Set(gone.map((item) => item.id));
    setIdeas((list) => (list || []).filter((item) => !ids.has(item.id)));
  };

  useEffect(() => {
    if (!userId || !actionIds) return;
    const today = new Date();
    getActionLogsAPICall(userId, formatIsoDay(subDays(today, WEEKS * 7 - 1)), formatIsoDay(today), token,
      (data) => setLogs(Array.isArray(data) ? data : []), () => setLogs([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, actionIds]);

  const climb = (level) => {
    setSaving(true);
    updateGoal(userId, goal._id, { reached: nextReached(goal.reached || null, level) }, token,
      () => setSaving(false),
      (error) => { setSaving(false); toast.error(error, t('goal.update_failed')); });
  };

  const toggleAchieved = async () => {
    const state = goal.achieved ? t('goal.cascade.state_not_achieved') : t('goal.cascade.state_achieved');
    // Not destructive: "Only this goal" (or closing the dialog) still updates this goal, just not its sub-goals.
    const updateChildren = subGoals.length > 0 && await confirm({
      title: t('goal.cascade.title', { state }),
      message: t('goal.cascade.body', { title: goal.title, state }),
      confirmLabel: t('goal.cascade.all'),
      cancelLabel: t('goal.cascade.only_this'),
    });
    updateGoal(userId, goal._id, { achieved: !goal.achieved, update_children: updateChildren }, token,
      () => { if (updateChildren) reloadGoals(); },
      (error) => toast.error(error, t('goal.update_failed')));
  };

  // Soft delete with Undo (I-04.06): sub-goals and actions go with it and come back with Undo.
  const removeGoal = () => {
    deleteGoal(userId, goal._id, token, (response, undo) => {
      navigate(`/app/values/${goal.value_id}`);
      toast.undoable(t('goal.deleted', { title: goal.title }), undo);
    }, (error) => toast.error(error, t('goal.delete_failed')));
  };

  const removeAction = (action) => {
    deleteAction(userId, action._id, token,
      (response, undo) => toast.undoable(t('action.deleted', { summary: action.summary }), undo),
      (error) => toast.error(error, t('action.delete_failed')));
  };

  // I-04.13: same action, another target level; its check-ins stay (they're keyed by the action).
  const moveAction = (action, level) => {
    updateAction(userId, action._id, { type: level }, token,
      () => toast.success(t('detail.moved', { summary: action.summary, level: t(`target.${level}`) })),
      (error) => toast.error(error, t('detail.move_failed')));
  };

  const skipReminder = (action) => {
    setNotificationModeAPICall(userId, action._id, 1, token,
      () => toast.success(t('reminder.paused', { summary: action.summary })),
      (error) => toast.error(error, t('reminder.failed')));
  };

  // I-04.30: a pause takes the action out of Today, reminders, the calendar feed and the report for those days.
  const [pausing, setPausing] = useState(null);
  const pause = (action) => (until) => pauseAction(userId, action._id, until, token, () => {
    setPausing(null);
    toast.success(t('pause.paused', { summary: action.summary }));
  }, (error) => toast.error(error, t('pause.failed')));
  const resume = (action) => resumeAction(userId, action._id, token,
    () => toast.success(t('pause.resumed', { summary: action.summary })),
    (error) => toast.error(error, t('pause.failed')));

  const closeEditor = (open) => { if (!open) setEditor(null); };

  return (
    <section aria-labelledby="goal-detail-title" className="p-3">
      {/* DS-15 (F10): one header; Edit is the main action, achieve beside it, Delete moves into the ⋯ menu. */}
      <PageHeader id="goal-detail-title" className="px-0 pt-0"
        title={<>{goal.achieved && <Icon name="check" className="me-1 text-success" />}{goal.title}</>}
        back={value ? { to: `/app/values/${value._id}`, label: t('detail.back', { title: value.title }) } : undefined}
        actions={(
          <>
            <Button size="sm" variant="secondary" onClick={() => setEditor({ kind: 'goal' })}>
              <Icon name="edit" className="me-1" />{t('goal.card.edit')}
            </Button>
            <Button size="sm" variant="ghost" aria-pressed={!!goal.achieved} onClick={toggleAchieved}>
              <Icon name={goal.achieved ? 'uncheck' : 'check'} className="me-1" />
              {goal.achieved ? t('goal.card.unachieve') : t('goal.card.achieve')}
            </Button>
            <Dropdown align="end">
              <Dropdown.Toggle variant="ghost" size="sm" className="btn-icon" bsPrefix="btn" aria-label={t('detail.more', { title: goal.title })}>
                <Icon name="more" />
              </Dropdown.Toggle>
              <Dropdown.Menu>
                <Dropdown.Item as="button" className="text-danger" onClick={removeGoal}>
                  <Icon name="trash" className="me-1" />{t('goal.card.delete')}
                </Dropdown.Item>
              </Dropdown.Menu>
            </Dropdown>
          </>
        )} />
      <p className={deadline.key === 'overdue' && !goal.achieved ? 'text-danger' : 'text-muted'}>
        <Icon name="calendar" className="me-1" />
        {t(`ladder.deadline.${deadline.key}`, { count: deadline.days })}
      </p>
      <h2 className="h6">{t('ladder.title')}</h2>
      <TargetBar reached={goal.reached || null} className={styles.ladderBar} />
      <ol className={styles.ladder}>
        {LEVELS.map((level, index) => {
          const reached = index <= reachedIndex;
          const levelActions = actions.filter((action) => action.type === level);
          // DS-23 (F10): an empty level (no target, no actions, not reached) is just its name and one link.
          if (!goal[level] && !levelActions.length && !reached) {
            return (
              <li key={level} className={`${styles.step} ${styles.stepEmpty}`}>
                <p className={styles.stepName}>{t(`target.${level}`)}</p>
                <Button size="sm" variant="link" className="align-self-start p-0"
                  aria-label={t('ladder.add_target_for', { level: t(`target.${level}`) })}
                  onClick={() => setEditor({ kind: 'goal', section: 'measurements' })}>
                  <Icon name="plus" className="me-1" />{t('ladder.add_target')}
                </Button>
              </li>
            );
          }
          return (
            <li key={level} className={`${styles.step} ${reached ? styles.stepReached : ''}`}>
              <p className={styles.stepName}>
                {reached && <Icon name="check" className="me-1" />}{t(`target.${level}`)}
              </p>
              <p className={styles.stepText}>{goal[level] || t('ladder.no_target')}</p>
              <button type="button" className={`btn btn-sm ${reached ? 'btn-success' : 'btn-ghost'}`}
                aria-pressed={reached} disabled={saving}
                onClick={() => climb(level)}>
                {t(reached ? 'ladder.reached' : 'ladder.mark', { level: t(`target.${level}`) })}
              </button>
              {levelActions.length > 0 ? (
                <ul className="list-unstyled m-0">
                  {levelActions.map((action) => {
                    const weeks = weeklyDone(logs, action._id);
                    return (
                      <li key={action._id} className="mb-2">
                        <span className="d-flex align-items-start gap-1">
                          <span className={styles.stepText}>{action.summary}</span>
                          <ActionMenu action={action} onDelete={removeAction} onSkipReminder={skipReminder} onPause={setPausing} onResume={resume}
                            onMove={moveAction}
                            onEdit={(item) => setEditor({ kind: 'action', type: level, action: item })} />
                        </span>
                        <small className="text-muted d-block"><Schedule action={action} /></small>
                        {endedOn(action) && renewAction && (
                          <RenewButton action={action} renewAction={renewAction} className="mb-1" />
                        )}
                        <span className={styles.weeks} role="img"
                          aria-label={t('ladder.weeks', { counts: weeks.join(', ') })}>
                          {weeks.map((n, i) => <span key={i} className={`${styles.week} ${n ? styles.weekDone : ''}`}>{n}</span>)}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              ) : <small className="text-muted">{t('ladder.no_actions')}</small>}
              <Button size="sm" variant="link" className="align-self-start p-0"
                aria-label={t('goal.card.add_action_for', { target: t(`target.${level}`) })}
                onClick={() => setEditor({ kind: 'action', type: level })}>
                <Icon name="calendar-plus" className="me-1" />{t('goal.card.add_action')}
              </Button>
              {addActions && (
                <LevelSuggestions level={level} goal={goal} items={ideasByLevel[level]} onRemove={removeIdeas}
                  addActions={addActions} />
              )}
            </li>
          );
        })}
      </ol>
      {addActions && ideasLocked && <UpgradePrompt className="mb-3" feature="suggestions.actions" />}

      <div className="d-flex flex-wrap align-items-center gap-2 mb-2">
        <h2 className="h6 m-0 me-auto">{t('detail.sub_goals')}</h2>
        <Button size="sm" variant="ghost" onClick={() => setEditor({ kind: 'sub' })}>
          <Icon name="sub-goal" className="me-1" />{t('goal.card.add_sub_goal')}
        </Button>
      </div>
      {subGoals.length ? (
        <ul className="list-unstyled">
          {subGoals.map((child) => (
            <li key={child._id}>
              {child.achieved && <Icon name="check" className="me-1 text-success" />}
              <Link to={`/app/goals/${child._id}`}>{child.title}</Link>
            </li>
          ))}
        </ul>
      ) : <p className="text-muted">{t('detail.no_sub_goals')}</p>}

      {editor && editor.kind !== 'action' && value && (
        <GoalEditor value={value} setOpen={closeEditor} currentGoals={goals} addGoal={addGoal} updateGoal={updateGoal}
          selectedGoal={editor.kind === 'goal' ? goal : null} parentGoalId={editor.kind === 'sub' ? goal._id : null}
          initialSection={editor.section} setSelectedGoal={() => {}} />
      )}
      {pausing && <PauseDialog action={pausing} onPause={pause(pausing)} onClose={() => setPausing(null)} />}
      {editor?.kind === 'action' && value && (
        <ActionEditor value={value} goal={goal} type={editor.type} action={editor.action || null} setOpen={closeEditor}
          initialRepeatRule={editor.repeatRule}
          addAction={addAction} updateAction={updateAction} />
      )}
    </section>
  );
});

export default GoalDetail;
