import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { trackEvent } from '../analytics/client';
import { saveOnboardingAPICall } from '../util/api/user.api';
import { updateNotificationPreferencesAPICall } from '../util/api/inbox.api';
import { toApiDate } from '../util/dates';
import ValueCatalogue from './ValueCatalogue';
import { goalDraftFrom, useGoalSuggestions } from './GoalInspiration';
import { actionFromSuggestion, useActionSuggestions } from './ActionSuggestions';
import PageHeader from '../components/layout/PageHeader';
import { rangeFill } from '../util/rangeFill';

export const STEPS = ['intro', 'values', 'importance', 'goals', 'actions'];
export const MIN_VALUES = 3;
export const MAX_VALUES = 5;
const GOAL_IDEAS = 5;
const ACTION_IDEAS = 3;
const OWN = 'own';
const NONE = 'none';
const EMAIL = 'email';
const REMIND_AT = '08:00';

/** A canvas callback API as a promise. */
const call = (fn, ...args) => new Promise((resolve, reject) => fn(...args, resolve, reject));

/** Should the first-login wizard open instead of Today? Only for accounts that never saw it and have no values. */
export function needsOnboarding(profile, values, loaded) {
  const state = profile?.onboarding;
  if (!loaded) return false;
  if (state?.status === 'in_progress') return true;
  return state === null && values.length === 0;   // undefined = a profile cached before the flag existed
}

/** The goal create body for a wizard pick: a suggestion (I-03.12 fields + template_id) or the user's own title. */
export function goalBodyFor(value, pick) {
  if (pick.kind === OWN) {
    return { title: pick.title.trim(), weight: 3, value_id: value._id, min: '', mid: '', max: '', deadline: null, update_children: false };
  }
  const draft = goalDraftFrom(pick.idea);
  return {
    title: draft.title, weight: draft.weight, value_id: value._id, min: draft.min, mid: draft.mid, max: draft.max,
    deadline: draft.deadline ? toApiDate(draft.deadline) : null, template_id: draft.template_id, update_children: false,
  };
}

function Stepper({ step }) {
  const { t } = useTranslation('canvas');
  // DS-15 (F4): "Step 2 of 5" and a segmented bar show where you are; the named list keeps aria-current for AT.
  return (
    <div className="mb-3">
      <p className="small text-muted mb-1" aria-hidden="true">{t('common:page_purpose.welcome', { n: step + 1, total: STEPS.length })}</p>
      <div className="cs-steps mb-2" aria-hidden="true">
        {STEPS.map((key, index) => <span key={key} className={index <= step ? 'cs-steps-on' : ''} />)}
      </div>
      <ol className="d-flex flex-wrap gap-3 list-unstyled small mb-0" aria-label={t('onboarding.progress')}>
        {STEPS.map((key, index) => (
          <li key={key} aria-current={index === step ? 'step' : undefined}
            className={index === step ? 'fw-semibold text-primary' : 'text-muted'}>
            {index < step && <Icon name="checkmark" className="me-1" />}
            <span className="visually-hidden">{t('onboarding.step_of', { n: index + 1, total: STEPS.length })} </span>
            {t(`onboarding.steps.${key}`)}
          </li>
        ))}
      </ol>
    </div>
  );
}

