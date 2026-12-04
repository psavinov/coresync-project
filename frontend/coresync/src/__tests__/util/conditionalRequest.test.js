import { request } from '../../util/api/client';
import { linkFor } from '../../components/InboxPopover';

const reply = (status, body, etag) => ({
  ok: status >= 200 && status < 300, status,
  headers: { get: (name) => (name === 'ETag' ? etag : null) },
  json: () => (body === undefined ? Promise.reject(new Error('empty')) : Promise.resolve(body)),
});

describe('conditional GET for polling (I-06.17/22)', () => {
  afterEach(() => { vi.restoreAllMocks(); });

  test('sends If-None-Match, returns data with the new ETag, and turns 304 into notModified', async () => {
    const fetchMock = vi.spyOn(global, 'fetch')
      .mockResolvedValueOnce(reply(200, { total: 2 }, '"a"'))
      .mockResolvedValueOnce(reply(304, undefined, '"a"'));
    expect(await request('GET', '/social/badge', { token: 't', etag: null })).toEqual({ notModified: false, etag: '"a"', data: { total: 2 } });
    expect(fetchMock.mock.calls[0][1].headers['If-None-Match']).toBeUndefined();
    expect(fetchMock.mock.calls[0][1].cache).toBe('no-store');
    expect(await request('GET', '/social/badge', { token: 't', etag: '"a"' })).toEqual({ notModified: true, etag: '"a"' });
    expect(fetchMock.mock.calls[1][1].headers['If-None-Match']).toBe('"a"');
  });

  test('plain requests are unchanged', async () => {
    const fetchMock = vi.spyOn(global, 'fetch').mockResolvedValueOnce(reply(200, { ok: 1 }, '"x"'));
    expect(await request('GET', '/x', { token: 't' })).toEqual({ ok: 1 });
    expect(fetchMock.mock.calls[0][1].cache).toBeUndefined();
  });
});

describe('inbox links for community notifications (I-06.17)', () => {
  test('invites → Invites / Contacts, a message → its chat', () => {
    expect(linkFor({ type: 'invite.received' })).toBe('/app/community/invites');
    expect(linkFor({ type: 'invite.accepted' })).toBe('/app/community/contacts');
    expect(linkFor({ type: 'message.received', data: { conversation_id: 'c 1' } })).toBe('/app/community/chat/c%201');
    expect(linkFor({ type: 'message.received', data: {} })).toBe('/app/community/contacts');
  });
});
