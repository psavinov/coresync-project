/**
 * Date helpers on top of date-fns (FE-19: replaces moment).
 *
 * API values are local wall-clock ISO strings without an offset
 * ("2024-05-10T09:30:00", see backend util/time_util.py); they are parsed as
 * local time and formatted back the same way.
 */
import { addDays, addMinutes, format, isValid, parseISO, set } from 'date-fns';
import { enUS, es, ru } from 'date-fns/locale';
import { activeLanguage } from '../i18n';

// Short localized date (date-fns "P": MM/DD/YYYY with the default en-US locale); only ever used to *display* dates.
export const DATE_FORMAT = 'P';

export const TIMEZONE = Intl.DateTimeFormat().resolvedOptions().timeZone;

// I-01.12: display formats follow the active language (05/10/2024 · 10.05.2024 · 10/05/2024).
const DATE_LOCALES = { en: enUS, ru, es };
export const dateLocale = (lang = activeLanguage()) => DATE_LOCALES[lang] || enUS;
/** First day of the week for calendars: Sunday in English (US), Monday in Russian and Spanish. */
export const weekStartsOn = (lang = activeLanguage()) => dateLocale(lang).options?.weekStartsOn ?? 0;

/** Date | ISO string | null -> Date | null. */
export function toDate(value) {
  if (!value) return null;
  const date = value instanceof Date ? value : parseISO(value);
  return isValid(date) ? date : null;
}

/** Short localized date for display, e.g. "05/10/2024". */
export function formatDisplayDate(value) {
  const date = toDate(value);
  return date ? format(date, DATE_FORMAT, { locale: dateLocale() }) : '';
}

/** Short localized date + 24h time, e.g. "05/10/2024 09:00". */
export function formatDisplayDateTime(value) {
  const date = toDate(value);
  return date ? format(date, `${DATE_FORMAT} HH:mm`, { locale: dateLocale() }) : '';
}

/** "2024-05-10" for date inputs. */
export function formatIsoDay(value) {
  const date = toDate(value);
  return date ? format(date, 'yyyy-MM-dd') : '';
}

/** API date at midnight: "2024-05-10T00:00:00". */
export function toApiDate(value) {
  const date = toDate(value);
  return date ? format(date, "yyyy-MM-dd'T'00:00:00") : null;
}

/** API local date-time: "2024-05-10T09:30:00". */
export function toApiDateTime(value) {
  const date = toDate(value);
  return date ? format(date, "yyyy-MM-dd'T'HH:mm:ss") : null;
}

/** "HH:mm" of a date (defaults to now). */
export function timeOf(value) {
  return format(toDate(value) || new Date(), 'HH:mm');
}

/**
 * How long an action takes, in minutes, or null when it wasn't said (I-04.28). Actions saved before `duration_minutes`
 * existed say it with the time of day of their end date (backend: util.date_util.action_minutes).
 */
export function actionMinutes(action) {
  if (action?.duration_minutes) return action.duration_minutes;
  const start = toDate(action?.start_date);
  const end = toDate(action?.end_date);
  if (!start || !end) return null;
  const until = action.repeat ? atTime(start, timeOf(end)) : end;
  const minutes = Math.floor((until - start) / 60000);
  return minutes > 0 && minutes <= 24 * 60 ? minutes : null;
}

/**
 * B-069: when an action happens, as shown in lists: "07:00–07:30" when its length is known, else "07:00"; '' without a
 * start. An older one-off without a length shows its start only (its end was always start + 1 h).
 */
export function actionTimes(action) {
  const start = toDate(action?.start_date);
  if (!start) return '';
  const from = format(start, 'HH:mm');
  const minutes = action.repeat || action.duration_minutes ? actionMinutes(action) : null;
  return minutes ? `${from}–${format(addMinutes(start, minutes), 'HH:mm')}` : from;
}

/** The last day of a repeating action that is over (before `today`), else null (I-04.28). */
export function endedOn(action, today = new Date()) {
  const last = action?.repeat ? toDate(action.end_date) : null;
  return last && formatIsoDay(last) < formatIsoDay(today) ? last : null;
}

/** The pause (`{from, until?}`) that runs today or is still ahead, else null (I-04.30; backend: util/pauses.py). */
export function openPause(pauses, today = new Date()) {
  return (pauses || []).find((pause) => pause && (!pause.until || pause.until > formatIsoDay(today))) || null;
}

/** Same day as `value`, at the "HH:mm" time (seconds/ms zeroed). Never mutates `value`. */
export function atTime(value, time) {
  const [hours, minutes] = String(time || '00:00').split(':').map((part) => parseInt(part, 10) || 0);
  return set(toDate(value) || new Date(), { hours, minutes, seconds: 0, milliseconds: 0 });
}

export const tomorrow = () => addDays(new Date(), 1);

