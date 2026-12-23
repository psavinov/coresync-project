import { memo, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { compareReportsAPICall, explainScoreAPICall, listReportSnapshotsAPICall } from '../util/api/report.api';
import { formatDisplayDate } from '../util/dates';
import { formatPercent } from '../util/numbers';
import { useEntitlement } from '../context/useEntitlement';
import { trackEvent } from '../analytics/client';
import EmptyState from '../components/common/EmptyState';
import PageHeader from '../components/layout/PageHeader';
import UpgradePrompt from '../components/common/UpgradePrompt';
import { ScoreMoves } from './PointsBar';
import { scoreMoves } from './scorePoints';
import styles from './ReportPage.module.css';

const SNAPSHOT_CHOICES = 26;   // about half a year of weekly reports
const STATUS_KEY = { aligned: 'aligned', needs_attention: 'under', over_invested: 'over', none: 'none' };

/** One localized sentence per reason from GET /reports/why (`report:why.*`, lower-case codes). */
export function reasonText(t, reason) {
  const params = { ...reason.params };
  if (reason.code === 'SCORE_CHANGED') {
    params.delta = params.delta > 0 ? `+${params.delta}` : String(params.delta);
    params.since = formatDisplayDate(params.since);
  }
  if (reason.code === 'CHECK_INS_CHANGED') {          // RI-001: more, fewer or the same as before
    const diff = params.to - params.from;
    const key = diff > 0 ? 'more' : diff < 0 ? 'fewer' : 'same';
    return t(`why.check_ins_${key}`, { count: params.to, diff: Math.abs(diff), days: params.days });
  }
  if (reason.code === 'VALUE_STATUS_CHANGED') {
    params.from = t(`overview.status.${STATUS_KEY[params.from] || 'none'}`);
    params.to = t(`overview.status.${STATUS_KEY[params.to] || 'none'}`);
  }
  return t(`why.${reason.code.toLowerCase()}`, { ...params, defaultValue: reason.code });
}

function Reasons({ reasons }) {
  const { t } = useTranslation('report');
  return (
    <ul className={styles.howList}>
      {reasons.map((reason, i) => <li key={`${reason.code}-${i}`}>{reasonText(t, reason)}</li>)}
    </ul>
  );
}

/** Summary card's "Why it changed" (I-02.24): between the latest two snapshots, what moved the score per value
 *  (RP-02) and the reasons; nothing until there are two. */
export const WhyChanged = memo(function WhyChanged() {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const [why, setWhy] = useState(null);
  useEffect(() => {
    if (!profile?._id) return;
    explainScoreAPICall(profile._id, null, null, profile.token, (data) => setWhy(data || null), () => setWhy(null));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?._id]);
  const moves = why?.by_value && why.same_algorithm !== false ? scoreMoves(why.by_value, why.alignment) : null;
  const reasons = (why?.reasons || []).filter((r) => !(moves && r.code === 'SCORE_CHANGED'));   // the waterfall says it
  if (!reasons.length && !moves) return null;
  return (
    <div className={styles.why}>
      <ScoreMoves moves={moves} />
      {reasons.length > 0 && (
        <>
          <h3 className={`${styles.metricName} mt-2`}>{t('why_title')}</h3>
          <Reasons reasons={reasons} />
        </>
      )}
    </div>
  );
});

/** Report page: compare moved to a page of its own (RP-01); this card leads there. */
export function CompareLink() {
  const { t } = useTranslation('report');
  return (
    <section className={`${styles.card} ${styles.wide}`} aria-labelledby="report-compare">
      <h2 id="report-compare" className={styles.cardTitle}>{t('compare.title')}</h2>
      <p className={styles.help}>{t('compare.link_body')}</p>
      <Link className="btn btn-secondary btn-sm mt-2" to="/app/report/compare">{t('compare.link_cta')}</Link>
    </section>
  );
}

/** Rows for the per-value view: every value on either side, most important (now) first; `scale` is the largest share. */
export function valueRows(byValue = {}) {
  const rows = Object.entries(byValue).map(([id, row]) => ({ id, ...row }));
  rows.sort((x, y) => ((y.after?.importance ?? -1) - (x.after?.importance ?? -1)) || String(x.title).localeCompare(String(y.title)));
  const shares = rows.flatMap((r) => [r.before, r.after]).filter(Boolean).flatMap((side) => [side.importance, side.effort]);
  const scale = Math.max(0.1, ...shares.filter((n) => typeof n === 'number'));
  return { rows, scale };
}

/** One share before → after: a track with a hollow dot (earlier) and a filled dot (later); the numbers are text. */
function Dumbbell({ label, from, to, scale }) {
  const { t } = useTranslation('report');
  const pos = (n) => `${Math.min(100, (n / scale) * 100)}%`;
  const show = (n) => (typeof n === 'number' ? formatPercent(n) : t('compare.none'));
  const both = typeof from === 'number' && typeof to === 'number';
  return (
    <div className={`${styles.barRow} ${styles.dumbbellRow}`}>
      <span className={styles.barLabel}>{label}</span>
      <span className={styles.dumbbell} aria-hidden="true">
        {both && <span className={styles.dumbbellLine} style={{ insetInlineStart: pos(Math.min(from, to)), width: `calc(${pos(Math.max(from, to))} - ${pos(Math.min(from, to))})` }} />}
        {typeof from === 'number' && <span className={`${styles.dot} ${styles.dotBefore}`} style={{ insetInlineStart: pos(from) }} />}
        {typeof to === 'number' && <span className={`${styles.dot} ${styles.dotAfter}`} style={{ insetInlineStart: pos(to) }} />}
      </span>
      <span className={styles.dumbbellValue}>{t('compare.status_change', { from: show(from), to: show(to) })}</span>
    </div>
  );
}

const statusLabel = (t, status) => t(`overview.status.${STATUS_KEY[status] || 'none'}`);

function ValueRow({ row, scale }) {
  const { t } = useTranslation('report');
  const { before, after } = row;
  let change = null;
  if (!before) change = t('compare.value_new');
  else if (!after) change = t('compare.value_removed');
  else if (before.status !== after.status) change = t('compare.status_change', { from: statusLabel(t, before.status), to: statusLabel(t, after.status) });
  return (
    <li className={styles.valueCard}>
      <div className={styles.valueHead}>
        <h3 className={styles.valueTitle}>{row.title || t('snapshot.gone_goal')}</h3>
        {change ? <span className={`${styles.chip} ${styles[`chip_${STATUS_KEY[after?.status] || 'none'}`]}`}>{change}</span>
          : after && <span className={styles.help}>{statusLabel(t, after.status)}</span>}
      </div>
      <Dumbbell label={t('values.importance')} from={before?.importance} to={after?.importance} scale={scale} />
      <Dumbbell label={t('values.effort')} from={before?.effort} to={after?.effort} scale={scale} />
    </li>
  );
}

function Headline({ label, from, to, percent, comparable = true }) {
  const { t } = useTranslation('report');
  const show = (n) => (typeof n === 'number' ? (percent ? formatPercent(n) : String(n)) : t('compare.none'));
  const delta = comparable && typeof from === 'number' && typeof to === 'number' ? to - from : null;
  const key = delta === null ? null : delta > 0.0001 ? 'up' : delta < -0.0001 ? 'down' : 'same';
  const amount = delta === null ? '' : percent ? formatPercent(Math.abs(delta)) : String(Math.abs(delta));
  return (
    <div>
      <h3 className={styles.metricName}>{label}</h3>
      <p className={styles.number}>{t('compare.status_change', { from: show(from), to: show(to) })}</p>
      {key && <p className={`${styles.trend} ${styles[key]}`}>{t(`compare.change_${key}`, { amount })}</p>}
    </div>
  );
}

/** Chips naming what changed between the two reports, goal names as the snapshots stored them. */
export function changeChips(t, diff, goals = []) {
  const live = new Map(goals.map((goal) => [goal._id, goal.title]));
  const name = (id) => diff.goal_titles?.[id] || live.get(id) || t('snapshot.gone_goal');
  return [
    ...diff.goals_achieved.map((id) => ({ key: `a-${id}`, icon: 'check', text: t('compare.chip_achieved', { title: name(id) }) })),
    ...diff.goals_added.map((id) => ({ key: `n-${id}`, icon: 'plus', text: t('compare.chip_added', { title: name(id) }) })),
    ...diff.goals_removed.map((id) => ({ key: `r-${id}`, icon: 'trash', text: t('compare.chip_removed', { title: name(id) }) })),
    ...(diff.goals_with_new_targets || []).map((id) => ({ key: `t-${id}`, icon: 'targets-ladder', text: t('compare.chip_targets', { title: name(id) }) })),
  ];
}

/**
 * /app/report/compare?a=&b= (I-02.19, RP-01): two saved reports side by side. The pair lives in the URL, so a
 * comparison can be reopened; with none given it's the latest two. Score and follow-through before → after, one
 * row per value (importance and effort share as a dumbbell, status change as a chip), what changed with names,
 * and the reasons for that pair (I-02.24). Paid tiers (`reports.compare`).
 */
export const ComparePage = memo(function ComparePage({ goals = [] }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const canCompare = useEntitlement('reports.compare') !== false;
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [params, setParams] = useSearchParams();
  const [snapshots, setSnapshots] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const a = params.get('a') || '';
  const b = params.get('b') || '';

  useEffect(() => {
    if (!userId || !canCompare) return;
    trackEvent('report_compare_opened', {});
    listReportSnapshotsAPICall(userId, SNAPSHOT_CHOICES, tokenRef.current, (list) => {
      const items = Array.isArray(list) ? list : [];
      setSnapshots(items);
      if (items.length > 1 && !params.get('a') && !params.get('b')) {
        setParams({ a: items[1].id, b: items[0].id }, { replace: true });   // default: the latest two
      }
    }, () => setSnapshots([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, canCompare]);

  useEffect(() => {
    if (!userId || !canCompare || !a || !b || a === b) { setResult(null); return; }
    setError('');
    compareReportsAPICall(userId, a, b, tokenRef.current, (diff) => {
      explainScoreAPICall(userId, a, b, tokenRef.current, (why) => setResult({ diff, reasons: why?.reasons || [] }),
        () => setResult({ diff, reasons: [] }));
    }, (err) => { setResult(null); setError(err?.status === 404 ? t('snapshot.gone_title') : err?.message || t('compare.failed')); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, canCompare, a, b]);

  const pick = (key) => (event) => {
    const next = { a, b, [key]: event.target.value };
    setParams(Object.fromEntries(Object.entries(next).filter(([, v]) => v)), { replace: true });
  };
  const label = (s) => t('compare.option', { date: formatDisplayDate(s.created_at), trigger: t(`compare.trigger.${s.trigger}`, { defaultValue: s.trigger }), score: s.alignment ?? '–' });
  const header = (
    <PageHeader className={`${styles.wide} px-0`} title={t('compare.title')} purpose={t('compare.purpose')}
      back={{ to: '/app/report/history', label: t('history.title') }} />
  );

  if (!canCompare) {
    return <div className={styles.page}>{header}<UpgradePrompt feature="reports.compare" className={styles.wide} /></div>;
  }
  if (snapshots === null) return <p className="p-4" role="status">{t('loading')}</p>;

  const diff = result?.diff;
  const { rows, scale } = valueRows(diff?.by_value);
  const listed = (result?.reasons || []).filter((r) => !['SCORE_CHANGED', 'CALCULATION_CHANGED'].includes(r.code));   // said above
  const chips = diff ? changeChips(t, diff, goals) : [];
  const open = (side) => ({ pathname: `/app/report/${diff[side].id}`, state: { from: 'compare' } });
  return (
    <div className={styles.page}>
      {header}
      <section className={`${styles.card} ${styles.wide}`} aria-label={t('compare.choose')}>
        {snapshots.length < 2 ? (
          <EmptyState compact>{t('compare.need_two')}</EmptyState>
        ) : (
          <div className={styles.pickers}>
            <label className="form-label" htmlFor="compare-a">{t('compare.from')}
              <select id="compare-a" className="form-select form-select-sm" value={a} onChange={pick('a')}>
                <option value="">{t('compare.choose')}</option>
                {snapshots.map((s) => <option key={s.id} value={s.id}>{label(s)}</option>)}
              </select>
            </label>
            <label className="form-label" htmlFor="compare-b">{t('compare.to')}
              <select id="compare-b" className="form-select form-select-sm" value={b} onChange={pick('b')}>
                <option value="">{t('compare.choose')}</option>
                {snapshots.map((s) => <option key={s.id} value={s.id}>{label(s)}</option>)}
              </select>
            </label>
          </div>
        )}
        {a && b && a === b && <p className={styles.howText}>{t('compare.same')}</p>}
        {error && <p className="text-danger mt-2 mb-0" role="alert"><Icon name="frown" className="me-1" />{error}</p>}
      </section>
      {diff && (
        <>
          <section className={`${styles.card} ${styles.wide}`} aria-labelledby="compare-summary" aria-live="polite">
            <h2 id="compare-summary" className={styles.cardTitle}>{t('compare.period', {
              from: formatDisplayDate(diff.a.created_at), to: formatDisplayDate(diff.b.created_at),
            })}</h2>
            {!diff.same_algorithm && <p className={styles.help}>{t('compare.algorithm_changed')}</p>}
            <div className={styles.metrics}>
              <Headline label={t('page.score')} from={diff.alignment.from} to={diff.alignment.to} comparable={diff.same_algorithm} />
              <Headline label={t('page.follow_through')} from={diff.follow_through.from} to={diff.follow_through.to} percent />
            </div>
            {diff.same_algorithm && <ScoreMoves moves={scoreMoves(diff.by_value, diff.alignment)} />}
            <div className={`${styles.toolbar} cs-gap mt-2`}>
              <Link className="btn btn-ghost btn-sm" to={open('a')}>{t('compare.open', { date: formatDisplayDate(diff.a.created_at) })}</Link>
              <Link className="btn btn-ghost btn-sm" to={open('b')}>{t('compare.open', { date: formatDisplayDate(diff.b.created_at) })}</Link>
            </div>
          </section>
          <section className={styles.card} aria-labelledby="compare-values">
            <h2 id="compare-values" className={styles.cardTitle}>{t('compare.per_value')}</h2>
            <p className={styles.help}>{t('compare.per_value_help')}</p>
            <ul className={`${styles.valueList} mt-2`}>
              {rows.map((row) => <ValueRow key={row.id} row={row} scale={scale} />)}
            </ul>
          </section>
          <section className={styles.card} aria-labelledby="compare-changes">
            <h2 id="compare-changes" className={styles.cardTitle}>{t('compare.changes')}</h2>
            {chips.length ? (
              <ul className={styles.chips}>
                {chips.map((chip) => <li key={chip.key} className={styles.chip}><Icon name={chip.icon} className="me-1" />{chip.text}</li>)}
              </ul>
            ) : <p className={styles.help}>{t('compare.no_changes')}</p>}
            {listed.length > 0 && (
              <>
                <h3 className={`${styles.metricName} mt-3`}>{t('why_title')}</h3>
                <Reasons reasons={listed} />
              </>
            )}
          </section>
        </>
      )}
    </div>
  );
});
