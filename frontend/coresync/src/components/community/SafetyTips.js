import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../../context/AuthContext';
import { helpPath } from '../../help/pages';
import { getProfileAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';

export const SAFETY_TIPS = ['anonymous', 'private_details', 'money', 'meet_public', 'block_report'];

/**
 * First-use safety panel (I-06.23, plans/06 §6.6): shown at the top of Community until the user taps "Got it",
 * which saves `profiles.social.safety_tips_seen`, so it appears once per user on every device. If saving fails it
 * still closes for this visit. It links to the full guide (help page `community-safety`).
 */
export function SafetyPanel() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const [show, setShow] = useState(false);

  useEffect(() => {
    let alive = true;
    getProfileAPICall(profile._id, profile.token)
      .then((doc) => { if (alive) setShow(!doc?.social?.safety_tips_seen); })
      .catch(() => {});
    return () => { alive = false; };
  }, [profile._id, profile.token]);

  if (!show) return null;
  const dismiss = () => {
    setShow(false);
    updateProfileFieldsAPICall(profile._id, profile.token, { social: { safety_tips_seen: true } }).catch(() => {});
  };
  return (
    <section className="border rounded p-3 mb-3" aria-labelledby="safety-tips-title" data-testid="safety-panel">
      <h2 className="h5" id="safety-tips-title">{t('community.safety.title')}</h2>
      <ul className="mb-2">
        {SAFETY_TIPS.map((tip) => <li key={tip}>{t(`community.safety.tips.${tip}`)}</li>)}
      </ul>
      <div className="d-flex flex-wrap align-items-center gap-3">
        <Button size="sm" onClick={dismiss}>{t('community.safety.got_it')}</Button>
        <Link to={helpPath('community-safety')}>{t('community.safety.read_more')}</Link>
      </div>
    </section>
  );
}

/** "This is the start of your conversation" note with a link to the guide: for the top of every chat (I-06.22). */
export function ChatStartNote() {
  const { t } = useTranslation('common');
  return (
    <p className="small text-muted text-center my-3" data-testid="chat-start-note">
      {t('community.safety.chat_start')}{' '}
      <Link to={helpPath('community-safety')}>{t('community.safety.read_more')}</Link>
    </p>
  );
}
