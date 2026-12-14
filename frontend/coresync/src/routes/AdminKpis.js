import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useEntitlement } from '../context/useEntitlement';
import { saveFile } from '../components/AccountSecurity';
import { adminMetricsAPICall, adminMetricsCsvAPICall } from '../util/api/user.api';
import { formatDisplayDate } from '../util/dates';
import Notice from '../components/common/Notice';

const W = 640;
const H = 200;
const PAD = { top: 12, right: 12, bottom: 24, left: 44 };
const RANGES = [30, 90, 365];
// Inline styles: a CSS module here would split the report's styles into another chunk (CSS budget, I-04.26).
const LINE = [{ stroke: 'var(--cs-chart-1)' }, { stroke: 'var(--cs-chart-2)', strokeDasharray: '6 3' },
  { stroke: 'var(--cs-chart-3)', strokeDasharray: '2 3' }];
const swatch = (i) => ({ display: 'inline-block', width: '1.25rem', borderTop: `2px ${['solid', 'dashed', 'dotted'][i]} var(--cs-chart-${i + 1})` });
const GRID = { stroke: 'var(--cs-border)' };
const AXIS = { fill: 'var(--cs-text-muted)', fontSize: 12 };
const PAGE = 'container-lg d-grid gap-3 pb-3';
// B-080: clear of the fixed 90 px header (Header.module.css), like the Help and Accessibility pages.
const PAGE_STYLE = { paddingTop: 'calc(90px + var(--cs-space-3))' };
const CARD = 'border rounded-3 p-3';

/** The §14.1 KPIs as charts: [id, series keys, percent?]. Column meanings: backend analytics/dashboard.py. */
export const CHARTS = [
  ['north_star', ['follow_through_users_7d']],
  ['active', ['dau', 'wau', 'mau']],
  ['signups', ['signups', 'cohort_size']],
  ['activation', ['activation_rate'], true],
  ['retention', ['retention_d1', 'retention_d7', 'retention_d30'], true],
  ['follow_through', ['follow_through_rate_7d'], true],
  ['nps', ['nps_score']],
  ['ai', ['ai_acceptance_rate_7d', 'ai_helpful_rate_7d'], true],     // I-16.11
];

const value = (row, key, percent) => {
  const v = row[key];
  if (typeof v !== 'number') return null;
  return percent ? Math.round(v * 1000) / 10 : v;
};

/** Axis bounds for the visible numbers: from min(0, lowest) to a rounded-up highest (at least 1). */
export function bounds(rows, keys, percent) {
  const nums = rows.flatMap((r) => keys.map((k) => value(r, k, percent))).filter((v) => v !== null);
  if (percent) return [0, 100];
  const lo = Math.min(0, ...nums);
  const hi = Math.max(1, ...nums);
  const step = 10 ** Math.floor(Math.log10(hi - lo || 1));
  return [Math.floor(lo / step) * step, Math.ceil(hi / step) * step];
}

