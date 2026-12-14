import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Discover, { whyChips } from '../../components/community/Discover';
import { blockedReason, INVITE_PRESETS } from '../../components/community/InviteDialog';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { blockPersonAPICall, dismissMatchAPICall, getMatchesAPICall, reportPersonAPICall, sendInviteAPICall } from '../../util/api/social.api';
import { axeViolations } from '../../test-utils/axe';
import { getProfileAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import { ChatStartNote, SAFETY_TIPS } from '../../components/community/SafetyTips';
import en from '../../locales/en/common.json';
import ru from '../../locales/ru/common.json';
import es from '../../locales/es/common.json';
import i18n from '../../i18n';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/profile.api', () => ({ getProfileAPICall: vi.fn(), updateProfileFieldsAPICall: vi.fn() }));
vi.mock('../../util/api/social.api', () => ({
  getMatchesAPICall: vi.fn(), dismissMatchAPICall: vi.fn(), sendInviteAPICall: vi.fn(),
  reportPersonAPICall: vi.fn(), blockPersonAPICall: vi.fn(),
}));

const card = (id, alias, extra = {}) => ({
  card_id: `ref-${id}`, alias, intents: ['mentee'], languages: ['en'], country: 'ES', bio: 'Hi there',
  top_values: ['family'], why: { badge: 'very_similar', parts: [
    { kind: 'values', keys: ['family', 'health'] }, { kind: 'intents', keys: ['mentee'] }] }, ...extra,
});
const PAGE = { items: [card(1, 'Calm Heron'), card(2, 'Bright Otter')], labels: { values: { family: 'Family', health: 'Health' } },
  next_cursor: 'c1' };

function apiError(status, code, body = {}) {
  return Object.assign(new Error(code), { status, code, body: { code, ...body } });
}

function renderDiscover() {
  return render(<MemoryRouter><FeedbackProvider><Discover /></FeedbackProvider></MemoryRouter>);
}

beforeEach(() => {
  vi.clearAllMocks();
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' } });
  getMatchesAPICall.mockResolvedValue(PAGE);
  dismissMatchAPICall.mockResolvedValue('');
  sendInviteAPICall.mockResolvedValue({ id: 'i1', status: 'pending' });
  getProfileAPICall.mockResolvedValue({ social: { safety_tips_seen: true } });
  updateProfileFieldsAPICall.mockResolvedValue({});
});

describe('Community › Discover (I-06.20)', () => {
  test('anonymous cards titled by alias, with badge and "why you match" chips; no axe violations', async () => {
    const { container } = renderDiscover();
    const first = await screen.findByRole('article', { name: 'Calm Heron' });
    expect(within(first).getByText('Very similar')).toBeInTheDocument();
    const why = within(first).getByRole('list', { name: 'Why you match' });
    expect(within(why).getByText('You both value Family, Health')).toBeInTheDocument();
    expect(within(why).getByText('Both looking for: A mentor')).toBeInTheDocument();
    expect(screen.getAllByTestId('match-card')).toHaveLength(2);
    expect(getMatchesAPICall).toHaveBeenCalledWith('t', null);
    expect(await axeViolations(container)).toEqual([]);
  });

  test('"Show more" loads the next page with the cursor', async () => {
    getMatchesAPICall.mockResolvedValueOnce(PAGE).mockResolvedValueOnce({ items: [card(3, 'Quiet Lynx')], labels: {}, next_cursor: null });
    renderDiscover();
    userEvent.click(await screen.findByRole('button', { name: 'Show more' }));
    expect(await screen.findByRole('article', { name: 'Quiet Lynx' })).toBeInTheDocument();
    expect(getMatchesAPICall).toHaveBeenLastCalledWith('t', 'c1');
    expect(screen.queryByRole('button', { name: 'Show more' })).not.toBeInTheDocument();
  });

  test('Not interested removes the card, announces it and moves focus to the next card', async () => {
    renderDiscover();
    userEvent.click(await screen.findByRole('button', { name: 'Not interested in Calm Heron' }));
    await waitFor(() => expect(screen.queryByRole('article', { name: 'Calm Heron' })).not.toBeInTheDocument());
    expect(dismissMatchAPICall).toHaveBeenCalledWith('t', 'ref-1');
    expect(screen.getAllByText("Calm Heron won't be suggested for 30 days.").length).toBeGreaterThan(0);
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Bright Otter' })).toHaveFocus());
  });

  test('[B-075] Report on a card: reason, note, Also block; reported as a card, dismissed, blocked, card leaves', async () => {
    reportPersonAPICall.mockResolvedValue({ id: 'r1', status: 'open' });
    blockPersonAPICall.mockResolvedValue({});
    renderDiscover();
    userEvent.click(await screen.findByRole('button', { name: 'Report Calm Heron' }));
    const dialog = await screen.findByRole('dialog', { name: 'Report Calm Heron' });
    userEvent.click(within(dialog).getByLabelText('Spam or advertising'));
    userEvent.click(within(dialog).getByRole('button', { name: 'Send report' }));
    await waitFor(() => expect(screen.queryByRole('article', { name: 'Calm Heron' })).not.toBeInTheDocument());
    expect(reportPersonAPICall).toHaveBeenCalledWith('t', expect.objectContaining({ targetRef: 'ref-1', context: 'card', reason: 'spam' }));
    expect(dismissMatchAPICall).toHaveBeenCalledWith('t', 'ref-1');
    expect(blockPersonAPICall).toHaveBeenCalledWith('t', 'ref-1');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('invite in two taps: a preset is preselected; the card leaves the list', async () => {
    renderDiscover();
    userEvent.click(await screen.findByRole('button', { name: 'Invite Calm Heron' }));
    const dialog = screen.getByRole('dialog', { name: 'Invite Calm Heron' });
    // B-048: Bootstrap hides a bare `.modal`; the dialog must carry a class that displays it.
    expect(dialog).toHaveClass('modal', 'd-block');
    expect(within(dialog).getByLabelText(en.community.invite_presets.accountability)).toBeChecked();
    userEvent.click(within(dialog).getByRole('button', { name: 'Send invite' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(sendInviteAPICall).toHaveBeenCalledWith('t', { cardId: 'ref-1', presetId: 'accountability', message: '' });
    expect(screen.queryByRole('article', { name: 'Calm Heron' })).not.toBeInTheDocument();
  });

  test('another preset plus a note; a blocked note shows why and keeps the dialog open', async () => {
    sendInviteAPICall.mockRejectedValueOnce(apiError(422, 'CONTENT_BLOCKED', { findings: ['EMAIL'] }));
    renderDiscover();
    userEvent.click(await screen.findByRole('button', { name: 'Invite Calm Heron' }));
    userEvent.click(screen.getByLabelText(en.community.invite_presets.mentor));
    userEvent.type(screen.getByLabelText('Add a personal note (optional)'), 'mail me a@b.io');
    expect(screen.getByText('14 of 200 characters')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Send invite' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/Remove links, emails/);
    expect(sendInviteAPICall).toHaveBeenCalledWith('t', { cardId: 'ref-1', presetId: 'mentor', message: 'mail me a@b.io' });
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  test('weekly limit shows the plan prompt inside the dialog; a gone person closes it and leaves the list', async () => {
    sendInviteAPICall.mockRejectedValueOnce(apiError(403, 'LIMIT_REACHED', { feature: 'social.invites_per_week', limit: 1 }))
      .mockRejectedValueOnce(apiError(404, 'NOT_FOUND'));
    renderDiscover();
    userEvent.click(await screen.findByRole('button', { name: 'Invite Calm Heron' }));
    userEvent.click(screen.getByRole('button', { name: 'Send invite' }));
    expect(await within(screen.getByRole('dialog')).findByRole('note')).toHaveTextContent(/Invites per week/);
    userEvent.click(screen.getByRole('button', { name: 'Send invite' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(screen.queryByRole('article', { name: 'Calm Heron' })).not.toBeInTheDocument();
  });

  test('Escape closes the invite dialog without sending', async () => {
    renderDiscover();
    userEvent.click(await screen.findByRole('button', { name: 'Invite Calm Heron' }));
    userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(sendInviteAPICall).not.toHaveBeenCalled();
  });

  test('not set up → link to Social & privacy; ineligible → reasons; empty list', async () => {
    getMatchesAPICall.mockRejectedValueOnce(apiError(403, 'NOT_DISCOVERABLE'));
    const { unmount } = renderDiscover();
    expect(await screen.findByText(/Join the community/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open Social & privacy' })).toHaveAttribute('href', '/settings/social');
    unmount();

    getMatchesAPICall.mockRejectedValueOnce(apiError(403, 'TOO_FEW_VALUES',
      { reasons: [{ code: 'TOO_FEW_VALUES', params: { need: 3, have: 1 } }] }));
    const second = renderDiscover();
    expect(await screen.findByText('Add at least 3 values (you have 1).')).toBeInTheDocument();
    second.unmount();

    getMatchesAPICall.mockResolvedValueOnce({ items: [], labels: {}, next_cursor: null });
    renderDiscover();
    expect(await screen.findByTestId('discover-empty')).toBeInTheDocument();
  });

  test('daily page limit shows the plan prompt', async () => {
    getMatchesAPICall.mockRejectedValueOnce(apiError(403, 'LIMIT_REACHED', { feature: 'social.match_pages_per_day', limit: 3 }));
    renderDiscover();
    expect(await screen.findByText("You've seen all the suggestion pages for today.")).toBeInTheDocument();
    expect(screen.getByRole('note')).toHaveTextContent(/Suggestion pages per day/);
  });
});

describe('helpers and texts', () => {
  test('chip text for goal areas falls back to the key; unknown kinds are skipped', () => {
    const t = i18n.getFixedT('en', ['common', 'settings', 'canvas']);
    expect(whyChips({ why: { parts: [{ kind: 'goal_categories', keys: ['health'] }, { kind: 'x', keys: [] }] } }, {}, t))
      .toEqual([expect.stringMatching(/^Both working on /)]);
  });

  test('blocked-note reasons', () => {
    const t = (key) => key;
    expect(blockedReason(['SPAM'], t)).toBe('community.invite.blocked_spam');
    expect(blockedReason(['PHONE'], t)).toBe('community.invite.blocked_contact');
    expect(blockedReason(['SLUR'], t)).toBe('community.invite.blocked_words');
  });

  test('every preset has text in en, ru and es, and the catalogues have the same Community keys', () => {
    // Plural forms differ by language (ru: one/few/many/other, es: one/many/other): compare base keys.
    const base = (key) => key.replace(/_(zero|one|two|few|many|other)$/, '');
    const keys = (obj, prefix = '') => [...new Set(Object.entries(obj).flatMap(([k, v]) => (
      typeof v === 'object' ? keys(v, `${prefix}${k}.`) : [`${prefix}${base(k)}`])))].sort();
    for (const catalogue of [en, ru, es]) {
      expect(Object.keys(catalogue.community.invite_presets).sort()).toEqual([...INVITE_PRESETS].sort());
      expect(keys(catalogue.community)).toEqual(keys(en.community));
      expect(catalogue.nav.community).toBeTruthy();
    }
  });
});

describe('safety tips (I-06.23)', () => {
  test('first visit: the panel shows above the cards; "Got it" hides it and saves the flag', async () => {
    getProfileAPICall.mockResolvedValue({ social: { safety_tips_seen: false } });
    renderDiscover();
    const panel = await screen.findByRole('region', { name: 'Stay safe in the community' });
    expect(within(panel).getAllByRole('listitem')).toHaveLength(SAFETY_TIPS.length);
    expect(within(panel).getByRole('link', { name: 'Read the safety guide' })).toHaveAttribute('href', '/help/community-safety');
    userEvent.click(within(panel).getByRole('button', { name: 'Got it' }));
    expect(screen.queryByTestId('safety-panel')).not.toBeInTheDocument();
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', { social: { safety_tips_seen: true } });
  });

  test('already seen: no panel', async () => {
    renderDiscover();
    await screen.findByRole('article', { name: 'Calm Heron' });
    await waitFor(() => expect(getProfileAPICall).toHaveBeenCalled());
    expect(screen.queryByTestId('safety-panel')).not.toBeInTheDocument();
  });

  test('chat start note links to the guide', () => {
    render(<MemoryRouter><ChatStartNote /></MemoryRouter>);
    expect(screen.getByText(/This is the start of your conversation/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Read the safety guide' })).toHaveAttribute('href', '/help/community-safety');
  });
});
