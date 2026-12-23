import { memo, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Loader from '../components/common/Loader';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useEntitlement } from '../context/useEntitlement';
import { useToast } from '../components/feedback/FeedbackProvider';
import {
  dismissInsightAPICall, getReportV2APICall, listReportSnapshotsAPICall, restoreInsightAPICall,
} from '../util/api/report.api';
import { formatDisplayDate } from '../util/dates';
import ValueCards from './ValueCards';
import Rhythm from './Rhythm';
import { BestMoves, MoveButton, moveText, planPage, Simulator } from './WhatIf';
import { useRememberedOpen } from '../components/common/MoreOptions';
import HealthChecklist from './HealthChecklist';
import { FocusSection, WinsSection } from './FocusAndWins';
import HowCalculated from './HowCalculated';
import WeeklyAiSummary from './WeeklyAiSummary';
import { CompareLink, WhyChanged } from './Compare';
import { PointsBar } from './PointsBar';
import { pointsBreakdown } from './scorePoints';
import UpgradePrompt from '../components/common/UpgradePrompt';
import { formatPercent } from '../util/numbers';
import { insightText } from './insightText';
import styles from './ReportPage.module.css';
import { FLAGS, useFlag } from '../context/useFlag';
import ScoreDial from '../components/progress/ScoreDial';
import PageHeader from '../components/layout/PageHeader';

const WHOLE_INSIGHT = '_';
const FOLLOW_THROUGH_DAYS = 28;

/** Where an insight's button goes and what it says: the first entity it names, or the values page. */
export function insightCta(insight) {
  const first = insight.entity_ids?.[0];
  const goal = (labelKey) => ({ labelKey, to: first ? `/app/goals/${first}` : '/app/values' });
  switch (insight.code) {
    case 'VALUES_WITHOUT_GOALS': return { labelKey: 'cta.add_goal', to: first ? `/app/values/${first}` : '/app/values' };
    case 'GOALS_WITHOUT_TARGETS': return goal('cta.add_targets');
    case 'GOALS_OVERDUE': return goal('cta.update_deadline');
    case 'GOALS_DUE_SOON': return goal('cta.open_goal');
    case 'GOALS_NO_ACTIONS': return goal('cta.plan_action');
    case 'GOALS_STALE': return goal('cta.check_in');
    case 'ACTION_NEVER_DONE': {                          // RP-03: the page that holds the action, to change its plan
      const action = insight.params?.first;
      return { labelKey: 'cta.change_plan', to: action?.goal_id || action?.value_id ? planPage(action.goal_id, action.value_id) : '/app/values' };
    }
    default: return { labelKey: 'cta.review_importance', to: first ? `/app/values/${first}` : '/app/values' };
  }
}

/** `problems` without entity `id` in insight `code` (or in every insight when `code` is null); empty insights go. */
export function withoutEntity(problems, code, id) {
  return problems
    .map((item) => ((code === null || item.code === code) && item.entity_ids.includes(id)
      ? { ...item, entity_ids: item.entity_ids.filter((eid) => eid !== id) } : item))
    .filter((item) => item.entity_ids.length || !(code === null || item.code === code));
}

/** I-02.26: scores of different calculations aren't a trend. */
const newRules = (previous, version) => !!(previous?.algorithm_version && version && previous.algorithm_version !== version);

/** "up" / "down" / "same" against the previous snapshot, or null when there is nothing to compare. */
export function trendOf(score, previous, version) {
  if (typeof score !== 'number' || typeof previous?.alignment !== 'number' || newRules(previous, version)) return null;
  const delta = score - previous.alignment;
  return { key: delta > 0 ? 'up' : delta < 0 ? 'down' : 'same', delta: Math.abs(delta), date: previous.created_at };
}

const TREND_ICON = { up: 'trend-up', down: 'trend-down', same: 'trend-flat' };

