import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HINTS, HINT_IDS } from '../../hints/registry';
import { BANNER_PRIORITY, bannerWinner, DELAY_MS, mayShow } from '../../hints/rules';
import { HintsProvider, useBannerSlot, useHints, useVisitCount, VISITS_KEY as HINT_VISITS } from '../../hints/HintsProvider';
import { VISITS_KEY as INSTALL_VISITS } from '../../components/shell/InstallPrompt';
import Hint, { HintCallout } from '../../hints/Hint';
import { HELP_PAGES } from '../../help/pages';
import { useAuth } from '../../context/AuthContext';
import { saveUiHintsAPICall } from '../../util/api/user.api';
import { trackEvent } from '../../analytics/client';
import en from '../../locales/en/common.json';
import es from '../../locales/es/common.json';
import ru from '../../locales/ru/common.json';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/user.api', () => ({ saveUiHintsAPICall: vi.fn() }));
vi.mock('../../analytics/client', () => ({ trackEvent: vi.fn() }));

const base = { prefs: { off: false, dismissed: [] }, session: { shown: [] }, shows: {}, visible: null, blocked: false, banner: false, since: DELAY_MS };

describe('tip rules (UX-Hints §4)', () => {
  test.each([
    ['shows when nothing stops it', {}, true],
    ['tips off', { prefs: { off: true, dismissed: [] } }, false],
    ['dismissed for good', { prefs: { off: false, dismissed: ['a'] } }, false],
    ['one per screen', { visible: 'b' }, false],
    ['two per session', { session: { shown: ['b', 'c'] } }, false],
    ['…but one already shown this session may come back', { session: { shown: ['a', 'b'] } }, true],
    ['not over a dialog or onboarding', { blocked: true }, false],
    ['not while a banner is up', { banner: true }, false],
    ['not in the first 2 s after navigating', { since: DELAY_MS - 1 }, false],
    ['ignored in 3 sessions: retired', { shows: { a: 3 } }, false],
  ])('%s', (_, over, expected) => {
    expect(mayShow('a', { ...base, ...over })).toBe(expected);
  });

  test('banners share one slot, by priority', () => {
    expect(BANNER_PRIORITY).toEqual(['verify', 'survey', 'review', 'insight', 'push', 'install']);   // DS-21
    expect(bannerWinner(new Set(['survey', 'verify']))).toBe('verify');
    expect(bannerWinner(new Set(['install', 'review']))).toBe('review');
    expect(bannerWinner(new Set())).toBeNull();
  });
});

describe('catalogue and copy', () => {
  test('six tips, each with short copy in en, es and ru', () => {
    expect(HINT_IDS).toEqual(['values.reorder', 'goal.targets', 'today.swipe', 'map.overview', 'community.privacy', 'settings.tips']);
    for (const locale of [en, es, ru]) {
      for (const { id } of HINTS) {
        const [area, name] = id.split('.');
        const copy = locale.hints[area][name];
        expect(copy.title.length).toBeLessThanOrEqual(40);
        expect(copy.body.length).toBeLessThanOrEqual(140);
      }
      expect(locale.hints.got_it && locale.hints.turn_off).toBeTruthy();
    }
  });

  test('DS-21: at most 8 tips; help links point at real help pages', () => {
    expect(HINTS.length).toBeLessThanOrEqual(8);
    const linked = HINTS.filter((hint) => hint.help);
    expect(linked.map((hint) => hint.id)).toEqual(['values.reorder', 'goal.targets', 'community.privacy']);
    linked.forEach((hint) => expect(HELP_PAGES).toContain(hint.help));
    render(<HintCallout id="goal.targets" onDismiss={() => {}} onTurnOff={() => {}} />);
    expect(screen.getByRole('link', { name: 'Learn more' })).toHaveAttribute('href', '/help/targets');
  });
});

function Switches() {
  const { off, setOff, reset } = useHints();
  return (
    <>
      <span data-testid="off">{String(off)}</span>
      <button type="button" onClick={() => setOff(!off)}>toggle</button>
      <button type="button" onClick={reset}>reset</button>
    </>
  );
}

function Banner({ id, wants }) {
  return useBannerSlot(id, wants) ? <p>{`banner ${id}`}</p> : null;
}

