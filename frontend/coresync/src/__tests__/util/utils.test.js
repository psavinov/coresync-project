import { render, screen, fireEvent } from '@testing-library/react';
import { getContrastColor, rgbToHex, iconMouseOverConstrastColor, contrastColorStyle } from '../../util/colorUtil';
import { calculateNodeCoordinates } from '../../util/positionUtil';
import { width, height } from '../../util/screenUtil';
import { DATE_FORMAT, TIMEZONE } from '../../util/dateUtil';
import { CORESYNC_URL } from '../../util/constants/common';
import { getRandomValueQuote } from '../../util/constants/popularValueQuotes';
import { getRandomGoalQuote } from '../../util/constants/popularGoalQuotes';
import { getRandomActionQuote } from '../../util/constants/popularActionQuotes';
import DatePickerPopover from '../../util/DatePickerPopover';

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

describe('positionUtil', () => {
  test('calculateNodeCoordinates lays nodes out in rows', () => {
    // 1024 / (150 + 30) -> 6 nodes per row
    expect(calculateNodeCoordinates(0, 1024)).toEqual([20, 20]);
    expect(calculateNodeCoordinates(5, 1024)).toEqual([770, 20]);
    expect(calculateNodeCoordinates(6, 1024)).toEqual([20, 170]);
    expect(calculateNodeCoordinates(13, 1024)).toEqual([170, 320]);
  });

  test('calculateNodeCoordinates falls back to the window width', () => {
    window.innerWidth = 1024;
    expect(calculateNodeCoordinates(6)).toEqual([20, 170]);
  });

  test('[FE-12] narrow screens still get one card per row instead of looping forever', () => {
    expect(calculateNodeCoordinates(0, 50)).toEqual([20, 20]);
    expect(calculateNodeCoordinates(2, 50)).toEqual([20, 320]);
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

describe('dateUtil & constants', () => {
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

describe('DatePickerPopover', () => {
  test('calls back with the clicked day', () => {
    const cb = vi.fn();
    render(DatePickerPopover({ show: true, selectedDate: new Date(2024, 4, 10), selectedCallback: cb }));
    fireEvent.click(screen.getByText('15'));
    expect(cb).toHaveBeenCalledWith(expect.any(Date));
    expect(cb.mock.calls[0][0].getDate()).toBe(15);
  });

  test('[FE-14] highlights the currently selected date (uses `today` instead of `selected`)', () => {
    render(DatePickerPopover({ show: true, selectedDate: new Date(2024, 4, 10), selectedCallback: vi.fn() }));
    expect(screen.getByText('10').closest('button')).toHaveAttribute('aria-selected', 'true');
  });
});
