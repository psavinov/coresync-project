import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { addHours, addWeeks, addMinutes, setMinutes, setSeconds, setMilliseconds } from 'date-fns';
import Icon from '../components/common/Icon';
import { useAuth } from '../context/AuthContext';
import { useEntitlement } from '../context/useEntitlement';
import { useToast } from '../components/feedback/FeedbackProvider';
import { activeLanguage } from '../i18n';
import { toApiDateTime } from '../util/dates';
import { getActionSuggestionsAPICall, sendSuggestionEvents, suggestionEvents } from '../util/api/suggestions.api';
import { normalizeRepeatRule } from './repeatRules';
import styles from './canvas.module.css';

export const PER_LEVEL = 5;
export const BULK_COUNT = 3;
export const REPEAT_WEEKS = 12;

/** The next full hour after `now` (a one-click action starts then, like a new action in the editor). */
export const nextFullHour = (now = new Date()) => setMilliseconds(setSeconds(setMinutes(addHours(now, 1), 0), 0), 0);

/**
 * The create body for one suggestion (I-03.13): its summary and repeat rule, the goal's level, starting at the next
 * full hour. Repeating actions run for REPEAT_WEEKS weeks (the editor asks for an end date too); one-offs last
 * `duration_minutes` (or an hour). No reminder and no calendar entry: those stay a choice made in the editor.
 */
export function actionFromSuggestion(suggestion, goal, now = new Date()) {
  const start = nextFullHour(now);
  const repeat = !!suggestion.repeat_rule;
  const end = repeat ? addWeeks(start, REPEAT_WEEKS) : addMinutes(start, suggestion.duration_minutes || 60);
  return {
    goal_id: goal._id,
    value_id: goal.value_id,
    summary: suggestion.summary,
    type: suggestion.target_level || 'min',
    repeat,
    ...(repeat ? { repeat_rule: normalizeRepeatRule(suggestion.repeat_rule) } : {}),
    notify: false,
    google: false,
    start_date: toApiDateTime(start),
    end_date: toApiDateTime(end),
    template_id: suggestion.id,
  };
}

/** Up to PER_LEVEL ideas per target level, in the server's order. */
export function groupByLevel(items, perLevel = PER_LEVEL) {
  const groups = { min: [], mid: [], max: [] };
  for (const item of items) {
    const level = groups[item.target_level] ? item.target_level : 'min';
    if (groups[level].length < perLevel) groups[level].push(item);
  }
  return groups;
}

/**
 * Action ideas for a goal (I-03.09), loaded once per goal; null while loading, [] when none or on failure.
 * `wizard`: the first-run wizard asks on every plan; the server allows it for the goals that wizard created (B-054).
 */
export function useActionSuggestions(goalId, { wizard = false } = {}) {
  const { profile } = useAuth();
  const [items, setItems] = useState(null);
  const userId = profile?._id;
  const token = profile?.token;
  const entitled = useEntitlement('suggestions.actions') !== false;   // I-07.14: paid tiers; no request otherwise
  const allowed = wizard || entitled;
  useEffect(() => {
    if (!allowed || !userId || !goalId || String(goalId).startsWith('pending-')) { setItems([]); return undefined; }
    let alive = true;
    getActionSuggestionsAPICall(userId, goalId, { lang: activeLanguage(), limit: PER_LEVEL * 3 }, token,
      (list) => { if (alive) setItems(Array.isArray(list) ? list : []); },
      () => { if (alive) setItems([]); });
    return () => { alive = false; };
  }, [allowed, userId, token, goalId]);
  return [items, setItems];
}

/**
 * "Suggested actions (n)" under one rung of the targets ladder (I-03.13, plans/03 §3.6): a disclosure with one-click
 * Add per idea (summary + repeat rule) and, on the Minimum rung, "Add all 3 minimum actions" in one request with a
 * single Undo. `shown` events when the list opens, `accepted` on add, `dismissed` on "Not relevant".
 */
export function LevelSuggestions({ level, goal, items, onRemove, addActions }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const reported = useRef(new Set());
  const lang = activeLanguage();
  const listId = `suggested-${level}`;

  useEffect(() => {
    if (!open) return;
    const fresh = items.filter((item) => !reported.current.has(item.id));
    if (!fresh.length) return;
    fresh.forEach((item) => reported.current.add(item.id));
    sendSuggestionEvents(profile?._id, profile?.token, suggestionEvents('action', 'shown', fresh, lang));
  });

  if (!items.length) return null;

  const add = (chosen) => {
    setBusy(true);
    addActions(profile._id, chosen.map((item) => actionFromSuggestion(item, goal)), profile.token,
      (created, undo) => {
        setBusy(false);
        onRemove(chosen);
        sendSuggestionEvents(profile._id, profile.token, suggestionEvents('action', 'accepted', chosen, lang));
        const message = chosen.length === 1
          ? t('suggest.action.added', { summary: chosen[0].summary })
          : t('suggest.action.added_many', { count: chosen.length });
        toast.undoable(message, undo, t('suggest.action.undone'));
      },
      (error) => { setBusy(false); toast.error(error, t('suggest.action.add_failed')); });
  };

  const dismiss = (item) => {
    onRemove([item]);
    sendSuggestionEvents(profile?._id, profile?.token, suggestionEvents('action', 'dismissed', [item], lang));
  };

  const bulk = level === 'min' ? items.slice(0, BULK_COUNT) : [];

  return (
    <div>
      <button type="button" className={`btn btn-sm btn-outline-secondary ${styles.disclosure}`} aria-expanded={open}
        aria-controls={listId} onClick={() => setOpen((value) => !value)}>
        <Icon name="sparkles" className="me-1" />{t('suggest.action.toggle', { count: items.length })}
        <Icon name="chevron-down" className={`ms-1 ${styles.disclosureChevron}`} />
      </button>
      {open && (
        <div id={listId} className={styles.disclosurePanel}>
          <div className="text-end">
            <button type="button" className="btn btn-sm btn-link p-0" onClick={() => setOpen(false)}>{t('suggest.hide')}</button>
          </div>
          <ul className="list-unstyled m-0">
            {items.map((item) => (
              <li key={item.id} className={styles.idea}>
                <span className="flex-grow-1 py-1">
                  {item.summary}
                  <small className="text-muted d-block">
                    {item.repeat_rule ? t(`action.repeat.${normalizeRepeatRule(item.repeat_rule)}`) : t('suggest.action.once')}
                  </small>
                </span>
                <button type="button" className="btn btn-sm btn-outline-primary" disabled={busy}
                  aria-label={t('suggest.action.add_item', { summary: item.summary })} onClick={() => add([item])}>
                  <Icon name="plus" />
                </button>
                <button type="button" className="btn btn-sm btn-link text-muted"
                  aria-label={t('suggest.not_relevant_for', { title: item.summary })} onClick={() => dismiss(item)}>
                  <Icon name="close" />
                </button>
              </li>
            ))}
          </ul>
          {bulk.length > 1 && (
            <button type="button" className="btn btn-sm btn-outline-primary mt-1" disabled={busy} onClick={() => add(bulk)}>
              {t('suggest.action.add_all_min', { count: bulk.length })}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
