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
  test('[B-109] bottom tab labels: 12 px on one line, ellipsis only as the narrow-screen fallback; short tab labels', () => {
    const shell = css('components/shell/Shell.module.css');
    expect(rule(shell, '.tab')).toMatch(/font-size: 0\.75rem;/);
    expect(rule(shell, '.tab-label')).toMatch(/overflow: hidden;\s*white-space: nowrap;\s*text-overflow: ellipsis;/);
    expect(rule(shell, '.tab-label')).not.toMatch(/overflow-wrap/);
    // The widest tab label is "Comunidad"/"Community" (fits 68 px at 12 px bold: a 360 px phone with five tabs);
    // Russian uses a short tab label, "Сообщество" didn't fit below ~405 px.
    const label = (lang) => JSON.parse(readFileSync(resolve(__dirname, '../../locales', lang, 'common.json'), 'utf8')).nav;
    expect(label('ru').community_tab).toBe('Люди');
    ['en', 'es', 'ru'].forEach((lang) => {
      const nav = label(lang);
      [nav.today, nav.values, nav.report, nav.community_tab, nav.profile].forEach((text) => expect(text.length).toBeLessThanOrEqual(9));
    });
  });

  test('value titles clamp to two lines, wrap and hyphenate', () => {
    const grid = css('canvas/ValuesGrid.module.css');                       // the values grid (I-04.07)
    expect(rule(grid, '.title')).toMatch(/-webkit-line-clamp: 2;[\s\S]*line-clamp: 2;[\s\S]*overflow: hidden;[\s\S]*overflow-wrap: anywhere;[\s\S]*hyphens: auto/);
  });

  test('dialog titles and alerts wrap; editor buttons stay on one line with flexible padding', () => {
    const utilities = css('styles/utilities.css');
    expect(utilities).toMatch(/\.modal-title,\s*\.alert \{\s*overflow-wrap: anywhere;\s*hyphens: auto;/);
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
