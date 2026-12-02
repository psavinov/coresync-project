import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { addMonths, addYears } from 'date-fns';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { activeLanguage } from '../i18n';
import { getGoalSuggestionsAPICall, sendSuggestionEvents, suggestionEvents } from '../util/api/suggestions.api';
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

/**
 * Goal ideas for one value (I-03.08). Loads up to 30 once per value; `items` is null while loading and [] when
 * there are none (or the request failed: suggestions are a bonus, never an error).
 */
export function useGoalSuggestions(valueId, limit = 30) {
  const { profile } = useAuth();
  const [items, setItems] = useState(null);
  const userId = profile?._id;
  const token = profile?.token;
  useEffect(() => {
    if (!userId || !valueId || String(valueId).startsWith('pending-')) { setItems([]); return undefined; }
    let alive = true;
    setItems(null);
    getGoalSuggestionsAPICall(userId, valueId, { lang: activeLanguage(), limit }, token,
      (list) => { if (alive) setItems(Array.isArray(list) ? list : []); },
      () => { if (alive) setItems([]); });
    return () => { alive = false; };
  }, [userId, token, valueId, limit]);
  return [items, setItems];
}

/**
 * "Need inspiration?" in the goal editor (I-03.12, plans/03 §3.6): ten goal ideas for the current value; one click
 * fills the editor (`onPick(suggestion)`), "Show more" reveals the next ten and "Not relevant" hides one and tells
 * the ranking (a `dismissed` event). Ideas count as `shown` once the panel is open and they're on screen.
 * Renders nothing when the value has no ideas, so custom values without a match don't get an empty box.
 */
export default function GoalInspiration({ valueId, onPick, pickedId = null }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const [items, setItems] = useGoalSuggestions(valueId);
  const [open, setOpen] = useState(false);
  const [visible, setVisible] = useState(PAGE_SIZE);
  const reported = useRef(new Set());
  const shownItems = (items || []).slice(0, visible);

  useEffect(() => {
    if (!open) return;
    const fresh = shownItems.filter((item) => !reported.current.has(item.id));
    if (!fresh.length) return;
    fresh.forEach((item) => reported.current.add(item.id));
    sendSuggestionEvents(profile?._id, profile?.token, suggestionEvents('goal', 'shown', fresh, activeLanguage()));
  });

  if (!items || !items.length) return null;

  const dismiss = (item) => {
    setItems((list) => list.filter((entry) => entry.id !== item.id));
    sendSuggestionEvents(profile?._id, profile?.token, suggestionEvents('goal', 'dismissed', [item], activeLanguage()));
  };

  return (
    <div className="mb-3">
      <button type="button" className="btn btn-sm btn-outline-secondary" aria-expanded={open}
        aria-controls="goal-inspiration-list" onClick={() => setOpen((value) => !value)}>
        <Icon name="sparkles" className="me-1" />{t('suggest.goal.toggle')}
      </button>
      {open && (
        <div id="goal-inspiration-list" className="mt-2">
          <p className="small text-muted mb-2">{t('suggest.goal.intro')}</p>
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
        </div>
      )}
    </div>
  );
}
