import styles from './Skeleton.module.css';

const Block = ({ className = '' }) => <span className={`${styles.block} ${className}`} />;

/**
 * Placeholder in the shape of the page that is loading (I-04.16), instead of a spinner: `grid` (values grid),
 * `list` (goal tree, Today), `detail` (goal page). It is one `role="status"` region with a text label for screen
 * readers; the shapes are hidden from them.
 */
export default function Skeleton({ kind = 'list', label, count = 3 }) {
  const items = Array.from({ length: count }, (_, i) => i);
  return (
    <div className={styles.page} role="status" aria-busy="true">
      <span className="visually-hidden">{label}</span>
      <div aria-hidden="true">
        {kind === 'grid' && (
          <div className={styles.grid}>
            {items.map((i) => (
              <div key={i} className={styles.card}><Block className={styles.title} /><Block /><Block className={styles.short} /></div>
            ))}
          </div>
        )}
        {kind === 'list' && (
          <div className={styles.stack}>
            <Block className={styles.title} />
            {items.map((i) => <Block key={i} className={styles.row} />)}
          </div>
        )}
        {kind === 'detail' && (
          <div className={styles.stack}>
            <Block className={styles.title} />
            <Block className={styles.short} />
            <div className={styles.grid}>
              {items.map((i) => <div key={i} className={styles.card}><Block /><Block /><Block className={styles.short} /></div>)}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
