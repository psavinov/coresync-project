import { render } from '@testing-library/react';
import Rhythm, { dayState, heatmapGrid, rhythmSentences } from '../../report/Rhythm';
import { formatIsoDay } from '../../util/dates';
import i18n from '../../i18n';
import { axeViolations } from '../../test-utils/axe';

const RHYTHM = {
  from: '2026-09-07', to: '2026-11-29',            // Monday … Sunday, 12 full ISO weeks
  days: { expected: Array(84).fill(2), done: Array(84).fill(1), skipped: Array(84).fill(0) },
  by_weekday: [], best_weekday: null, weak_weekday: null, by_value: {}, top_action: null, weak_action: null,
  periods: { days: 28, recent: { rate: 0.5 }, before: { rate: null } }, streak: 0,
};

describe('Rhythm (RP-03)', () => {
  test('day states: none, all, part, skipped (a decision), missed (silence), today', () => {
    expect(dayState(0, 0, 0)).toBe('none');
    expect(dayState(2, 2, 0)).toBe('all');
    expect(dayState(2, 1, 1)).toBe('part');
    expect(dayState(2, 0, 1)).toBe('skipped');
    expect(dayState(2, 0, 0)).toBe('missed');
    expect(dayState(2, 0, 0, true)).toBe('today');
  });

  test('the grid follows the locale week start; days outside the window are empty', () => {
    const monday = heatmapGrid(RHYTHM, 1);
    expect(monday).toHaveLength(7);
    expect(monday[0]).toHaveLength(12);
    expect(formatIsoDay(monday[0][0].date)).toBe('2026-09-07');
    expect(formatIsoDay(monday[6][11].date)).toBe('2026-11-29');
    const sunday = heatmapGrid(RHYTHM, 0);                                       // Sunday-first: 13 columns
    expect(sunday[0]).toHaveLength(13);
    expect(sunday[0][0]).toBeNull();                                              // Sun 6 Sep is before the window
    expect(formatIsoDay(sunday[1][0].date)).toBe('2026-09-07');
    expect(sunday[0][12].state).toBe('part');                                     // 29 Nov (today): 1 of 2 done
  });

  test('sentences appear only with data; one period without the previous one', () => {
    const t = i18n.getFixedT('en', 'report');
    expect(rhythmSentences(t, RHYTHM, 'en')).toEqual(['Last 28 days: 50% done.']);
    expect(rhythmSentences(t, { ...RHYTHM, periods: {} }, 'en')).toEqual([]);
  });

  test('no axe violations', async () => {
    const { container } = render(<Rhythm rhythm={RHYTHM} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
