import { memo, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { compareReportsAPICall, explainScoreAPICall, listReportSnapshotsAPICall } from '../util/api/report.api';
import { formatDisplayDate } from '../util/dates';
import { formatPercent } from '../util/numbers';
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

/** Summary card's "Why it changed" (I-02.24): reasons between the latest two snapshots; nothing until there are two. */
export const WhyChanged = memo(function WhyChanged() {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const [reasons, setReasons] = useState([]);
  useEffect(() => {
    if (!profile?._id) return;
    explainScoreAPICall(profile._id, null, null, profile.token, (data) => setReasons(data?.reasons || []), () => setReasons([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?._id]);
  if (!reasons.length) return null;
  return (
    <div className={styles.why}>
      <h3 className={styles.metricName}>{t('why_title')}</h3>
      <Reasons reasons={reasons} />
    </div>
  );
});

function Delta({ label, from, to, percent }) {
  const { t } = useTranslation('report');
  const show = (n) => (typeof n === 'number' ? (percent ? formatPercent(n) : String(n)) : t('compare.none'));
  return <li>{t('compare.delta', { label, from: show(from), to: show(to) })}</li>;
}

/**
 * Compare two saved reports (I-02.19): two snapshot pickers (kept in the URL as `?a=&b=`, so a comparison can be
 * shared or reopened), then the score and follow-through change, what was added, removed or achieved, value status
 * changes and the reasons for that pair (I-02.24).
 */
export const CompareSection = memo(function CompareSection({ goals = [] }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [params, setParams] = useSearchParams();
  const [snapshots, setSnapshots] = useState([]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [openedWithPair] = useState(() => !!(params.get('a') && params.get('b')));   // a shared ?a=&b= link
  const a = params.get('a') || '';
  const b = params.get('b') || '';

  useEffect(() => {
    if (!userId) return;
    listReportSnapshotsAPICall(userId, SNAPSHOT_CHOICES, tokenRef.current, (list) => {
      const items = Array.isArray(list) ? list : [];
      setSnapshots(items);
      if (items.length > 1 && !params.get('a') && !params.get('b')) {
        setParams({ a: items[1].id, b: items[0].id }, { replace: true });   // default: the latest two
      }
    }, () => setSnapshots([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  useEffect(() => {
    if (!userId || !a || !b || a === b) { setResult(null); return; }
    setError('');
    compareReportsAPICall(userId, a, b, tokenRef.current, (diff) => {
      explainScoreAPICall(userId, a, b, tokenRef.current, (why) => setResult({ diff, reasons: why?.reasons || [] }),
        () => setResult({ diff, reasons: [] }));
    }, (err) => { setResult(null); setError(err?.message || t('compare.failed')); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, a, b]);

  const pick = (key) => (event) => {
    const next = { a, b, [key]: event.target.value };
    setParams(Object.fromEntries(Object.entries(next).filter(([, v]) => v)), { replace: true });
  };
  const label = (s) => t('compare.option', { date: formatDisplayDate(s.created_at), trigger: t(`compare.trigger.${s.trigger}`, { defaultValue: s.trigger }), score: s.alignment ?? '–' });
  const title = (id) => goals.find((goal) => goal._id === id)?.title;
  const named = (ids) => {
    const titles = ids.map((id) => title(id)).filter(Boolean);
    return titles.length ? `: ${titles.join(', ')}` : '';
  };

  return (
    <details className={`${styles.card} ${styles.wide}`} open={openedWithPair || undefined}>
      <summary className={styles.howSummary}>{t('compare.title')}</summary>
      {snapshots.length < 2 ? (
        <p className={`${styles.howText} text-muted`}>{t('compare.need_two')}</p>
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
      {error && <p className="text-danger" role="alert"><Icon name="frown" className="me-1" />{error}</p>}
      {result && (
        <div aria-live="polite">
          <p className={styles.help}>{t('compare.period', {
            from: formatDisplayDate(result.diff.a.created_at), to: formatDisplayDate(result.diff.b.created_at),
          })}{!result.diff.same_algorithm && ` ${t('compare.algorithm_changed')}`}</p>
          <ul className={styles.howList}>
            <Delta label={t('page.score')} from={result.diff.alignment.from} to={result.diff.alignment.to} />
            <Delta label={t('page.follow_through')} from={result.diff.follow_through.from} to={result.diff.follow_through.to} percent />
            {result.diff.values_added.length > 0 && <li>{t('compare.values_added', { titles: result.diff.values_added.map((v) => v.title).join(', ') })}</li>}
            {result.diff.values_removed.length > 0 && <li>{t('compare.values_removed', { titles: result.diff.values_removed.map((v) => v.title).join(', ') })}</li>}
            {result.diff.goals_added.length > 0 && <li>{t('compare.goals_added', { count: result.diff.goals_added.length })}{named(result.diff.goals_added)}</li>}
            {result.diff.goals_removed.length > 0 && <li>{t('compare.goals_removed', { count: result.diff.goals_removed.length })}</li>}
            {result.diff.goals_achieved.length > 0 && <li>{t('compare.goals_achieved', { count: result.diff.goals_achieved.length })}{named(result.diff.goals_achieved)}</li>}
          </ul>
          {result.reasons.length > 0 && (
            <>
              <h3 className={styles.metricName}>{t('why_title')}</h3>
              <Reasons reasons={result.reasons} />
            </>
          )}
        </div>
      )}
    </details>
  );
});
