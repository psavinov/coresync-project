import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Invites from '../../components/community/Invites';
import Community from '../../components/community/Community';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { blockPersonAPICall, getInvitesAPICall, getMatchesAPICall, reportPersonAPICall, respondInviteAPICall } from '../../util/api/social.api';
import { axeViolations } from '../../test-utils/axe';
import en from '../../locales/en/common.json';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/profile.api', () => ({
  getProfileAPICall: vi.fn(() => Promise.resolve({ social: { safety_tips_seen: true } })), updateProfileFieldsAPICall: vi.fn(),
}));
vi.mock('../../util/api/social.api', () => ({
  getInvitesAPICall: vi.fn(), respondInviteAPICall: vi.fn(), blockPersonAPICall: vi.fn(),
  getMatchesAPICall: vi.fn(), dismissMatchAPICall: vi.fn(), sendInviteAPICall: vi.fn(), reportPersonAPICall: vi.fn(),
}));

const RECEIVED = [
  { id: 'i1', preset_id: 'mentor', message: 'Hope to hear from you', created_at: '2026-12-01T10:00:00Z',
    from: { card_id: 'uref-1', alias: 'Calm Heron', languages: ['en'], intents: [] } },
  { id: 'i2', preset_id: 'say_hello', from: { card_id: 'uref-2', alias: 'Bright Otter', languages: ['es'], intents: [] } },
];
const SENT = [
  { id: 's1', status: 'no_response', preset_id: 'accountability', to: { alias: 'Quiet Lynx' } },
  { id: 's2', status: 'expired', preset_id: 'mentor', to: { alias: 'Bold Finch' } },
  { id: 's3', status: 'accepted', preset_id: 'mentor', to: { alias: 'Kind Wren', person: { display_name: 'Ana', handle: 'ana_r' } } },
];

function renderInvites(ui = <Invites />, path = '/app/community/invites') {
  return render(<MemoryRouter initialEntries={[path]}><FeedbackProvider>{ui}</FeedbackProvider></MemoryRouter>);
}

beforeEach(() => {
  vi.clearAllMocks();
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' } });
  getInvitesAPICall.mockImplementation((token, box) => Promise.resolve({ items: box === 'sent' ? SENT : RECEIVED }));
  respondInviteAPICall.mockResolvedValue('');
  blockPersonAPICall.mockResolvedValue({});
  getMatchesAPICall.mockResolvedValue({ items: [], labels: {}, next_cursor: null });
});

