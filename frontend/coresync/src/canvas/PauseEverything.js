import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../context/AuthContext';
import { useCanvas } from '../context/CanvasContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import Notice from '../components/common/Notice';
import { pauseEverythingAPICall, resumeEverythingAPICall } from '../util/api/action.api';
import { formatDisplayDate, openPause } from '../util/dates';
import { PauseForm } from './PauseForm';

/** "Pause everything" (I-04.30): `profile.paused` is the account's pause; the actions reload with their own days. */
export function useAccountPause() {
  const { t } = useTranslation('canvas');
  const { profile, setProfile } = useAuth();
  const canvas = useCanvas();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const paused = openPause([profile?.paused]);
  const settle = (message) => (data) => {
    setBusy(false);
    setProfile({ ...profile, paused: data?.paused || null });
    canvas?.getActions(profile._id, profile.token, () => {}, () => {});
    toast.success(t(message));
  };
  const failed = (error) => { setBusy(false); toast.error(error, t('pause.failed')); };
  return {
    paused, busy,
    text: paused && (paused.until ? t('pause.all_banner_until', { date: formatDisplayDate(paused.until) }) : t('pause.all_banner')),
    pause: (until) => { setBusy(true); pauseEverythingAPICall(profile._id, until, profile.token, settle('pause.all_paused'), failed); },
    resume: () => { setBusy(true); resumeEverythingAPICall(profile._id, profile.token, settle('pause.all_resumed'), failed); },
  };
}

/** Today's banner while everything is paused. */
export function PausedBanner() {
  const { t } = useTranslation('canvas');
  const { paused, text, busy, resume } = useAccountPause();
  if (!paused) return null;
  return (
    <Notice variant="info" icon="calendar"
      actions={<Button size="sm" variant="secondary" disabled={busy} onClick={resume}>{t('pause.resume')}</Button>}>
      {text}
    </Notice>
  );
}

/** Settings › Notifications. */
export default function PauseEverything() {
  const { t } = useTranslation('canvas');
  const { paused, text, busy, pause, resume } = useAccountPause();
  return (
    <section aria-labelledby="pause-all-title" className="mt-4 pt-3 border-top">
      <h3 id="pause-all-title" className="h6">{t('pause.all_title')}</h3>
      <p className="small text-muted">{t('pause.all_help')}</p>
      {paused ? (
        <div className="d-flex flex-wrap align-items-center gap-2">
          <span>{text}</span>
          <Button size="sm" variant="secondary" disabled={busy} onClick={resume}>{t('pause.resume')}</Button>
        </div>
      ) : <PauseForm onPause={pause} busy={busy} />}
    </section>
  );
}
