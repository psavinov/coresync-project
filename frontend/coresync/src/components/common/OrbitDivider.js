import styles from './OrbitDivider.module.css';

/** Landing section divider (DS-18): a thin orbit arc with the core at its crest. Decorative. */
export default function OrbitDivider({ className = '' }) {
  return (
    <div className={`${styles.divider} ${className}`.trim()} aria-hidden="true">
      <svg viewBox="0 0 240 24" focusable="false">
        <path className={styles.arc} d="M4 20Q120 -6 236 20" />
        <circle className={styles.core} cx="120" cy="7" r="4" />
      </svg>
    </div>
  );
}