describe('<Hint> with the provider', () => {
  let profile;
  const setProfile = vi.fn((next) => { profile = next; });
  const tree = (children) => <MemoryRouter><HintsProvider>{children}</HintsProvider></MemoryRouter>;
  const ui = (children) => render(tree(children));

  beforeEach(() => {
    vi.useFakeTimers();
    localStorage.clear();
    sessionStorage.clear();
    profile = { _id: 'u1', token: 't', ui_hints: { off: false, dismissed: [] } };
    useAuth.mockImplementation(() => ({ profile, setProfile }));
    saveUiHintsAPICall.mockClear();
    trackEvent.mockClear();
  });
  afterEach(() => vi.useRealTimers());

  const wait = (ms) => act(() => { vi.advanceTimersByTime(ms); });

  test('appears after the delay, in place, labelled, without taking focus; Got it stores the dismissal', () => {
    const { rerender } = ui(<><button type="button">anchor</button><Hint id="map.overview" /></>);
    expect(screen.queryByRole('note')).toBeNull();
    wait(DELAY_MS + 600);
    const tip = screen.getByRole('note', { name: 'The whole picture.' });
    expect(tip.closest('[data-hint="map.overview"]').previousElementSibling).toHaveTextContent('anchor');
    expect(document.activeElement).toBe(document.body);
    expect(trackEvent).toHaveBeenCalledWith('hint_shown', { hint: 'map.overview' });
    fireEvent.click(screen.getByRole('button', { name: 'Got it' }));
    expect(screen.queryByRole('note')).toBeNull();
    expect(saveUiHintsAPICall).toHaveBeenCalledWith('u1', 't', { dismiss: 'map.overview' }, expect.any(Function), expect.any(Function));
    expect(profile.ui_hints.dismissed).toEqual(['map.overview']);
    expect(trackEvent).toHaveBeenCalledWith('hint_dismissed', { hint: 'map.overview' });
    rerender(tree(<Hint id="map.overview" />));
    wait(DELAY_MS + 600);
    expect(screen.queryByRole('note')).toBeNull();   // the account says dismissed: never again, on any device
  });

  test('Esc inside the tip dismisses it; Turn off tips hides every tip at once', () => {
    ui(<><Hint id="map.overview" /><Hint id="values.reorder" /><Switches /></>);
    wait(DELAY_MS + 600);
    expect(screen.getAllByRole('note')).toHaveLength(1);   // one per screen
    fireEvent.keyDown(screen.getByRole('button', { name: 'Got it' }), { key: 'Escape' });
    wait(600);
    const next = screen.getByRole('note');   // the other tip takes the slot (2 per session)
    fireEvent.click(screen.getByRole('button', { name: 'Turn off tips' }));
    expect(next).not.toBeInTheDocument();
    expect(screen.queryByRole('note')).toBeNull();
    expect(saveUiHintsAPICall).toHaveBeenCalledWith('u1', 't', { off: true }, expect.any(Function), expect.any(Function));
    expect(trackEvent).toHaveBeenCalledWith('hints_turned_off', {});
  });

  test('never over a dialog that does not contain it, nor while a banner holds the slot', () => {
    const dialog = document.createElement('div');
    dialog.setAttribute('aria-modal', 'true');
    document.body.appendChild(dialog);
    const { unmount } = ui(<Hint id="map.overview" />);
    wait(DELAY_MS + 1000);
    expect(screen.queryByRole('note')).toBeNull();
    dialog.remove();
    unmount();
    sessionStorage.clear();
    ui(<><Banner id="install" wants /><Banner id="survey" wants /><Hint id="map.overview" /></>);
    wait(DELAY_MS + 1000);
    expect(screen.getByText('banner survey')).toBeInTheDocument();
    expect(screen.queryByText('banner install')).toBeNull();   // one non-critical banner at a time
    expect(screen.queryByRole('note')).toBeNull();
  });

  test('anonymous dismissals live in localStorage and join the account on sign-in', () => {
    profile = null;
    const { rerender } = ui(<Hint id="goal.targets" />);
    wait(DELAY_MS + 600);
    fireEvent.click(screen.getByRole('button', { name: 'Got it' }));
    expect(JSON.parse(localStorage.getItem('coresync.hints')).dismissed).toEqual(['goal.targets']);
    expect(saveUiHintsAPICall).not.toHaveBeenCalled();
    profile = { _id: 'u1', token: 't', ui_hints: { off: false, dismissed: [] } };
    rerender(tree(<Hint id="goal.targets" />));
    expect(saveUiHintsAPICall).toHaveBeenCalledWith('u1', 't', { dismiss: 'goal.targets' }, expect.any(Function), expect.any(Function));
    expect(localStorage.getItem('coresync.hints')).toBeNull();
  });

  test('reset brings every tip back and turns tips on', () => {
    profile.ui_hints = { off: true, dismissed: ['map.overview'] };
    ui(<Switches />);
    fireEvent.click(screen.getByRole('button', { name: 'reset' }));
    expect(saveUiHintsAPICall).toHaveBeenCalledWith('u1', 't', { reset: true }, expect.any(Function), expect.any(Function));
    expect(profile.ui_hints).toEqual({ off: false, dismissed: [] });
  });
});

// B-087: the tips' per-session visit count and the install prompt's counter used the same localStorage key.
describe('visit counts (B-087)', () => {
  function Count() { return <span>{useVisitCount('values')}</span>; }

  test('the tips keep their own key, so the install counter does not reset them', () => {
    expect(HINT_VISITS).not.toBe(INSTALL_VISITS);
    localStorage.clear(); sessionStorage.clear();
    localStorage.setItem(INSTALL_VISITS, '5');   // what the install prompt writes on every load
    const first = render(<Count />);
    expect(first.container.textContent).toBe('1');
    first.unmount();
    sessionStorage.clear();                       // a new browser session
    localStorage.setItem(INSTALL_VISITS, '6');
    const second = render(<Count />);
    expect(second.container.textContent).toBe('2');
    expect(localStorage.getItem(INSTALL_VISITS)).toBe('6');
  });
});
