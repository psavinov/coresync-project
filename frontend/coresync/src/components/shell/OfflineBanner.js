import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import useOnline from '../../util/useOnline';
import Notice from '../common/Notice';

/** I-04.24: offline, the app shows the last saved data read-only; say so, and that changes wait for the network. */
export default function OfflineBanner() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const online = useOnline();
  if (online && !profile?.offline) return null;
  return (
    <Notice variant="neutral" banner>{t('offline.banner')}</Notice>
  );
}
