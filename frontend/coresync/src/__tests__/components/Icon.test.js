import React from 'react';
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { render, screen } from '@testing-library/react';
import Icon, { ICONS } from '../../components/common/Icon';
import { clickable } from '../../util/a11y';

const ROOT = resolve(__dirname, '../../..');

function sourceFiles(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return name === '__tests__' ? [] : sourceFiles(path);
    return /\.(js|css|scss)$/.test(name) ? [path] : [];
  });
}

describe('<Icon> (I-09.10)', () => {
  test('is decorative by default: aria-hidden, no role, not focusable', () => {
    const { container } = render(<Icon name="trash" className="me-1" />);
    const svg = container.querySelector('svg');
    expect(svg).toHaveAttribute('aria-hidden', 'true');
    expect(svg).not.toHaveAttribute('role');
    expect(svg).toHaveAttribute('focusable', 'false');
    expect(svg).toHaveClass('cs-icon', 'cs-icon-trash', 'me-1');
  });

  test('a label makes it meaningful: role=img, accessible name and <title>', () => {
    const { container } = render(<Icon name="warning" label="Warning" />);
    expect(screen.getByRole('img', { name: 'Warning' })).toBeInTheDocument();
    expect(container.querySelector('svg title').textContent).toBe('Warning');
    expect(container.querySelector('svg')).not.toHaveAttribute('aria-hidden');
  });

  test('an interactive icon keeps the role and name the caller gives it', () => {
    render(<Icon name="edit" {...clickable(() => {}, 'Edit value')} />);
    const button = screen.getByRole('button', { name: 'Edit value' });
    expect(button).not.toHaveAttribute('aria-hidden');
    expect(button).toHaveAttribute('tabindex', '0');
  });

  test('size and filled are applied; unknown names fail loudly', () => {
    const { container } = render(<Icon name="heart" size={20} filled />);
    const svg = container.querySelector('svg');
    expect(svg).toHaveAttribute('width', '20');
    expect(svg).toHaveAttribute('fill', 'currentColor');
    expect(() => render(<Icon name="nope" />)).toThrow('Unknown icon "nope"');
  });

  test('every registered icon renders an SVG', () => {
    Object.keys(ICONS).forEach((name) => {
      const { container, unmount } = render(<Icon name={name} />);
      expect(container.querySelector('svg')).not.toBeNull();
      unmount();
    });
  });

  test('no icon font is shipped or referenced', () => {
    expect(existsSync(resolve(ROOT, 'public/css/bootstrap-icons.min.css'))).toBe(false);
    expect(existsSync(resolve(ROOT, 'public/css/fonts'))).toBe(false);
    expect(readFileSync(resolve(ROOT, 'index.html'), 'utf8')).not.toMatch(/bootstrap-icons/);
    const offenders = sourceFiles(resolve(ROOT, 'src')).filter((path) =>
      /className=["{`][^"}`]*\bbi bi-|bootstrap-icons|\.bi\b/.test(readFileSync(path, 'utf8')));
    expect(offenders).toEqual([]);
  });
});
