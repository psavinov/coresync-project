import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { renderMarkdown } from '../../../scripts/markdown.mjs';
import { HELP_PAGES } from '../../help/pages';
import { LEGAL_DOCS, LEGAL_LANGS, LEGAL_VERSIONS, legalPath, loadLegalPage } from '../../legal/pages';
import { LEGAL_ENTITY, LEGAL_PLACEHOLDERS, fillLegalPlaceholders, formatAddress } from '../../legal/entity';
import {
  COOKIE_CONSENT_KEY, getCookieConsent, hasCookieConsent, openCookieSettings, setCookieConsent,
} from '../../privacy/cookieConsent';
import Legal from '../../routes/Legal';
import CookieConsent from '../../components/CookieConsent';
import Contact from '../../components/Contact';
import Footer from '../../components/Footer';
import { routeKey } from '../../routes/routeTitles';
import i18n from '../../i18n';

const CONTENT = resolve(__dirname, '../../legal/content');
const CONSENTS_PY = resolve(__dirname, '../../../../../backend/src/auth/consents.py');
const BACKEND_ENTITY = resolve(__dirname, '../../../../../backend/src/legal_entity.json');

describe('legal documents (SF-039)', () => {
  it('exist in every language with a title, and every internal link resolves', () => {
    LEGAL_LANGS.forEach((lang) => {
      expect(readdirSync(join(CONTENT, lang)).sort()).toEqual(LEGAL_DOCS.map((doc) => `${doc}.md`).sort());
      LEGAL_DOCS.forEach((doc) => {
        const page = renderMarkdown(readFileSync(join(CONTENT, lang, `${doc}.md`), 'utf8'));
        expect(page.title).not.toBe('');
        for (const [, href] of page.html.matchAll(/href="(\/[^"#]*)/g)) {
          const ok = LEGAL_DOCS.some((d) => href === legalPath(d)) || HELP_PAGES.some((slug) => href === `/help/${slug}`);
          expect([lang, doc, href, ok]).toEqual([lang, doc, href, true]);
        }
      });
    });
  });

  it('have the same sections in every language', () => {
    LEGAL_DOCS.forEach((doc) => {
      const counts = LEGAL_LANGS.map((lang) => (readFileSync(join(CONTENT, lang, `${doc}.md`), 'utf8').match(/^## /gm) || []).length);
      expect(new Set(counts).size).toBe(1);
    });
  });

  it('publish the versions the server records for terms and privacy', () => {
    const source = readFileSync(CONSENTS_PY, 'utf8');
    ['terms', 'privacy'].forEach((kind) => {
      expect(source).toMatch(new RegExp(`"${kind}": "${LEGAL_VERSIONS[kind]}"`));
    });
  });

  it('render at /privacy, /terms and /cookies in the current language', async () => {
    expect(['privacy', 'terms', 'cookies'].map((doc) => routeKey(`/${doc}`))).toEqual(['privacy', 'terms', 'cookies']);
    window.scrollTo = vi.fn();
    render(<MemoryRouter initialEntries={['/terms']}><Routes><Route path="/terms" element={<Legal doc="terms" />} /></Routes></MemoryRouter>);
    expect(await screen.findByRole('heading', { level: 1, name: 'Terms of service' })).toBeInTheDocument();
    expect(screen.getByText(`Version ${LEGAL_VERSIONS.terms}`)).toBeInTheDocument();
    expect((await loadLegalPage('privacy', 'ru')).title).toBe('Политика конфиденциальности');
    expect((await loadLegalPage('cookies', 'es')).title).toBe('Aviso de cookies');
    expect((await loadLegalPage('privacy', 'de')).title).toBe('Privacy policy');
    expect(await loadLegalPage('nope', 'en')).toBeNull();
    expect(() => legalPath('nope')).toThrow();
  });
});

describe('legal entity (GDPR Art. 13(1)(a), LSSI art. 10)', () => {
  it('is the same in the web app and the backend, with every field filled in', () => {
    expect(JSON.parse(readFileSync(BACKEND_ENTITY, 'utf8'))).toEqual(LEGAL_ENTITY);
    Object.entries(LEGAL_PLACEHOLDERS).forEach(([key, value]) => expect([key, typeof value, value.trim() !== '']).toEqual([key, 'string', true]));
    expect(formatAddress({ street: 'Calle 1', postalCode: '28001', city: 'Madrid', country: 'Spain' })).toBe('Calle 1, 28001 Madrid, Spain');
  });

  it('fills every placeholder, escaped, and refuses an unknown one', () => {
    expect(fillLegalPlaceholders('<p>{{legal.name}}, {{ legal.taxId }}</p>', { name: 'A & <B>', taxId: 'X1' })).toBe('<p>A &amp; &lt;B&gt;, X1</p>');
    expect(() => fillLegalPlaceholders('{{legal.nope}}')).toThrow(/legal\.nope/);
  });

  it('names the controller and the provider in the privacy policy and the terms, in every language', async () => {
    for (const lang of LEGAL_LANGS) {
      for (const doc of LEGAL_DOCS) {
        const page = await loadLegalPage(doc, lang);
        expect([lang, doc, /\{\{|\}\}/.test(page.html + page.title)]).toEqual([lang, doc, false]);
        if (doc === 'cookies') continue;
        ['name', 'address', 'taxId', 'email'].forEach((key) => expect([lang, doc, key, page.html.includes(LEGAL_PLACEHOLDERS[key].replace(/&/g, '&amp;'))])
          .toEqual([lang, doc, key, true]));
      }
    }
    expect((await loadLegalPage('privacy', 'en')).html).toContain(LEGAL_ENTITY.representative);
  });

  it('shows the entity and its address in the contact section and the footer', () => {
    render(<MemoryRouter><Contact /><Footer /></MemoryRouter>);
    expect(screen.getByText(LEGAL_ENTITY.address.street, { exact: false })).toHaveTextContent(LEGAL_ENTITY.name);
    expect(screen.getByRole('link', { name: 'Open in Google Maps' }).getAttribute('href')).toContain(encodeURIComponent(formatAddress()));
    expect(screen.getByText(new RegExp(`© \\d{4} ${LEGAL_ENTITY.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`))).toBeInTheDocument();
  });
});

describe('cookie consent (SF-039)', () => {
  beforeEach(() => localStorage.clear());
  const renderBanner = () => render(<MemoryRouter><CookieConsent /></MemoryRouter>);

  it('asks until the visitor chooses; reject stores every optional category off', () => {
    renderBanner();
    expect(screen.getByRole('region', { name: 'Cookies and similar storage' })).toBeInTheDocument();
    expect(hasCookieConsent('analytics')).toBe(false);
    fireEvent.click(screen.getByRole('button', { name: 'Reject all' }));
    expect(screen.queryByRole('region', { name: 'Cookies and similar storage' })).toBeNull();
    const stored = JSON.parse(localStorage.getItem(COOKIE_CONSENT_KEY));
    expect(stored).toMatchObject({ version: LEGAL_VERSIONS.cookies, analytics: false, media: false });
    expect(stored.at).toBeTruthy();
  });

  it('accepts all, or a granular choice, and can be reopened from the footer', () => {
    renderBanner();
    fireEvent.click(screen.getByRole('button', { name: 'Choose' }));
    fireEvent.click(screen.getByLabelText(/^External media/));
    fireEvent.click(screen.getByRole('button', { name: 'Save choice' }));
    expect(getCookieConsent()).toMatchObject({ analytics: false, media: true });
    act(() => openCookieSettings());
    expect(screen.getByLabelText(/^External media/)).toBeChecked();
    fireEvent.click(screen.getByRole('button', { name: 'Accept all' }));
    expect(getCookieConsent()).toMatchObject({ analytics: true, media: true });
  });

  it('B-043: "Cookie settings" from inside a dialog opens a modal dialog above it; Escape returns focus', () => {
    setCookieConsent({ analytics: false, media: false });
    render(
      <MemoryRouter>
        <div className="modal show settings-modal" role="dialog" aria-modal="true" aria-label="Settings">
          <button type="button" onClick={openCookieSettings}>Cookie settings</button>
        </div>
        <CookieConsent />
      </MemoryRouter>,
    );
    const opener = screen.getByRole('button', { name: 'Cookie settings' });
    opener.focus();
    fireEvent.click(opener);
    const dialog = screen.getByRole('dialog', { name: 'Cookies and similar storage' });
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(dialog.parentElement.parentElement).toBe(document.body);          // portalled, after the settings dialog
    expect(dialog.contains(document.activeElement)).toBe(true);
    fireEvent.click(within(dialog).getByLabelText(/^External media/));
    fireEvent.click(within(dialog).getByRole('button', { name: 'Save choice' }));
    expect(getCookieConsent()).toMatchObject({ media: true });
    expect(screen.queryByRole('dialog', { name: 'Cookies and similar storage' })).toBeNull();
    fireEvent.click(opener);
    fireEvent.keyDown(screen.getByRole('dialog', { name: 'Cookies and similar storage' }), { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Cookies and similar storage' })).toBeNull();
    expect(document.activeElement).toBe(opener);
  });

  it('the first-visit notice stays a non-modal region', () => {
    renderBanner();
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(screen.getByRole('region', { name: 'Cookies and similar storage' })).toBeInTheDocument();
  });

  it('asks again when the cookie notice version changes', () => {
    localStorage.setItem(COOKIE_CONSENT_KEY, JSON.stringify({ version: '2000-01', analytics: true, media: true }));
    expect(getCookieConsent()).toBeNull();
    renderBanner();
    expect(screen.getByRole('button', { name: 'Accept all' })).toBeInTheDocument();
  });

  it('loads Google Maps only with consent to external media (SF-038)', () => {
    const { container } = render(<MemoryRouter><Contact /></MemoryRouter>);
    expect(container.querySelector('iframe')).toBeNull();
    expect(screen.getByRole('link', { name: 'Open in Google Maps' })).toHaveAttribute('href', expect.stringMatching(/^https:\/\/www\.google\.com\/maps\//));
    fireEvent.click(screen.getByRole('button', { name: 'Load the map' }));
    expect(container.querySelector('iframe').getAttribute('src')).toMatch(/^https:\/\/www\.google\.com\/maps\/embed/);
    expect(hasCookieConsent('media')).toBe(true);
    expect(hasCookieConsent('analytics')).toBe(false);
  });

  it('the footer links the documents and the cookie settings', () => {
    setCookieConsent({});
    render(<MemoryRouter><Footer /><CookieConsent /></MemoryRouter>);
    expect(screen.getByRole('link', { name: 'Privacy policy' })).toHaveAttribute('href', '/privacy');
    expect(screen.getByRole('link', { name: 'Terms of service' })).toHaveAttribute('href', '/terms');
    expect(screen.getByRole('link', { name: 'Cookie notice' })).toHaveAttribute('href', '/cookies');
    fireEvent.click(screen.getByRole('button', { name: 'Cookie settings' }));
    expect(screen.getByRole('button', { name: 'Save choice' })).toBeInTheDocument();
  });
});

afterAll(() => i18n.changeLanguage('en'));
