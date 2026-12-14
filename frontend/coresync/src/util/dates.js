/**
 * Date helpers on top of date-fns (FE-19: replaces moment).
 *
 * API values are local wall-clock ISO strings without an offset
 * ("2024-05-10T09:30:00", see backend util/time_util.py); they are parsed as
 * local time and formatted back the same way.
 */
import { addDays, addHours, format, formatISO, isValid, parseISO, set } from 'date-fns';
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
 * B-069: when an action happens, as shown in lists: "07:00–07:30" for a repeating action (its start and end time),
 * "07:00" for a one-off (its end is just start + 1 h) or when both times are the same; '' without a start.
 */
export function actionTimes(action) {
  const start = toDate(action?.start_date);
  if (!start) return '';
  const from = format(start, 'HH:mm');
  const end = action.repeat ? toDate(action.end_date) : null;
  const to = end ? format(end, 'HH:mm') : from;
  return to === from ? from : `${from}–${to}`;
}

/** Same day as `value`, at the "HH:mm" time (seconds/ms zeroed). Never mutates `value`. */
export function atTime(value, time) {
  const [hours, minutes] = String(time || '00:00').split(':').map((part) => parseInt(part, 10) || 0);
  return set(toDate(value) || new Date(), { hours, minutes, seconds: 0, milliseconds: 0 });
}

export const tomorrow = () => addDays(new Date(), 1);

export const plusHours = (value, hours) => addHours(toDate(value), hours);

/** ISO-8601 with the local offset, e.g. "2024-05-10T09:30:00+02:00" (Google Calendar dateTime). */
export const toOffsetIso = (value) => formatISO(toDate(value));

/** RFC 5545 UTC basic format, e.g. "20240520T073000Z" (RRULE UNTIL). */
export function toUtcBasic(value) {
  return toDate(value).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
}

