import { memo, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { listReportSnapshotsAPICall } from '../util/api/report.api';
import { formatDisplayDate } from '../util/dates';
import styles from './ReportPage.module.css';
import EmptyState from '../components/common/EmptyState';
import PageHeader from '../components/layout/PageHeader';
import UpgradePrompt from '../components/common/UpgradePrompt';
import { useEntitlement } from '../context/useEntitlement';

const HISTORY_LIMIT = 52;                       // a year of weekly reports
const W = 640;
const H = 240;
const PAD = { top: 16, right: 96, bottom: 28, left: 36 };
const TICKS = [0, 25, 50, 75, 100];

/**
 * Chart points, oldest first. Overall: alignment (0–100) and follow-through (as %); for one value: its importance
 * and effort shares (as %). Both lines share one 0–100 axis. Markers: goals achieved / values added since the
 * previous snapshot.
 */
export function historyPoints(snapshots, valueId = '') {
  // the list comes newest first; reversed, two reports saved in the same second keep their order (B-125)
  const ordered = [...snapshots].reverse().sort((a, b) => String(a.created_at).localeCompare(String(b.created_at)));
  return ordered.map((snap, i) => {
    const prev = ordered[i - 1];
    const pct = (n) => (typeof n === 'number' ? Math.round(n * 100) : null);
    const v = valueId ? snap.by_value?.[valueId] : null;
    return {
      id: snap.id,
      date: snap.created_at,
      newRules: !!prev && prev.algorithm_version !== snap.algorithm_version,      // I-02.26
      first: valueId ? pct(v?.importance) : (typeof snap.alignment === 'number' ? snap.alignment : null),
      second: valueId ? pct(v?.effort) : pct(snap.follow_through),
      achieved: prev ? (snap.goals_achieved || []).filter((id) => !(prev.goals_achieved || []).includes(id)).length : 0,
      added: prev ? (snap.values || []).filter((id) => !(prev.values || []).includes(id)).length : 0,
    };
  });
}

const x = (i, n) => PAD.left + (n <= 1 ? (W - PAD.left - PAD.right) / 2 : (i * (W - PAD.left - PAD.right)) / (n - 1));
const y = (v) => PAD.top + ((100 - v) * (H - PAD.top - PAD.bottom)) / 100;

/** `breaks`: the line stops where the calculation changed, so two scales aren't joined into one trend. */
function path(points, key, breaks = false) {
  let d = '';
  let pen = false;
  points.forEach((p, i) => {
    if (p[key] === null) { pen = false; return; }
    if (breaks && p.newRules) pen = false;
    d += `${pen ? 'L' : 'M'}${x(i, points.length).toFixed(1)},${y(p[key]).toFixed(1)}`;
    pen = true;
  });
  return d;
}

function lastOf(points, key) {
  for (let i = points.length - 1; i >= 0; i -= 1) if (points[i][key] !== null) return { i, v: points[i][key] };
  return null;
}

/**
 * /app/report/history (I-02.18): the score and follow-through over saved reports as one line chart (a single
 * 0–100 axis; a value toggle switches to that value's importance vs. effort share), markers where goals were
 * achieved or values added, a hover crosshair with a tooltip, a legend plus end labels, and the numbers as a table.
 * RP-01: touch (tap or drag) and keyboard (← → Home End, Enter opens) move the crosshair; the selected report opens
 * with a button, every table row links to its saved report and to a comparison with the one before.
 */
const ReportHistory = memo(function ReportHistory({ values = [] }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const [snapshots, setSnapshots] = useState(null);
  const [valueId, setValueId] = useState('');
  const [hover, setHover] = useState(null);
  const svgRef = useRef(null);
  const navigate = useNavigate();
  const canCompare = useEntitlement('reports.compare') !== false;

  useEffect(() => {
    if (!profile?._id) return;
    listReportSnapshotsAPICall(profile._id, HISTORY_LIMIT, profile.token,
      (list) => setSnapshots(Array.isArray(list) ? list : []), () => setSnapshots([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?._id]);

  const points = useMemo(() => historyPoints(snapshots || [], valueId), [snapshots, valueId]);
  const value = values.find((item) => item._id === valueId);
  const names = valueId
    ? [t('history.importance'), t('history.effort')]
    : [t('page.score'), t('page.follow_through')];
  const show = (n, second) => (n === null ? '–' : (second || valueId ? `${n}%` : String(n)));

  // RP-01: pointer events, so a tap or a drag moves the crosshair like the mouse does
  const onMove = (event) => {
    const box = svgRef.current?.getBoundingClientRect();
    if (!box || !points.length || !box.width) return;
    const px = ((event.clientX - box.left) / box.width) * W;
    let best = 0;
    points.forEach((p, i) => { if (Math.abs(x(i, points.length) - px) < Math.abs(x(best, points.length) - px)) best = i; });
    setHover(best);
  };
  const pointText = (p) => t('history.point', { date: formatDisplayDate(p.date), first: names[0], a: show(p.first), second: names[1], b: show(p.second, true) });
  const onLeave = (event) => { if (event.pointerType === 'mouse') setHover(null); };
  const openSnapshot = (point) => navigate(`/app/report/${point.id}`, { state: { from: 'history' } });
  // ← → (Home / End) move between reports, Enter opens the one in focus, Esc leaves it.
  const onKey = (event) => {
    const last = points.length - 1;
    const current = hover ?? last;
    const moves = { ArrowLeft: current - 1, ArrowRight: current + 1, Home: 0, End: last };
    if (event.key in moves) {
      event.preventDefault();
      const start = hover === null && event.key.startsWith('Arrow');      // the first arrow shows the newest; Home and End jump (B-125)
      setHover(Math.max(0, Math.min(last, start ? last : moves[event.key])));
    } else if (event.key === 'Enter' && hover !== null) {
      event.preventDefault();
      openSnapshot(points[hover]);
    } else if (event.key === 'Escape') {
      setHover(null);
    }
  };

  if (snapshots === null) return <p className="p-4" role="status">{t('loading')}</p>;

  const endFirst = lastOf(points, 'first');
  const endSecond = lastOf(points, 'second');
  const hovered = hover !== null ? points[hover] : null;

  return (
    <div className={styles.page}>
      <PageHeader id="history-title" className={`${styles.wide} px-0`} title={t('history.title')}
        purpose={t('common:page_purpose.history')} back={{ to: '/app/report', label: t('history.back') }} />
      <HistoryPlanNote className={`${styles.wide} mb-3`} />
      <section aria-labelledby="history-title" className={`${styles.card} ${styles.wide}`}>
        <div className="d-flex flex-wrap align-items-end gap-2 mb-2">
          {values.length > 0 && (
            <label className="form-label mb-0" htmlFor="history-value">{t('history.show')}
              <select id="history-value" className="form-select form-select-sm" value={valueId}
                onChange={(event) => { setValueId(event.target.value); setHover(null); }}>
                <option value="">{t('history.overall')}</option>
                {values.map((item) => <option key={item._id} value={item._id}>{item.title}</option>)}
              </select>
            </label>
          )}
        </div>

        {points.length < 2 ? (
          <EmptyState compact>{t('history.empty')}</EmptyState>
        ) : (
          <figure className={`m-0 ${styles.chart}`}>
            <ul className={styles.legend} aria-hidden="true">
              <li className={styles.legendItem}><span className={`${styles.swatch} ${styles.series1}`} />{names[0]}</li>
              <li className={styles.legendItem}><span className={`${styles.swatch} ${styles.series2}`} />{names[1]}</li>
              <li className={styles.legendItem}><span className={`${styles.markerKey} ${styles.markerAchieved}`} />{t('history.marker_achieved')}</li>
              <li className={styles.legendItem}><span className={`${styles.markerKey} ${styles.markerAdded}`} />{t('history.marker_added')}</li>
            </ul>
            {/* RP-01: the chart is a slider over the saved reports: ← → move, Enter opens */}
            <div className={styles.plot} tabIndex={0} role="slider" onKeyDown={onKey}
              aria-label={`${t('history.chart_label', { first: names[0], second: names[1], count: points.length })} ${t('history.chart_keys')}`}
              aria-valuemin={1} aria-valuemax={points.length} aria-valuenow={(hover ?? points.length - 1) + 1}
              aria-valuetext={pointText(points[hover ?? points.length - 1])}>
              <svg ref={svgRef} viewBox={`0 0 ${W} ${H}`} className={styles.lineChart} aria-hidden="true"
                onPointerMove={onMove} onPointerDown={onMove} onPointerLeave={onLeave}>
                {TICKS.map((tick) => (
                  <g key={tick}>
                    <line x1={PAD.left} x2={W - PAD.right} y1={y(tick)} y2={y(tick)} className={styles.grid} />
                    <text x={PAD.left - 6} y={y(tick) + 4} className={styles.axis} textAnchor="end">{tick}</text>
                  </g>
                ))}
                <text x={PAD.left} y={H - 8} className={styles.axis}>{formatDisplayDate(points[0].date)}</text>
                <text x={W - PAD.right} y={H - 8} className={styles.axis} textAnchor="end">
                  {formatDisplayDate(points[points.length - 1].date)}
                </text>
                {hovered && <line x1={x(hover, points.length)} x2={x(hover, points.length)} y1={PAD.top} y2={H - PAD.bottom} className={styles.crosshair} />}
                <path d={path(points, 'first', !valueId)} className={`${styles.line} ${styles.series1Line}`} />
                <path d={path(points, 'second', !!valueId)} className={`${styles.line} ${styles.series2Line}`} />
                {points.map((p, i) => (
                  <g key={p.id}>
                    {p.first !== null && <circle cx={x(i, points.length)} cy={y(p.first)} r={hover === i ? 5 : 3} className={styles.series1Dot} />}
                    {p.second !== null && <circle cx={x(i, points.length)} cy={y(p.second)} r={hover === i ? 5 : 3} className={styles.series2Dot} />}
                    {p.achieved > 0 && <rect x={x(i, points.length) - 4} y={H - PAD.bottom - 9} width="8" height="8" rx="1" className={styles.markerAchieved} />}
                    {p.added > 0 && <path d={`M${x(i, points.length)},${H - PAD.bottom - 20} l5,8 l-10,0 z`} className={styles.markerAdded} />}
                  </g>
                ))}
                {endFirst && <text x={x(endFirst.i, points.length) + 8} y={y(endFirst.v) + 4} className={styles.endLabel}>{names[0]}</text>}
                {endSecond && <text x={x(endSecond.i, points.length) + 8} y={y(endSecond.v) + (endFirst && Math.abs(endFirst.v - endSecond.v) < 8 ? 16 : 4)} className={styles.endLabel}>{names[1]}</text>}
              </svg>
              {hovered && (
                <div className={styles.tooltip} style={{ left: `${(x(hover, points.length) / W) * 100}%` }} aria-hidden="true">
                  <strong>{formatDisplayDate(hovered.date)}</strong>
                  <span>{names[0]}: {show(hovered.first)}</span>
                  <span>{names[1]}: {show(hovered.second, true)}</span>
                  {hovered.achieved > 0 && <span>{t('history.achieved', { count: hovered.achieved })}</span>}
                  {hovered.added > 0 && <span>{t('history.added', { count: hovered.added })}</span>}
                </div>
              )}
            </div>
            {hovered && (
              <div className={`${styles.toolbar} cs-gap mt-2`}>
                <Link className="btn btn-secondary btn-sm" to={`/app/report/${hovered.id}`} state={{ from: 'history' }}>
                  {t('history.open_date', { date: formatDisplayDate(hovered.date) })}
                </Link>
              </div>
            )}
            <figcaption className={styles.help}>
              {value ? t('history.caption_value', { title: value.title }) : t('history.caption')}
              {points.some((p) => p.newRules) && ` ${t('history.new_rules')}`}
            </figcaption>
            <details className={styles.details} open>
              <summary className={styles.detailsSummary}>{t('focus.show_numbers')}</summary>
              <table className="table table-sm w-auto mb-0">
                <thead>
                  <tr><th scope="col">{t('history.date')}</th><th scope="col">{names[0]}</th><th scope="col">{names[1]}</th><th scope="col">{t('history.events')}</th>
                    {canCompare && <th scope="col"><span className="visually-hidden">{t('compare.title')}</span></th>}</tr>
                </thead>
                <tbody>
                  {[...points].reverse().map((p, i, list) => (
                    <tr key={p.id}>
                      <td><Link to={`/app/report/${p.id}`} state={{ from: 'history' }}>{formatDisplayDate(p.date)}</Link></td>
                      <td>{show(p.first)}</td>
                      <td>{show(p.second, true)}</td>
                      <td>{[p.achieved && t('history.achieved', { count: p.achieved }), p.added && t('history.added', { count: p.added })].filter(Boolean).join(', ')}</td>
                      {canCompare && (
                        <td>{list[i + 1] && (
                          <Link to={`/app/report/compare?a=${list[i + 1].id}&b=${p.id}`}>{t('history.compare_previous')}</Link>
                        )}</td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </figure>
        )}
      </section>
    </div>
  );
});

export default ReportHistory;

/**
 * Plan 10: what the plan holds back on this page. Without the automatic weekly report nothing is saved on its own;
 * otherwise the number of saved reports kept. Nothing on a plan without limits.
 */
export function HistoryPlanNote({ className }) {
  const autoWeekly = useEntitlement('reports.auto_weekly');
  const kept = useEntitlement('reports.history.max_snapshots');
  const upgrades = useAuth()?.entitlements?.upgrades || {};
  if (autoWeekly === false) return <UpgradePrompt feature="reports.auto_weekly" className={className} />;
  if (typeof kept === 'number' && upgrades['reports.history.max_snapshots']) {
    return <UpgradePrompt feature="reports.history.max_snapshots" limit={kept} className={className} />;
  }
  return null;
}