describe('Community › Invites (I-06.21)', () => {
  test('[B-075] Report on a received invite: filed against the invite, which is declined and leaves the box', async () => {
    reportPersonAPICall.mockResolvedValue({ id: 'r1', status: 'open' });
    renderInvites();
    userEvent.click(await screen.findByRole('button', { name: 'Report Calm Heron' }));
    const dialog = await screen.findByRole('dialog', { name: 'Report Calm Heron' });
    userEvent.click(within(dialog).getByLabelText('Harassment or bullying'));
    userEvent.type(within(dialog).getByLabelText('Anything else we should know? (optional)'), 'Rude note');
    userEvent.click(within(dialog).getByLabelText('Also block Calm Heron'));      // off: report only
    userEvent.click(within(dialog).getByRole('button', { name: 'Send report' }));
    await waitFor(() => expect(screen.queryByRole('article', { name: 'Calm Heron' })).not.toBeInTheDocument());
    expect(reportPersonAPICall).toHaveBeenCalledWith('t', { targetRef: 'uref-1', context: 'invite', reason: 'harassment',
      note: 'Rude note', refId: 'i1' });
    expect(respondInviteAPICall).toHaveBeenCalledWith('t', 'i1', 'decline');
    expect(blockPersonAPICall).not.toHaveBeenCalled();
    expect(screen.getByRole('article', { name: 'Bright Otter' })).toBeInTheDocument();
  });

  test('received: anonymous sender cards with preset and note; no axe violations', async () => {
    const { container } = renderInvites();
    const first = await screen.findByRole('article', { name: 'Calm Heron' });
    expect(within(first).getByText(en.community.invite_presets.mentor)).toBeInTheDocument();
    expect(within(first).getByText('Hope to hear from you')).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Received' })).toHaveAttribute('aria-selected', 'true');
    expect(getInvitesAPICall).toHaveBeenCalledWith('t', 'received');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('accept reveals the name in the toast and removes the invite without a reload', async () => {
    respondInviteAPICall.mockResolvedValueOnce({ contact_id: 'c1', person: { display_name: 'Max', handle: 'max_k' } });
    renderInvites();
    userEvent.click(await screen.findByRole('button', { name: 'Accept the invite from Calm Heron' }));
    await waitFor(() => expect(screen.queryByRole('article', { name: 'Calm Heron' })).not.toBeInTheDocument());
    expect(respondInviteAPICall).toHaveBeenCalledWith('t', 'i1', 'accept');
    expect(screen.getAllByText("You're now contacts with Max (@max_k).").length).toBeGreaterThan(0);
    expect(getInvitesAPICall).toHaveBeenCalledTimes(1);
  });

  test('decline is announced as silent; block asks first and sends the card ref', async () => {
    renderInvites();
    userEvent.click(await screen.findByRole('button', { name: 'Decline the invite from Calm Heron' }));
    expect(await screen.findByText("Invite from Calm Heron declined. They won't be told.")).toBeInTheDocument();
    expect(respondInviteAPICall).toHaveBeenCalledWith('t', 'i1', 'decline');

    userEvent.click(screen.getByRole('button', { name: 'Block Bright Otter' }));
    const dialog = await screen.findByRole('dialog', { name: 'Block Bright Otter?' });
    userEvent.click(within(dialog).getByRole('button', { name: 'Block' }));
    await waitFor(() => expect(blockPersonAPICall).toHaveBeenCalledWith('t', 'uref-2'));
    await waitFor(() => expect(screen.getByTestId('invites-empty')).toBeInTheDocument());
  });

  test('accepting over the contact limit shows the plan prompt and keeps the invite', async () => {
    respondInviteAPICall.mockRejectedValueOnce(Object.assign(new Error('limit'), {
      status: 403, code: 'LIMIT_REACHED', body: { code: 'LIMIT_REACHED', feature: 'social.max_contacts', limit: 3 } }));
    renderInvites();
    userEvent.click(await screen.findByRole('button', { name: 'Accept the invite from Calm Heron' }));
    expect(await screen.findByRole('note')).toHaveTextContent(/Contacts/);
    expect(screen.getByRole('article', { name: 'Calm Heron' })).toBeInTheDocument();
  });

  test('sent tab (arrow keys): statuses, revealed name once accepted, withdraw while waiting', async () => {
    renderInvites();
    await screen.findByRole('article', { name: 'Calm Heron' });
    screen.getByRole('tab', { name: 'Received' }).focus();
    userEvent.keyboard('{ArrowRight}');
    const sentTab = screen.getByRole('tab', { name: 'Sent' });
    expect(sentTab).toHaveFocus();
    expect(sentTab).toHaveAttribute('aria-selected', 'true');
    const waiting = await screen.findByRole('article', { name: 'Quiet Lynx' });
    expect(within(waiting).getByText('No response yet')).toBeInTheDocument();
    expect(within(screen.getByRole('article', { name: 'Bold Finch' })).getByText('Expired')).toBeInTheDocument();
    expect(within(screen.getByRole('article', { name: 'Kind Wren' })).getByText('Accepted: Ana (@ana_r)')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Withdraw/ })).toHaveLength(1);
    userEvent.click(within(waiting).getByRole('button', { name: 'Withdraw the invite to Quiet Lynx' }));
    await waitFor(() => expect(screen.queryByRole('article', { name: 'Quiet Lynx' })).not.toBeInTheDocument());
    expect(respondInviteAPICall).toHaveBeenCalledWith('t', 's1', 'withdraw');
  });

  test('empty boxes and a failed load', async () => {
    getInvitesAPICall.mockRejectedValueOnce(new Error('down'));
    renderInvites();
    expect(await screen.findByText("Couldn't load invites.")).toBeInTheDocument();
    getInvitesAPICall.mockResolvedValueOnce({ items: [] });
    userEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByTestId('invites-empty')).toHaveTextContent(/No invites right now/);
  });

  test('Community sub-navigation marks the current section', async () => {
    renderInvites(<Community />);
    expect(await screen.findByRole('link', { name: 'Invites' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('link', { name: 'Discover' })).toHaveAttribute('href', '/app/community');
  });
});
