import { readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { render, screen } from '@testing-library/react';
import ProgressRing from '../../components/progress/ProgressRing';
import TargetBar from '../../components/progress/TargetBar';
import ScoreDial from '../../components/progress/ScoreDial';
import Chip from '../../components/common/Chip';

const SRC = resolve(__dirname, '../..');
const sources = (dir = SRC) => readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
  if (e.isDirectory()) return e.name === '__tests__' ? [] : sources(join(dir, e.name));
  return e.name.endsWith('.js') ? [join(dir, e.name)] : [];
});

describe('progress and chips (DS-12)', () => {
  test('ring: arc share, complete tick; decorative unless labelled', () => {
    const { container, rerender } = render(<ProgressRing done={2} total={4} />);
    const svg = container.querySelector('svg');
    expect(svg).toHaveAttribute('aria-hidden', 'true');
    const arc = svg.querySelectorAll('circle')[1];
    expect(Number(arc.getAttribute('stroke-dashoffset'))).toBeCloseTo(Number(arc.getAttribute('stroke-dasharray')) / 2, 3);
    rerender(<ProgressRing done={4} total={4} label="4 of 4 done" />);
    expect(screen.getByRole('img', { name: '4 of 4 done' }).querySelector('path')).not.toBeNull();
  });

  test('target bar fills up to the reached level; stretch segment is its own class (Dawn)', () => {
    const { container, rerender } = render(<TargetBar reached="mid" />);
    const on = () => [...container.querySelectorAll('span')].map((s) => /(^|\s)\S*on\b/.test(s.className));
    expect(on()).toEqual([true, true, false]);
    rerender(<TargetBar reached={null} label="No target reached yet" />);
    expect(on()).toEqual([false, false, false]);
    expect(screen.getByRole('img', { name: 'No target reached yet' })).toBeInTheDocument();
  });

  test('score dial is decorative (the number is printed next to it)', () => {
    const { container } = render(<ScoreDial score={72} />);
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });

  test('chips: value dot, status icon + tone, count', () => {
    const { container } = render(<>
      <Chip variant="value" color="#123456">Health</Chip>
      <Chip variant="status" tone="success">Done</Chip>
      <Chip variant="count">12</Chip>
    </>);
    const [value, status, count] = container.querySelectorAll('.cs-chip');
    expect(value.style.getPropertyValue('--value-color')).toBe('#123456');
    expect(value.querySelector('.cs-chip-dot')).not.toBeNull();
    expect(status).toHaveClass('cs-tone-success');
    expect(status.querySelector('svg')).not.toBeNull();
    expect(count).toHaveClass('cs-chip-count');
  });

  test('no Bootstrap ProgressBar, ListGroup or Badge left; value stripes use the stripe token', () => {
    const hits = sources().filter((f) => /react-bootstrap\/(ProgressBar|ListGroup|Badge)|list-group|className="badge/.test(readFileSync(f, 'utf8')));
    expect(hits.map((f) => f.slice(SRC.length + 1))).toEqual([]);
    for (const f of ['canvas/TodayView.module.css', 'report/ReportPage.module.css']) {
      expect(readFileSync(resolve(SRC, f), 'utf8')).toMatch(/border-inline-start: var\(--cs-stripe\) solid var\(--value-color\)/);
    }
  });

  test('[B-116] the goal page lines the target bar up with the ladder: full width, same gap, a gap below; 1 or 3 columns', () => {
    const { container } = render(<TargetBar reached="min" className="extra" />);
    expect(container.firstChild).toHaveClass('extra');
    const css = readFileSync(resolve(SRC, 'canvas/GoalDetail.module.css'), 'utf8');
    const bar = css.match(/div\.ladder-bar \{([^}]*)\}/)[1];
    expect(bar).toMatch(/max-width: none/);
    expect(bar).toMatch(/gap: var\(--cs-space-2\)/);
    expect(bar).toMatch(/margin-bottom: var\(--cs-space-1\)/);
    expect(css).toMatch(/minmax\(clamp\(\(100% - 2 \* var\(--cs-space-2\)\) \/ 3, \(30rem - 100%\) \* 999, 100%\), 1fr\)/);
    expect(readFileSync(resolve(SRC, 'canvas/GoalDetail.js'), 'utf8')).toMatch(/<TargetBar [^>]*className=\{styles\.ladderBar\}/);
  });
});
