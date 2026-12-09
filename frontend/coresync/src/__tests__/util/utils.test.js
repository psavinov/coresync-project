import { render, screen, fireEvent } from '@testing-library/react';
import { getContrastColor, rgbToHex, iconMouseOverConstrastColor, contrastColorStyle } from '../../util/colorUtil';
import { width, height } from '../../util/screenUtil';
import { DATE_FORMAT, TIMEZONE } from '../../util/dates';
import { CORESYNC_URL } from '../../util/constants/common';
import { getRandomValueQuote } from '../../util/constants/popularValueQuotes';
import { getRandomGoalQuote } from '../../util/constants/popularGoalQuotes';
import { getRandomActionQuote } from '../../util/constants/popularActionQuotes';
import DateField, { parseIsoDay } from '../../components/common/DateField';

describe('colorUtil', () => {
  test.each([
    ['#ffffff', '#111827'],
    ['#000000', '#ffffff'],
    ['#ffff00', '#111827'],
    ['#0000ff', '#ffffff'],
    ['#808080', '#111827'],   // I-09.02: dark is 4.3:1, white only 3.9:1
  ])('getContrastColor(%s) -> %s', (bg, expected) => {
    expect(getContrastColor(bg)).toBe(expected);
  });

  test('[FE-13] getContrastColor supports 3-digit hex', () => {
    expect(getContrastColor('#fff')).toBe('#111827');
  });

  test('rgbToHex converts css rgb()', () => {
    expect(rgbToHex('rgb(255, 0, 16)')).toBe('#ff0010');
  });

  test('[FE-13] rgbToHex tolerates an empty/unknown color', () => {
    expect(() => rgbToHex('')).not.toThrow();
  });

  test('contrastColorStyle builds a style object for any property', () => {
    expect(contrastColorStyle({ color: '#ffffff' })).toEqual({ color: '#111827' });
    expect(contrastColorStyle({ color: '#000000' }, '--action-color')).toEqual({ '--action-color': '#ffffff' });
  });

  test('iconMouseOverConstrastColor flips the icon color', () => {
    const target = document.createElement('i');
    target.style.color = 'rgb(0, 0, 0)';
    iconMouseOverConstrastColor({ target });
    expect(target.style.color).toBe('rgb(255, 255, 255)');
    iconMouseOverConstrastColor({ target });
    expect(target.style.color).toBe('rgb(17, 24, 39)');   // DARK_TEXT #111827 (I-09.02)
  });
});

describe('screenUtil', () => {
  test('width/height read the window size', () => {
    window.innerWidth = 800;
    window.innerHeight = 600;
    expect(width()).toBe(800);
    expect(height()).toBe(600);
  });
});

describe('DATE_FORMAT, TIMEZONE & constants', () => {
  test('DATE_FORMAT is the date-fns short localized date token', () => {
    expect(DATE_FORMAT).toBe('P');
  });

  test('TIMEZONE is an IANA zone', () => {
    expect(typeof TIMEZONE).toBe('string');
    expect(TIMEZONE.length).toBeGreaterThan(0);
  });

  test('CORESYNC_URL', () => {
    expect(CORESYNC_URL).toBe('https://coresync.me');
  });

  test.each([
    ['value', getRandomValueQuote],
    ['goal', getRandomGoalQuote],
    ['action', getRandomActionQuote],
  ])('random %s quote has quote and author', (_, fn) => {
    for (const r of [0, 0.5, 0.9999]) {
      vi.spyOn(Math, 'random').mockReturnValue(r);
      const q = fn();
      expect(q.quote).toEqual(expect.any(String));
      expect(q.author).toEqual(expect.any(String));
      Math.random.mockRestore();
    }
  });
});

describe('DateField (I-04.19)', () => {
  test('a native, typeable date input that calls back with a local Date (or null when cleared)', () => {
    const onChange = vi.fn();
    render(<DateField id="d" aria-label="Day" value={new Date(2024, 4, 10)} min={new Date(2024, 4, 1)} max={new Date(2024, 11, 31)} onChange={onChange} />);
    const input = screen.getByLabelText('Day');
    expect(input).toHaveAttribute('type', 'date');
    expect(input).toHaveValue('2024-05-10');
    expect(input).toHaveAttribute('min', '2024-05-01');
    expect(input).toHaveAttribute('max', '2024-12-31');
    fireEvent.change(input, { target: { value: '2024-05-15' } });
    expect(onChange.mock.calls[0][0].getDate()).toBe(15);
    fireEvent.change(input, { target: { value: '' } });
    expect(onChange).toHaveBeenLastCalledWith(null);
  });

  test('parseIsoDay', () => {
    expect(parseIsoDay('2024-02-29')).toEqual(new Date(2024, 1, 29));
    expect(parseIsoDay('29.02.2024')).toBeNull();
    expect(parseIsoDay(undefined)).toBeNull();
  });
});
