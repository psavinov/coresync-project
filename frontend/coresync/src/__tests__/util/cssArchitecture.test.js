import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import postcss from 'postcss';
import { APP_CSS } from '../../test-utils/appCss';

const ROOT = resolve(__dirname, '../../..');
const read = (path) => readFileSync(resolve(ROOT, path), 'utf8');

describe('CSS architecture (I-09.07)', () => {
  test('legacy global stylesheets are gone; component styles are CSS Modules', () => {
    expect(existsSync(resolve(ROOT, 'src/styles/legacy'))).toBe(false);
    expect(existsSync(resolve(ROOT, 'public/css'))).toBe(false);
    expect(APP_CSS).toEqual(expect.arrayContaining([
      'src/components/Header.module.css', 'src/landing/landing.module.css', 'src/canvas/canvas.module.css']));
  });

  test.each(APP_CSS)('no element-level selectors outside base.css: %s', (file) => {
    const bare = [];
    postcss.parse(read(file)).walkRules((rule) => {
      if (rule.parent.type === 'atrule' && /keyframes/.test(rule.parent.name)) return;
      rule.selectors.forEach((selector) => { if (!/[.#[]/.test(selector)) bare.push(selector); });
    });
    expect(bare).toEqual([]);
  });

  test.each(APP_CSS)('no font-family in %s', (file) => {
    const css = read(file);
    expect(css).not.toMatch(/font-family:/);          // fonts are inherited from base.css
  });

  test('modules only reach library classes through :global()', () => {
    expect(read('src/components/common/EditorSurface.module.css')).toContain(':global(.modal-footer .btn)');
    expect(read('src/canvas/canvas.module.css')).not.toMatch(/(^|[\s,{}])\.(alert|modal|btn|breadcrumb)[\w-]*/m);
  });

  test('[B-001] app pages sit on the page background, never under the photo scrim', () => {
    const css = read('src/canvas/canvas.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).not.toMatch(/--cs-overlay/);
    expect(css).not.toMatch(/\.canvas:before/);
    expect(css).toMatch(/\.canvas \{[^}]*background: var\(--cs-bg\);[^}]*color: var\(--cs-text\);/);
  });

  test('[B-011] value cards don\'t clip their "…" menu, and the open menu sits above the other cards', () => {
    const css = read('src/canvas/ValuesGrid.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
    const card = css.match(/\.card \{[^}]*\}/)[0];
    expect(card).not.toMatch(/overflow/);
    expect(css).toMatch(/\.card::before \{[^}]*border-radius:/);
    expect(css).toMatch(/\.menuOpen \{\s*z-index: 10;/);
  });

  test('[B-053] mobile menu: one left edge for every row; the chosen language stays readable', () => {
    const css = read('src/components/Header.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
    // A bare `.active` would also recolour `.dropdown-item.active` (blue on blue in the light theme).
    expect(css).not.toMatch(/\.nav-open :global\(\.active\),/);
    expect(css).toMatch(/\.nav-open :global\(\.cs-nav-item\.active\)/);
    // One inset for every row, on the li; the toggles sit on it, left-aligned.
    expect(css).toMatch(/\.nav-open\.nav>ul\.top-nav>li \{\s*padding: 0 20px;/);
    expect(css).toMatch(/\.nav-open :global\(\.cs-nav-item\):focus \{\s*padding: 10px 0;/);
    expect(css).toMatch(/\.nav-open \.auth-item :global\(\.dropdown-toggle\) \{\s*justify-content: flex-start;\s*min-width: 0;\s*padding: 10px 0;/);
    // The profile toggle's 24px offset is for the desktop bar only.
    expect(read('src/components/ProfileBar.js')).toMatch(/className=\{`ms-lg-4 /);
  });

  test('[B-106] mobile menu: the close cross is white on the dark overlay in both themes', () => {
    const css = read('src/components/Header.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).toMatch(/\.nav-open \{[^}]*background: var\(--cs-overlay-strong\);/);
    expect(css).toMatch(/\.nav-open \.menu-toggle \{[^}]*color: var\(--cs-white\);/);
    // The overlay stays dark in both themes, so white keeps its contrast there.
    const tokens = read('src/styles/tokens.css');
    expect(tokens).toMatch(/--cs-overlay-strong: rgba\(11, 17, 28, 0\.9\);/);
    expect(tokens).toMatch(/--cs-overlay-strong: rgba\(6, 10, 18, 0\.92\);/);
  });

  test('[B-107] mobile menu: the user menu covers the sheet (fixed, own scroll) instead of extending its scroll area', () => {
    const css = read('src/components/ProfileBar.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).toMatch(/\.sheet-menu:global\(\.dropdown-menu\) \{[^}]*position: fixed;[^}]*top: 55px;[^}]*right: 15px;[^}]*left: 15px;[^}]*max-height: calc\(100dvh - 70px\);[^}]*overflow-y: auto;/);
    // Same insets as the sheet it covers.
    expect(read('src/components/Header.module.css')).toMatch(/\.nav-open ul\.top-nav \{[^}]*top: 55px;[^}]*right: 15px;[^}]*left: 15px;/);
    expect(read('src/components/Header.js')).toMatch(/<ProfileBar [^>]*inSheet=\{mobileNavBar\}/);
  });

  test('[B-112] chat: sent bubbles are filled with the primary colour, received ones are the surface with a hairline', () => {
    const css = read('src/components/community/Chat.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).toMatch(/\.bubble-mine \{[^}]*background: var\(--cs-primary\);[^}]*color: var\(--cs-on-primary\);/);
    expect(css).toMatch(/\.bubble-theirs \{[^}]*background: var\(--cs-surface\);[^}]*border-color: var\(--cs-border\);/);
    // The time / "Seen" line on the fill: 88% on-primary keeps >= 4.5:1 in both themes (.text-muted would not).
    expect(css).toMatch(/\.bubble-mine \.meta \{\s*color: color-mix\(in srgb, var\(--cs-on-primary\) 88%, var\(--cs-primary\)\);/);
    const chat = read('src/components/community/Chat.js');
    expect(chat).toMatch(/message\.mine \? styles\.bubbleMine : styles\.bubbleTheirs/);
    expect(chat).not.toMatch(/primary-subtle|surface-2/);
  });

  test('[B-003] adjacent buttons are 8 px apart, except where the container already spaces them', () => {
    const css = read('src/styles/utilities.css').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).toMatch(/:where\(\.btn\) \+ :where\(\.btn\) \{\s*margin-inline-start: var\(--cs-space-2\);/);
    expect(css).toMatch(/:where\(\[class\*="gap-"\], \.btn-group[^)]*\.modal-footer, \.cs-gap\) > \.btn \+ \.btn \{\s*margin-inline-start: 0;/);
    expect(read('src/styles/tokens.css')).toMatch(/--cs-space-2: 0\.5rem;/);    // 8 px
  });

  test('[B-117] landing nav: the section in view keeps its underline (as specific as the hidden rule, so it wins)', () => {
    const css = read('src/components/Header.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).toMatch(/\.nav>ul>li>:global\(\.cs-nav-item\):not\(\.btn-top\):before \{[^}]*visibility: hidden;[^}]*transform: scaleX\(0\);/);
    expect(css).toMatch(/\.nav>ul>li>:global\(\.cs-section-link\.active\):not\(\.btn-top\):before,[^{]*\{[^}]*visibility: visible;[^}]*transform: scaleX\(1\);/);
    expect(css).not.toMatch(/span:global\(\.active\):before/);
  });
});
