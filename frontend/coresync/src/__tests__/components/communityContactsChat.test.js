import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Community from '../../components/community/Community';
import Chat, { CHAT_POLL_LIVE_MS, CHAT_POLL_MS, mergeMessages, pollCursor, unreadMarker } from '../../components/community/Chat';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { useNotifications } from '../../context/NotificationsContext';
import {
  blockPersonAPICall, getContactsAPICall, getInvitesAPICall, respondInviteAPICall, getConversationsAPICall, getMessagesAPICall, getSocialBadgeAPICall,
  markConversationReadAPICall, pollMessagesAPICall, removeContactAPICall, reportPersonAPICall, sendMessageAPICall,
} from '../../util/api/social.api';
import { BADGE_POLL_MS, resetSocialBadge } from '../../context/useSocialBadge';
import { axeViolations } from '../../test-utils/axe';
import en from '../../locales/en/common.json';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../context/NotificationsContext', () => ({ useNotifications: vi.fn() }));
vi.mock('../../util/api/profile.api', () => ({
  getProfileAPICall: vi.fn(() => Promise.resolve({ social: { safety_tips_seen: true } })), updateProfileFieldsAPICall: vi.fn(),
}));
vi.mock('../../util/api/social.api', () => ({
  getInvitesAPICall: vi.fn(() => Promise.resolve({ items: [] })), respondInviteAPICall: vi.fn(), blockPersonAPICall: vi.fn(),
  getMatchesAPICall: vi.fn(), dismissMatchAPICall: vi.fn(), sendInviteAPICall: vi.fn(),
  getContactsAPICall: vi.fn(), removeContactAPICall: vi.fn(), getConversationsAPICall: vi.fn(), getMessagesAPICall: vi.fn(),
  pollMessagesAPICall: vi.fn(), sendMessageAPICall: vi.fn(), markConversationReadAPICall: vi.fn(),
  reportPersonAPICall: vi.fn(), getSocialBadgeAPICall: vi.fn(),
}));

const ANA = { id: 'p-ana', display_name: 'Ana', handle: 'ana_r' };
const CONTACTS = [
  { id: 'c1', person: ANA, user_ref: 'uref-ana', conversation_id: 'conv1', last_message_at: '2026-12-04T09:00:00Z',
    last_message_preview: 'See you at the gym', created_at: '2026-12-01T10:00:00Z' },
  { id: 'c2', person: { id: 'p-max', display_name: null, handle: 'max_k' }, user_ref: 'uref-max', conversation_id: 'conv2',
    last_message_at: null, last_message_preview: null, created_at: '2026-12-02T10:00:00Z' },
];
const CONVERSATIONS = { notModified: false, etag: '"c"', data: { items: [{ id: 'conv1', unread: 2 }, { id: 'conv2', unread: 0 }], unread_total: 2 } };
// Newest first, as the API pages them.
const PAGE = { items: [
  { id: '01J00000000000000000000004', mine: false, body: 'Ready? <b>bold</b> https://example.com', created_at: '2026-12-04T09:03:00Z' },
  { id: '01J00000000000000000000003', mine: false, body: 'Hi!', created_at: '2026-12-04T09:02:00Z' },
  { id: '01J00000000000000000000002', mine: true, body: 'Hello Ana', created_at: '2026-12-04T09:01:00Z', read: true },
], next_before: null };

function renderAt(path, ui = <Community />) {
  return render(<MemoryRouter initialEntries={[path]}><FeedbackProvider>{ui}</FeedbackProvider></MemoryRouter>);
}

beforeEach(() => {
  vi.clearAllMocks();
  resetSocialBadge();
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' } });
  useNotifications.mockReturnValue({ unread: null, status: 'idle', subscribe: () => () => {} });
  getContactsAPICall.mockResolvedValue({ items: CONTACTS });
  getConversationsAPICall.mockResolvedValue(CONVERSATIONS);
  getMessagesAPICall.mockResolvedValue(PAGE);
  pollMessagesAPICall.mockResolvedValue({ notModified: true, etag: '"p"' });
  markConversationReadAPICall.mockResolvedValue('');
  removeContactAPICall.mockResolvedValue('');
  blockPersonAPICall.mockResolvedValue({});
  reportPersonAPICall.mockResolvedValue({ id: 'r1', status: 'open' });
  getSocialBadgeAPICall.mockResolvedValue({ notModified: false, etag: '"b"', data: { invites: 0, messages: 0, total: 0 } });
});

