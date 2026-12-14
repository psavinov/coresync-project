import { useTranslation } from 'react-i18next';
import { Link, useInRouterContext } from 'react-router-dom';
import Icon from '../components/common/Icon';
import { useUpgrade } from './useUpgrade';

/** Plan 10: the header's "Upgrade" for free users (nothing for paying users or while signed out). */
export default function UpgradeButton({ className, onClick }) {
  const { t } = useTranslation('common');
  const upgrade = useUpgrade();
  const inRouter = useInRouterContext();   // the header also renders outside the router (landing tests)
  if (!upgrade?.free) return null;
  const label = <><Icon name="sparkles" className="me-1" />{t('upgrade.cta')}</>;
  return inRouter
    ? <Link to={upgrade.to} className={className} onClick={onClick} data-testid="header-upgrade">{label}</Link>
    : <a href={upgrade.to} className={className} onClick={onClick} data-testid="header-upgrade">{label}</a>;
}
