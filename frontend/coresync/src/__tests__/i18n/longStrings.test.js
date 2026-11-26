import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import ValuesGrid from '../../canvas/ValuesGrid';
import { useAuth } from '../../context/AuthContext';
import { PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
const css = (file) => readFileSync(resolve(__dirname, '../..', file), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const rule = (source, selector) => source.slice(source.indexOf(`${selector} {`)).split('}')[0];

describe('long-string safeguards (I-01.19)', () => {
  test('card titles wrap and hyphenate; value titles clamp to two lines', () => {
    const canvas = css('canvas/canvas.module.css');
    expect(rule(canvas, '.canvas-node-title')).toMatch(/overflow-wrap: anywhere;[\s\S]*hyphens: auto/);
    const grid = css('canvas/ValuesGrid.module.css');                       // the values grid (I-04.07)
    expect(rule(grid, '.title')).toMatch(/-webkit-line-clamp: 2;[\s\S]*line-clamp: 2;[\s\S]*overflow: hidden;[\s\S]*overflow-wrap: anywhere;[\s\S]*hyphens: auto/);
  });

  test('dialog titles, breadcrumbs and alerts wrap; editor buttons stay on one line with flexible padding', () => {
    const utilities = css('styles/utilities.css');
    expect(utilities).toMatch(/\.modal-title,\s*\.breadcrumb-item,\s*\.card-title,\s*\.alert \{\s*overflow-wrap: anywhere;\s*hyphens: auto;/);
    const surface = css('components/common/EditorSurface.module.css');
    expect(rule(surface, '.surface :global(.modal-footer .btn)')).toMatch(/white-space: nowrap;[\s\S]*padding-inline: clamp\(/);
  });

  test('a clamped value title keeps the full text in its title attribute', () => {
    useAuth.mockReturnValue({ profile: PROFILE });
    const long = 'Persönlichkeitsentwicklung und lebenslanges Lernen in allen Lebensbereichen';
    const { container } = render(<MemoryRouter><ValuesGrid values={[{ ...VALUE, title: long }]} goals={[]} updateValue={vi.fn()}
      deleteValue={vi.fn()} onAddValue={vi.fn()} /></MemoryRouter>, FEEDBACK);
    expect(container.querySelector('li h2')).toHaveAttribute('title', long);
  });
});