/** One value's goal choice: up to five ideas, the user's own goal, or nothing for now. */
function GoalChoice({ value, pick, onChange }) {
  const { t } = useTranslation('canvas');
  const [ideas, , , { failed, retry }] = useGoalSuggestions(value._id, GOAL_IDEAS);
  useEffect(() => {
    // B-055: a failed request is not "no ideas": leave the choice open (Try again), never preset "Not now"
    if (pick === undefined && ideas && !failed) onChange(ideas.length ? { kind: 'idea', idea: ideas[0] } : { kind: NONE });
  }, [ideas, failed, pick, onChange]);
  const name = `goal-${value._id}`;
  const current = pick?.kind === 'idea' ? pick.idea.id : pick?.kind;
  return (
    <fieldset className="mb-3">
      <legend className="h6">{value.title}</legend>
      {ideas === null && <p className="small text-muted" role="status">{t('onboarding.loading')}</p>}
      {failed && (
        <p className="small" role="alert">
          {t('onboarding.goals.failed')}{' '}
          <Button variant="link" size="sm" className="p-0 align-baseline" onClick={retry}>{t('onboarding.goals.retry')}</Button>
        </p>
      )}
      {(ideas || []).map((idea) => (
        <Form.Check key={idea.id} type="radio" id={`${name}-${idea.id}`} name={name} label={idea.title}
          checked={current === idea.id} onChange={() => onChange({ kind: 'idea', idea })} />
      ))}
      <Form.Check type="radio" id={`${name}-own`} name={name} label={t('onboarding.goals.own')}
        checked={current === OWN} onChange={() => onChange({ kind: OWN, title: pick?.title || '' })} />
      {current === OWN && (
        <Form.Control className="mt-1" aria-label={t('onboarding.goals.own_label', { value: value.title })}
          value={pick.title} onChange={(event) => onChange({ kind: OWN, title: event.target.value })} />
      )}
      <Form.Check type="radio" id={`${name}-none`} name={name} label={t('onboarding.goals.none')}
        checked={current === NONE} onChange={() => onChange({ kind: NONE })} />
    </fieldset>
  );
}

/** One goal's suggested actions as checkboxes; the first minimum-level one starts ticked. */
function ActionChoice({ goal, chosen, onChange }) {
  const { t } = useTranslation('canvas');
  const [ideas] = useActionSuggestions(goal._id, { wizard: true });   // B-054: on every plan
  const shown = useMemo(() => {
    const list = ideas || [];
    return [...list.filter((i) => i.target_level === 'min'), ...list.filter((i) => i.target_level !== 'min')].slice(0, ACTION_IDEAS);
  }, [ideas]);
  useEffect(() => {
    if (chosen === undefined && ideas) onChange(shown.length ? [shown[0]] : []);
  }, [ideas, shown, chosen, onChange]);
  const ids = new Set((chosen || []).map((idea) => idea.id));
  const toggle = (idea) => onChange(ids.has(idea.id) ? chosen.filter((i) => i.id !== idea.id) : [...(chosen || []), idea]);
  return (
    <fieldset className="mb-3">
      <legend className="h6">{goal.title}</legend>
      {ideas === null && <p className="small text-muted" role="status">{t('onboarding.loading')}</p>}
      {ideas && !shown.length && <p className="small text-muted">{t('onboarding.actions.none')}</p>}
      {shown.map((idea) => (
        <Form.Check key={idea.id} type="checkbox" id={`action-${goal._id}-${idea.id}`} label={idea.summary}
          checked={ids.has(idea.id)} onChange={() => toggle(idea)} />
      ))}
    </fieldset>
  );
}

/**
 * I-08.22: the last question. Nothing is preselected and it needn't be answered; only "Email me my day" changes a
 * preference (one email a day, on days with something planned).
 */
function ReminderChoice({ choice, time, onChoice, onTime }) {
  const { t } = useTranslation('canvas');
  return (
    <fieldset className="mb-3">
      <legend className="h6">{t('onboarding.reminder.title')}</legend>
      <div className="d-flex flex-wrap align-items-center gap-2">
        <Form.Check type="radio" id="reminder-email" name="reminder" label={t('onboarding.reminder.email')}
          checked={choice === EMAIL} onChange={() => onChoice(EMAIL)} />
        {choice === EMAIL && (
          <Form.Control type="time" size="sm" style={{ width: '9rem' }} value={time} aria-label={t('onboarding.reminder.time')}
            onChange={(event) => onTime(event.target.value)} />
        )}
      </div>
      <Form.Check type="radio" id="reminder-none" name="reminder" label={t('onboarding.reminder.none')}
        checked={choice === NONE} onChange={() => onChoice(NONE)} />
      <Form.Text muted>{t('onboarding.reminder.help')}</Form.Text>
    </fieldset>
  );
}

