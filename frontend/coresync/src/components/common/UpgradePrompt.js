import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { helpPath } from '../../help/pages';
import { featureName, planMessage, upgradeSentence } from '../../util/api/errorMessages';
import Icon from './Icon';
import styles from './UpgradePrompt.module.css';

/**
 * "Comparing reports is available on Advanced. See what each plan includes" (I-07.13): shown instead of a dead
 * button. The hint comes from `GET /me/entitlements` (`upgrades`), or from a 403 body passed as `error`.
 *
 *   <UpgradePrompt feature="reports.compare" />
 *   <UpgradePrompt feature="values.max" limit={10} />        // limit reached: "Values: up to 10 on your plan. …"
 *   <UpgradePrompt error={apiError.body} />                   // FEATURE_NOT_AVAILABLE / LIMIT_REACHED from the API
 */
export default function UpgradePrompt({ feature, limit, error, className = '' }) {
  const { t } = useTranslation('errors');
  const upgrades = useAuth()?.entitlements?.upgrades || {};
  let text;
  if (error) {
    text = planMessage(error);
  } else if (limit !== undefined) {
    text = planMessage({ code: 'LIMIT_REACHED', feature, limit, upgrade: upgrades[feature] || null });
  } else {
    text = upgrades[feature]
      ? upgradeSentence(feature, upgrades[feature], 'bool')
      : t('plan.feature_off', { feature: featureName(feature) });
  }
  if (!text) return null;
  return (
    <div className={`${styles.prompt} ${className}`} role="note">
      <Icon name="sparkles" className={styles.icon} />
      <p className={styles.text}>
        {text}{' '}
        <a href={helpPath('plans')} target="_blank" rel="noreferrer">{t('plan.see_plans')}</a>
      </p>
    </div>
  );
}
