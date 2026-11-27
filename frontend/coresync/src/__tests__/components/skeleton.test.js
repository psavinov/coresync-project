import { render, screen } from '@testing-library/react';
import Skeleton from '../../components/common/Skeleton';
import { axeViolations } from '../../test-utils/axe';

describe('Skeleton (I-04.16)', () => {
  test.each([['grid', 3], ['list', 4], ['detail', 3]])('%s: one labelled, busy status region; shapes hidden', async (kind, cards) => {
    const { container } = render(<Skeleton kind={kind} label="Loading…" />);
    const status = screen.getByRole('status');
    expect(status).toHaveAttribute('aria-busy', 'true');
    expect(status).toHaveTextContent('Loading…');
    expect(container.querySelector('[aria-hidden="true"]').querySelectorAll('span, div').length).toBeGreaterThanOrEqual(cards);
    expect(await axeViolations(container)).toEqual([]);
  });

  test('the pulse only runs without reduced motion', () => {
    const css = require('node:fs').readFileSync(require('node:path').resolve(__dirname, '../../components/common/Skeleton.module.css'), 'utf8');
    expect(css).toMatch(/@media \(prefers-reduced-motion: no-preference\) \{\s*\.block \{\s*animation:/);
  });
});
