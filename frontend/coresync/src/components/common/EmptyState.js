import Illustration from '../../illustrations/Illustration';
import styles from './EmptyState.module.css';

/**
 * Empty list or screen (DS-13): illustration (≤ 120 px, decorative), one sentence on what this is for, and at most one
 * action, usually the button that creates the first item. `compact` drops the illustration (sidebars, popovers).
 */
export default function EmptyState({ illustration, children, action, compact = false, className = '', ...rest }) {
  return (
    <div className={`${styles.empty} ${compact ? styles.compact : ''} ${className}`} {...rest}>
      {illustration && !compact && <Illustration name={illustration} className={styles.art} />}
      <p className={styles.text}>{children}</p>
      {action && <div className={styles.action}>{action}</div>}
    </div>
  );
}
