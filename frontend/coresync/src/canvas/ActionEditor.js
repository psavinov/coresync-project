import { useCallback, useEffect, useMemo, useState, useRef } from "react";
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Button from 'react-bootstrap/Button';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from "../context/AuthContext";
import { useEntitlement } from "../context/useEntitlement";
import { useGoogleLogin } from '@react-oauth/google';
import WithGoogle, { googleClientId } from '../components/common/WithGoogle';
import { Row, Col } from "react-bootstrap";
import { TIMEZONE } from "../util/dateUtil";
import DateField from "../components/common/DateField";
import { addWeeks, isAfter } from "date-fns";
import { atTime, plusHours, timeOf, toApiDateTime, toDate, toOffsetIso, toUtcBasic } from "../util/dates";
import { CORESYNC_URL } from "../util/constants/common";
import EditorSurface from "../components/common/EditorSurface";
import FieldHelp from "../components/common/FieldHelp";
import { ErrorSummary, FieldError, useFieldErrors } from "../components/common/FormErrors";
import { useTranslation } from "react-i18next";
import Icon from '../components/common/Icon';
import { useToast } from '../components/feedback/FeedbackProvider';
import Combobox from '../components/common/Combobox';
import { activeLanguage } from '../i18n';
import { sendSuggestionEvents, suggestionEvents } from '../util/api/suggestions.api';
import { groupByLevel, REPEAT_WEEKS, useActionSuggestions } from './ActionSuggestions';

