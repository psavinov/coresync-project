import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../context/AuthContext';
import { disablePush, enablePush, isPushOn, offerAnswered, pushKey, pushSupport } from '../util/push';

/**
 * Settings › Notifications: "Notifications in this browser" (I-11.15). Nothing shows while the server has no key.
 * `onAvailable` tells the parent whether to offer the per-type "Browser" switches.
 */
export default function PushSettings({ onAvailable }) {
  const { t } = useTranslation('settings');
  const { profile } = useAuth();
  const [available, setAvailable] = useState(false);
  const [on, setOn] = useState(() => isPushOn(profile));
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const support = pushSupport();

  useEffect(() => {
    let current = true;
    pushKey().then((key) => { if (current) { setAvailable(!!key); onAvailable(!!key); } }, () => {});
    return () => { current = false; };
  }, [onAvailable]);

  if (!available) return null;
  const change = (event) => {
    setBusy(true);
    setProblem('');
    const work = event.target.checked
      ? enablePush(profile).then((result) => {
        offerAnswered();
        setOn(result === 'on');
        if (result !== 'on') setProblem(t('common:push.refused'));
      })
      : disablePush(profile).then(() => setOn(false));
    work.catch(() => setProblem(t('common:push.failed'))).then(() => setBusy(false));
  };
  const note = { ok: 'push_help', install: 'push_install', blocked: 'push_blocked', unsupported: 'push_unsupported' }[support];
  return (
    <div className="mb-4">
      <Form.Check type="switch" id="notif-push" label={t('notifications.push_here')} checked={on} aria-describedby="notif-push-help"
        disabled={busy || support !== 'ok'} onChange={change} />
      <Form.Text id="notif-push-help" className="fw-light helper-text" muted>{t(`notifications.${note}`)}</Form.Text>
      {problem && <p className="small text-danger mb-0" role="alert">{problem}</p>}
    </div>
  );
}
