import { memo, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Loader from '../components/common/Loader';
import Icon from '../components/common/Icon';
import EmptyState from '../components/common/EmptyState';
import PageHeader from '../components/layout/PageHeader';
import { useAuth } from '../context/AuthContext';
import { FLAGS, useFlag } from '../context/useFlag';
import { useEntitlement } from '../context/useEntitlement';
import { getReportSnapshotAPICall } from '../util/api/report.api';
import { trackEvent } from '../analytics/client';
import { formatDisplayDate } from '../util/dates';
import ValueCards from './ValueCards';
import HealthChecklist from './HealthChecklist';
import { WinsSection } from './FocusAndWins';
import HowCalculated from './HowCalculated';
import WeeklyAiSummary from './WeeklyAiSummary';
import { NextSteps, SummaryCard } from './ReportPage';
import { pointsBreakdown } from './scorePoints';
import styles from './ReportPage.module.css';

const CURRENT_ALGORITHM = '2.0';   // backend report/rules.py ALGORITHM_VERSION
const SOURCES = ['history', 'notification', 'compare', 'review', 'pager'];

/**
 * A saved report's values and goals with the names it stored; older snapshots (no titles) fall back to the live
 * item, then to "a goal that no longer exists". Colours always come from the live value.
 */
export function snapshotItems(snapshot, liveValues, liveGoals, goneLabel) {
  const value = new Map(liveValues.map((v) => [v._id, v]));
  const goal = new Map(liveGoals.map((g) => [g._id, g]));
  return {
    values: (snapshot.values || []).map((v) => ({
      ...v, color: value.get(v._id)?.color, title: v.title || value.get(v._id)?.title || goneLabel,
    })),
    goals: (snapshot.goals || []).map((g) => ({
      ...g, title: g.title || goal.get(g._id)?.title || goneLabel, gone: !goal.has(g._id),
    })),
  };
}

/** The snapshot in the shape the live report's cards read. */
export function asReport(snapshot) {
  return {
    algorithm_version: snapshot.algorithm_version,
    metrics: snapshot.metrics || {},
    insights: snapshot.insights || { problems: [], top: [], wins: [] },
    inputs_summary: { follow_through: snapshot.metrics?.follow_through_counts || {}, rules: snapshot.rules || {} },
  };
}

/**
 * /app/report/:reportId (RP-01): one saved report as it was, read-only. Built from the snapshot alone (metrics,
 * insights, the names it stored, its own rules), so it reads the same a month later. Previous / next page through
 * the saved reports; no Hide, Fix or Achieve buttons. A report hidden by the plan's retention, deleted or not the
 * user's own gets one friendly "no longer available" state.
 */
const SnapshotPage = memo(function SnapshotPage({ reportId, values = [], goals = [] }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const { state: navState } = useLocation();
  const canCompare = useEntitlement('reports.compare') !== false;
  const recapOn = useFlag(FLAGS.REPORT_RECAP, true) !== false;      // RI-002
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [snapshot, setSnapshot] = useState(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    if (!userId || !reportId) return;
    setSnapshot(null);
    setMissing(false);
    getReportSnapshotAPICall(userId, reportId, tokenRef.current, setSnapshot, () => setMissing(true));
    const source = SOURCES.includes(navState?.from) ? navState.from : 'link';
    trackEvent('report_snapshot_opened', { source });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, reportId]);

  const gone = t('snapshot.gone_goal');
  const items = useMemo(() => (snapshot ? snapshotItems(snapshot, values, goals, gone) : null),
    [snapshot, values, goals, gone]);

  const header = (
    <PageHeader className={`${styles.wide} px-0`} title={t('snapshot.title')} purpose={t('snapshot.purpose')}
      back={{ to: '/app/report/history', label: t('history.title') }} />
  );

  if (missing) {
    return (
      <div className={styles.page}>
        {header}
        <section className={`${styles.card} ${styles.wide}`}>
          <EmptyState action={<Link className="btn btn-secondary" to="/app/report/history">{t('history.title')}</Link>}>
            <strong>{t('snapshot.gone_title')}</strong> {t('snapshot.gone_body')}
          </EmptyState>
        </section>
      </div>
    );
  }
  if (!snapshot || !items) {
    return <div className="p-4" role="status"><Loader size={20} className="me-2" />{t('loading')}</div>;
  }

  const report = asReport(snapshot);
  const breakdown = pointsBreakdown(report.metrics.by_value, items.values, report.metrics.alignment);   // RP-02
  const trigger = t(`compare.trigger.${snapshot.trigger}`, { defaultValue: snapshot.trigger });
  const pager = (where) => ({ pathname: `/app/report/${snapshot[where].id}`, state: { from: 'pager' } });
  return (
    <div className={styles.page}>
      {header}
      <nav className={`${styles.card} ${styles.wide} ${styles.banner}`} aria-label={t('snapshot.nav')}>
        <p className="m-0">
          <Icon name="calendar" className="me-1" />
          <strong>{t('snapshot.banner', { date: formatDisplayDate(snapshot.created_at), trigger })}</strong>
          {' '}<span className={styles.help}>{t('snapshot.readonly')}</span>
        </p>
        {snapshot.algorithm_version !== CURRENT_ALGORITHM && (
          <p className={styles.help}>{t('snapshot.rules_changed', { version: snapshot.algorithm_version })}</p>
        )}
        <div className={`${styles.toolbar} cs-gap mt-2`}>
          {snapshot.previous && (
            <Link className="btn btn-ghost btn-sm" to={pager('previous')}>
              <Icon name="chevron-left" className="me-1" />{t('snapshot.previous')}
            </Link>
          )}
          {snapshot.next && (
            <Link className="btn btn-ghost btn-sm" to={pager('next')}>
              {t('snapshot.next')}<Icon name="chevron-right" className="ms-1" />
            </Link>
          )}
          {canCompare && snapshot.previous && (
            <Link className="btn btn-ghost btn-sm" to={`/app/report/compare?a=${snapshot.previous.id}&b=${snapshot._id}`}>
              {t('snapshot.compare_previous')}
            </Link>
          )}
          {recapOn && (
            <Link className="btn btn-ghost btn-sm" to={`/app/report/${snapshot._id}/recap?from=report`}>
              <Icon name="sparkles" className="me-1" />{t('recap.play')}
            </Link>
          )}
          <Link className="btn btn-secondary btn-sm" to="/app/report">{t('snapshot.today')}</Link>
        </div>
      </nav>
      <div className={styles.main}>
        <SummaryCard report={report} previous={snapshot.previous} why={false} breakdown={breakdown} />
        <WeeklyAiSummary stored={snapshot.ai_summary || null} />
        <NextSteps insights={report.insights.top || []} readOnly />
        <HealthChecklist problems={report.insights.problems || []} goals={items.goals} readOnly />
      </div>
      <div className={styles.side}>
        <ValueCards values={items.values} byValue={report.metrics.by_value} points={breakdown?.byId} readOnly />
        <WinsSection wins={report.insights.wins || []} goals={items.goals} streak={null} />
      </div>
      <HowCalculated report={report} values={items.values} />
    </div>
  );
});

export default SnapshotPage;