/** The last step: actions per goal, then the reminder question. */
function FirstSteps({ goals, picks, onPick, reminder }) {
  const { t } = useTranslation('canvas');
  return (
    <>
      {goals.length ? goals.map((goal) => (
        <ActionChoice key={goal._id} goal={goal} chosen={picks[goal._id]} onChange={(list) => onPick(goal._id, list)} />
      )) : <p>{t('onboarding.actions.no_goals')}</p>}
      <ReminderChoice {...reminder} />
    </>
  );
}

/**
 * First-login wizard at /app/welcome (I-04.17, plans/04 §6): a 30-second intro → pick 3–5 values → rate their
 * importance → pick a goal per value (suggestions, your own, or none) → accept suggested actions, and say whether to
 * email the day's plan (I-08.22) → Today with a celebration. Each step saves what it made right away and stores the step on the user (`PUT …/onboarding`), so a
 * reload resumes where it stopped; "Skip setup" ends it at any point.
 */
export default function OnboardingWizard({ values, goals, loaded, addValue, updateValue, deleteValue, addGoal, deleteGoal, addActions }) {
  const { t } = useTranslation('canvas');
  const { profile, setProfile } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const saved = profile?.onboarding?.status === 'in_progress' ? profile.onboarding : null;
  const [step, setStep] = useState(saved?.step || 0);
  const [valueIds, setValueIds] = useState(saved?.value_ids || []);
  const [goalIds, setGoalIds] = useState(saved?.goal_ids || []);
  const [picked, setPicked] = useState([]);
  const [weights, setWeights] = useState({});
  const [goalPicks, setGoalPicks] = useState({});
  const [actionPicks, setActionPicks] = useState({});
  const [reminder, setReminder] = useState(null);
  const [remindAt, setRemindAt] = useState(REMIND_AT);
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);
  const heading = useRef(null);
  const first = useRef(true);
  const userId = profile?._id;
  const token = profile?.token;

  const myValues = valueIds.map((id) => values.find((v) => v._id === id)).filter(Boolean);
  const myGoals = goalIds.map((id) => goals.find((g) => g._id === id)).filter(Boolean);

  useEffect(() => {
    trackEvent('onboarding_step_viewed', { step: STEPS[step] });
    if (first.current) { first.current = false; return; }
    heading.current?.focus();   // a new step: screen readers start at its heading
  }, [step]);

  const save = (state) => call(saveOnboardingAPICall, userId, token, state)
    .then((response) => { setProfile({ ...profile, onboarding: response.onboarding }); return response; });

  const advance = (next, ids = {}) => {
    const state = { status: 'in_progress', step: next, value_ids: ids.valueIds || valueIds, goal_ids: ids.goalIds || goalIds };
    return save(state).catch(() => {}).then(() => { setProblem(''); setStep(next); });
  };

  const fail = (error) => { setBusy(false); setProblem(error?.message || t('onboarding.failed')); };

  /** B-056: one step back; what the wizard made stays, and the next "Next" reuses it instead of making it again. */
  const back = () => {
    if (step === 2 && !picked.length) {
      setPicked(myValues.map((v) => ({ template_key: v.template_key, title: v.title, suggested_color: v.color })));
    }
    return advance(step - 1);
  };

  /** Archive what the wizard made earlier but the user has now dropped (going Back and changing a pick). */
  const dropThen = (remove, ids, next) => (remove && ids.length
    ? Promise.all(ids.map((id) => call(remove, userId, id, token).catch(() => {}))).then(next)
    : next());

  const finish = (status, counts = null) => {
    setBusy(true);
    save({ status, step, value_ids: valueIds, goal_ids: goalIds }).catch(() => {}).then(() => {
      if (counts) {
        trackEvent('onboarding_completed', counts);
        toast.success(t('onboarding.celebrate'));
      }
      navigate('/app', { replace: true });
    });
  };

  const togglePick = (entry) => {
    if (picked.some((p) => p.template_key === entry.template_key)) {
      setPicked(picked.filter((p) => p.template_key !== entry.template_key));
    } else if (picked.length >= MAX_VALUES) {
      setProblem(t('onboarding.values.too_many', { max: MAX_VALUES }));
    } else {
      setProblem('');
      setPicked([...picked, entry]);
    }
  };

  const nextFromValues = () => {
    if (picked.length < MIN_VALUES) { setProblem(t('onboarding.values.too_few', { min: MIN_VALUES })); return; }
    setBusy(true);
    const made = new Map(myValues.map((v) => [v.template_key, v]));
    const kept = new Set(picked.map((entry) => entry.template_key));
    dropThen(deleteValue, myValues.filter((v) => !kept.has(v.template_key)).map((v) => v._id),
      () => Promise.all(picked.map((entry) => made.get(entry.template_key) || call(addValue, userId, {
        title: entry.title, color: entry.suggested_color || '#ffffff', weight: 3, custom: false, template_key: entry.template_key,
      }, token))))
      .then((created) => {
        const ids = created.map((v) => v._id);
        setValueIds(ids);
        setBusy(false);
        return advance(2, { valueIds: ids });
      }, fail);
  };

  const nextFromImportance = () => {
    const changed = myValues.filter((v) => weights[v._id] && weights[v._id] !== v.weight);
    setBusy(true);
    Promise.all(changed.map((v) => call(updateValue, userId, v._id, { weight: weights[v._id] }, token)))
      .then(() => { setBusy(false); return advance(3); }, fail);
  };

  const nextFromGoals = () => {
    const chosen = myValues.map((value) => [value, goalPicks[value._id]])
      .filter(([, pick]) => pick && (pick.kind === 'idea' || (pick.kind === OWN && pick.title.trim())));
    const same = (goal, pick) => (pick.kind === OWN ? !goal.template_id && goal.title === pick.title.trim()
      : goal.template_id === pick.idea.id);
    const reuse = new Map();
    chosen.forEach(([value, pick]) => {
      const goal = myGoals.find((g) => g.value_id === value._id && same(g, pick));
      if (goal) reuse.set(value._id, goal);
    });
    setBusy(true);
    dropThen(deleteGoal, myGoals.filter((g) => ![...reuse.values()].includes(g)).map((g) => g._id),
      () => Promise.all(chosen.map(([value, pick]) => reuse.get(value._id) || call(addGoal, userId, goalBodyFor(value, pick), token))))
      .then((created) => {
        const ids = created.map((g) => g._id);
        setGoalIds(ids);
        setBusy(false);
        return advance(4, { goalIds: ids });
      }, fail);
  };

  /** "Email me my day": the morning summary time plus reminder emails. A failure doesn't hold up the finish. */
  const saveReminder = () => (reminder !== EMAIL ? Promise.resolve()
    : call((patch, ok, no) => updateNotificationPreferencesAPICall(userId, token, patch, ok, no),
      { morning_summary: remindAt || REMIND_AT, types: { 'reminder.due': { email: 'instant' } } })
      .catch((error) => toast.error(error, t('onboarding.reminder.failed'))));

  const finishFromActions = () => {
    const batches = myGoals.map((goal) => [goal, actionPicks[goal._id] || []]).filter(([, list]) => list.length);
    setBusy(true);
    Promise.all(batches.map(([goal, list]) => call(addActions, userId, list.map((idea) => actionFromSuggestion(idea, goal)), token)))
      .then((created) => saveReminder().then(() => finish('done', {
        values: myValues.length, goals: myGoals.length, actions: created.reduce((n, list) => n + list.length, 0),
        reminder: reminder || 'unanswered',
      })), fail);
  };

  const others = values.filter((v) => !valueIds.includes(v._id));   // the wizard's own values stay pickable on Back
  const ownedKeys = others.map((v) => v.template_key).filter(Boolean);
  const waiting = step >= 2 && !loaded;

  return (
    <section aria-labelledby="onboarding-title" className="p-3 cs-has-sticky-actions" style={{ maxWidth: '44rem' }}>
      <PageHeader className="px-0 pt-0" title={t('common:page_title.welcome')} />
      <Stepper step={step} />
      <h2 id="onboarding-title" ref={heading} tabIndex={-1} className="h4">{t(`onboarding.${STEPS[step]}.title`)}</h2>
      <p className="text-muted">{t(`onboarding.${STEPS[step]}.body`, { min: MIN_VALUES, max: MAX_VALUES })}</p>
      {problem && <p className="text-danger" role="alert">{problem}</p>}

      {step === 1 && (
        <>
          <p className="small" role="status">{t('onboarding.values.count', { count: picked.length, min: MIN_VALUES, max: MAX_VALUES })}</p>
          <ValueCatalogue inputId="onboarding-search" selectedKeys={picked.map((p) => p.template_key)} onSelect={togglePick}
            ownedKeys={ownedKeys} ownedTitles={others.map((v) => v.title)}
            inputProps={{ 'aria-label': t('onboarding.values.search') }} />
        </>
      )}
      {step === 2 && !waiting && myValues.map((value) => (
        <div key={value._id} className="mb-3">
          <Form.Label htmlFor={`weight-${value._id}`}>
            {t('onboarding.importance.label', { value: value.title, weight: weights[value._id] || value.weight })}
          </Form.Label>
          <Form.Range id={`weight-${value._id}`} min={1} max={5} step={1} value={weights[value._id] || value.weight}
            style={rangeFill(weights[value._id] || value.weight)}
            onChange={(event) => setWeights({ ...weights, [value._id]: Number(event.target.value) })} />
        </div>
      ))}
      {step === 3 && !waiting && myValues.map((value) => (
        <GoalChoice key={value._id} value={value} pick={goalPicks[value._id]}
          onChange={(pick) => setGoalPicks((all) => ({ ...all, [value._id]: pick }))} />
      ))}
      {step === 4 && !waiting && (
        <FirstSteps goals={myGoals} picks={actionPicks} reminder={{ choice: reminder, time: remindAt, onChoice: setReminder, onTime: setRemindAt }}
          onPick={(goalId, list) => setActionPicks((all) => ({ ...all, [goalId]: list }))} />
      )}
      {waiting && <p className="text-muted" role="status">{t('onboarding.loading')}</p>}

      {/* DS-15 (F5): the step's buttons stay in view while a long list scrolls */}
      <div className="cs-sticky-actions d-flex flex-wrap gap-2 mt-3">
        {step > 0 && <Button variant="ghost" onClick={back} disabled={busy}>{t('onboarding.back')}</Button>}
        {step === 0 && <Button onClick={() => advance(1)}>{t('onboarding.start')}</Button>}
        {step === 1 && <Button onClick={nextFromValues} disabled={busy}>{t('onboarding.next')}</Button>}
        {step === 2 && <Button onClick={nextFromImportance} disabled={busy || waiting}>{t('onboarding.next')}</Button>}
        {step === 3 && <Button onClick={nextFromGoals} disabled={busy || waiting}>{t('onboarding.next')}</Button>}
        {step === 4 && <Button onClick={finishFromActions} disabled={busy || waiting}>{t('onboarding.finish')}</Button>}
        <Button variant="ghost" onClick={() => finish('skipped')} disabled={busy}>{t('onboarding.skip')}</Button>
      </div>
    </section>
  );
}
