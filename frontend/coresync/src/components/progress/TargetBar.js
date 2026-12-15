import styles from './Progress.module.css';

const LEVELS = ['min', 'mid', 'max'];

/**
 * Goal target bar (DS-12): Minimum → Target → Stretch as three segments; reached ones fill (Stretch in Dawn).
 * `reached` is the highest level reached ('min' | 'mid' | 'max') or null. Decorative above the ladder list, which
 * names each level and its state (the text equivalent); pass `label` when it stands alone. `className` lets a page
 * line the segments up with its own layout (B-116).
 */
export default function TargetBar({ reached = null, label, className = '' }) {
  const upTo = LEVELS.indexOf(reached);
  return (
    <div className={`${styles.bar} ${className}`.trim()} data-reached={reached || 'none'}
      {...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': 'true' })}>
      {LEVELS.map((level, index) => (
        <span key={level} className={`${styles.segment} ${styles[`segment-${level}`]} ${index <= upTo ? styles.on : ''}`} />
      ))}
    </div>
  );
}