/** Score and follow-through. `why` adds "Why it changed" (latest two snapshots: the live report only). */
export function SummaryCard({ report, previous, why = true, breakdown = null }) {
  const { t } = useTranslation('report');
  const score = report.metrics?.alignment;
  const rate = report.metrics?.follow_through;
  const counts = report.inputs_summary?.follow_through || {};
  const trend = trendOf(score, previous, report.algorithm_version);
  return (
    <section aria-labelledby="report-summary" className={styles.card}>
      <h2 id="report-summary" className={styles.cardTitle}>{t('page.summary')}</h2>
      <div className={styles.metrics}>
        <div>
          <h3 className={styles.metricName}>{t('page.score')}</h3>
          {typeof score === 'number' ? (
            <>
              <div className="d-flex align-items-center gap-3">
                <ScoreDial score={score} size={72} />
                <p className={styles.number} aria-label={t('page.score_value', { score })}>
                  {score}<span className={styles.unit} aria-hidden="true">/100</span>
                </p>
              </div>
              <p className={`${styles.trend} ${trend ? styles[trend.key] : ''}`}>
                {trend ? (
                  <><Icon name={TREND_ICON[trend.key]} className="me-1" />
                    {t(`page.trend_${trend.key}`, { delta: trend.delta, date: formatDisplayDate(trend.date) })}</>
                ) : newRules(previous, report.algorithm_version)
                  ? t('page.trend_new_rules', { date: formatDisplayDate(previous.created_at) }) : t('page.trend_none')}
              </p>
            </>
          ) : <p>{t('page.score_none')}</p>}
          <p className={styles.help}>{t('page.score_help')}</p>
          <PointsBar breakdown={breakdown} />
          {why && <WhyChanged />}
        </div>
        <div>
          <h3 className={styles.metricName}>{t('page.follow_through')}</h3>
          {typeof rate === 'number' ? (
            <>
              <p className={styles.number}>{formatPercent(rate)}</p>
              <p className={styles.trend}>{t('page.follow_through_counts', { done: counts.done ?? 0, expected: counts.expected ?? 0 })}</p>
            </>
          ) : <p>{t('page.follow_through_none')}</p>}
          <p className={styles.help}>{t('page.follow_through_help', { days: FOLLOW_THROUGH_DAYS })}</p>
        </div>
      </div>
    </section>
  );
}

/** The top steps; `readOnly` (a saved report, RP-01) lists what it suggested, without buttons. */
export function NextSteps({ insights, onHide, readOnly = false }) {
  const { t } = useTranslation('report');
  return (
    <section aria-labelledby="report-next" className={styles.card}>
      <h2 id="report-next" className={styles.cardTitle}>{t('page.next_steps')}</h2>
      {insights.length ? (
        <ol className={styles.steps}>
          {/* I-02.27: the page's one primary is the best move above; a saved report has none */}
          {insights.map((insight) => {
            const text = insightText(t, insight);
            const cta = insightCta(insight);
            return (
              <li key={insight.code} className={styles.step}>
                <span className={styles.stepText}>{text}</span>
                {!readOnly && <span className={`${styles.stepButtons} cs-gap`}>
                  <Link className={`btn btn-secondary btn-sm`} to={cta.to}>{t(cta.labelKey)}</Link>
                  <button type="button" className="btn btn-ghost btn-sm" aria-label={t('page.hide_named', { text })}
                    onClick={() => onHide(insight)}>{t('page.hide')}</button>
                </span>}
              </li>
            );
          })}
        </ol>
      ) : <p className="m-0">{t('page.next_none')}</p>}
    </section>
  );
}

/**
 * The one thing to do next (I-02.27): the move that raises the score most, else the first next step, else "nothing".
 * The full lists are under Details.
 */
