import React from 'react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { renderToStaticMarkup } from 'react-dom/server';
import { render, screen } from '@testing-library/react';
import Illustration, { ILLUSTRATIONS } from '../../illustrations/Illustration';

const ROOT = resolve(__dirname, '../../..');

describe('empty-state illustrations (I-09.15)', () => {
  test('one for each empty screen, each under 5 KB of markup', () => {
    expect(ILLUSTRATIONS).toEqual(['values', 'goals', 'today', 'report', 'community']);
    ILLUSTRATIONS.forEach((name) => {
      expect(renderToStaticMarkup(<Illustration name={name} />).length).toBeLessThan(5 * 1024);
    });
  });

  test('theme automatically: colours come only from tokens, never from hex in the art', () => {
    const js = readFileSync(resolve(ROOT, 'src/illustrations/Illustration.js'), 'utf8');
    const css = readFileSync(resolve(ROOT, 'src/illustrations/Illustration.module.css'), 'utf8');
    expect(js).not.toMatch(/#[0-9a-f]{3,6}\b|fill="(?!none)|stroke="/i);
    const colours = [...css.matchAll(/(?:fill|stroke):\s*([^;]+);/g)].map(([, v]) => v.trim());
    colours.forEach((value) => expect(value).toMatch(/^(none|var\(--cs-[a-z-]+\)|CanvasText|Highlight|HighlightText)$/));   // system colours: forced-colours mode (DS-18)
  });

  test('decorative by default, labelled when asked; unknown names fail', () => {
    const { container } = render(<Illustration name="goals" />);
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
    render(<Illustration name="report" label="Your report is empty" />);
    expect(screen.getByRole('img', { name: 'Your report is empty' })).toBeInTheDocument();
    expect(() => render(<Illustration name="nope" />)).toThrow('Unknown illustration');
  });
});

describe('core-and-orbit motif (DS-18)', () => {
  const css = (f) => readFileSync(resolve(ROOT, f), 'utf8');

  test('every illustration has a Core centre, an orbit and exactly one Dawn element', () => {
    ILLUSTRATIONS.forEach((name) => {
      const { container, unmount } = render(<Illustration name={name} />);
      const count = (part) => container.querySelectorAll(`[class*="${part}"]`).length;
      expect(count('core')).toBeGreaterThan(0);
      expect(count('orbit')).toBeGreaterThan(0);
      expect(count('dawn')).toBe(1);
      unmount();
    });
  });

  test('forced-colours rules for the art, loader and divider; the loader stands still under reduced motion', () => {
    for (const f of ['src/illustrations/Illustration.module.css', 'src/components/common/Loader.module.css', 'src/components/common/OrbitDivider.module.css']) {
      expect(css(f)).toMatch(/@media \(forced-colors: active\)/);
    }
    expect(css('src/components/common/Loader.module.css')).toMatch(/prefers-reduced-motion: reduce\)\s*\{\s*\.spin\s*\{\s*animation: none/);
  });

  test('loader: a status with a hidden label, decorative without one', async () => {
    const { default: Loader } = await import('../../components/common/Loader');
    const { container } = render(<><Loader label="Loading" /><Loader /></>);
    expect(screen.getByRole('status')).toHaveTextContent('Loading');
    expect(container.querySelectorAll('[aria-hidden="true"]')[1].tagName).toBe('SPAN');
  });
});
