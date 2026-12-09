import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { useEntitlement } from '../context/useEntitlement';

/** Settings › Security: links to staff tools for admins (I-14.07). Hidden for everyone else. */
export default function StaffLinks() {
  const { t } = useTranslation('common');
  if (useEntitlement('admin.access') !== true) return null;
  return (
    <p className="mt-3 mb-0"><Link to="/admin/kpis">{t('admin_kpis.link')}</Link></p>
  );
}
