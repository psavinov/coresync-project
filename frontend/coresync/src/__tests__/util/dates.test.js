import {
  actionTimes,
  atTime, formatDisplayDate, formatDisplayDateTime, formatIsoDay, plusHours, timeOf, toApiDate, toApiDateTime,
  toDate, toOffsetIso, toUtcBasic, tomorrow,
} from '../../util/dates';

describe('util/dates (date-fns, FE-19)', () => {
  test('toDate parses local ISO strings and passes Dates through', () => {
    const d = toDate('2024-05-10T09:30:00');
    expect([d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes()]).toEqual([2024, 4, 10, 9, 30]);
    const same = new Date(2024, 0, 1);
    expect(toDate(same)).toBe(same);
    expect(toDate(null)).toBeNull();
    expect(toDate('')).toBeNull();
    expect(toDate('not a date')).toBeNull();
  });

  test('display formats', () => {
    expect(formatDisplayDate('2030-01-15T00:00:00')).toBe('01/15/2030');
    expect(formatDisplayDateTime('2024-05-10T09:00:00')).toBe('05/10/2024 09:00');
    expect(formatIsoDay('1990-01-02T00:00:00')).toBe('1990-01-02');
    expect(formatDisplayDate(null)).toBe('');
    expect(formatDisplayDateTime(undefined)).toBe('');
    expect(formatIsoDay('')).toBe('');
  });

  test('API formats keep local wall-clock time without an offset', () => {
    const d = new Date(2024, 4, 10, 9, 30, 15);
    expect(toApiDate(d)).toBe('2024-05-10T00:00:00');
    expect(toApiDateTime(d)).toBe('2024-05-10T09:30:15');
    expect(toApiDate(null)).toBeNull();
    expect(toApiDateTime(null)).toBeNull();
  });

  test('atTime sets the time without mutating the input', () => {
    const d = new Date(2024, 4, 10, 8, 0, 42, 5);
    const at = atTime(d, '09:30');
    expect(toApiDateTime(at)).toBe('2024-05-10T09:30:00');
    expect(d.getHours()).toBe(8);
    expect(toApiDateTime(atTime('2024-05-10T08:00:00', undefined))).toBe('2024-05-10T00:00:00');
    expect(atTime(null, '10:00').getHours()).toBe(10);
  });

  test('timeOf / plusHours / tomorrow', () => {
    expect(timeOf('2024-05-10T07:05:00')).toBe('07:05');
    expect(timeOf(null)).toMatch(/^\d\d:\d\d$/);
    const d = new Date(2024, 4, 10, 23, 30);
    expect(toApiDateTime(plusHours(d, 1))).toBe('2024-05-11T00:30:00');
    expect(d.getHours()).toBe(23);
    expect(tomorrow().getDate()).toBe(new Date(Date.now() + 86400000).getDate());
  });

  test('toOffsetIso and toUtcBasic', () => {
    const d = new Date(2024, 4, 20, 9, 30);
    expect(new Date(toOffsetIso(d)).getTime()).toBe(d.getTime());
    expect(toOffsetIso(d)).toMatch(/^2024-05-20T09:30:00([+-]\d\d:\d\d|Z)$/);
    expect(toUtcBasic(d)).toBe(d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, ''));
    expect(toUtcBasic(d)).toMatch(/^\d{8}T\d{6}Z$/);
  });
});

test('[B-069] actionTimes: start–end for a repeating action, start for a one-off, nothing without a start', () => {
  expect(actionTimes({ repeat: true, start_date: '2026-12-01T07:00:00', end_date: '2026-12-11T07:30:00' })).toBe('07:00–07:30');
  expect(actionTimes({ repeat: false, start_date: '2026-12-01T07:00:00', end_date: '2026-12-01T08:00:00' })).toBe('07:00');
  expect(actionTimes({ repeat: true, start_date: '2026-12-01T07:00:00', end_date: '2026-12-11T07:00:00' })).toBe('07:00');
  expect(actionTimes({ repeat: true })).toBe('');
  expect(actionTimes(null)).toBe('');
});
