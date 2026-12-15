import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { rangeFill } from '../../util/rangeFill';

describe('[B-114] importance slider track', () => {
  test('rangeFill maps the value to 0–1 and clamps it', () => {
    expect(rangeFill(1)).toEqual({ '--cs-range-fill': 0 });
    expect(rangeFill('3')).toEqual({ '--cs-range-fill': 0.5 });
    expect(rangeFill(5)).toEqual({ '--cs-range-fill': 1 });
    expect(rangeFill(9)).toEqual({ '--cs-range-fill': 1 });
    expect(rangeFill(undefined)).toEqual({ '--cs-range-fill': 0 });
  });

  test('the track is the boundary token (>= 3:1) with the primary fill; thumbs follow the theme', () => {
    const css = readFileSync(resolve(__dirname, '../../styles/vendor.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).toMatch(/\.form-range::-webkit-slider-runnable-track \{\s*background: linear-gradient\(to right, var\(--cs-primary\) var\(--cs-range-stop\), var\(--cs-border-strong\) var\(--cs-range-stop\)\);/);
    expect(css).toMatch(/\.form-range::-moz-range-track \{\s*background-color: var\(--cs-border-strong\);/);
    expect(css).toMatch(/\.form-range::-moz-range-progress \{[^}]*background-color: var\(--cs-primary\);/);
    expect(css).toMatch(/\.form-range::-webkit-slider-thumb \{\s*background-color: var\(--cs-primary\);/);
    ['canvas/ValueEditor.js', 'canvas/GoalEditor.js', 'canvas/OnboardingWizard.js'].forEach((file) => {
      expect(readFileSync(resolve(__dirname, '../..', file), 'utf8')).toMatch(/<Form\.Range[^>]*style=\{rangeFill\(/);
    });
  });
});
