import styles from './Progress.module.css';

const R = 22;
const C = 2 * Math.PI * R;

/**
 * Today's progress ring (DS-12): `done` of `total` as an arc in the primary colour (≥ 3:1 on the surface).
 * Decorative next to the visible "3 of 5 done" text, which is the text equivalent; pass `label` when it stands alone.
 */
export default function ProgressRing({ done = 0, total = 0, size = 40, label }) {
  const share = total > 0 ? Math.min(1, Math.max(0, done / total)) : 0;
  return (
    <svg className={styles.ring} width={size} height={size} viewBox="0 0 52 52"
      {...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': 'true', focusable: 'false' })}>
      <circle className={styles.track} cx="26" cy="26" r={R} />
      <circle className={`${styles.arc} ${share === 1 ? styles.complete : ''}`} cx="26" cy="26" r={R}
        strokeDasharray={C} strokeDashoffset={C * (1 - share)} transform="rotate(-90 26 26)" />
      {share === 1 && <path className={styles.tick} d="M18 27l6 6 11-13" />}
    </svg>
  );
}