afterEach(() => {
  vi.useRealTimers();
});

describe('Community › Contacts (I-06.22)', () => {
  test('[B-051] the contacts section doesn\'t clip the ⋯ menu (global `section { overflow: hidden }`)', async () => {
    getContactsAPICall.mockResolvedValue({ items: [CONTACTS[0]] });
    renderAt('/app/community/contacts');
    await screen.findByRole('article', { name: /Ana/ });
    expect(screen.getByRole('region', { name: en.community.contacts.title })).toHaveClass('overflow-visible');
  });

  test('lists contacts with name, handle, last message and unread count; no axe violations', async () => {
    const { container } = renderAt('/app/community/contacts');
    const ana = await screen.findByRole('article', { name: /Ana/ });
    expect(within(ana).getByRole('link', { name: 'Ana' })).toHaveAttribute('href', '/app/community/chat/conv1');
    expect(within(ana).getByText('@ana_r')).toBeInTheDocument();
    expect(within(ana).getByText(/See you at the gym/)).toBeInTheDocument();
    expect(within(ana).getByText('2 unread messages')).toBeInTheDocument();
    const max = screen.getByRole('article', { name: '@max_k' });
    expect(within(max).getByText(en.community.contacts.no_messages)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Contacts' })).toHaveAttribute('aria-current', 'page');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('Remove asks first, removes the row in place and announces it', async () => {
    renderAt('/app/community/contacts');
    userEvent.click(await screen.findByRole('button', { name: 'More actions for Ana' }));
    userEvent.click(await screen.findByRole('button', { name: 'Remove contact' }));
    const dialog = await screen.findByRole('dialog', { name: 'Remove Ana?' });
    userEvent.click(within(dialog).getByRole('button', { name: 'Remove contact' }));
    await waitFor(() => expect(removeContactAPICall).toHaveBeenCalledWith('t', 'c1'));
    await waitFor(() => expect(screen.queryByRole('article', { name: /Ana/ })).not.toBeInTheDocument());
    expect(screen.getByText('Ana was removed from your contacts.')).toBeInTheDocument();
  });

  test('Report needs a reason, sends the user ref with context "contact", and blocks by default', async () => {
    renderAt('/app/community/contacts');
    userEvent.click(await screen.findByRole('button', { name: 'More actions for Ana' }));
    userEvent.click(await screen.findByRole('button', { name: 'Report' }));
    const dialog = await screen.findByRole('dialog', { name: 'Report Ana' });
    // B-118: the intro names the person (it showed a raw {{name}})
    expect(within(dialog).getByText("Reports go to our moderators. Ana won't be told who reported them.")).toBeInTheDocument();
    userEvent.click(within(dialog).getByRole('button', { name: 'Send report' }));
    expect(await within(dialog).findByText('Choose a reason.')).toBeInTheDocument();
    expect(reportPersonAPICall).not.toHaveBeenCalled();
    userEvent.click(within(dialog).getByLabelText('Scam or asking for money'));
    userEvent.type(within(dialog).getByLabelText(/Anything else/), 'Asked for a gift card');
    userEvent.click(within(dialog).getByRole('button', { name: 'Send report' }));
    await waitFor(() => expect(reportPersonAPICall).toHaveBeenCalledWith('t', {
      targetRef: 'uref-ana', context: 'contact', reason: 'scam', note: 'Asked for a gift card', refId: undefined }));
    await waitFor(() => expect(blockPersonAPICall).toHaveBeenCalledWith('t', 'uref-ana'));
    await waitFor(() => expect(screen.queryByRole('article', { name: /Ana/ })).not.toBeInTheDocument());
  });

  test('empty list explains how contacts appear', async () => {
    getContactsAPICall.mockResolvedValueOnce({ items: [] });
    renderAt('/app/community/contacts');
    expect(await screen.findByTestId('contacts-empty')).toHaveTextContent(en.community.contacts.empty);
  });
});

describe('Community › Chat (I-06.22)', () => {
  test('thread: safety note at the start, plain-text bodies, unread marker, marks read; no axe violations', async () => {
    const { container } = renderAt('/app/community/chat/conv1');
    expect(await screen.findByRole('heading', { name: /Ana/, level: 2 })).toBeInTheDocument();
    expect(screen.getByTestId('chat-start-note')).toBeInTheDocument();
    const items = screen.getAllByTestId('chat-message');
    expect(items.map((li) => li.querySelector('p').textContent)).toEqual(['Hello Ana', 'Hi!', 'Ready? <b>bold</b> https://example.com']);
    expect(within(items[2]).queryByRole('link')).not.toBeInTheDocument();
    expect(items[2].querySelector('b')).toBeNull();
    expect(within(items[0]).getByText(/Seen/)).toBeInTheDocument();
    // Two unread from Ana: the marker sits before "Hi!".
    const marker = screen.getByTestId('chat-unread-marker');
    expect(marker.nextSibling).toBe(items[1]);
    await waitFor(() => expect(markConversationReadAPICall).toHaveBeenCalledWith('t', 'conv1'));
    expect(screen.getByRole('link', { name: 'Contacts' })).not.toHaveAttribute('aria-current');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('[B-113] opening a chat brings its end (latest messages, composer) into view above the tab bar', async () => {
    const scrollIntoView = vi.fn();
    const original = Element.prototype.scrollIntoView;
    Element.prototype.scrollIntoView = scrollIntoView;
    try {
      renderAt('/app/community/chat/conv1');
      const heading = await screen.findByRole('heading', { name: /Ana/, level: 2 });
      const section = heading.closest('section');
      expect(scrollIntoView).toHaveBeenCalledWith({ block: 'end' });
      expect(scrollIntoView.mock.contexts).toContain(section);
      expect(section.style.scrollMarginBottom).toMatch(/--cs-shell-bottom/);
    } finally {
      Element.prototype.scrollIntoView = original;
    }
  });

  test('polls every 5 s with the ETag and announces new messages politely', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    renderAt('/app/community/chat/conv1');
    await screen.findByTestId('chat-messages');
    await act(async () => { vi.advanceTimersByTime(CHAT_POLL_MS); });
    expect(pollMessagesAPICall).toHaveBeenCalledWith('t', 'conv1', '01J00000000000000000000004', null);
    pollMessagesAPICall.mockResolvedValueOnce({ notModified: false, etag: '"q"', data: { items: [
      { id: '01J00000000000000000000005', mine: false, body: 'Are you there?', created_at: '2026-12-04T09:05:00Z' },
    ] } });
    await act(async () => { vi.advanceTimersByTime(CHAT_POLL_MS); });
    expect(pollMessagesAPICall).toHaveBeenLastCalledWith('t', 'conv1', '01J00000000000000000000004', '"p"');
    const live = screen.getByTestId('chat-live');
    await waitFor(() => expect(live).toHaveTextContent('New message from Ana: Are you there?'));
    expect(live).toHaveAttribute('aria-live', 'polite');
    expect(screen.getAllByTestId('chat-message')).toHaveLength(4);
  });

  test('[B-077] a message that arrives while the chat is open gets the "New messages" marker until the user replies', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    getConversationsAPICall.mockResolvedValue({ ...CONVERSATIONS, data: { items: [{ id: 'conv1', unread: 0 }], unread_total: 0 } });
    renderAt('/app/community/chat/conv1');
    await screen.findByTestId('chat-messages');
    expect(screen.queryByTestId('chat-unread-marker')).toBeNull();
    pollMessagesAPICall.mockResolvedValueOnce({ notModified: false, etag: '"q"', data: { items: [
      { id: '01J00000000000000000000005', mine: false, body: 'Are you there?', created_at: '2026-12-04T09:05:00Z' },
    ] } });
    await act(async () => { vi.advanceTimersByTime(CHAT_POLL_MS); });
    const marker = await screen.findByTestId('chat-unread-marker');
    expect(marker.nextElementSibling).toHaveTextContent('Are you there?');
    pollMessagesAPICall.mockResolvedValueOnce({ notModified: false, etag: '"r"', data: { items: [
      { id: '01J00000000000000000000006', mine: false, body: 'Hello?', created_at: '2026-12-04T09:06:00Z' },
    ] } });
    await act(async () => { vi.advanceTimersByTime(CHAT_POLL_MS); });
    await screen.findByText('Hello?');
    expect(screen.getAllByTestId('chat-unread-marker')).toHaveLength(1);   // stays above the first one
    expect(screen.getByTestId('chat-unread-marker').nextElementSibling).toHaveTextContent('Are you there?');
    sendMessageAPICall.mockResolvedValueOnce({ id: '01J00000000000000000000007', mine: true, body: 'Yes', created_at: '2026-12-04T09:07:00Z' });
    userEvent.type(screen.getByLabelText('Message to Ana'), 'Yes{enter}');
    await waitFor(() => expect(screen.queryByTestId('chat-unread-marker')).toBeNull());
  });

  test('live stream (I-06.26): a chat.message ping fetches at once and the poll slows to 30 s', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const listeners = new Set();
    useNotifications.mockReturnValue({ unread: null, status: 'open', subscribe: (fn) => { listeners.add(fn); return () => listeners.delete(fn); } });
    renderAt('/app/community/chat/conv1');
    await screen.findByTestId('chat-messages');
    await act(async () => { vi.advanceTimersByTime(CHAT_POLL_MS); });
    expect(pollMessagesAPICall).not.toHaveBeenCalled();
    pollMessagesAPICall.mockResolvedValueOnce({ notModified: false, etag: '"q"', data: { items: [
      { id: '01J00000000000000000000005', mine: false, body: 'Instant', created_at: '2026-12-04T09:05:00Z' },
    ] } });
    await act(async () => { listeners.forEach((fn) => fn({ event: 'chat.message', data: { conversation_id: 'other' } })); });
    expect(pollMessagesAPICall).not.toHaveBeenCalled();
    await act(async () => { listeners.forEach((fn) => fn({ event: 'chat.message', data: { conversation_id: 'conv1', id: 'x' } })); });
    await waitFor(() => expect(screen.getByTestId('chat-live')).toHaveTextContent('New message from Ana: Instant'));
    await act(async () => { vi.advanceTimersByTime(CHAT_POLL_LIVE_MS); });
    expect(pollMessagesAPICall).toHaveBeenCalledTimes(2);
  });

  test('Enter sends; a CONTENT_WARNING asks first and resends with confirm', async () => {
    sendMessageAPICall
      .mockRejectedValueOnce(Object.assign(new Error('warn'), { code: 'CONTENT_WARNING', status: 422, body: { findings: ['PHONE'] } }))
      .mockResolvedValueOnce({ id: '01J00000000000000000000006', mine: true, body: 'Call me 555 1234', created_at: '2026-12-04T09:06:00Z', read: false });
    renderAt('/app/community/chat/conv1');
    const box = await screen.findByLabelText('Message to Ana');
    userEvent.type(box, 'Call me 555 1234{enter}');
    const dialog = await screen.findByRole('dialog', { name: en.community.chat.warning_title });
    expect(sendMessageAPICall).toHaveBeenCalledWith('t', 'conv1', 'Call me 555 1234', false);
    userEvent.click(within(dialog).getByRole('button', { name: 'Send anyway' }));
    await waitFor(() => expect(sendMessageAPICall).toHaveBeenLastCalledWith('t', 'conv1', 'Call me 555 1234', true));
    await waitFor(() => expect(screen.getAllByTestId('chat-message')).toHaveLength(4));
    expect(box).toHaveValue('');
    expect(screen.queryByTestId('chat-unread-marker')).not.toBeInTheDocument();
  });

  test('blocked words are shown on the composer; the plan gate shows the upgrade prompt', async () => {
    sendMessageAPICall.mockRejectedValueOnce(Object.assign(new Error('no'), { code: 'CONTENT_BLOCKED', status: 422, body: { findings: ['PROFANITY'] } }));
    renderAt('/app/community/chat/conv1');
    const box = await screen.findByLabelText('Message to Ana');
    userEvent.type(box, 'bad words');
    userEvent.click(screen.getByRole('button', { name: 'Send' }));
    expect(await screen.findByText(en.community.chat.blocked_words)).toBeInTheDocument();
    expect(box).toHaveValue('bad words');
  });

  test('[B-076] without chat on the plan the thread shows the upgrade note instead of the composer', async () => {
    useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' }, entitlements: { features: { 'social.chat': false },
      upgrades: { 'social.chat': { plan: 'advanced', plan_name: 'Advanced' } } } });
    renderAt('/app/community/chat/conv1');
    expect(await screen.findByRole('note')).toHaveTextContent('Chat: available on Advanced.');
    expect(screen.queryByLabelText('Message to Ana')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Send' })).toBeNull();
    expect(screen.getByTestId('chat-messages')).toBeInTheDocument();   // the history is still readable
  });

  test('a closed (removed/blocked) conversation says so and links back to Contacts', async () => {
    getMessagesAPICall.mockRejectedValueOnce(Object.assign(new Error('nf'), { status: 404 }));
    renderAt('/app/community/chat/conv1', <Chat conversationId="conv1" />);
    const gone = await screen.findByTestId('chat-gone');
    expect(gone).toHaveTextContent(en.community.chat.gone);
    expect(within(gone).getByRole('link')).toHaveAttribute('href', '/app/community/contacts');
  });

  test('helpers: merge by id, poll cursor before my first unseen message, marker position', () => {
    const a = { id: 'A', mine: true, read: true };
    const b = { id: 'B', mine: true, read: false };
    const c = { id: 'C', mine: false };
    expect(mergeMessages([b, a], [{ ...b, read: true }, c]).map((m) => [m.id, m.read])).toEqual([['A', true], ['B', true], ['C', undefined]]);
    expect(pollCursor([a, b, c])).toBe('A');
    expect(pollCursor([a, c])).toBe('C');
    expect(pollCursor([b])).toBeNull();
    expect(pollCursor([])).toBeNull();
    expect(unreadMarker([a, c, { id: 'D', mine: false }], 1)).toBe('D');
    expect(unreadMarker([a, c], 0)).toBeNull();
  });
});

