import { useCallback, useEffect, useMemo, useState, useRef } from "react";
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Button from 'react-bootstrap/Button';
import { useAuth } from "../context/AuthContext";
import { Row, Col } from "react-bootstrap";
import DateField from "../components/common/DateField";
import { actionMinutes, atTime, timeOf, toApiDate, toApiDateTime, toDate } from "../util/dates";
import EditorSurface from "../components/common/EditorSurface";
import FieldHelp from "../components/common/FieldHelp";
import { ErrorSummary, FieldError, useFieldErrors } from "../components/common/FormErrors";
import { useTranslation } from "react-i18next";
import LoadingOverlay from '../components/common/LoadingOverlay';
import DismissibleError from '../components/common/DismissibleError';
import Combobox from '../components/common/Combobox';
import { activeLanguage } from '../i18n';
import { sendSuggestionEvents, suggestionEvents } from '../util/api/suggestions.api';
import { groupByLevel, useActionSuggestions } from './ActionSuggestions';
import { hasWeekdays, normalizeRepeatRule, REPEAT_RULES, weekdayOf } from './repeatRules';
import WeekdayPicker from './WeekdayPicker';
import { parseAmount } from './goalMeasure';
import AppButton from '../components/common/Button';
import MoreOptions from "../components/common/MoreOptions";
import Chip from "../components/common/Chip";

/** The next full hour from `now` (14:20 → 15:00; 23:30 → 00:00 tomorrow). */
export function nextFullHour(now = new Date()) {
  const next = new Date(now);
  next.setMinutes(0, 0, 0);
  next.setHours(next.getHours() + 1);
  return next;
}

export const DURATIONS = [5, 10, 15, 20, 30, 45, 60, 90, 120, 180];

/** "1 h 30 min" */
export function durationLabel(t, minutes) {
  const hours = Math.floor(minutes / 60);
  return [hours && t('action.duration.h', { count: hours }), minutes % 60 && t('action.duration.m', { count: minutes % 60 })]
    .filter(Boolean).join(' ');
}

const SUGGESTED = { summary: 'summary', date: 'date', time: 'time', repeat: 'repeat' };

/** The first of `weekdays` (0 = Monday) on or after `from`. */
export function nextWeekday(from, weekday) {
  const day = toDate(from);
  const ahead = (weekday - weekdayOf(day) + 7) % 7;
  return new Date(day.getFullYear(), day.getMonth(), day.getDate() + ahead, day.getHours(), day.getMinutes());
}

/**
 * I-16.16: the editor's starting state from a quick-add draft (`POST …/ai/quick-add`): the start day (its date, or
 * the nearest of its weekdays from today), time, repeat rule, weekdays and summary, plus which fields were suggested.
 */
export function draftState(draft, now = new Date()) {
  const time = draft.time || timeOf(nextFullHour(now));
  let day = draft.start ? atTime(`${draft.start}T00:00:00`, time) : atTime(now, time);
  if (!draft.start && draft.weekdays?.length) day = new Date(Math.min(...draft.weekdays.map((weekday) => nextWeekday(day, weekday))));
  if (!draft.start && !draft.weekdays?.length && !draft.time) day = nextFullHour(now);
  const repeat = !!draft.repeat_rule;
  return {
    summary: draft.summary || '', repeat, repeatRule: draft.repeat_rule || 'daily', startDate: day,
    startTime: timeOf(day), endDate: null, duration: null,
    weekdays: repeat && draft.weekdays?.length ? draft.weekdays : null,
    suggested: new Set([
      draft.summary && 'summary', (draft.start || draft.weekdays?.length) && 'date', draft.time && 'time',
      repeat && 'repeat',
    ].filter(Boolean)),
  };
}

/** Starting values: the action being edited, else a quick-add draft, else a new action at the next full hour. */
function initialState({ action, draft, initialRepeatRule, goal, type }) {
  if (action) {
    return { repeat: action.repeat, repeatRule: action.repeat_rule ? normalizeRepeatRule(action.repeat_rule) : 'daily',
      startDate: toDate(action.start_date), endDate: toDate(action.end_date), duration: actionMinutes(action),
      weekdays: action.weekdays || null, summary: action.summary, suggested: new Set() };
  }
  if (draft) return draftState(draft);
  // DS-23 (F12): a new action starts at the next full hour, not "now".
  return { repeat: !!initialRepeatRule, repeatRule: initialRepeatRule || 'daily', startDate: nextFullHour(), endDate: null, duration: null,
    weekdays: null,
    summary: goal?.[type] || '', suggested: new Set() };
}

