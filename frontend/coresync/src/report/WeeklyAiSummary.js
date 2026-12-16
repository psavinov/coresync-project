import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import AiResult from '../components/ai/AiResult';
import { useAiShown } from '../components/ai/useAiAvailable';
import { getWeeklyAiSummaryAPICall } from '../util/api/ai.api';
import styles from './ReportPage.module.css';

/**
 * "Your week" on the report (I-16.09): the AI recap a background job writes after the Sunday snapshot — what went
 * well, what slipped, one suggestion — labelled "AI suggestion". Only for users who turned AI suggestions on; renders
 * nothing when there is no recap from the last 8 days (or the request fails: it's a bonus, never an error).
 * `stored` (RP-01): the recap saved on a snapshot (`null` when it has none) instead of the latest one.
 */
export default function WeeklyAiSummary({ stored }) {
  const { t } = useTranslation('report');
  const { profile } = useAuth();
  const [summary, setSummary] = useState(null);
  const userId = profile?._id;
  const token = profile?.token;
  const optedIn = profile?.ai_opt_in === true;

  useEffect(() => {
    if (stored !== undefined) { setSummary(optedIn ? stored : null); return undefined; }   // RP-01: a saved report's own
    if (!userId || !optedIn) { setSummary(null); return undefined; }
    let alive = true;
    getWeeklyAiSummaryAPICall(userId, token,
      (data) => { if (alive) setSummary(data?.summary || null); },
      () => { if (alive) setSummary(null); });
    return () => { alive = false; };
  }, [userId, token, optedIn, stored]);
  const result = summary && { ...summary, use_case: 'weekly_summary' };
  useAiShown(summary, 'weekly_summary');

  if (!summary) return null;
  const out = summary.output || {};
  return (
    <section aria-labelledby="report-ai-week" className={styles.card}>
      <h2 id="report-ai-week" className={styles.cardTitle}>{t('ai_week.title')}</h2>
      <AiResult result={result}>
        <p className="mb-1">{out.went_well}</p>
        {out.slipped && <p className="mb-1">{out.slipped}</p>}
        <p className="mb-0"><strong>{t('ai_week.suggestion')}</strong> {out.suggestion}</p>
      </AiResult>
    </section>
  );
}