describe('Community badge (I-06.17)', () => {
  test('sub-nav shows pending invites and unread messages; repolls every 60 s with the ETag', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' }, entitlements: { flags: { social: true } } });
    getSocialBadgeAPICall.mockResolvedValueOnce({ notModified: false, etag: '"b1"', data: { invites: 2, messages: 3, total: 5 } });
    renderAt('/app/community/contacts');
    expect(await screen.findByRole('link', { name: 'Invites 2 new invites' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Contacts 3 unread messages' })).toBeInTheDocument();
    expect(getSocialBadgeAPICall).toHaveBeenCalledWith('t', null);
    getSocialBadgeAPICall.mockResolvedValueOnce({ notModified: true, etag: '"b1"' });
    await act(async () => { vi.advanceTimersByTime(BADGE_POLL_MS); });
    expect(getSocialBadgeAPICall).toHaveBeenLastCalledWith('t', '"b1"');
    expect(screen.getByRole('link', { name: 'Invites 2 new invites' })).toBeInTheDocument();
  });

  test('answering an invite updates the Invites count at once, and drops the badge at zero (B-050)', async () => {
    useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' }, entitlements: { flags: { social: true } } });
    getInvitesAPICall.mockResolvedValue({ items: [
      { id: 'i1', from: { card_id: 'uref-1', alias: 'Calm Heron', languages: [], intents: [] } },
      { id: 'i2', from: { card_id: 'uref-2', alias: 'Bright Otter', languages: [], intents: [] } },
    ] });
    respondInviteAPICall.mockResolvedValue({ contact_id: 'c1', person: { display_name: 'Max', handle: 'max_k' } });
    getSocialBadgeAPICall
      .mockResolvedValueOnce({ notModified: false, etag: '"b2"', data: { invites: 2, messages: 0, total: 2 } })
      .mockResolvedValueOnce({ notModified: false, etag: '"b1"', data: { invites: 1, messages: 0, total: 1 } })
      .mockResolvedValueOnce({ notModified: false, etag: '"b0"', data: { invites: 0, messages: 0, total: 0 } });
    renderAt('/app/community/invites');
    expect(await screen.findByRole('link', { name: 'Invites 2 new invites' })).toBeInTheDocument();
    userEvent.click(await screen.findByRole('button', { name: 'Accept the invite from Calm Heron' }));
    expect(await screen.findByRole('link', { name: 'Invites 1 new invite' })).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Decline the invite from Bright Otter' }));
    await waitFor(() => expect(screen.getByRole('link', { name: 'Invites' })).toBeInTheDocument());
    expect(screen.queryByTestId('count-badge')).not.toBeInTheDocument();
  });

  test('no polling while the social flag is off', async () => {
    renderAt('/app/community/contacts');
    await screen.findByRole('article', { name: /Ana/ });
    expect(getSocialBadgeAPICall).not.toHaveBeenCalled();
  });
});