function ActionEditor({value, goal = null, setOpen, type, addAction, updateAction, action, initialRepeatRule = null, draft = null,
  onSaved }) {
  const { profile } = useAuth();
  const { t } = useTranslation('canvas');

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [sendNotification, setSendNotification] = useState(action ? action.notify : false);
  const [initial] = useState(() => initialState({ action, draft, initialRepeatRule, goal, type }));
  const fromDraft = !action && draft ? initial : null;
  // I-16.16: fields a quick-add draft filled in say "Suggested" until the user changes them
  const [suggested, setSuggested] = useState(initial.suggested);
  const edited = (field) => setSuggested((prev) => {
    if (!prev.has(field)) return prev;
    const next = new Set(prev);
    next.delete(field);
    return next;
  });
  const mark = (field) => suggested.has(field) && <Chip className="ms-2 small">{t('action.editor.suggested')}</Chip>;
  const [repeat, setRepeatState] = useState(initial.repeat);
  const [repeatRule, setRepeatRuleState] = useState(initial.repeatRule);
  const [startDate, setStartDateState] = useState(initial.startDate);
  const [endDate, setEndDate] = useState(initial.endDate);
  const [summary, setSummaryState] = useState(initial.summary);
  const setSummary = (next) => { edited('summary'); setSummaryState(next); };
  const setStartDate = (next) => { edited('date'); setStartDateState(next); };
  const setRepeat = (next) => { edited('repeat'); setRepeatState(next); };
  const setRepeatRule = (next) => { edited('repeat'); setRepeatRuleState(next); };
  // I-04.31: chosen weekdays; null = the start date's weekday, whichever it is
  const [weekdays, setWeekdaysState] = useState(initial.weekdays);
  const setWeekdays = (next) => { edited('repeat'); setWeekdaysState(next); };
  const [startTime, setStartTimeState] = useState(timeOf(startDate));
  const setStartTime = (next) => { edited('time'); setStartTimeState(next); };
  const [duration, setDuration] = useState(initial.duration);
  // I-04.33: what one check-in adds to a goal counted in numbers
  const [amount, setAmount] = useState(String(action?.progress_amount ?? 1));

  // I-03.13 / I-04.18: a new action's summary suggests ideas for this level (the others when it has none).
  const [ideas] = useActionSuggestions(action ? null : goal?._id);
  const [templateId, setTemplateId] = useState(null);
  const options = useMemo(() => {
    const byLevel = groupByLevel(ideas || []);
    const list = byLevel[type]?.length ? byLevel[type] : [...byLevel.min, ...byLevel.mid, ...byLevel.max].slice(0, 5);
    return list.map((idea) => ({
      id: idea.id, label: idea.summary, idea,
      hint: idea.repeat_rule ? t(`action.repeat.${normalizeRepeatRule(idea.repeat_rule)}`) : t('suggest.action.once'),
    }));
  }, [ideas, type, t]);
  const reportedIdeas = useRef(new Set());
  const reportShown = useCallback((shown) => {
    const fresh = shown.filter((option) => !reportedIdeas.current.has(option.id));
    fresh.forEach((option) => reportedIdeas.current.add(option.id));
    if (fresh.length) sendSuggestionEvents(profile?._id, profile?.token, suggestionEvents('action', 'shown', fresh, activeLanguage()));
  }, [profile]);
  const applyIdea = ({ idea }) => {
    setSummary(idea.summary);
    setTemplateId(idea.id);
    setRepeat(!!idea.repeat_rule);
    if (idea.repeat_rule) setRepeatRule(normalizeRepeatRule(idea.repeat_rule));
    if (idea.duration_minutes) setDuration(idea.duration_minutes);
  };

  // I-04.12: inline validation (was: Save disabled with no reason given).
  const problems = [
    !startDate && { field: 'startDate', message: t('action.editor.date_required') },
    !startTime && { field: 'start-time', message: t('action.editor.start_time_required') },
    !(summary || '').trim() && { field: 'summary', message: t('action.editor.summary_required') },
    goal?.measure && !(parseAmount(amount) > 0) && { field: 'progress-amount', message: t('measure.problem.number') },
  ].filter(Boolean);
  const validation = useFieldErrors(problems);

  const handleSave = () => {
    if (!validation.validate()) return;
    setLoading(true);

    // FE-01: date-fns never mutates, so the start keeps the chosen time.
    const currentStartDate = atTime(startDate, startTime);

    const actionData = {
      goal_id: goal?._id ?? null,        // I-04.32: none = an everyday action under the value
      value_id: value._id,
      summary,
      repeat,
      type,
      notify: sendNotification,
      start_date: toApiDateTime(currentStartDate),
      end_date: repeat ? toApiDate(endDate) : null,   // I-04.28: the last day; none = goes on
      duration_minutes: duration || null,
    };

    if (repeat) {
      actionData.repeat_rule = repeatRule;
      actionData.weekdays = hasWeekdays(repeatRule) ? weekdays : null;
    }
    if (goal?.measure) actionData.progress_amount = parseAmount(amount);
    if (templateId && !action) {
      actionData.template_id = templateId;
    }

    const successCallback = () => {
      if (templateId && !action) {
        sendSuggestionEvents(profile._id, profile.token,
          [{ kind: 'action', event: 'accepted', template_id: templateId, lang: activeLanguage() }]);
      }
      setLoading(false);
      setOpen(false);
    };

    const saved = () => {
      onSaved?.({ actions: 1, edited: suggested.size < (fromDraft?.suggested.size || 0) });
      successCallback();
    };
    const failed = (error) => {
      setErrorMessage(error?.message || t('action.editor.create_failed'));
      setLoading(false);
    };
    if (!action) {
      addAction(profile._id, actionData, profile.token, saved, failed);
    } else {
      updateAction(profile._id, action._id, actionData, profile.token,
        successCallback,
        (error) => {
          setErrorMessage(error?.message || t('action.editor.update_failed'));
          setLoading(false);
      });
    }
  };

  useEffect(() => {
    if (!repeat) {
      setEndDate(null);
    }
  }, [repeat]);

  return (
    <EditorSurface className="action-editor" onClose={loading ? undefined : () => setOpen(false)} labelledBy="action-editor-title">
      {loading && <LoadingOverlay />}
      <Modal.Header closeButton={!loading} onHide={() => setOpen(false)}>
        <Modal.Title as="h2" id="action-editor-title" className="h4 text-truncate">{action ? action.summary : t('action.editor.title_new')}</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <ErrorSummary problems={validation.summary} />
        {errorMessage && <DismissibleError message={errorMessage} onClose={() => setErrorMessage('')} />}
        <div className="d-flex justify-content-center">
          <Form className="w-90 " onSubmit={(event) => event.preventDefault()}>
            {/* DS-23: what you'll do first (the one field you type), then when; reminder and calendar wait under More options */}
            <Row>
                <Col className="text-justify">
                  <label htmlFor="summary" className="form-label">{t('action.editor.summary')}{mark(SUGGESTED.summary)}</label>
                  <Combobox
                    id="summary"
                    className={`form-control ${validation.invalid('summary') ? 'is-invalid' : ''}`}
                    inputProps={{ ...validation.fieldProps('summary', 'summaryHelpBlock'), 'data-autofocus': true }}
                    placeholder={t('action.editor.summary_placeholder')}
                    value={summary}
                    onChange={setSummary}
                    options={options}
                    onSelect={applyIdea}
                    onOpen={reportShown}
                  />
                  <FieldError id={validation.errorId('summary')}>{validation.messageFor('summary')}</FieldError>
                  <FieldHelp id="summaryHelpBlock" learnMore="actions">
                    {t('action.editor.summary_help')}{options.length > 0 && ` ${t('suggest.action.combobox_help', { count: options.length })}`}
                  </FieldHelp>
                </Col>
            </Row>
            <Row>
              <Col className="text-justify mt-3 row pe-0">
                <label htmlFor="startDate" className="form-label">
                  {repeat ? t('action.editor.start_date') : t('action.editor.date')}{mark(SUGGESTED.date)}{mark(SUGGESTED.time)}
                </label>
                <Col className="w-md-70 w-sm-50">
                  <DateField id="startDate" {...validation.fieldProps('startDate')} value={startDate} min={action ? undefined : new Date()}
                    onChange={(date) => setStartDate(date)} />
                  <FieldError id={validation.errorId('startDate')}>{validation.messageFor('startDate')}</FieldError>
                </Col>
                <Col className="w-md-30 w-sm-50 px-0">
                  <input
                    id="start-time"
                    type="time"
                    aria-label={t('action.editor.start_time')}
                    className={`form-control ${validation.invalid('start-time') ? 'is-invalid' : ''}`}
                    value={startTime}
                    onChange={(event) => setStartTime(event.target.value)}
                    {...validation.fieldProps('start-time')}
                  />
                  <FieldError id={validation.errorId('start-time')}>{validation.messageFor('start-time')}</FieldError>
                </Col>
              </Col>
            </Row>
            <Row>
              <Col className="text-justify">
                <Form.Label htmlFor="duration" className="mt-2 mb-1">{t('action.editor.duration')}</Form.Label>
                <Form.Select id="duration" value={duration || ''} onChange={(event) => setDuration(Number(event.target.value) || null)}>
                  <option value="">{t('action.editor.duration_none')}</option>
                  {[...new Set([...DURATIONS, ...(duration ? [duration] : [])])].sort((a, b) => a - b).map((minutes) => (
                    <option key={minutes} value={minutes}>{durationLabel(t, minutes)}</option>
                  ))}
                </Form.Select>
              </Col>
            </Row>
            {goal?.measure && (
              <Row>
                <Col className="text-justify">
                  <Form.Label htmlFor="progress-amount" className="mt-2 mb-1">{t('measure.each', { unit: goal.measure.unit })}</Form.Label>
                  <Form.Control id="progress-amount" inputMode="decimal" value={amount} isInvalid={validation.invalid('progress-amount')}
                    onChange={(event) => setAmount(event.target.value)} {...validation.fieldProps('progress-amount')} />
                  <FieldError id={validation.errorId('progress-amount')}>{validation.messageFor('progress-amount')}</FieldError>
                </Col>
              </Row>
            )}
            <Row>
              <Col className="text-justify">
                <Form.Check // prettier-ignore
                  type="checkbox"
                  id="repeat-switch"
                  className={`mt-3 ${!repeat ? "mb-3" : ""}`}
                  checked={repeat}
                  label={<>{t('action.editor.repeat_toggle')}{mark(SUGGESTED.repeat)}</>}
                  onChange={(event) => setRepeat(event.target.checked)}
                />
                {repeat && (
                  <>
                    <Form.Label htmlFor="repeat-rule" className="mt-2 mb-1">{t('action.editor.repeat')}</Form.Label>
                    <Form.Select id="repeat-rule" value={repeatRule} onChange={(event) => setRepeatRule(event.target.value)}>
                      {REPEAT_RULES.map((id) => (
                        <option key={id} value={id}>{t(`action.repeat.${id}`)}</option>
                      ))}
                    </Form.Select>
                    {hasWeekdays(repeatRule) && (
                      <WeekdayPicker value={weekdays || (startDate ? [weekdayOf(startDate)] : [])} onChange={setWeekdays} />
                    )}

                    <label htmlFor="endDate" className="form-label mt-2">{t('action.editor.end_date')}</label>
                    <DateField id="endDate" className="form-control" aria-describedby="end-date-help" value={endDate}
                      min={startDate || undefined} onChange={(date) => setEndDate(date)} />
                    <Form.Text id="end-date-help" className="d-block mb-3" muted>{t('action.editor.end_date_help')}</Form.Text>
                  </>
                )}
              </Col>
            </Row>
            <MoreOptions name="action-editor" summary={t(sendNotification ? 'action.editor.more_on' : 'action.editor.more_off')}>
              <Row>
                <Col className="text-justify">
                  <Form.Check // prettier-ignore
                    type="checkbox"
                    id="notify-switch"
                    className="mt-2"
                    checked={sendNotification}
                    label={t('action.editor.notify')}
                    aria-describedby="notify-help"
                    onChange={(event) => setSendNotification(event.target.checked)}
                  />
                  {/* B-068: reminder emails are opt-in (Settings › Notifications); say so where the reminder is set */}
                  <Form.Text id="notify-help" className="fw-light helper-text" muted>{t('action.editor.notify_help')}</Form.Text>
                </Col>
              </Row>
            </MoreOptions>
          </Form>
        </div>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="ghost" onClick={() => setOpen(false)} disabled={loading}>{t('common:action.close')}</Button>
        <AppButton variant="primary" onClick={handleSave} loading={loading}>{t('common:action.save')}</AppButton>
      </Modal.Footer>
    </EditorSurface>
  );
}

export default ActionEditor;
