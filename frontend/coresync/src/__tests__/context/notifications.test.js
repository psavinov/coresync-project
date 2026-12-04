import { act, render, screen, waitFor } from '@testing-library/react';
import { NotificationsProvider, useNotifications } from '../../context/NotificationsContext';
import { useAuth } from '../../context/AuthContext';
import { SSEParser, backoffDelay, openEventStream } from '../../util/sse';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

/** A fetch Response whose body streams the given chunks; `hold` keeps it open until closed. */
function streamResponse(chunks, { status = 200, hold = false } = {}) {
  let controller;
  const body = new ReadableStream({
    start(c) {
      controller = c;
      chunks.forEach((chunk) => c.enqueue(new TextEncoder().encode(chunk)));
      if (!hold) c.close();
    },
  });
  return { response: Promise.resolve({ ok: status < 400, status, body }), close: () => controller.close(),
    push: (chunk) => controller.enqueue(new TextEncoder().encode(chunk)) };
}

const frame = (event, data, id) => `${id ? `id: ${id}\n` : ''}event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;

function Probe() {
  const { unread, status } = useNotifications();
  return <p>unread {String(unread)} · {status}</p>;
}

describe('SSE parser and client (I-08.13)', () => {
  test('parses events split across chunks, ignores heartbeats and keeps ids', () => {
    const parser = new SSEParser();
    expect(parser.push('id: 01A\nevent: notification.created\ndata: {"a"')).toEqual([]);
    expect(parser.push(':1}\n\n: keep-alive\n\nevent: unread.count\ndata: {"unread":3}\n\n')).toEqual([
      { id: '01A', event: 'notification.created', data: { a: 1 } },
      { event: 'unread.count', data: { unread: 3 } },
    ]);
    expect(parser.push('data: not json\n\n')).toEqual([{ event: 'message', data: 'not json' }]);
  });

  test('sends the token in a header, never in the URL, and Last-Event-ID', async () => {
    const { response } = streamResponse([frame('unread.count', { unread: 2 })]);
    fetch.mockReturnValueOnce(response);
    const events = [];
    await openEventStream({ token: 'secret-token', lastEventId: '01B', onEvent: (e) => events.push(e) });
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/events/stream');
    expect(url).not.toContain('secret-token');
    expect(init.headers).toEqual({ Accept: 'text/event-stream', Authorization: 'Bearer secret-token', 'Last-Event-ID': '01B' });
    expect(events).toEqual([{ event: 'unread.count', data: { unread: 2 } }]);
  });

  test('uses REACT_APP_EVENTS_SERVER for the stream when set (B-012)', async () => {
    vi.stubEnv('REACT_APP_EVENTS_SERVER', 'http://events.test');
    try {
      const { response } = streamResponse([]);
      fetch.mockReturnValueOnce(response);
      await openEventStream({ token: 't', onEvent: () => {} });
      expect(fetch.mock.calls[0][0]).toBe('http://events.test/api/v1/events/stream');
    } finally {
      vi.unstubAllEnvs();
    }
  });

  test('backoff grows from 1 s to 30 s with jitter', () => {
    expect(backoffDelay(0, () => 1)).toBe(1000);
    expect(backoffDelay(0, () => 0)).toBe(500);
    expect(backoffDelay(3, () => 1)).toBe(8000);
    expect(backoffDelay(10, () => 1)).toBe(30000);
  });
});

describe('NotificationsProvider (I-08.13)', () => {
  beforeEach(() => { vi.useFakeTimers({ shouldAdvanceTime: true }); });
  afterEach(() => { vi.useRealTimers(); });

  test('live unread count; reconnects with backoff and Last-Event-ID after a drop', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, refresh: vi.fn(), logout: vi.fn() });
    const first = streamResponse([frame('unread.count', { unread: 1 }), frame('notification.created', { read_at: null }, '01C')]);
    const second = streamResponse([frame('notification.read', { id: '01C', unread: 0 })], { hold: true });
    fetch.mockReturnValueOnce(first.response).mockReturnValueOnce(second.response);
    render(<NotificationsProvider><Probe /></NotificationsProvider>);
    expect(await screen.findByText(/unread 2/)).toBeInTheDocument();
    await act(async () => { vi.advanceTimersByTime(1100); });             // first stream ended: retry after ≤ 1 s
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
    expect(fetch.mock.calls[1][1].headers['Last-Event-ID']).toBe('01C');
    expect(await screen.findByText(/unread 0 · open/)).toBeInTheDocument();
    second.close();
  });

  test('session.reauth refreshes the token and reconnects; a 401 does too', async () => {
    const refresh = vi.fn().mockResolvedValue(true);
    useAuth.mockReturnValue({ profile: PROFILE, refresh, logout: vi.fn() });
    const held = streamResponse([], { hold: true });
    fetch.mockReturnValueOnce(streamResponse([frame('session.reauth', {})]).response)
      .mockReturnValueOnce(Promise.resolve({ ok: false, status: 401 }))
      .mockReturnValueOnce(held.response);
    render(<NotificationsProvider><Probe /></NotificationsProvider>);
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3));
    expect(refresh).toHaveBeenCalledTimes(2);
    held.close();
  });

  test('session.revoked logs out; unsupported browsers stay quiet', async () => {
    const logout = vi.fn();
    useAuth.mockReturnValue({ profile: PROFILE, refresh: vi.fn(), logout });
    fetch.mockReturnValueOnce(streamResponse([frame('session.revoked', { all: true })]).response);
    const { unmount } = render(<NotificationsProvider><Probe /></NotificationsProvider>);
    await waitFor(() => expect(logout).toHaveBeenCalled());
    unmount();
    fetch.mockReturnValueOnce(Promise.resolve({ ok: true, status: 200, body: null }));
    render(<NotificationsProvider><Probe /></NotificationsProvider>);
    expect(await screen.findByText(/unsupported/)).toBeInTheDocument();
    await waitFor(() => expect(fetch.mock.calls.some(([url]) => url.endsWith('/users/u1/inbox/unread-count'))).toBe(true));
  });

  test('sse flag off (I-14.09 kill switch): no stream, the unread count is polled', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, refresh: vi.fn(), logout: vi.fn(), entitlements: { flags: { sse: false } } });
    fetch.mockResolvedValue({ ok: true, status: 200, json: () => Promise.resolve({ unread: 4 }),
      text: () => Promise.resolve('{"unread": 4}'), headers: new Headers({ 'Content-Type': 'application/json' }) });
    render(<NotificationsProvider><Probe /></NotificationsProvider>);
    expect(await screen.findByText(/polling/)).toBeInTheDocument();
    expect(fetch.mock.calls.every(([url]) => !url.includes('/events/'))).toBe(true);
    expect(fetch.mock.calls.some(([url]) => url.endsWith('/users/u1/inbox/unread-count'))).toBe(true);
    fetch.mockReset();
  });

  test('no stream when logged out', () => {
    useAuth.mockReturnValue({ profile: null, refresh: vi.fn(), logout: vi.fn() });
    render(<NotificationsProvider><Probe /></NotificationsProvider>);
    expect(fetch).not.toHaveBeenCalled();
  });
});
