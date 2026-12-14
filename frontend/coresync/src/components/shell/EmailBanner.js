import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import Notice from '../common/Notice';

/**
 * I-11.12: when emails to the user bounce (`email_status: "undeliverable"`) ask them to fix the address; after a
 * change, remind them to confirm it. The server clears the flag once the new address is verified. B-018: a change
 * waits for the link sent to the new address (`pending_email`); the banner says where to look.
 */
export default function EmailBanner() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const status = profile?.email_status;
  const pending = profile?.pending_email;
  if (!pending && status !== 'undeliverable' && status !== 'unverified_fix') return null;
  let message;
  if (pending) message = t('email_banner.pending', { email: pending });
  else if (status === 'undeliverable') message = t('email_banner.undeliverable', { email: profile.email });
  else message = t('email_banner.unverified', { email: profile.email });
  return (
    <Notice variant="warning" banner icon="email"
      actions={!pending && <Link to="/settings" className="alert-link">{t('email_banner.fix')}</Link>}>
      {message}
    </Notice>
  );
}
