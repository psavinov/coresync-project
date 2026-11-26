import { useEffect, useState } from "react";
import 'react-bootstrap-typeahead/css/Typeahead.css';
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Button from 'react-bootstrap/Button';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from "../context/AuthContext";
import { useGoogleLogin } from '@react-oauth/google';
import { Row, Col } from "react-bootstrap";
import { TIMEZONE } from "../util/dateUtil";
import DatePickerPopover from "../util/DatePickerPopover";
import { isAfter } from "date-fns";
import { atTime, formatDisplayDate, plusHours, timeOf, toApiDateTime, toDate, toOffsetIso, toUtcBasic, tomorrow } from "../util/dates";
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import { CORESYNC_URL } from "../util/constants/common";
import EditorSurface from "../components/common/EditorSurface";
import FieldHelp from "../components/common/FieldHelp";
import { ErrorSummary, FieldError, useFieldErrors } from "../components/common/FormErrors";
import { useTranslation } from "react-i18next";
import Icon from '../components/common/Icon';
import { useToast } from '../components/feedback/FeedbackProvider';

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
  const [startDatePicker, setStartDatePicker] = useState(false);
  const [endDate, setEndDate] = useState(action ? toDate(action.end_date) : null);
  const [endDatePicker, setEndDatePicker] = useState(false);
  const [summary, setSummary] = useState(action ? action.summary : goal[type]);
  const [startTime, setStartTime] = useState(timeOf(startDate));
  const [endTime, setEndTime] = useState(timeOf(endDate));
  const [addToGoogleCalendar, setAddToGoogleCalendar] = useState(action ? action.google : false);

  // I-04.12: inline validation (was: Save disabled with no reason given).
  const problems = [
    !startDate && { field: 'startDate', message: t('action.editor.date_required') },
    !startTime && { field: 'start-time', message: t('action.editor.start_time_required') },
    repeat && !endDate && { field: 'endDate', message: t('action.editor.end_date_required') },
    repeat && !endTime && { field: 'end-time', message: t('action.editor.end_time_required') },
    !(summary || '').trim() && { field: 'summary', message: t('action.editor.summary_required') },
  ].filter(Boolean);
  const validation = useFieldErrors(problems);

  const startDatePopover = DatePickerPopover({
    show: startDatePicker,
    selectedDate: startDate || new Date(),
    fromDate: new Date(),
    toYear: new Date().getFullYear() + 100,
    selectedCallback: (date) => {
      setStartDate(date);
      setStartDatePicker(false);
    }
  });

  const endDatePopover = DatePickerPopover({
    show: endDatePicker,
    selectedDate: endDate || new Date(),
    fromDate: tomorrow(),
    toYear: new Date().getFullYear() + 100,
    selectedCallback: (date) => {
      setEndDate(date);
      setEndDatePicker(false);
    }
  });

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

    const successCallback = () => {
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

  const googleLogin = useGoogleLogin({
    flow: 'implicit',
    scope: 'https://www.googleapis.com/auth/calendar https://www.googleapis.com/auth/calendar.events',
    onSuccess: (tokenResponse) => {
      setLoading(true);
      setAccessToken(tokenResponse.access_token);
      getGoogleCalendars(tokenResponse.access_token, (calendars) => {
        setGoogleCalendars(calendars);
        setLoading(false);
      }, () => {
        setLoading(false);
        setErrorMessage(t('action.editor.google_list_failed'));
      });
    },
    onError: () => {
      setErrorMessage(t('action.editor.google_list_failed'));
    }
  });

  useEffect(() => {
    if (!repeat) {
      setEndDate(null);
    }
  }, [repeat]);

  useEffect(() => {
    if (!action && addToGoogleCalendar && !accessToken) {
      googleLogin();
    }
  }, [action, addToGoogleCalendar, accessToken, googleLogin]);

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
                  <OverlayTrigger trigger="click" placement="bottom" overlay={startDatePopover} show={startDatePicker}>
                    <input id="startDate" type="text" className="form-control" {...validation.fieldProps('startDate')} value={formatDisplayDate(startDate || new Date())} onClick={() => setStartDatePicker(true)} readOnly={true}/>
                  </OverlayTrigger>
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
                        <OverlayTrigger trigger="click" placement="bottom" overlay={endDatePopover} show={endDatePicker}>
                          <input id="endDate" type="text" className="form-control mb-3" {...validation.fieldProps('endDate')} value={formatDisplayDate(endDate || new Date())} onClick={() => setEndDatePicker(true)} readOnly={true}/>
                        </OverlayTrigger>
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
                  <Form.Control
                    as="textarea"
                    rows={2}
                    id="summary"
                    isInvalid={validation.invalid('summary')}
                    {...validation.fieldProps('summary', 'summaryHelpBlock')}
                    placeholder={t('action.editor.summary_placeholder')}
                    value={summary}
                    onChange={(event) => setSummary(event.target.value)}
                    style={{resize: "none"}}
                  />
                  <FieldError id={validation.errorId('summary')}>{validation.messageFor('summary')}</FieldError>
                  <FieldHelp id="summaryHelpBlock">{t('action.editor.summary_help')}</FieldHelp>
                </Col>
            </Row>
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