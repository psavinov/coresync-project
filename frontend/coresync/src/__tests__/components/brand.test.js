import React from 'react';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render, screen } from '@testing-library/react';
import Logo from '../../components/common/Logo';

const PUBLIC = resolve(__dirname, '../../../public');
const read = (path) => readFileSync(resolve(PUBLIC, path), 'utf8');

describe('logo, favicon and app icons (I-09.13)', () => {
  test('no CRA default icons or PNG logos are left', () => {
    ['logo192.png', 'logo512.png', 'img/new_logo.png', 'img/new_logo_2.png'].forEach((file) =>
      expect(existsSync(resolve(PUBLIC, file))).toBe(false));
    const manifest = JSON.parse(read('manifest.json'));
    expect(manifest.name).not.toMatch(/React App/);
  });

  test('logo sources: two-colour, currentColor mono and the mark', () => {
    expect(read('brand/logo.svg')).toMatch(/#0A94F5[\s\S]*#00508A/);
    const mono = read('brand/logo-mono.svg');
    expect(mono).toContain('currentColor');
    expect(mono).not.toMatch(/#[0-9a-f]{3,6}\b/i);
    expect(read('brand/mark.svg')).toContain('viewBox="0 0 512 512"');
  });

  test('favicon.svg adapts to the colour scheme; manifest and index.html point at real files', () => {
    expect(read('favicon.svg')).toContain('prefers-color-scheme:dark');
    const manifest = JSON.parse(read('manifest.json'));
    manifest.icons.forEach(({ src }) => expect(existsSync(resolve(PUBLIC, `.${src}`))).toBe(true));
    expect(manifest.icons.filter((icon) => icon.purpose === 'maskable').map((icon) => icon.sizes)).toEqual(['192x192', '512x512']);
    const html = readFileSync(resolve(PUBLIC, '../index.html'), 'utf8');
    [...html.matchAll(/<link rel="(?:icon|apple-touch-icon)" href="([^"]+)"/g)].forEach(([, href]) =>
      expect(existsSync(resolve(PUBLIC, `.${href}`))).toBe(true));
    expect(html).toContain('href="/favicon.svg"');
  });

  test('<Logo> has an accessible name in both variants', () => {
    const { unmount } = render(<Logo />);
    expect(screen.getByRole('img', { name: 'CoreSync' })).toHaveAttribute('src', '/brand/logo.svg');
    unmount();
    render(<Logo variant="mono" />);
    expect(screen.getByRole('img', { name: 'CoreSync' })).toHaveClass('cs-logo-mono');
  });
});
