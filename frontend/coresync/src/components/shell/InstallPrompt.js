import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Notice from '../common/Notice';
import { useBannerSlot } from '../../hints/HintsProvider';

export const VISITS_KEY = 'coresync.visits';
export const DISMISSED_KEY = 'coresync.installDismissed';
const MIN_VISITS = 3;      // not on the first visits: only once someone keeps coming back

function read(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
function write(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* ignore */ } }

/**
 * "Install CoreSync" (I-04.24): the browser's install prompt is deferred (`beforeinstallprompt` is kept) and only
 * offered from the third visit, until the user installs or says "Not now" (then never again).
 */
export default function InstallPrompt() {
  const { t } = useTranslation('common');
  const [deferred, setDeferred] = useState(null);
  const [visits] = useState(() => {
    const next = (Number(read(VISITS_KEY)) || 0) + 1;
    write(VISITS_KEY, String(next));
    return next;
  });

  useEffect(() => {
    const onPrompt = (event) => { event.preventDefault(); setDeferred(event); };
    const onInstalled = () => { write(DISMISSED_KEY, '1'); setDeferred(null); };
    window.addEventListener('beforeinstallprompt', onPrompt);
    window.addEventListener('appinstalled', onInstalled);
    return () => { window.removeEventListener('beforeinstallprompt', onPrompt); window.removeEventListener('appinstalled', onInstalled); };
  }, []);

  // DS-20: one non-critical banner at a time (shared slot with the survey and Today's prompts).
  const granted = useBannerSlot('install', !!deferred && visits >= MIN_VISITS && !read(DISMISSED_KEY));
  if (!granted) return null;
  const install = async () => {
    deferred.prompt();
    const choice = await deferred.userChoice.catch(() => null);
    if (choice?.outcome === 'accepted') write(DISMISSED_KEY, '1');
    setDeferred(null);
  };
  const later = () => { write(DISMISSED_KEY, '1'); setDeferred(null); };
  return (
    <Notice variant="neutral" banner icon="devices" role="region" aria-label={t('install.label')} actions={(
      <>
        <button type="button" className="btn btn-primary btn-sm" onClick={install}>{t('install.install')}</button>
        <button type="button" className="btn btn-ghost btn-sm" onClick={later}>{t('install.later')}</button>
      </>
    )}>
      {t('install.body')}
    </Notice>
  );
}
