import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Notice from '../common/Notice';
import { useAuth } from '../../context/AuthContext';
import { useBannerSlot } from '../../hints/HintsProvider';
import { useToast } from '../feedback/FeedbackProvider';
import { enablePush, isPushOn, OFFER_EVENT, offerAnswered, offerIsDue, OPEN_MESSAGE, pushKey, pushSupport, syncPush } from '../../util/push';

/**
 * Browser notifications (I-11.15): once, after the first reminder is set, ask in the app before the browser's own
 * dialog (which only a tap on "Turn on" opens). On an iPhone or iPad it says to add CoreSync to the Home Screen first.
 * Also keeps this browser registered while they're on, and opens the page of a notification tapped while the app is open.
 */
export default function PushOffer() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [due, setDue] = useState(false);
  const support = pushSupport();
  const live = useRef(profile);
  live.current = profile;
  const userId = profile?._id;
  const signedIn = !!profile?.token;

  useEffect(() => {
    if (signedIn) syncPush(live.current).catch(() => {});             // tried again on the next start
  }, [userId, signedIn]);

  useEffect(() => {
    const check = () => {
      if (!offerIsDue() || isPushOn(live.current) || !['ok', 'install'].includes(pushSupport())) return;
      pushKey().then((key) => setDue(!!key), () => {});               // off on the server: nothing to offer
    };
    check();
    window.addEventListener(OFFER_EVENT, check);
    return () => window.removeEventListener(OFFER_EVENT, check);
  }, []);

  useEffect(() => {
    const worker = navigator.serviceWorker;
    if (!worker?.addEventListener) return undefined;
    const open = (event) => { if (event.data?.type === OPEN_MESSAGE) navigate(event.data.url); };
    worker.addEventListener('message', open);
    return () => worker.removeEventListener('message', open);
  }, [navigate]);

  const granted = useBannerSlot('push', due);
  if (!granted) return null;
  const close = () => { offerAnswered(); setDue(false); };
  const turnOn = () => enablePush(profile).then((result) => {
    close();
    if (result === 'on') toast.success(t('push.on')); else toast.error(null, t('push.refused'));
  }, (error) => toast.error(error, t('push.failed')));
  return (
    <Notice variant="neutral" banner icon="bell" role="region" aria-label={t('push.label')} actions={(
      <>
        {support === 'ok' && <button type="button" className="btn btn-primary btn-sm" onClick={turnOn}>{t('push.turn_on')}</button>}
        <button type="button" className="btn btn-ghost btn-sm" onClick={close}>{t(support === 'ok' ? 'install.later' : 'push.got_it')}</button>
      </>
    )}>
      {t(support === 'ok' ? 'push.offer' : 'push.install_first')}
    </Notice>
  );
}
