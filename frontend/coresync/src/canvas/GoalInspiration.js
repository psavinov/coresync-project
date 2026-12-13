import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { addMonths, addYears } from 'date-fns';
import AiResult from '../components/ai/AiResult';
import { useAiShown } from '../components/ai/useAiAvailable';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { activeLanguage } from '../i18n';
import { getGoalIdeasAPICall, sendSuggestionEvents, suggestionEvents } from '../util/api/suggestions.api';
import styles from './canvas.module.css';

export const PAGE_SIZE = 10;

/** The deadline a template's `horizon` suggests: none for ongoing goals, else 3 months / 1 year from `today`. */
export function deadlineForHorizon(horizon, today = new Date()) {
  if (horizon === '3m') return addMonths(today, 3);
  if (horizon === '1y') return addYears(today, 1);
  return null;
}

/** The goal-editor fields a suggestion fills in (I-03.12): the user can still change any of them before saving. */
export function goalDraftFrom(suggestion, today = new Date()) {
  const deadline = deadlineForHorizon(suggestion.horizon, today);
  return {
    template_id: suggestion.id,
    title: suggestion.title || '',
    min: suggestion.min || '',
    mid: suggestion.mid || '',
    max: suggestion.max || '',
    weight: Math.min(5, Math.max(1, Number(suggestion.default_weight) || 3)),
    deadline,
  };
}

/** An AI goal draft (I-16.07) as a suggestion `goalDraftFrom` understands: no template, ongoing, middle weight. */
export function suggestionFromAiDraft(draft) {
  return { id: null, title: draft.title, min: draft.levels?.min, mid: draft.levels?.mid, max: draft.levels?.max,
    horizon: 'ongoing', default_weight: 3, ai: 'custom_value_ideas' };
}

/**
 * Goal ideas for one value (I-03.08). Loads up to 30 once per value; `items` is null while loading and [] when
 * there are none (or the request failed: suggestions are a bonus, never an error). `ai` is the AI answer for a
 * custom value the catalogue barely covers (I-16.07), else null. `status.failed` tells a failed request from an
 * empty answer, and `status.retry()` asks again (B-055: the setup wizard offers "Try again" instead of "Not now").
 */
export function useGoalSuggestions(valueId, limit = 30) {
  const { profile } = useAuth();
  const [items, setItems] = useState(null);
  const [ai, setAi] = useState(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const userId = profile?._id;
  const token = profile?.token;
  useEffect(() => {
    setAi(null);
    setFailed(false);
    if (!userId || !valueId || String(valueId).startsWith('pending-')) { setItems([]); return undefined; }
    let alive = true;
    setItems(null);
    getGoalIdeasAPICall(userId, valueId, { lang: activeLanguage(), limit }, token,
      (data) => {
        if (!alive) return;
        setItems(Array.isArray(data?.items) ? data.items : []);
        setAi(data?.ai || null);
      },
      () => { if (alive) { setFailed(true); setItems([]); } });
    return () => { alive = false; };
  }, [userId, token, valueId, limit, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return [items, setItems, ai, { failed, retry }];
}

/**
 * "Need inspiration?" in the goal editor (I-03.12, plans/03 §3.6): ten goal ideas for the current value; one click
 * fills the editor (`onPick(suggestion)`), "Show more" reveals the next ten and "Not relevant" hides one and tells
 * the ranking (a `dismissed` event). Ideas count as `shown` once the panel is open and they're on screen.
 * Custom values the catalogue barely covers also get AI drafts (I-16.07), labelled "AI suggestion"; picking one
 * fills the editor the same way (no template). Renders nothing when there are no ideas at all.
 */
export default function GoalInspiration({ valueId, onPick, pickedId = null }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const [items, setItems, ai] = useGoalSuggestions(valueId);
  const [open, setOpen] = useState(false);
  const [visible, setVisible] = useState(PAGE_SIZE);
  const reported = useRef(new Set());
  const shownItems = (items || []).slice(0, visible);
  useAiShown(open ? ai : null, 'custom_value_ideas');                    // I-16.11: once the drafts are on screen

  useEffect(() => {
    if (!open) return;
    const fresh = shownItems.filter((item) => !reported.current.has(item.id));
    if (!fresh.length) return;
    fresh.forEach((item) => reported.current.add(item.id));
    sendSuggestionEvents(profile?._id, profile?.token, suggestionEvents('goal', 'shown', fresh, activeLanguage()));
  });

  const aiDrafts = ai?.kind === 'draft' ? ai.output?.goals || [] : [];
  if (!items || (!items.length && !ai)) return null;

  const dismiss = (item) => {
    setItems((list) => list.filter((entry) => entry.id !== item.id));
    sendSuggestionEvents(profile?._id, profile?.token, suggestionEvents('goal', 'dismissed', [item], activeLanguage()));
  };

  return (
    <div className="mb-3">
      <button type="button" className={`btn btn-sm btn-outline-secondary ${styles.disclosure}`} aria-expanded={open}
        aria-controls="goal-inspiration-list" onClick={() => setOpen((value) => !value)}>
        <Icon name="sparkles" className="me-1" />{t('suggest.goal.toggle')}
        <Icon name="chevron-down" className={`ms-1 ${styles.disclosureChevron}`} />
      </button>
      {open && (
        <div id="goal-inspiration-list" className={styles.disclosurePanel}>
          <div className="d-flex align-items-start gap-2 mb-2">
            <p className="small text-muted m-0 flex-grow-1">{t('suggest.goal.intro')}</p>
            <button type="button" className="btn btn-sm btn-link p-0 text-nowrap" onClick={() => setOpen(false)}>
              {t('suggest.hide')}
            </button>
          </div>
          <ul className={`list-unstyled m-0 ${styles.ideaList}`}>
            {shownItems.map((item) => (
              <li key={item.id} className={styles.idea}>
                <button type="button" className={styles.ideaPick} aria-pressed={item.id === pickedId}
                  onClick={() => onPick(item)}>
                  <span className="d-block">{item.title}</span>
                  {item.min && item.max && (
                    <small className="text-muted d-block">{t('suggest.goal.range', { min: item.min, max: item.max })}</small>
                  )}
                </button>
                <button type="button" className="btn btn-sm btn-link text-muted"
                  aria-label={t('suggest.not_relevant_for', { title: item.title })} onClick={() => dismiss(item)}>
                  <Icon name="close" />
                </button>
              </li>
            ))}
          </ul>
          {items.length > visible && (
            <button type="button" className="btn btn-sm btn-link px-0" onClick={() => setVisible((n) => n + PAGE_SIZE)}>
              {t('suggest.show_more')}
            </button>
          )}
          {ai && (
            <AiResult result={ai} className="mt-2">
              <ul className={`list-unstyled m-0 ${styles.ideaList}`} aria-label={t('suggest.goal.ai_list')}>
                {aiDrafts.map((draft) => (
                  <li key={draft.title} className={styles.idea}>
                    <button type="button" className={styles.ideaPick} onClick={() => onPick(suggestionFromAiDraft(draft))}>
                      <span className="d-block">{draft.title}</span>
                      <small className="text-muted d-block">
                        {t('suggest.goal.range', { min: draft.levels.min, max: draft.levels.max })}
                      </small>
                      {draft.actions?.[0] && (
                        <small className="text-muted d-block">
                          {t('suggest.goal.starter_action', { action: draft.actions[0].summary })}
                        </small>
                      )}
                    </button>
                  </li>
                ))}
              </ul>
            </AiResult>
          )}
        </div>
      )}
    </div>
  );
}
