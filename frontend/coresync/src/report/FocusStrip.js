import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { FLAGS, useFlag } from '../context/useFlag';
import { getFocusGoalsAPICall } from '../util/api/report.api';

/** This week's focus goals from the latest weekly review (RP-05), or [] while loading / when there are none. */
export function useFocusGoals() {
  const { profile } = useAuth();
  const on = useFlag(FLAGS.REPORT_RECAP, true) !== false;     // RI-002: off → no strip, no review pre-fill
  const [goals, setGoals] = useState([]);
  useEffect(() => {
    if (!profile?._id || !on) { setGoals([]); return; }
    getFocusGoalsAPICall(profile._id, profile.token, (data) => setGoals(Array.isArray(data?.goals) ? data.goals : []),
      () => setGoals([]));
  }, [profile?._id, profile?.token, on]);
  return goals;
}

/**
 * "This week's focus" on Today (RP-05): the goals picked at the last weekly review, as links. Nothing when there's
 * no review in the last 14 days. Achieved ones keep a check mark, so the commitment reads as kept.
 */
export default function FocusStrip() {
  const { t } = useTranslation('report');
  const goals = useFocusGoals();
  if (!goals.length) return null;
  return (
    <section aria-labelledby="today-focus" className="mb-3">
      <h2 id="today-focus" className="h6 mb-1">{t('focus_strip.title')}</h2>
      <ul className="list-inline mb-0">
        {goals.map((goal) => (
          <li key={goal._id} className="list-inline-item">
            <Link to={`/app/goals/${goal._id}`}>
              {goal.achieved && <><Icon name="check" className="me-1" /><span className="visually-hidden">{t('focus_strip.achieved')} </span></>}
              {goal.title}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
