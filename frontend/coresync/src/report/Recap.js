import { useEffect, useRef, useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import EmptyState from '../components/common/EmptyState';
import PageHeader from '../components/layout/PageHeader';
import { useAuth } from '../context/AuthContext';
import { FLAGS, useFlag } from '../context/useFlag';
import { trackEvent } from '../analytics/client';
import { getReportRecapAPICall } from '../util/api/report.api';
import { formatDisplayDate } from '../util/dates';
import { insightText } from './insightText';
import { insightCta } from './ReportPage';
import styles from './ReportPage.module.css';

const SWIPE_PX = 50;
const NONE = '–';
const SOURCES = ['notification', 'report', 'link'];

function WeekCard({ t, params }) {
  const { alignment, delta, done, expected } = params;
  return (
    <>
      <p className={styles.recapBig}>{alignment ?? NONE} <span className={styles.recapOf}>{t('recap.of_100')}</span></p>
      {typeof delta === 'number' && (
        <p className={styles.recapLine}>
          {delta > 0 ? t('recap.week.up', { count: delta }) : delta < 0 ? t('recap.week.down', { count: -delta }) : t('recap.week.same')}
        </p>
      )}
      <p className={styles.recapLine}>{expected ? t('recap.week.done', { done, expected }) : t('recap.week.none')}</p>
    </>
  );
}

function MoverCard({ t, params }) {
  if (params.steady) return <p className={styles.recapLine}>{t('recap.mover.steady')}</p>;
  const title = params.title || t('snapshot.gone_goal');
  return (
    <p className={styles.recapLine}>
      <Icon name={params.delta > 0 ? 'trend-up' : 'trend-down'} className="me-2" />
      {params.delta > 0 ? t('recap.mover.gained', { value: title, count: params.delta })
        : t('recap.mover.lost', { value: title, count: -params.delta })}
    </p>
  );
}

function FocusCard({ t, params }) {
  return (
    <>
      <p className={styles.recapLine}>{t('recap.focus.moved', { moved: params.moved, count: params.total })}</p>
      <ul className={styles.recapList}>
        {params.goals.map((goal) => (
          <li key={goal.goal_id}>
            <Link to={`/app/goals/${goal.goal_id}`}>{goal.title}</Link>{': '}
            {goal.achieved ? <strong><Icon name="check" className="me-1" />{t('recap.focus.achieved')}</strong>
              : !goal.has_actions ? <>{t('recap.focus.no_actions')}{' '}
                <Link to={`/app/goals/${goal.goal_id}?edit=action`}>{t('cta.plan_action')}</Link></>
                : goal.expected ? t('recap.focus.done', { done: goal.done, expected: goal.expected })
                  : t('recap.focus.nothing_due')}
          </li>
        ))}
      </ul>
    </>
  );
}

function WinsCard({ t, params }) {
  return (
    <ul className={styles.recapList}>
      {params.best && (
        <li><span className={styles.recapBadge}><Icon name="sparkles" className="me-1" />{t(`recap.wins.best_${params.best}`)}</span></li>
      )}
      {params.achieved.map((title, i) => (
        <li key={`${title}-${i}`}><Icon name="check" className="me-1" />{t('recap.wins.achieved', { title: title || t('snapshot.gone_goal') })}</li>
      ))}
      {params.streak >= 2 && <li><Icon name="flag" className="me-1" />{t('recap.wins.streak', { count: params.streak })}</li>}
    </ul>
  );
}

function NextCard({ t, params, tr }) {
  const cta = insightCta(params.insight);
  return (
    <>
      <p className={styles.recapLine}>{insightText(tr, params.insight)}</p>
      <div className="cs-gap d-flex flex-wrap">
        <Link className="btn btn-primary" to={cta.to} onClick={() => trackEvent('recap_cta_clicked', {})}>{tr(cta.labelKey)}</Link>
        <Link className="btn btn-secondary" to="/app/review">{t('recap.next.review')}</Link>
      </div>
    </>
  );
}

const CARDS = { WEEK: WeekCard, MOVER: MoverCard, FOCUS: FocusCard, WINS: WinsCard, NEXT: NextCard };

/**
 * /app/report/:reportId/recap (RP-05): the saved report as a few cards, one idea each: your week, the biggest
 * mover, last week's focus, wins, one next step. Built by the backend from stored snapshots only. One card at a
 * time, each a labelled region; Previous / Next buttons, ← → keys and a swipe all do the same; Esc goes back to the
 * report; no timer. Focus moves to each card's heading.
 */
/** RI-002: the `report_recap` flag off → the saved report itself (notification links keep working). */
export default function RecapPage({ reportId }) {
  const on = useFlag(FLAGS.REPORT_RECAP, true) !== false;
  return on ? <Recap reportId={reportId} /> : <Navigate to={`/app/report/${reportId}`} replace />;
}

function Recap({ reportId }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [recap, setRecap] = useState(null);
  const [missing, setMissing] = useState(false);
  const [index, setIndex] = useState(0);
  const headingRef = useRef(null);
  const start = useRef(null);
  const userId = profile?._id;
  const reportUrl = `/app/report/${reportId}`;

  useEffect(() => {
    if (!userId) return;
    setRecap(null);
    setMissing(false);
    setIndex(0);
    getReportRecapAPICall(userId, reportId, profile.token, (data) => {
      setRecap(data);
      const from = params.get('from');
      trackEvent('recap_opened', { source: SOURCES.includes(from) ? from : 'link' });
    }, () => setMissing(true));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, reportId]);

  const count = recap?.cards?.length || 0;
  const go = (next) => {
    const clamped = Math.max(0, Math.min(count - 1, next));
    if (clamped === index) return;
    setIndex(clamped);
    if (clamped === count - 1) trackEvent('recap_completed', {});
  };

  useEffect(() => { if (recap) headingRef.current?.focus(); }, [index, recap]);

  useEffect(() => {
    const onKey = (event) => {
      if (event.target.closest?.('input, select, textarea')) return;
      if (event.key === 'ArrowRight') go(index + 1);
      else if (event.key === 'ArrowLeft') go(index - 1);
      else if (event.key === 'Escape') navigate(reportUrl);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const header = (
    <PageHeader className={`${styles.wide} px-0`} title={t('recap.title')}
      purpose={recap ? t('recap.purpose', { date: formatDisplayDate(recap.created_at) }) : undefined}
      back={{ to: reportUrl, label: t('recap.open_report') }} />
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
  if (!recap) return <div className={styles.page}>{header}<p role="status">{t('loading')}</p></div>;

  const card = recap.cards[index];
  const Body = CARDS[card.code];
  const headingId = `recap-card-${card.code}`;
  return (
    <div className={styles.page}>
      {header}
      <div className={`${styles.wide} ${styles.recapProgress}`} aria-hidden="true">
        {recap.cards.map((c, i) => <span key={c.code} className={i <= index ? styles.recapStepOn : styles.recapStep} />)}
      </div>
      <section aria-labelledby={headingId} className={`${styles.card} ${styles.wide} ${styles.recapCard}`}
        onPointerDown={(e) => { start.current = e.clientX; }}
        onPointerUp={(e) => {
          if (start.current === null) return;
          const dx = e.clientX - start.current;
          start.current = null;
          if (Math.abs(dx) >= SWIPE_PX) go(index + (dx < 0 ? 1 : -1));
        }}>
        <p className={styles.help}>{t('recap.position', { n: index + 1, count })}</p>
        <h2 id={headingId} ref={headingRef} tabIndex={-1} className={styles.recapTitle}>{t(`recap.card.${card.code.toLowerCase()}`)}</h2>
        {Body && <Body t={t} tr={t} params={card.params} />}
      </section>
      <nav className={`${styles.wide} ${styles.toolbar} cs-gap`} aria-label={t('recap.nav')}>
        <button type="button" className="btn btn-ghost" onClick={() => go(index - 1)} disabled={index === 0}>
          <Icon name="chevron-left" className="me-1" />{t('recap.previous')}
        </button>
        {index < count - 1
          ? <button type="button" className="btn btn-primary" onClick={() => go(index + 1)}>{t('recap.next_card')}<Icon name="chevron-right" className="ms-1" /></button>
          : <Link className="btn btn-primary" to={reportUrl}>{t('recap.open_report')}</Link>}
        {index < count - 1 && <Link className="btn btn-ghost" to={reportUrl}>{t('recap.open_report')}</Link>}
      </nav>
    </div>
  );
}
