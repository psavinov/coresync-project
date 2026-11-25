import React from 'react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render, screen } from '@testing-library/react';
import Login from '../../components/Login';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../theme/ThemeContext';
import { parseThemes } from '../../styles/contrast';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../theme/ThemeContext', () => ({ useTheme: vi.fn() }));

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8');

describe('third-party widget theming (I-09.22)', () => {
  beforeEach(() => useAuth.mockReturnValue({ login: vi.fn(), loginWithGoogle: vi.fn(), profile: null }));

  test.each([['dark', 'filled_black'], ['light', 'outline']])('Google button in %s mode uses theme=%s', (resolved, expected) => {
    useTheme.mockReturnValue({ resolved });
    render(<Login setOpenLogin={vi.fn()} />);
    expect(screen.getByTestId('google-login')).toHaveAttribute('data-theme', expected);
  });

  test('day picker, typeahead and colour picker take their colours from tokens', () => {
    const vendor = read('src/styles/vendor.css');
    expect(vendor).toMatch(/\.rdp {[^}]*--rdp-accent-color: var\(--cs-primary\)/);
    expect(vendor).toMatch(/\.rdp {[^}]*--rdp-background-color: var\(--cs-primary-subtle\)/);
    expect(vendor).toMatch(/\.rbt-token {[^}]*background-color: var\(--cs-primary-subtle\)/);
    expect(vendor).toMatch(/\.react-colorful__pointer {[^}]*var\(--cs-surface\)/);
  });

  test('chart series tokens exist in both themes', () => {
    const { light, dark } = parseThemes(read('src/styles/tokens.css'));
    for (let n = 1; n <= 8; n += 1) {
      expect(light[`cs-chart-${n}`]).toMatch(/^#/);
      expect(dark[`cs-chart-${n}`]).toMatch(/^#/);
      expect(dark[`cs-chart-${n}`]).not.toBe(light[`cs-chart-${n}`]);
    }
  });

  test('print is always light: the dark block is screen-only and Bootstrap dark values are undone', () => {
    const css = read('src/styles/tokens.css');
    expect(css).toMatch(/@media screen {\s*\/\*[^*]*\*\/\s*\[data-bs-theme="dark"\] {/);
    expect(css).toMatch(/@media print {\s*\[data-bs-theme="dark"\] {[^}]*color-scheme: light;[^}]*--bs-body-bg: var\(--cs-surface\)/);
    expect(css).toMatch(/:root,\s*\[data-bs-theme="light"\] {/);
  });
});