function BestMove({ moves, insights, values }) {
  const { t } = useTranslation('report');
  const titles = Object.fromEntries(values.map((v) => [v._id, v.title]));
  const move = (Array.isArray(moves) ? moves : []).find((item) => titles[item.value_id] !== undefined);
  const cta = !move && insights.length ? insightCta(insights[0]) : null;
  return (
    <section aria-labelledby="report-best-move" className={styles.card}>
      <h2 id="report-best-move" className={styles.cardTitle}>{t('page.best_move')}</h2>
      <p className={cta || move ? 'mb-2' : 'm-0'}>
        {move ? moveText(t, move, titles[move.value_id]) : cta ? insightText(t, insights[0]) : t('page.next_none')}
      </p>
      {move && <MoveButton move={move} variant="primary" />}
      {cta && <Link className="btn btn-primary btn-sm" to={cta.to}>{t(cta.labelKey)}</Link>}
    </section>
  );
}

/** Everything beyond the score, the next move and the values (I-02.27); open or closed as the user left it. */
function Details({ children }) {
  const { t } = useTranslation('report');
  const [open, setOpen] = useRememberedOpen('report-details');
  return (
    <details className={`${styles.wide} ${styles.more}`} open={open} onToggle={(event) => {
      if (event.target === event.currentTarget) setOpen(event.currentTarget.open, false);   // also printing, not remembered
    }}>
      <summary className={`${styles.card} ${styles.moreSummary}`} onClick={(event) => { event.preventDefault(); setOpen(!open); }}>
        <h2 className={styles.cardTitle}>{t('page.details')}</h2>
        <span className={styles.help}>{t('page.details_help')}</span>
      </summary>
      <div className={styles.moreBody}>{children}</div>
    </details>
  );
}

/**
 * /app/report (I-02.09, plans/02 §2.5 + §2.8): a page, not a dialog, so the back button and deep links work.
 * I-02.27: one screen answers "how am I doing and what next": the score with its trend and follow-through, the best
 * next move, and the value cards (I-02.10). Under Details: the AI recap, all moves, the top 3 next steps (fix, or "Hide
 * for 30 days", I-02.16), goal health (I-02.11), Focus and Wins (I-02.12), rhythm, "Try it yourself", compare and
 * "How is this calculated?" (I-02.13).
 * Two columns from 992 px, one below.
 */
