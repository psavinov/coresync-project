import { act, render, screen } from '@testing-library/react';
import i18n from '../../i18n';
import { dateLocale, formatDisplayDate, formatDisplayDateTime, weekStartsOn } from '../../util/dates';
import { formatNumber, formatPercent } from '../../util/numbers';
import DatePickerPopover from '../../util/DatePickerPopover';

const switchTo = (lang) => act(async () => { await i18n.changeLanguage(lang); });

describe('dates per locale (I-01.12, plans/01 §1.3)', () => {
  test.each([
    ['en', '05/10/2024', '05/10/2024 09:30', 0],
    ['ru', '10.05.2024', '10.05.2024 09:30', 1],
    ['es', '10/05/2024', '10/05/2024 09:30', 1],
  ])('%s: format(date, "P") = %s; week starts on %s', async (lang, day, dayTime, firstDay) => {
    await switchTo(lang);
    expect(formatDisplayDate('2024-05-10T00:00:00')).toBe(day);
    expect(formatDisplayDateTime('2024-05-10T09:30:00')).toBe(dayTime);
    expect(weekStartsOn()).toBe(firstDay);
    expect(dateLocale()).toBe(dateLocale(lang));
  });

  test('unknown languages fall back to English (US)', () => {
    expect(dateLocale('de').code).toBe('en-US');
  });

  test('the calendar shows month and weekday names in the active language and starts on Monday in RU', async () => {
    await switchTo('ru');
    render(DatePickerPopover({ show: true, selectedDate: new Date(2024, 4, 10), selectedCallback: vi.fn() }));
    expect(screen.getAllByRole('columnheader')[0]).toHaveAttribute('aria-label', expect.stringMatching(/^понедельник$/i));
    expect(document.body.textContent).toMatch(/май/i);
  });
});

describe('numbers per locale (I-01.12)', () => {
  test.each([
    ['en', '0.50', '1,234.5'],
    ['ru', '0,50', '1 234,5'],
    ['es', '0,50', '1234,5'],
  ])('%s: 0.5 → %s, 1234.5 → %s', async (lang, half, big) => {
    await switchTo(lang);
    expect(formatNumber(0.5, { minimumFractionDigits: 2 })).toBe(half);
    expect(formatNumber(1234.5).replace(/ | /g, ' ')).toBe(big);
  });

  test('percentages and bad input', () => {
    expect(formatPercent(0.5, 'en')).toBe('50%');
    expect(formatPercent(0.5, 'ru').replace(/ /g, ' ')).toBe('50 %');
    expect(formatNumber(Number.NaN)).toBe('');
    expect(formatNumber('1')).toBe('');
  });
});
