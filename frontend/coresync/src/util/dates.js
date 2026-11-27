/**
 * Date helpers on top of date-fns (FE-19: replaces moment).
 *
 * API values are local wall-clock ISO strings without an offset
 * ("2024-05-10T09:30:00", see backend util/time_util.py); they are parsed as
 * local time and formatted back the same way.
 */
import { addDays, addHours, format, formatISO, isValid, parseISO, set } from 'date-fns';
import { enUS, es, ru } from 'date-fns/locale';
import { DATE_FORMAT } from './dateUtil';
import { activeLanguage } from '../i18n';

// I-01.12: display formats follow the active language (05/10/2024 · 10.05.2024 · 10/05/2024).
export const DATE_LOCALES = { en: enUS, ru, es };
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

/** `age_range` bucket for a date of birth (mirrors backend `util.age.age_range_for`, B-008); null without one. */
export function ageRangeFor(dateOfBirth, today = new Date()) {
  const dob = toDate(dateOfBirth);
  if (!dob) return null;
  const age = today.getFullYear() - dob.getFullYear()
    - ((today.getMonth() < dob.getMonth() || (today.getMonth() === dob.getMonth() && today.getDate() < dob.getDate())) ? 1 : 0);
  const buckets = [[17, '0-17'], [24, '18-24'], [34, '25-34'], [44, '35-44'], [54, '45-54'], [64, '55-64']];
  const hit = buckets.find(([high]) => age <= high);
  return hit ? hit[1] : '65+';
}
