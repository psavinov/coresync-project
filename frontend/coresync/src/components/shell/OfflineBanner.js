import { useTranslation } from 'react-i18next';
import Icon from '../common/Icon';
import { useAuth } from '../../context/AuthContext';
import useOnline from '../../util/useOnline';

/** I-04.24: offline, the app shows the last saved data read-only; say so, and that changes wait for the network. */
export default function OfflineBanner() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const online = useOnline();
  if (online && !profile?.offline) return null;
  return (
    <div className="alert alert-secondary d-flex align-items-center gap-2 m-2 d-print-none" role="status">
      <Icon name="info" />
      <span>{t('offline.banner')}</span>
    </div>
  );
}
