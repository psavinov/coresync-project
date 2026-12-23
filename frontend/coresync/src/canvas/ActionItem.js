import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Dropdown from 'react-bootstrap/Dropdown';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { actionTimes, endedOn, formatDisplayDate, formatDisplayDateTime, openPause } from '../util/dates';
import { setNotificationModeAPICall } from '../util/api/notification.api';
import PauseDialog, { pauseText } from './PauseForm';
import { repeatParts } from './repeatRules';

export const LEVELS = ['min', 'mid', 'max'];
const DOT = ' \u00b7 ';

/** When an action happens: "Weekly · Mon, Wed · 09:00–10:00", and whether it ended or is paused. */
export function Schedule({ action }) {
  const { t } = useTranslation('canvas');
  const paused = openPause(action.pauses);
  if (!action.repeat) return <>{[formatDisplayDateTime(action.start_date), paused && pauseText(t, paused)].filter(Boolean).join(DOT)}</>;
  const ended = endedOn(action);       // I-04.28
  const parts = [...repeatParts(t, action), actionTimes(action),   // B-069
    ended ? t('ended.on', { date: formatDisplayDate(ended) }) : paused && pauseText(t, paused)];
  return <>{parts.filter(Boolean).join(DOT)}</>;
}

/** Per-action menu: edit, move to another level (goal page), skip today's reminder, pause / resume, delete (with Undo). */
export function ActionMenu({ action, onEdit, onDelete, onSkipReminder, onPause, onResume, onMove }) {
  const { t } = useTranslation('canvas');
  return (
    <Dropdown align="end" className="d-inline-block ms-auto">
      <Dropdown.Toggle variant="ghost" size="sm" aria-label={t('detail.action_menu', { summary: action.summary })}>
        <Icon name="more" />
      </Dropdown.Toggle>
      <Dropdown.Menu>
        <Dropdown.Item as="button" onClick={() => onEdit(action)}>{t('common:action.edit')}</Dropdown.Item>
        {onMove && LEVELS.filter((level) => level !== action.type).map((level) => (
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
 * What the action menu does on the goal page and in a value's everyday actions: `commands` are ActionMenu's props,
 * `pausing` the open pause dialog (or null) to render.
 */
export function useActionCommands({ deleteAction, pauseAction, resumeAction }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth() || {};   // rendered without the provider in isolation (tests, gallery)
  const toast = useToast();
  const [paused, setPaused] = useState(null);
  const userId = profile?._id;
  const token = profile?.token;

  const onDelete = (action) => deleteAction(userId, action._id, token,
    (response, undo) => toast.undoable(t('action.deleted', { summary: action.summary }), undo),
    (error) => toast.error(error, t('action.delete_failed')));
  const onSkipReminder = (action) => setNotificationModeAPICall(userId, action._id, 1, token,
    () => toast.success(t('reminder.paused', { summary: action.summary })),
    (error) => toast.error(error, t('reminder.failed')));
  // I-04.30: a pause takes the action out of Today, reminders, the calendar feed and the report for those days.
  const pause = (until) => pauseAction(userId, paused._id, until, token, () => {
    setPaused(null);
    toast.success(t('pause.paused', { summary: paused.summary }));
  }, (error) => toast.error(error, t('pause.failed')));
  const onResume = (action) => resumeAction(userId, action._id, token,
    () => toast.success(t('pause.resumed', { summary: action.summary })),
    (error) => toast.error(error, t('pause.failed')));

  return {
    commands: { onDelete, onSkipReminder, onPause: setPaused, onResume },
    pausing: paused && <PauseDialog action={paused} onPause={pause} onClose={() => setPaused(null)} />,
  };
}