function KpiChart({ id, keys, percent = false, rows }) {
  const { t } = useTranslation('common');
  const [lo, hi] = bounds(rows, keys, percent);
  const n = rows.length;
  const x = (i) => PAD.left + (n <= 1 ? (W - PAD.left - PAD.right) / 2 : (i * (W - PAD.left - PAD.right)) / (n - 1));
  const y = (v) => PAD.top + ((hi - v) * (H - PAD.top - PAD.bottom)) / (hi - lo || 1);
  const path = (key) => {
    let d = '';
    let pen = false;
    rows.forEach((row, i) => {
      const v = value(row, key, percent);
      if (v === null) { pen = false; return; }
      d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
      pen = true;
    });
    return d;
  };
  const label = (key) => t(`admin_kpis.series.${key}`);
  const show = (v) => (v === null ? '–' : `${v}${percent ? ' %' : ''}`);
  const latest = (key) => {
    for (let i = rows.length - 1; i >= 0; i -= 1) if (value(rows[i], key, percent) !== null) return value(rows[i], key, percent);
    return null;
  };
  const summary = keys.map((key) => `${label(key)}: ${show(latest(key))}`).join(', ');
  return (
    <section aria-labelledby={`kpi-${id}`} className={CARD}>
      <h2 id={`kpi-${id}`} className="h5">{t(`admin_kpis.chart.${id}`)}</h2>
      <p className="mb-1">{t('admin_kpis.latest', { values: summary })}</p>
      <figure className="m-0">
        {keys.length > 1 && (
          <ul className="list-inline mb-1" aria-hidden="true">
            {keys.map((key, i) => (
              <li key={key} className="list-inline-item"><span className="me-1" style={swatch(i)} />{label(key)}</li>
            ))}
          </ul>
        )}
        <svg viewBox={`0 0 ${W} ${H}`} className="d-block w-100 h-auto" role="img"
          aria-label={t('admin_kpis.chart_label', { title: t(`admin_kpis.chart.${id}`), count: n, values: summary })}>
          {[lo, (lo + hi) / 2, hi].map((tick) => (
            <g key={tick}>
              <line x1={PAD.left} x2={W - PAD.right} y1={y(tick)} y2={y(tick)} style={GRID} />
              <text x={PAD.left - 6} y={y(tick) + 4} style={AXIS} textAnchor="end">{tick}</text>
            </g>
          ))}
          {n > 0 && <text x={PAD.left} y={H - 6} style={AXIS}>{formatDisplayDate(rows[0].date)}</text>}
          {n > 1 && <text x={W - PAD.right} y={H - 6} style={AXIS} textAnchor="end">{formatDisplayDate(rows[n - 1].date)}</text>}
          {keys.map((key, i) => <path key={key} d={path(key)} fill="none" strokeWidth="2" style={LINE[i]} />)}
        </svg>
      </figure>
      <details>
        <summary>{t('admin_kpis.show_data')}</summary>
        <div className="table-responsive">
          <table className="table table-sm">
            <caption className="visually-hidden">{t(`admin_kpis.chart.${id}`)}</caption>
            <thead><tr><th scope="col">{t('admin_kpis.date')}</th>{keys.map((key) => <th key={key} scope="col">{label(key)}</th>)}</tr></thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.date}>
                  <th scope="row">{formatDisplayDate(row.date)}{row.complete ? '' : ` ${t('admin_kpis.so_far')}`}</th>
                  {keys.map((key) => <td key={key}>{show(value(row, key, percent))}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}

/**
 * /admin/kpis (I-14.07): the §14.1 KPIs from `metrics_daily` as accessible line charts (each with its numbers in a
 * table) and a CSV export for investor updates. Only for `admin.access`; the API enforces it (with MFA and a fresh
 * login), so its error is shown as is.
 */
export default function AdminKpis() {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const isAdmin = useEntitlement('admin.access');
  const [days, setDays] = useState(30);
  const [data, setData] = useState(null);
  const [problem, setProblem] = useState(null);
  const token = profile?.token;

  useEffect(() => {
    if (isAdmin !== true || !token) return;
    setData(null);
    setProblem(null);
    adminMetricsAPICall(days, token, setData, (error) => setProblem(error.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [days, isAdmin]);

  const download = () => adminMetricsCsvAPICall(days, token, ({ blob, filename }) => saveFile(blob, filename),
    (error) => setProblem(error.message));

  if (isAdmin === false) {
    return <div className={PAGE} style={PAGE_STYLE}><h1 className="h2">{t('admin_kpis.title')}</h1><p role="alert">{t('admin_kpis.forbidden')}</p></div>;
  }
  return (
    <div className={PAGE} style={PAGE_STYLE}>
      <div className="d-flex flex-wrap align-items-end gap-2">
        <h1 className="h2 me-auto mb-0">{t('admin_kpis.title')}</h1>
        <label className="form-label mb-0" htmlFor="kpi-range">{t('admin_kpis.range')}
          <select id="kpi-range" className="form-select form-select-sm" value={days} onChange={(e) => setDays(Number(e.target.value))}>
            {RANGES.map((n) => <option key={n} value={n}>{t('admin_kpis.days', { count: n })}</option>)}
          </select>
        </label>
        <button type="button" className="btn btn-ghost btn-sm" onClick={download} disabled={!data}>
          {t('admin_kpis.csv')}
        </button>
      </div>
      <p className="mb-0">{t('admin_kpis.intro')}</p>
      {problem && (
        <Notice variant="warning" role="alert" className="mb-0">
          {problem} <Link to="/settings/security">{t('admin_kpis.security_link')}</Link>
        </Notice>
      )}
      {!data && !problem && <p role="status">{t('admin_kpis.loading')}</p>}
      {data && data.items.length === 0 && <p>{t('admin_kpis.empty')}</p>}
      {data && data.items.length > 0 && CHARTS.map(([id, keys, percent]) => (
        <KpiChart key={id} id={id} keys={keys} percent={percent} rows={data.items} />
      ))}
    </div>
  );
}
