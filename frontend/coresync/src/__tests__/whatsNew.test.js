import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import WhatsNew from '../routes/WhatsNew';
import ProfileBar from '../components/ProfileBar';
import { useAuth } from '../context/AuthContext';
import { hasUnseenRelease, LATEST_RELEASE, SEEN_KEY } from '../whatsnew';
import { routeKey } from '../routes/routeTitles';
import { PROFILE } from '../test-utils';

vi.mock('../context/AuthContext', () => ({ useAuth: vi.fn() }));

const content = (lang) => readFileSync(join(__dirname, '../whatsnew/content', `${lang}.md`), 'utf8');

beforeEach(() => window.localStorage.clear());

describe('"What\'s new" (I-14.15)', () => {
  test.each(['en', 'ru', 'es'])('the %s changelog starts with LATEST_RELEASE and every release is dated', (lang) => {
    const releases = [...content(lang).matchAll(/^## (\S+) · .+$/gm)].map((m) => m[1]);
    expect(releases[0]).toBe(LATEST_RELEASE);
    expect(releases.every((d) => /^\d{4}-\d{2}-\d{2}$/.test(d))).toBe(true);
    expect([...releases].sort().reverse()).toEqual(releases);   // newest first
    expect(releases).toEqual([...content('en').matchAll(/^## (\S+) · /gm)].map((m) => m[1]));
  });

  test('first visit: no badge; after a release: badge until the page is opened', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, logout: vi.fn() });
    expect(hasUnseenRelease()).toBe(false);                         // stores the current release as seen
    expect(window.localStorage.getItem(SEEN_KEY)).toBe(LATEST_RELEASE);
    window.localStorage.setItem(SEEN_KEY, '2000-01-01');            // the user last looked before this release
    render(<MemoryRouter><ProfileBar handleMenuClick={(fn) => fn()} setOpenCanvas={vi.fn()} setOpenSettings={vi.fn()} /></MemoryRouter>);
    expect(screen.getByRole('img', { name: 'New features since your last visit' })).toBeInTheDocument();
    render(<MemoryRouter><WhatsNew /></MemoryRouter>);
    expect(await screen.findByRole('heading', { level: 1, name: 'What’s new' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: /^2026-12-03 · Two-step verification/ })).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole('img', { name: 'New features since your last visit' })).toBeNull());
    expect(window.localStorage.getItem(SEEN_KEY)).toBe(LATEST_RELEASE);
  });

  test('has a page title route', () => {
    expect(routeKey('/whats-new')).toBe('whatsNew');
  });
});
