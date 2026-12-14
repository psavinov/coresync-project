import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Notice from './common/Notice';
import { useAuth } from '../context/AuthContext';

const NOTICE_STYLE = { pointerEvents: 'auto', maxWidth: 720, width: 'calc(100% - 2rem)' };

/**
 * I-13.05: staff (admin / moderator) without two-step verification can't use the staff API (401 MFA_REQUIRED), so
 * prompt them to turn it on. `staff_mfa_required` comes from GET /me/entitlements; `mfa_enabled` on the profile
 * hides the banner as soon as they enrol, before the entitlements reload.
 */
export default function StaffMfaBanner() {
  const { t } = useTranslation('auth');
  const auth = useAuth();
  const [hidden, setHidden] = useState(false);
  if (hidden || !auth?.entitlements?.staff_mfa_required || auth.profile?.mfa_enabled) return null;
  return (
    <Notice variant="warning" role="alert" onDismiss={() => setHidden(true)} className="mt-2 mb-0" style={NOTICE_STYLE}
      actions={<Link to="/settings/account?setup=mfa" className="btn btn-sm btn-ghost">{t('staff_mfa.action')}</Link>}>
      {t('staff_mfa.banner')}
    </Notice>
  );
}
