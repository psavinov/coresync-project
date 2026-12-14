import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

// B-098: buttons in a group (Monthly / Yearly on /pricing) are 4 px apart and keep their own corners.
describe('button groups (B-098)', () => {
  const css = readFileSync(resolve(__dirname, '../../styles/utilities.css'), 'utf8');

  test('a 4 px gap between grouped buttons, each with its own radius', () => {
    expect(css).toMatch(/\.btn-group \{\s*display: inline-flex;[^}]*gap: var\(--cs-space-1\);/);
    expect(css).toMatch(/\.btn-group-vertical \{\s*display: inline-flex;\s*flex-direction: column;\s*gap: var\(--cs-space-1\);/);
    expect(css).toMatch(/\.btn-group > \.btn,\s*\.btn-group-vertical > \.btn \{\s*margin: 0;\s*border-radius: var\(--bs-btn-border-radius\);/);
  });

  test('the pricing interval switch is such a group', () => {
    const page = readFileSync(resolve(__dirname, '../../billing/PricingPage.js'), 'utf8');
    expect(page).toMatch(/className="btn-group" role="group" aria-label=\{t\('billing\.interval_label'\)\}/);
  });
});
