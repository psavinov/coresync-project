import { render, screen, within } from '@testing-library/react';
import { largestRemainder, pointsBreakdown, scoreMoves, signed } from '../../report/scorePoints';
import { PointsBar, ScoreMoves } from '../../report/PointsBar';
import { reasonText } from '../../report/Compare';
import i18n from '../../i18n';
import { axeViolations } from '../../test-utils/axe';

const sum = (list) => list.reduce((a, b) => a + b, 0);

describe('score points (RP-02)', () => {
  test('largest remainder always adds up to the total, for random parts (positive and signed)', () => {
    let seed = 7;
    const rand = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (let run = 0; run < 300; run += 1) {
      const n = 1 + Math.floor(rand() * 8);
      const signedParts = run % 2 === 1;
      const parts = Array.from({ length: n }, () => (signedParts ? rand() * 30 - 15 : rand() * 30));
      const total = Math.round(sum(parts));
      const out = largestRemainder(parts, total);
      expect(sum(out) + 0).toBe(total + 0);                                  // + 0: no −0
      out.forEach((v, i) => expect(Math.abs(v - parts[i])).toBeLessThan(1.0001));
    }
    expect(largestRemainder([], 0)).toEqual([]);
    expect(largestRemainder([1.6, 1.6, 1.8], 5)).toEqual([2, 1, 2]);
  });

  const BY_VALUE = {
    h: { status: 'needs_attention', direction: 'under', points_lost: 14.4 },
    c: { status: 'over_invested', direction: 'over', points_lost: 9.3 },
    f: { status: 'aligned', direction: 'under', points_lost: 2.2 },
    x: { status: 'aligned', direction: 'over', points_lost: 1.6 },
  };
  const VALUES = [{ _id: 'h', title: 'Health', color: '#00aa00' }, { _id: 'c', title: 'Career' }, { _id: 'f', title: 'Friends' }, { _id: 'x', title: 'Fun' }];

  test('breakdown adds up to 100 − score; aligned values are grouped as on track', () => {
    const b = pointsBreakdown(BY_VALUE, VALUES, 72);
    expect(b.lost).toBe(28);
    expect(b.rows.map((r) => [r.title, r.points, r.direction])).toEqual([['Health', 15, 'under'], ['Career', 9, 'over']]);
    expect(b.onTrack).toBe(4);
    expect(sum(Object.values(b.byId))).toBe(28);
    expect(pointsBreakdown(BY_VALUE, VALUES, null)).toBeNull();
    expect(pointsBreakdown({}, VALUES, 50)).toBeNull();
    expect(pointsBreakdown({ h: { importance: 0.5 } }, VALUES, 50)).toBeNull();     // no points yet → no bar
  });

  test('moves add up to the change shown, largest first, zero steps dropped', () => {
    const moves = scoreMoves({
      h: { title: 'Health', points: { delta: -9.4 } }, c: { title: 'Career', points: { delta: -1.8 } },
      f: { title: 'Friends', points: { delta: 3.1 } }, z: { title: 'Zen', points: { delta: 0.1 } },
    }, { from: 64, to: 72 });
    expect(moves.steps.map((s) => [s.title, s.effect])).toEqual([['Health', 9], ['Friends', -3], ['Career', 2]]);
    expect(sum(moves.steps.map((s) => s.effect))).toBe(8);
    expect(scoreMoves({}, { from: null, to: 3 })).toBeNull();
    expect(scoreMoves({ h: { title: 'Health' } }, { from: 60, to: 64 })).toBeNull();
    expect(signed(3)).toBe('+3');
    expect(signed(-3)).toBe('−3');
    expect(signed(0)).toBe('0');
  });

  test('the bar says it in words and links each value to its card', async () => {
    const card = document.createElement('li');
    card.id = 'report-value-h';
    card.tabIndex = -1;
    card.scrollIntoView = vi.fn();
    document.body.appendChild(card);
    const { container } = render(<PointsBar breakdown={pointsBreakdown(BY_VALUE, VALUES, 72)} />);
    expect(screen.getByRole('heading', { name: 'Where the points go' })).toBeInTheDocument();
    expect(screen.getByText(/^72 of 100\./)).toBeInTheDocument();
    const items = within(screen.getByRole('list')).getAllByRole('listitem').map((li) => li.textContent);
    expect(items).toEqual(['Health: 15 points (less effort than its importance)',
      'Career: 9 points (more effort than its importance)', 'Values on track: 4 points together']);
    screen.getByRole('link', { name: 'Health' }).click();
    expect(card.scrollIntoView).toHaveBeenCalled();
    expect(document.activeElement).toBe(card);
    expect(await axeViolations(container)).toEqual([]);
    card.remove();
  });

  test('a perfect score says so and lists nothing', () => {
    render(<PointsBar breakdown={pointsBreakdown({ h: { status: 'aligned', points_lost: 0 } }, VALUES, 100)} />);
    expect(screen.getByText('Your effort matches what matters to you.')).toBeInTheDocument();
    expect(screen.queryByRole('list')).toBeNull();
  });

  test('the waterfall names each value, its effect and what happened to it', async () => {
    const { container } = render(<ScoreMoves moves={scoreMoves({
      h: { title: 'Health', points: { delta: -9 }, weight: { from: 3, to: 5 }, events: { goals_achieved: 1, goals_with_new_targets: 2 } },
      a: { title: 'Art', points: { delta: 1 }, weight: { from: null, to: 2 }, events: {} },
    }, { from: 64, to: 72 })} />);
    expect(screen.getByText('64 → 72 (+8)')).toBeInTheDocument();
    const rows = within(screen.getByRole('list')).getAllByRole('listitem');
    expect(rows[0]).toHaveTextContent('Health+9importance 3 → 5, 1 goal achieved, targets added to 2 goals');
    expect(rows[1]).toHaveTextContent('Art−1new value');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('a steady pair says nothing moved a full point', () => {
    render(<ScoreMoves moves={scoreMoves({ h: { title: 'Health', points: { delta: 0.2 } } }, { from: 70, to: 70 })} />);
    expect(screen.getByText('No value moved the score by a full point.')).toBeInTheDocument();
  });

  test('RI-001: the check-ins reason says more, fewer or the same', () => {
    const t = i18n.getFixedT('en', 'report');
    const r = (from, to) => reasonText(t, { code: 'CHECK_INS_CHANGED', params: { from, to, days: 28 } });
    expect(r(7, 12)).toBe('You completed 12 actions in 28 days, 5 more than before.');
    expect(r(12, 7)).toBe('You completed 7 actions in 28 days, 5 fewer than before.');
    expect(r(1, 1)).toBe('You completed 1 action in 28 days, the same as before.');
    expect(reasonText(t, { code: 'CHECK_INS_DONE', params: { count: 3, days: 28 } })).toBe('You completed 3 actions in the last 28 days.');
  });
});
