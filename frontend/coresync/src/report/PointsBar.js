import { memo } from 'react';
import { useTranslation } from 'react-i18next';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';
import { signed } from './scorePoints';
import styles from './ReportPage.module.css';

/** Move to a value card (`#report-value-<id>`) and focus it. */
function goToValue(event, id) {
  const card = document.getElementById(`report-value-${id}`);
  if (!card) return;
  event.preventDefault();
  card.scrollIntoView?.({ block: 'center' });
  card.focus({ preventScroll: true });
}

/**
 * "Where the points go" (RP-02): the score as 100 points, the kept part plus one segment per value that costs points,
 * largest first. The bar is decorative; the list under it says the same in words and links to each value's card.
 */
export const PointsBar = memo(function PointsBar({ breakdown }) {
  const { t } = useTranslation('report');
  const { resolved: theme } = useTheme();
  if (!breakdown) return null;
  const { score, lost, rows, onTrack } = breakdown;
  return (
    <div className={styles.points}>
      <h3 className={styles.metricName}>{t('points.title')}</h3>
      <div className={styles.pointsBar} aria-hidden="true">
        <span className={styles.pointsKept} style={{ width: `${score}%` }} />
        {rows.map((row) => (
          <span key={row.id} className={`${styles.pointsSegment} ${styles[`points_${row.direction}`] || ''}`}
            style={{ width: `${row.points}%`, ...valueColorVars(row.color, theme) }} />
        ))}
        {onTrack > 0 && <span className={styles.pointsRest} style={{ width: `${onTrack}%` }} />}
      </div>
      <p className={styles.help}>{lost ? t('points.summary', { score }) : t('points.perfect')}</p>
      {lost > 0 && (
        <ul className={styles.pointsList}>
          {rows.map((row) => (
            <li key={row.id}>
              <a href={`#report-value-${row.id}`} onClick={(event) => goToValue(event, row.id)}>{row.title}</a>
              {': '}{t(`points.${row.direction === 'over' ? 'over' : 'under'}`, { count: row.points })}
            </li>
          ))}
          {onTrack > 0 && <li>{t('points.on_track', { count: onTrack })}</li>}
        </ul>
      )}
    </div>
  );
});

function eventText(t, step) {
  const ev = step.events || {};
  const parts = [];
  if (step.weight?.from == null && step.weight?.to != null) parts.push(t('moved.value_new'));
  else if (step.weight?.to == null && step.weight?.from != null) parts.push(t('moved.value_removed'));
  else if (step.weight?.from !== step.weight?.to) parts.push(t('moved.importance', { from: step.weight.from, to: step.weight.to }));
  if (ev.goals_achieved) parts.push(t('moved.achieved', { count: ev.goals_achieved }));
  if (ev.goals_added) parts.push(t('moved.added', { count: ev.goals_added }));
  if (ev.goals_removed) parts.push(t('moved.removed', { count: ev.goals_removed }));
  if (ev.goals_with_new_targets) parts.push(t('moved.targets', { count: ev.goals_with_new_targets }));
  return parts.join(', ');
}

/**
 * "What moved the score" (RP-02): a waterfall from the older score to the newer one, one step per value (rounded so
 * the steps add up to the change), each with what happened to that value's goals and importance in between.
 */
export const ScoreMoves = memo(function ScoreMoves({ moves }) {
  const { t } = useTranslation('report');
  if (!moves) return null;
  const { from, to, steps } = moves;
  const max = Math.max(1, ...steps.map((s) => Math.abs(s.effect)));
  return (
    <div className={styles.moves}>
      <h3 className={styles.metricName}>{t('moved.title')}</h3>
      <p className="mb-1">{t('moved.summary', { from, to, delta: signed(to - from) })}</p>
      {steps.length ? (
        <ul className={styles.movesList}>
          {steps.map((step) => {
            const why = eventText(t, step);
            return (
              <li key={step.id} className={styles.moveRow}>
                <span className={styles.moveTitle}>{step.title || t('snapshot.gone_goal')}</span>
                <span className={styles.moveTrack} aria-hidden="true">
                  <span className={`${styles.moveBar} ${step.effect > 0 ? styles.moveUp : styles.moveDown}`}
                    style={{ width: `${(Math.abs(step.effect) / max) * 50}%` }} />
                </span>
                <span className={`${styles.moveValue} ${step.effect > 0 ? styles.up : styles.down}`}>{signed(step.effect)}</span>
                {why && <span className={styles.moveWhy}>{why}</span>}
              </li>
            );
          })}
        </ul>
      ) : <p className={styles.help}>{t('moved.steady')}</p>}
    </div>
  );
});
