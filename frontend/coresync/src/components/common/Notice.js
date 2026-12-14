import { useTranslation } from 'react-i18next';
import Icon from './Icon';

const ICON = { info: 'info', success: 'check', warning: 'warning', danger: 'alert', neutral: 'info' };
const CLASS = { info: 'info', success: 'success', warning: 'warning', danger: 'danger', neutral: 'secondary' };

/**
 * Inline notice or page banner (DS-13): a soft-tinted surface with the variant's icon, the message, optional actions
 * and an optional dismiss button. One component for every dismissible banner (email, offline, staff MFA, install).
 * `banner` = full-width strip under the header (outer margin, hidden in print). Danger defaults to role="alert",
 * everything else to role="status"; pass `role` to override.
 */
export default function Notice({ variant = 'info', banner = false, title, icon, actions, onDismiss, dismissLabel, role,
  className = '', children, ...rest }) {
  const { t } = useTranslation('common');
  const classes = ['alert', `alert-${CLASS[variant] || 'info'}`, 'cs-notice', banner && 'cs-notice-banner d-print-none', className]
    .filter(Boolean).join(' ');
  return (
    <div role={role ?? (variant === 'danger' ? 'alert' : 'status')} className={classes} {...rest}>
      <Icon name={icon || ICON[variant] || 'info'} className="cs-notice-icon" />
      <div className="cs-notice-body">
        {title && <strong className="cs-notice-title">{title}</strong>}
        {children}
      </div>
      {actions && <div className="cs-notice-actions">{actions}</div>}
      {onDismiss && (
        <button type="button" className="btn btn-ghost btn-sm btn-icon cs-notice-close" aria-label={dismissLabel || t('action.close')}
          onClick={onDismiss}>
          <Icon name="close" />
        </button>
      )}
    </div>
  );
}
