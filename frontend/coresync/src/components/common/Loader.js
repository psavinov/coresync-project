import styles from './Loader.module.css';

/**
 * Loader (DS-18): the core with a dot orbiting it. Reduced motion shows a still ring with the dot parked at the top.
 * `label` makes it a status (announced); without one it is decorative next to visible "Loading…" text.
 */
export default function Loader({ size = 40, label, className = '' }) {
  return (
    <span className={`${styles.loader} ${className}`.trim()} style={{ '--loader-size': `${size}px` }}
      {...(label ? { role: 'status' } : { 'aria-hidden': 'true' })}>
      <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden="true" focusable="false">
        <circle className={styles.orbit} cx="20" cy="20" r="15" />
        <circle className={styles.core} cx="20" cy="20" r="5" />
        <g className={styles.spin}><circle className={styles.dot} cx="20" cy="5" r="3.5" /></g>
      </svg>
      {label && <span className="visually-hidden">{label}</span>}
    </span>
  );
}