const ReportPage = memo(function ReportPage({ values = [], goals = [], updateGoal }) {
  const { t } = useTranslation('report');
  const reportV2 = useFlag(FLAGS.REPORT_V2, true) !== false;      // I-14.09
  const simulatorOn = useFlag(FLAGS.REPORT_SIMULATOR, true) !== false;   // RI-002
  const { profile } = useAuth();
  const canCompare = useEntitlement('reports.compare') !== false;   // I-07.14: paid tiers
  const toast = useToast();
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [report, setReport] = useState(null);
  const [previous, setPrevious] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!userId) return;
    getReportV2APICall(userId, tokenRef.current, setReport, (err) => setError(err?.message || t('load_failed')));
    listReportSnapshotsAPICall(userId, 1, tokenRef.current, (list) => setPrevious(Array.isArray(list) ? list[0] || null : null),
      () => setPrevious(null));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  const setTop = (update) => setReport((prev) => ({ ...prev, insights: { ...prev.insights, top: update(prev.insights.top) } }));

  const hide = (insight) => {
    setTop((top) => top.filter((item) => item.code !== insight.code));
    const putBack = () => setTop((top) => (top.some((i) => i.code === insight.code) ? top : [...top, insight]
      .sort((a, b) => b.priority - a.priority)));
    dismissInsightAPICall(userId, insight.code, WHOLE_INSIGHT, tokenRef.current, () => {
      toast.undoable(t('page.hidden'), (done, fail) => restoreInsightAPICall(userId, insight.code, WHOLE_INSIGHT,
        tokenRef.current, () => { putBack(); done(); }, fail));
    }, (err) => { putBack(); toast.error(err, t('page.hide_failed')); });
  };

  // Printing (I-02.15) opens the collapsed sections first, so "How is this calculated?" and the chart's numbers print.
  const pageRef = useRef(null);
  useEffect(() => {
    const openAll = () => pageRef.current?.querySelectorAll('details').forEach((item) => { item.open = true; });
    window.addEventListener('beforeprint', openAll);
    return () => window.removeEventListener('beforeprint', openAll);
  }, []);
  const print = () => {
    pageRef.current?.querySelectorAll('details').forEach((item) => { item.open = true; });
    window.print();
  };

  const setProblems = (update) => setReport((prev) => ({ ...prev, insights: { ...prev.insights, problems: update(prev.insights.problems || []) } }));

  // I-02.16 per entity: hide one goal from one insight for 30 days; Undo brings the row back.
  const hideEntity = (code, id) => {
    const before = report.insights?.problems || [];
    setProblems(() => withoutEntity(before, code, id));
    dismissInsightAPICall(userId, code, id, tokenRef.current, () => {
      toast.undoable(t('page.hidden'), (done, fail) => restoreInsightAPICall(userId, code, id, tokenRef.current,
        () => { setProblems(() => before); done(); }, fail));
    }, (err) => { setProblems(() => before); toast.error(err, t('page.hide_failed')); });
  };

  const achieve = (goal) => {
    updateGoal(userId, goal._id, { achieved: true }, tokenRef.current, () => {
      setProblems((problems) => withoutEntity(problems, null, goal._id));
      toast.success(t('checklist.achieved', { title: goal.title }));
    }, (err) => toast.error(err, t('checklist.achieve_failed')));
  };

  const breakdown = report ? pointsBreakdown(report.metrics?.by_value, values, report.metrics?.alignment) : null;   // RP-02

  if (error) {
    return <Alert variant="danger" className="m-3"><Icon name="frown" className="me-2" />{error}</Alert>;
  }
  if (!report) {
    return (
      <div className="p-4" role="status">
        <Loader size={20} className="me-2" />{t('loading')}
      </div>
    );
  }
  return (
    <div className={styles.page} ref={pageRef}>
      {/* DS-15: page header; the report's links are secondary (the next-step rows carry the one primary) */}
      <PageHeader className={`${styles.wide} px-0`} title={t('common:nav.report')} purpose={t('common:page_purpose.report')}
        actions={(
          <div className={`${styles.toolbar} cs-gap`}>
            {reportV2 && (
              <>
                <Link className="btn btn-ghost btn-sm" to="/app/review">
                  <Icon name="calendar-check" className="me-1" />{t('review.link')}
                </Link>
                <Link className="btn btn-ghost btn-sm" to="/app/report/history">
                  <Icon name="report" className="me-1" />{t('history.link')}
                </Link>
              </>
            )}
            <button type="button" className="btn btn-ghost btn-sm" onClick={print}>
              <Icon name="file-pdf" className="me-1" />{t('pdf.save')}
            </button>
          </div>
        )} />
      <div className={styles.main}>
        <SummaryCard report={report} previous={previous} breakdown={breakdown} />
        <BestMove moves={report.moves} insights={report.insights?.top || []} values={values} />
      </div>
      <div className={styles.side}>
        <ValueCards values={values} byValue={report.metrics?.by_value} rhythm={report.rhythm?.by_value} points={breakdown?.byId} />
      </div>
      <Details>
        <div className={styles.main}>
          <WeeklyAiSummary />
          <BestMoves moves={report.moves} values={values} />
          <NextSteps insights={report.insights?.top || []} onHide={hide} />
          <HealthChecklist problems={report.insights?.problems || []} goals={goals} onHide={hideEntity} onAchieve={achieve} />
        </div>
        <div className={styles.side}>
          <FocusSection values={values} goals={goals}
            focus={(report.insights?.problems || []).find((item) => item.code === 'FOCUS')} />
          <WinsSection wins={report.insights?.wins || []} goals={goals} streak={report.rhythm?.streak ?? 0} />
        </div>
        <Rhythm rhythm={report.rhythm} />
        {simulatorOn && values.length > 1 && <Simulator values={values} goals={goals} current={report.metrics?.alignment ?? null} />}
        {canCompare ? <CompareLink /> : <UpgradePrompt feature="reports.compare" className={styles.wide} />}
        <HowCalculated report={report} values={values} />
      </Details>
    </div>
  );
});

export default ReportPage;
