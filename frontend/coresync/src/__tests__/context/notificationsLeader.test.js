import { act, render, screen, waitFor, within } from '@testing-library/react';
import { FAILURES_BEFORE_POLLING, HIDDEN_CLOSE_MS, NotificationsProvider, useNotifications } from '../../context/NotificationsContext';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

/** Same-process stand-ins for the Web Locks API and BroadcastChannel (one "browser", many "tabs"). */
class MockChannel {
  static channels = new Set();

  constructor(name) { this.name = name; MockChannel.channels.add(this); }

  postMessage(data) {
    [...MockChannel.channels].filter((c) => c !== this && c.name === this.name)
      .forEach((c) => setTimeout(() => c.onmessage?.({ data: structuredClone(data) }), 0));
  }

  close() { MockChannel.channels.delete(this); }
}

function mockLocks() {
  const queues = new Map();
  const next = (name) => {
    const queue = queues.get(name);
    if (!queue.length) { queues.delete(name); return; }
    const callback = queue[0];
    Promise.resolve(callback()).finally(() => { queue.shift(); next(name); });
  };
  return {
    request(name, callback) {
      if (!queues.has(name)) queues.set(name, []);
      const queue = queues.get(name);
      return new Promise((resolve) => {
        queue.push(() => Promise.resolve(callback()).then(resolve));
        if (queue.length === 1) next(name);
      });
    },
  };
}

function heldStream(chunks = []) {
  let controller;
  const body = new ReadableStream({ start(c) { controller = c; chunks.forEach((x) => c.enqueue(new TextEncoder().encode(x))); } });
  return { response: Promise.resolve({ ok: true, status: 200, body }), push: (x) => controller.enqueue(new TextEncoder().encode(x)), close: () => controller.close() };
}

const frame = (event, data, id) => `${id ? `id: ${id}\n` : ''}event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
const streamCalls = () => fetch.mock.calls.filter(([url]) => url.endsWith('/events/stream'));

function Tab({ name }) {
  const { unread, leader, status } = useNotifications();
  return <p data-testid={name}>{name}: unread {String(unread)} · {leader ? 'leader' : 'follower'} · {status}</p>;
}

let visibility = 'visible';

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  globalThis.BroadcastChannel = MockChannel;
  Object.defineProperty(navigator, 'locks', { value: mockLocks(), configurable: true });
  Object.defineProperty(document, 'visibilityState', { get: () => visibility, configurable: true });
  visibility = 'visible';
  useAuth.mockReturnValue({ profile: PROFILE, refresh: vi.fn().mockResolvedValue(true), logout: vi.fn() });
});

afterEach(() => {
  vi.useRealTimers();
  MockChannel.channels.clear();
  delete navigator.locks;
});

describe('one stream per browser (I-08.14)', () => {
  test('one leader holds the stream and rebroadcasts; handover when the leader tab closes', async () => {
    const first = heldStream([frame('unread.count', { unread: 2 })]);
    const second = heldStream([]);
    fetch.mockImplementation((url) => (url.endsWith('/events/stream')
      ? (streamCalls().length === 1 ? first.response : second.response)
      : Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ unread: 0 }) })));
    const a = render(<NotificationsProvider><Tab name="A" /></NotificationsProvider>);
    render(<NotificationsProvider><Tab name="B" /></NotificationsProvider>);
    expect(await screen.findByText(/A: unread 2 · leader · open/)).toBeInTheDocument();
    expect(screen.getByTestId('B')).toHaveTextContent('follower');
    expect(streamCalls()).toHaveLength(1);                           // ten tabs, one connection
    await act(async () => { first.push(frame('notification.created', { read_at: null }, '01X')); });
    expect(await screen.findByText(/B: unread 3/)).toBeInTheDocument();   // snapshot (2) + rebroadcast (+1)
    await act(async () => { first.push(frame('notification.read', { id: '01W', unread: 2 })); });
    expect(await screen.findByText(/B: unread 2/)).toBeInTheDocument();   // read in one tab → every tab updates
    a.unmount();                                                      // the leader tab closes
    expect(await screen.findByText(/B: .* leader/)).toBeInTheDocument();
    await waitFor(() => expect(streamCalls()).toHaveLength(2));
    expect(streamCalls()[1][1].headers['Last-Event-ID']).toBe('01X');  // no gap after the handover
    second.close();
  });

  test('closes after 10 minutes with every tab hidden and reconnects when one is visible again', async () => {
    const streams = [heldStream([frame('unread.count', { unread: 0 })]), heldStream([frame('unread.count', { unread: 4 })])];
    fetch.mockImplementation(() => streams[Math.min(streamCalls().length - 1, 1)].response);
    render(<NotificationsProvider><Tab name="A" /></NotificationsProvider>);
    expect(await screen.findByText(/leader · open/)).toBeInTheDocument();
    visibility = 'hidden';
    act(() => { document.dispatchEvent(new Event('visibilitychange')); });
    await act(async () => { vi.advanceTimersByTime(HIDDEN_CLOSE_MS - 1000); });
    expect(screen.getByTestId('A')).toHaveTextContent('open');
    await act(async () => { vi.advanceTimersByTime(2000); });
    expect(await screen.findByText(/paused/)).toBeInTheDocument();
    visibility = 'visible';
    act(() => { document.dispatchEvent(new Event('visibilitychange')); });
    expect(await screen.findByText(/unread 4 · leader · open/)).toBeInTheDocument();
    expect(streamCalls()).toHaveLength(2);
  });

  test(`polls unread-count every 60 s after ${FAILURES_BEFORE_POLLING} failed connections`, async () => {
    fetch.mockImplementation((url) => (url.endsWith('/events/stream')
      ? Promise.resolve({ ok: false, status: 503 })
      : Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ unread: 7 }), headers: new Headers() })));
    render(<NotificationsProvider><Tab name="A" /></NotificationsProvider>);
    for (let i = 0; i < 4; i += 1) {
      await act(async () => { vi.advanceTimersByTime(31000); });
    }
    await waitFor(() => expect(streamCalls().length).toBeGreaterThanOrEqual(FAILURES_BEFORE_POLLING));
    await waitFor(() => expect(fetch.mock.calls.some(([url]) => url.endsWith('/inbox/unread-count'))).toBe(true));
    expect(await within(screen.getByTestId('A')).findByText(/unread 7/)).toBeInTheDocument();
  });
});
