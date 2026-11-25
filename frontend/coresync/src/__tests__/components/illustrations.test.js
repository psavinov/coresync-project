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
    colours.forEach((value) => expect(value).toMatch(/^(none|var\(--cs-[a-z-]+\))$/));
  });

  test('decorative by default, labelled when asked; unknown names fail', () => {
    const { container } = render(<Illustration name="goals" />);
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
    render(<Illustration name="report" label="Your report is empty" />);
    expect(screen.getByRole('img', { name: 'Your report is empty' })).toBeInTheDocument();
    expect(() => render(<Illustration name="nope" />)).toThrow('Unknown illustration');
  });
});
