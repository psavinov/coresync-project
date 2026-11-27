import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../common/Icon';
import { useAuth } from '../../context/AuthContext';

/**
 * I-11.12: when emails to the user bounce (`email_status: "undeliverable"`) ask them to fix the address; after a
 * change, remind them to confirm it. The server clears the flag once the new address is verified.
 */
export default function EmailBanner() {
  const { t } = useTranslation();
  const { profile } = useAuth();
  const status = profile?.email_status;
  if (status !== 'undeliverable' && status !== 'unverified_fix') return null;
  return (
    <div className="alert alert-warning d-flex flex-wrap align-items-center gap-2 m-2 d-print-none" role="status">
      <Icon name="email" />
      <span className="flex-grow-1">
        {status === 'undeliverable'
          ? t('email_banner.undeliverable', { email: profile.email })
          : t('email_banner.unverified', { email: profile.email })}
      </span>
      <Link to="/settings" className="alert-link">{t('email_banner.fix')}</Link>
    </div>
  );
}
