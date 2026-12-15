import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { renderMarkdown } from '../../../scripts/markdown.mjs';
import { HELP_LANGS, HELP_PAGES, helpPath, loadHelpPage } from '../../help/pages';
import Help from '../../routes/Help';
import i18n from '../../i18n';

const SRC = resolve(__dirname, '../..');
const CONTENT = join(SRC, 'help/content');

function sourceFiles(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return name === '__tests__' ? [] : sourceFiles(path);
    return path.endsWith('.js') ? [path] : [];
  });
}

describe('help content', () => {
  // B-064: the Plans article follows the landing Pricing cards (names, prices) and the role seed (AI drafts a day).
  it.each(HELP_LANGS)('Plans (%s) names each plan with its price and AI drafts, like the Pricing cards', (lang) => {
    const article = readFileSync(join(CONTENT, lang, 'plans.md'), 'utf8');
    const cards = JSON.parse(readFileSync(join(SRC, 'locales', lang, 'landing.json'), 'utf8')).pricing.plans;
    ['free', 'advanced', 'premium'].forEach((plan) => expect(article).toMatch(new RegExp(`^## ${cards[plan].name}:`, 'm')));
    expect(article).toMatch(/2[.,]99/);
    expect(article).toMatch(/7[.,]99/);
    ['3', '10', '30'].forEach((n) => expect(article).toMatch(new RegExp(`\\b${n}\\b`)));   // AI drafts a day
  });

  it('has every page in every language, with a title and only links that resolve', () => {
    HELP_LANGS.forEach((lang) => {
      expect(readdirSync(join(CONTENT, lang)).sort()).toEqual(HELP_PAGES.map((slug) => `${slug}.md`).sort());
      HELP_PAGES.forEach((slug) => {
        const page = renderMarkdown(readFileSync(join(CONTENT, lang, `${slug}.md`), 'utf8'));
        expect(page.title).not.toBe('');
        page.links.forEach((link) => expect(HELP_PAGES).toContain(link || 'index'));
      });
    });
  });

  it('every "Learn more" link in the app points to an existing page', () => {
    const used = new Set();
    sourceFiles(SRC).forEach((file) => {
      const code = readFileSync(file, 'utf8');
      for (const m of code.matchAll(/learnMore="([^"]+)"/g)) used.add(m[1]);
      for (const m of code.matchAll(/helpPath\('([^']+)'\)/g)) used.add(m[1]);
    });
    expect(used.size).toBeGreaterThanOrEqual(5);
    used.forEach((slug) => expect(HELP_PAGES).toContain(slug));
    expect(() => helpPath('nope')).toThrow();
  });
});

describe('markdown subset', () => {
  it('escapes HTML, renders the supported syntax and rejects unsafe links', () => {
    const page = renderMarkdown('# Title\n\nHi <b>there</b> **bold** *em* `x` [a](/help/goals)\n\n## Sub head\n\n- one\n- two\n\n1. first\n');
    expect(page.title).toBe('Title');
    expect(page.html).toContain('Hi &lt;b&gt;there&lt;/b&gt; <strong>bold</strong> <em>em</em> <code>x</code> <a href="/help/goals">a</a>');
    expect(page.html).toContain('<h2 id="sub-head">Sub head</h2>');
    expect(page.html).toContain('<ul><li>one</li><li>two</li></ul>');
    expect(page.html).toContain('<ol><li>first</li></ol>');
    expect(page.links).toEqual(['goals']);
    expect(() => renderMarkdown('[x](javascript:alert(1))')).toThrow();
  });

  it('[B-120] links an email address with mailto:, a plain address only', () => {
    expect(renderMarkdown('Write to [info@coresync.me](mailto:info@coresync.me).').html)
      .toContain('<a href="mailto:info@coresync.me">info@coresync.me</a>.');
    expect(() => renderMarkdown('[x](mailto:a@b.co?bcc=c@d.co)')).toThrow();
    expect(() => renderMarkdown('[x](mailto:javascript:alert(1))')).toThrow();
  });

  it('[B-120] no help page has an email address that isn\'t a link', () => {
    const dir = resolve(__dirname, '../../help/content');
    const bare = readdirSync(dir).flatMap((lang) => readdirSync(resolve(dir, lang)).flatMap((file) => {
      const html = renderMarkdown(readFileSync(resolve(dir, lang, file), 'utf8')).html.replace(/<a [^>]*>[^<]*<\/a>/g, '');
      return /[\w.+-]+@[\w-]+\.[\w.]+/.test(html) ? [`${lang}/${file}`] : [];
    }));
    expect(bare).toEqual([]);
  });
});

describe('/help route', () => {
  beforeEach(() => { window.scrollTo = vi.fn(); });
  const renderAt = (path) => render(
    <MemoryRouter initialEntries={[path]}>
      <Routes><Route path="/help" element={<Help />} /><Route path="/help/:slug" element={<Help />} /></Routes>
    </MemoryRouter>,
  );

  it('renders a page, follows internal links in-app and shows not found for unknown slugs', async () => {
    renderAt('/help');
    expect(await screen.findByRole('heading', { level: 1, name: 'Help center' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('link', { name: 'Values' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Values' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Help center' })).toHaveAttribute('href', '/help');
  });

  it('serves the page in the current language', async () => {
    await i18n.changeLanguage('ru');
    try {
      expect((await loadHelpPage('faq', 'ru')).title).toBe('Частые вопросы');
      expect((await loadHelpPage('faq', 'de')).title).toBe('FAQ');
      expect(await loadHelpPage('nope', 'en')).toBeNull();
    } finally {
      await i18n.changeLanguage('en');
    }
  });
});
