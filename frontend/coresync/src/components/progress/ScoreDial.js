import styles from './Progress.module.css';

const R = 40;
const SWEEP = 270;                                   // a ¾ dial, open at the bottom
const ARC = (2 * Math.PI * R * SWEEP) / 360;

/**
 * Alignment score dial (DS-12): 0–100 as a Sync arc with the core-and-orbit motif, a small "orbit" dot at the score
 * and the core at the centre. Decorative: the score is printed next to it (the text equivalent).
 */
export default function ScoreDial({ score = 0, size = 96 }) {
  const share = Math.min(1, Math.max(0, score / 100));
  const angle = (135 + SWEEP * share) * (Math.PI / 180);
  const x = 50 + R * Math.cos(angle);
  const y = 50 + R * Math.sin(angle);
  return (
    <svg className={styles.dial} width={size} height={size} viewBox="0 0 100 100" aria-hidden="true" focusable="false">
      <circle className={styles.track} cx="50" cy="50" r={R} strokeDasharray={`${ARC} 999`} transform="rotate(135 50 50)" />
      <circle className={styles.score} cx="50" cy="50" r={R} strokeDasharray={`${ARC * share} 999`} transform="rotate(135 50 50)" />
      <circle className={styles.orbit} cx={x} cy={y} r="5" />
      <circle className={styles.core} cx="50" cy="50" r="6" />
    </svg>
  );
}