const addGoogleCalendarEvent = (accessToken, calendarId, event, sendNotification, successCallback, errorCallback) => {
  fetch(`https://www.googleapis.com/calendar/v3/calendars/${calendarId}/events?sendUpdates=${sendNotification ? "all" : "none"}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json"
    },
    body: JSON.stringify(event)
  })
  .then((response) => {
    if (!response.ok) {
      return response.json().then(errorInfo => Promise.reject(errorInfo));
    }
    return response.json();
  })
  .then(() => {
    successCallback();
  })
  .catch(error => {
    if (error.error) {
      errorCallback(error.error);
    } else {
      errorCallback();
    }
  });
};

const getGoogleCalendars = (accessToken, successCallback, errorCallback) => {
  fetch('https://www.googleapis.com/calendar/v3/users/me/calendarList', {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    }
  })
  .then((response) => response.json())
  .then((data) => {
    const calendars = data.items?.filter((calendar) => calendar.accessRole === "owner")
      .map((calendar) => ({ id: calendar.id, name: calendar.summary }));

    successCallback(calendars);
  })
  .catch(() => errorCallback());
};

// Keys are the backend's canonical rule names (FE-02, backend BE-11).
export const RECURRENCE_RULES = {
  daily: { rrule: 'RRULE:FREQ=DAILY' },
  weekly: { rrule: 'RRULE:FREQ=WEEKLY' },
  'bi-weekly': { rrule: 'RRULE:FREQ=WEEKLY;INTERVAL=2' },
  monthly: { rrule: 'RRULE:FREQ=MONTHLY' },
  yearly: { rrule: 'RRULE:FREQ=YEARLY' },
};

const RULE_ALIASES = { biweekly: 'bi-weekly', biWeekly: 'bi-weekly', bi_weekly: 'bi-weekly' };

export function normalizeRepeatRule(rule) {
  const canonical = RULE_ALIASES[rule] || rule;
  return RECURRENCE_RULES[canonical] ? canonical : 'daily';
}

const CALENDAR_SCOPE = 'https://www.googleapis.com/auth/calendar https://www.googleapis.com/auth/calendar.events';

/**
 * Asks Google for a calendar token once, when mounted. Rendered only when a client id is configured and the user
 * ticked "Add to my Google Calendar", so Google's library never initialises without one (B-004).
 */
function GoogleTokenRequest({ onToken, onError }) {
  const login = useGoogleLogin({
    flow: 'implicit',
    scope: CALENDAR_SCOPE,
    onSuccess: (tokenResponse) => onToken(tokenResponse.access_token),
    onError,
  });
  const asked = useRef(false);
  useEffect(() => {
    if (asked.current) return;
    asked.current = true;
    login();
  }, [login]);
  return null;
}

function ActionEditor({value, goal, setOpen, type, addAction, updateAction, action }) {
  const { profile } = useAuth();
  const { t } = useTranslation('canvas');
  const { t: tc } = useTranslation();
  const toast = useToast();

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [googleCalendars, setGoogleCalendars] = useState([]);
  const [calendarId, setCalendarId] = useState(null);
  const [sendNotification, setSendNotification] = useState(action ? action.notify : false);
  const [repeat, setRepeat] = useState(action ? action.repeat : false);
  const [repeatRule, setRepeatRule] = useState(action?.repeat_rule ? normalizeRepeatRule(action.repeat_rule) : 'daily');
  const [startDate, setStartDate] = useState(action ? toDate(action.start_date) : new Date());
  const [endDate, setEndDate] = useState(action ? toDate(action.end_date) : null);
  const [summary, setSummary] = useState(action ? action.summary : goal[type]);
  const [startTime, setStartTime] = useState(timeOf(startDate));
  const [endTime, setEndTime] = useState(timeOf(endDate));
  const [addToGoogleCalendar, setAddToGoogleCalendar] = useState(action ? action.google : false);

  // I-03.13 / I-04.18: a new action's summary suggests ideas for this level (the others when it has none).
  const [ideas] = useActionSuggestions(action ? null : goal._id);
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
    if (idea.repeat_rule) {
      setRepeatRule(normalizeRepeatRule(idea.repeat_rule));
      if (!endDate) setEndDate(addWeeks(startDate || new Date(), REPEAT_WEEKS));
      if (!endTime) setEndTime(startTime);
    }
  };

  // I-04.12: inline validation (was: Save disabled with no reason given).
  const problems = [
    !startDate && { field: 'startDate', message: t('action.editor.date_required') },
    !startTime && { field: 'start-time', message: t('action.editor.start_time_required') },
    repeat && !endDate && { field: 'endDate', message: t('action.editor.end_date_required') },
    repeat && !endTime && { field: 'end-time', message: t('action.editor.end_time_required') },
    !(summary || '').trim() && { field: 'summary', message: t('action.editor.summary_required') },
  ].filter(Boolean);
  const validation = useFieldErrors(problems);

  const handleSave = () => {
    if (!validation.validate()) return;
    setLoading(true);

    // FE-01: date-fns never mutates, so the start keeps the chosen time.
    const currentStartDate = atTime(startDate, startTime);
    const currentEndDate = repeat && endDate
      ? atTime(endDate, endTime)
      : plusHours(currentStartDate, 1);

    const actionData = {
      goal_id: goal._id,
      value_id: value._id,
      summary,
      repeat,
      type,
      notify: sendNotification,
      google: addToGoogleCalendar,
      start_date: toApiDateTime(currentStartDate),
      end_date: toApiDateTime(currentEndDate)
    };

    if (repeat) {
      actionData.repeat_rule = repeatRule;
    }
    if (templateId && !action) {
      actionData.template_id = templateId;
    }

    const successCallback = () => {
      if (templateId && !action) {
        sendSuggestionEvents(profile._id, profile.token,
          [{ kind: 'action', event: 'accepted', template_id: templateId, lang: activeLanguage() }]);
      }
      if (addToGoogleCalendar && !action) {
        // Each occurrence runs from the start time to the end time (or one hour).
        let occurrenceEnd = atTime(currentStartDate, endTime);
        if (!repeat || !isAfter(occurrenceEnd, currentStartDate)) {
          occurrenceEnd = plusHours(currentStartDate, 1);
        }
        const event = {
          summary,
          description: `${value.title} › ${goal.title}`,
          start: {
            dateTime: toOffsetIso(currentStartDate),
            timeZone: TIMEZONE
          },
          end: {
            dateTime: toOffsetIso(occurrenceEnd),
            timeZone: TIMEZONE
          },
          // UNTIL must be UTC when it carries a Z suffix (FE-02).
          recurrence: repeat ? [`${RECURRENCE_RULES[repeatRule].rrule};UNTIL=${toUtcBasic(currentEndDate)}`] : [],
          attendees: [
            {email: profile.email}
          ],
          reminders: {
            useDefault: false,
            overrides: [
              {method: "email", minutes: 30},
              {method: "popup", minutes: 10}
            ]
          },
          status: "confirmed",
          source: {
            title: "CoreSync",
            url: CORESYNC_URL
          }
        };

        addGoogleCalendarEvent(
          accessToken, calendarId, event, sendNotification,
          () => {
            toast.success(t('action.editor.google_added'));
            setLoading(false);
            setOpen(false);
          },
          () => {
            toast.warning(t('action.editor.google_partial'));
            setLoading(false);
            setOpen(false);
          }
        );
      } else {
        setLoading(false);
        setOpen(false);
      }
    };

    if (!action) {
      addAction(profile._id, actionData, profile.token,
        successCallback,
        (error) => {
          setErrorMessage(error?.message || t('action.editor.create_failed'));
          setLoading(false);
      });
    } else {
      updateAction(profile._id, action._id, actionData, profile.token,
        successCallback,
        (error) => {
          setErrorMessage(error?.message || t('action.editor.update_failed'));
          setLoading(false);
      });
    }
  };

  // I-07.07/12: the plan may not include calendar export; an existing action still shows its (read-only) switch.
  const calendarAllowed = useEntitlement('actions.google_calendar') !== false;
  const googleEnabled = !!googleClientId() && (calendarAllowed || !!action);
  const onGoogleToken = (token) => {
      setLoading(true);
      setAccessToken(token);
      getGoogleCalendars(token, (calendars) => {
        setGoogleCalendars(calendars);
        setLoading(false);
      }, () => {
        setLoading(false);
        setErrorMessage(t('action.editor.google_list_failed'));
      });
  };
  const onGoogleError = () => setErrorMessage(t('action.editor.google_list_failed'));

  useEffect(() => {
    if (!repeat) {
      setEndDate(null);
    }
  }, [repeat]);

  return (
    <EditorSurface className="action-editor" onClose={loading ? undefined : () => setOpen(false)} labelledBy="action-editor-title">
      {loading && (
        <div className="spinner-overlay d-flex">
          <Spinner animation="border" role="status" className="loading-spinner">
            <span className="visually-hidden">{tc('app.loading')}</span>
          </Spinner>
        </div>
      )}
      <Modal.Header closeButton={!loading} onHide={() => setOpen(false)}>
        <Modal.Title as="h2" id="action-editor-title" className="h4 text-truncate">{action ? action.summary : t('action.editor.title_new')}</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <ErrorSummary problems={validation.summary} />
        {errorMessage && (
          <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
              <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
          </Alert>
        )}
        <div className="d-flex justify-content-center">
          <Form className="w-90 " onSubmit={(event) => event.preventDefault()}>
            <Row>
              <Col className="text-justify mt-3 row pe-0">
                <label htmlFor="startDate" className="form-label">{repeat ? t('action.editor.start_date') : t('action.editor.date')}</label>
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
                <Form.Check // prettier-ignore
                  type="switch"
                  id="repeat-switch"
                  className={`mt-3 ${!repeat ? "mb-3" : ""}`}
                  checked={repeat}
                  label={t('action.editor.repeat_toggle')}
                  onChange={(event) => setRepeat(event.target.checked)}
                />
                {repeat && (
                  <>
                    <Form.Label htmlFor="repeat-rule" className="mt-2 mb-1">{t('action.editor.repeat')}</Form.Label>
                    <Form.Select id="repeat-rule" value={repeatRule} onChange={(event) => setRepeatRule(event.target.value)}>
                      {Object.keys(RECURRENCE_RULES).map((id) => (
                        <option key={id} value={id}>{t(`action.repeat.${id}`)}</option>
                      ))}
                    </Form.Select>

                    <Row className="pe-0">
                      <label htmlFor="endDate" className="form-label mt-2">{t('action.editor.end_date')}</label>
                      <Col className="w-md-70 w-sm-50">
                        <DateField id="endDate" className="form-control mb-3" {...validation.fieldProps('endDate')} value={endDate}
                          min={startDate || undefined} onChange={(date) => setEndDate(date)} />
                        <FieldError id={validation.errorId('endDate')}>{validation.messageFor('endDate')}</FieldError>
                      </Col>
                      <Col className="ps-0 w-md-30 w-sm-50">
                        <input
                          id="end-time"
                          type="time"
                          aria-label={t('action.editor.end_time')}
                          className={`form-control ${validation.invalid('end-time') ? 'is-invalid' : ''}`}
                          value={endTime}
                          onChange={(event) => setEndTime(event.target.value)}
                          {...validation.fieldProps('end-time')}
                        />
                        <FieldError id={validation.errorId('end-time')}>{validation.messageFor('end-time')}</FieldError>
                      </Col>
                    </Row>

                  </>
                )}
              </Col>
            </Row>
            <Row>
                <Col className="text-justify">
                  <label htmlFor="summary" className="form-label">{t('action.editor.summary')}</label>
                  <Combobox
                    id="summary"
                    className={`form-control ${validation.invalid('summary') ? 'is-invalid' : ''}`}
                    inputProps={validation.fieldProps('summary', 'summaryHelpBlock')}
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
            {googleEnabled && !action && addToGoogleCalendar && !accessToken && (
              <WithGoogle><GoogleTokenRequest onToken={onGoogleToken} onError={onGoogleError} /></WithGoogle>
            )}
            {googleEnabled && (
            <Row className="text-justify mt-2 mb-2">
              <Col>
                <Form.Check // prettier-ignore
                  type="switch"
                  id="gcal-switch"
                  className=""
                  checked={addToGoogleCalendar}
                  label={t('action.editor.google')}
                  onChange={(event) => setAddToGoogleCalendar(event.target.checked)}
                  disabled={!!action}
                />
              </Col>
            </Row>
            )}


            {addToGoogleCalendar && accessToken && googleCalendars.length > 0 && (
              <Row>
                <Col>
                  <Form.Label htmlFor="google-calendar" className="mb-1">{t('action.editor.google_calendar')}</Form.Label>
                  <Form.Select id="google-calendar" onChange={(event) => setCalendarId(event.target.value)}>
                    <option value="">{t('action.editor.google_calendar_placeholder')}</option>
                    {googleCalendars.map((calendar) => (
                      <option key={calendar.id} value={calendar.id}>{calendar.name}</option>
                    ))}
                  </Form.Select>
                </Col>
              </Row>
            )}

            <Row>
              <Col className="text-justify">
                <Form.Check // prettier-ignore
                  type="switch"
                  id="notify-switch"
                  className="mt-2"
                  checked={sendNotification}
                  label={t('action.editor.notify')}
                  onChange={(event) => setSendNotification(event.target.checked)}
                />
              </Col>
            </Row>
          </Form>
        </div>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={() => setOpen(false)} disabled={loading}>{tc('action.close')}</Button>
        <Button variant="primary" onClick={handleSave} disabled={loading}>{tc('action.save')}</Button>
      </Modal.Footer>
    </EditorSurface>
  );
}

export default ActionEditor;
