import React from 'react';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, render } from '@testing-library/react';
import Reveal from '../../components/common/Reveal';

const ROOT = resolve(__dirname, '../../..');

describe('<Reveal> and the removed template runtime (I-09.06)', () => {
  afterEach(() => { delete window.IntersectionObserver; });

  test('without IntersectionObserver the content is shown at once', () => {
    const { container } = render(<Reveal className="box" effect="zoom-in" delay={100}>Hi</Reveal>);
    const el = container.firstChild;
    expect(el).toHaveAttribute('data-reveal', 'zoom-in');
    expect(el).toHaveClass('box', 'is-revealed');
    expect(el.style.getPropertyValue('--cs-reveal-delay')).toBe('100ms');
  });

  test('reveals once the element intersects, then stops observing', () => {
    let callback;
    const disconnect = vi.fn();
    window.IntersectionObserver = vi.fn(function IO(cb) { callback = cb; this.observe = vi.fn(); this.disconnect = disconnect; });
    const { container } = render(<Reveal as="section">Hi</Reveal>);
    const el = container.firstChild;
    expect(el.tagName).toBe('SECTION');
    expect(el).not.toHaveClass('is-revealed');
    act(() => callback([{ isIntersecting: false }]));
    expect(el).not.toHaveClass('is-revealed');
    act(() => callback([{ isIntersecting: true }]));
    expect(el).toHaveClass('is-revealed');
    expect(disconnect).toHaveBeenCalled();
  });

  test('reduced motion shows content without movement', () => {
    const css = readFileSync(resolve(ROOT, 'src/styles/base.css'), 'utf8');
    expect(css).toMatch(/@media \(prefers-reduced-motion: reduce\) {\s*\[data-reveal\] {\s*opacity: 1;\s*transform: none;/);
  });

  test('no second Bootstrap runtime, AOS or template main.js', () => {
    ['public/js/bootstrap.bundle.min.js', 'public/js/aos.js', 'public/js/main.js', 'public/css/aos.css'].forEach((file) =>
      expect(existsSync(resolve(ROOT, file))).toBe(false));
    const html = readFileSync(resolve(ROOT, 'index.html'), 'utf8');
    expect(html).not.toMatch(/bootstrap\.bundle|aos\.|AOS\.init/);
    expect(html.match(/<script/g)).toHaveLength(2);       // the theme head script (I-09.18) + the Vite entry
  });
});
