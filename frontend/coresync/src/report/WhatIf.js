import { memo, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import UpgradePrompt from '../components/common/UpgradePrompt';
import { useAuth } from '../context/AuthContext';
import { useEntitlement } from '../context/useEntitlement';
import { trackEvent } from '../analytics/client';
import { simulateReportAPICall } from '../util/api/report.api';
import { PointsBar } from './PointsBar';
import { pointsBreakdown } from './scorePoints';
import { STATUS } from './ValueCards';
import styles from './ReportPage.module.css';

const MAX_CHANGES = 10;            // the simulate endpoint's limit
const MAX_EXTRA_WEEKLY = 2;        // extra weekly actions to try per value
const WEIGHTS = [1, 2, 3, 4, 5];
const DEBOUNCE_MS = 300;
const NONE = '–';

/** The page an action is planned on: its goal's, or its value's when it has no goal (I-04.32). */
export const planPage = (goalId, valueId) => (goalId ? `/app/goals/${goalId}` : `/app/values/${valueId}`);

/** Where a move's button goes: the action editor pre-set to weekly, or the page with the action to pause. */
export function moveLink(move) {
  const page = planPage(move.goal_id, move.value_id);
  return move.code === 'MOVE_ADD_WEEKLY_ACTION' ? `${page}?edit=action&repeat=weekly` : page;
}

export function moveText(t, move, valueTitle) {
  const params = { value: valueTitle, title: move.title || '', from: move.from, to: move.to };
  return move.code === 'MOVE_ADD_WEEKLY_ACTION' ? t('moves.add_weekly', params) : t('moves.pause', params);
}

/** The button that takes a move to where it's done. */
export function MoveButton({ move, variant }) {
  const { t } = useTranslation('report');
  const adds = move.code === 'MOVE_ADD_WEEKLY_ACTION';
  return (
    <Link className={`btn btn-${variant} btn-sm`} to={moveLink(move)}
      onClick={() => trackEvent('report_move_clicked', { type: adds ? 'add_weekly_action' : 'pause_action' })}>
      {t(adds ? 'moves.cta_add' : move.goal_id ? 'moves.cta_pause' : 'cta.change_plan')}
    </Link>
  );
}

/**
 * "Biggest moves" (RP-04): up to three computed changes that raise the score most, each with the score it would
 * lead to and a button to the editor that makes it. Computed by the backend from the same engine; never generated.
 */
export const BestMoves = memo(function BestMoves({ moves, values }) {
  const { t } = useTranslation('report');
  if (!Array.isArray(moves)) return null;           // an older payload
  const titles = Object.fromEntries(values.map((v) => [v._id, v.title]));
  const shown = moves.filter((move) => titles[move.value_id] !== undefined);
  return (
    <section aria-labelledby="report-moves" className={styles.card}>
      <h2 id="report-moves" className={styles.cardTitle}>{t('moves.title')}</h2>
      {shown.length ? (
        <ol className={styles.steps}>
          {shown.map((move) => (
            <li key={move.value_id} className={styles.step}>
              <span className={styles.stepText}>{moveText(t, move, titles[move.value_id])}</span>
              <span className={`${styles.stepButtons} cs-gap`}><MoveButton move={move} variant="secondary" /></span>
            </li>
          ))}
        </ol>
      ) : <p className="m-0">{t('moves.none')}</p>}
      <p className={`${styles.help} mb-0 mt-2`}>{t('moves.not_a_grade')}</p>
    </section>
  );
});

/** The changes the simulator's controls stand for, in the endpoint's vocabulary. */
export function changesFrom(values, weights, extra) {
  const changes = [];
  for (const value of values) {
    if (weights[value._id] !== undefined && weights[value._id] !== value.weight) {
      changes.push({ type: 'set_value_weight', value_id: value._id, weight: weights[value._id] });
    }
    for (let i = 0; i < (extra[value._id] || 0); i += 1) changes.push({ type: 'add_weekly_action', value_id: value._id });
  }
  return changes;
}

/**
 * "Try it yourself" (RP-04): per value, importance 1–5 and extra weekly actions; the score, the points and the
 * statuses update after each change (debounced); nothing is saved. "What to change" lists the real edits with links.
 */
export function Simulator({ values, goals, current }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const allowed = useEntitlement('reports.simulator') !== false;
  const [weights, setWeights] = useState({});
  const [extra, setExtra] = useState({});
  const [result, setResult] = useState(null);
  const [failed, setFailed] = useState(false);
  const used = useRef(false);
  const goalFor = useMemo(() => {
    const out = {};
    for (const goal of [...goals].filter((g) => !g.achieved).sort((a, b) => (b.weight ?? 3) - (a.weight ?? 3))) {
      if (!out[goal.value_id]) out[goal.value_id] = goal._id;
    }
    return out;
  }, [goals]);
  const changes = changesFrom(values, weights, extra);
  const tooMany = changes.length > MAX_CHANGES;
  const key = JSON.stringify(changes);

  useEffect(() => {
    if (!allowed || !profile?._id || !changes.length || tooMany) { setResult(null); return undefined; }
    const timer = setTimeout(() => {
      if (!used.current) { used.current = true; trackEvent('report_simulator_used', {}); }
      simulateReportAPICall(profile._id, changes, profile.token,
        (data) => { setResult(data); setFailed(false); }, () => setFailed(true));
    }, DEBOUNCE_MS);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, allowed, profile?._id]);

  const reset = () => { setWeights({}); setExtra({}); setResult(null); };
  const titles = Object.fromEntries(values.map((v) => [v._id, v.title]));
  const breakdown = result ? pointsBreakdown(result.by_value, values, result.alignment) : null;

  return (
    <details className={`${styles.card} ${styles.wide} ${styles.simulator}`}>
      <summary className={styles.simulatorSummary}>
        <h2 className={styles.cardTitle}>{t('simulator.title')}</h2>
      </summary>
      {!allowed ? <UpgradePrompt feature="reports.simulator" /> : (
        <>
          <p className={styles.help}>{t('simulator.intro')}</p>
          <table className={styles.simTable}>
            <thead>
              <tr>
                <th scope="col">{t('simulator.value')}</th>
                <th scope="col">{t('simulator.importance')}</th>
                <th scope="col">{t('simulator.extra')}</th>
                <th scope="col">{t('simulator.status')}</th>
              </tr>
            </thead>
            <tbody>
              {values.map((value) => {
                const status = STATUS[result?.by_value?.[value._id]?.status];
                return (
                  <tr key={value._id}>
                    <th scope="row">{value.title}</th>
                    <td>
                      <select className="form-select form-select-sm" value={weights[value._id] ?? value.weight}
                        aria-label={t('simulator.importance_of', { value: value.title })}
                        onChange={(e) => setWeights({ ...weights, [value._id]: Number(e.target.value) })}>
                        {WEIGHTS.map((w) => <option key={w} value={w}>{w}</option>)}
                      </select>
                    </td>
                    <td>
                      <select className="form-select form-select-sm" value={extra[value._id] || 0}
                        aria-label={t('simulator.extra_of', { value: value.title })}
                        onChange={(e) => setExtra({ ...extra, [value._id]: Number(e.target.value) })}>
                        {Array.from({ length: MAX_EXTRA_WEEKLY + 1 }, (_, n) => (
                          <option key={n} value={n}>{t('simulator.extra_n', { count: n })}</option>
                        ))}
                      </select>
                    </td>
                    <td>{status ? <span className={`${styles.chip} ${styles[`chip_${status.key}`]}`}>
                      <Icon name={status.icon} className="me-1" />{t(`overview.status.${status.key}`)}</span> : NONE}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p aria-live="polite" className={styles.simResult}>
            {tooMany ? t('simulator.too_many', { max: MAX_CHANGES })
              : failed ? t('simulator.failed')
                : result ? t('simulator.result', { score: result.alignment ?? NONE, now: current ?? NONE })
                  : t('simulator.idle')}
          </p>
          {breakdown && <PointsBar breakdown={breakdown} />}
          {changes.length > 0 && (
            <>
              <h3 className={styles.metricName}>{t('simulator.apply')}</h3>
              <ul className={styles.howList}>
                {values.filter((v) => weights[v._id] !== undefined && weights[v._id] !== v.weight).map((v) => (
                  <li key={`w-${v._id}`}>
                    <Link to="/app/values">{t('simulator.apply_weight', { value: v.title, weight: weights[v._id] })}</Link>
                  </li>
                ))}
                {values.filter((v) => extra[v._id] > 0).map((v) => (
                  <li key={`a-${v._id}`}>
                    <Link to={`${planPage(goalFor[v._id], v._id)}?edit=action&repeat=weekly`}>
                      {t('simulator.apply_weekly', { count: extra[v._id], value: titles[v._id] })}
                    </Link>
                  </li>
                ))}
              </ul>
              <button type="button" className="btn btn-ghost btn-sm" onClick={reset}>{t('simulator.reset')}</button>
            </>
          )}
        </>
      )}
    </details>
  );
}
