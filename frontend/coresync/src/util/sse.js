import { apiUrl, versionedPath } from './api/client';

/**
 * Minimal Server-Sent Events client over fetch (I-08.13). Unlike `EventSource` it can send the access token in the
 * `Authorization` header (tokens never go in URLs or logs) and `Last-Event-ID` on reconnect.
 */

/** Incremental parser: feed text chunks, get complete events `{id, event, data}` (data JSON-parsed if possible). */
export class SSEParser {
  constructor() { this.buffer = ''; }

  push(text) {
    this.buffer += text.replace(/\r\n/g, '\n');
    const events = [];
    let end;
    while ((end = this.buffer.indexOf('\n\n')) !== -1) {
      const block = this.buffer.slice(0, end);
      this.buffer = this.buffer.slice(end + 2);
      const event = { event: 'message', data: '' };
      let hasData = false;
      for (const line of block.split('\n')) {
        if (!line || line.startsWith(':')) continue;          // comments are heartbeats
        const colon = line.indexOf(':');
        const field = colon === -1 ? line : line.slice(0, colon);
        const value = colon === -1 ? '' : line.slice(colon + 1).replace(/^ /, '');
        if (field === 'data') { event.data += (hasData ? '\n' : '') + value; hasData = true; }
        else if (field === 'event') event.event = value;
        else if (field === 'id') event.id = value;
      }
      if (!hasData && !event.id && event.event === 'message') continue;
      try { event.data = event.data ? JSON.parse(event.data) : {}; } catch { /* keep text */ }
      events.push(event);
    }
    return events;
  }
}

/**
 * Where `/events/*` lives. Production serves it behind the same reverse proxy as the API (I-08.19), so this
 * defaults to the API address. Local builds against docker compose set REACT_APP_EVENTS_SERVER to the events
 * service (:8001): the compose API runs a small gunicorn thread pool, and long-lived streams would use it up (B-012).
 */
export function eventsUrl(path) {
  const base = import.meta.env.REACT_APP_EVENTS_SERVER;
  return base ? `${base}${versionedPath(path)}` : apiUrl(path);
}

export class StreamError extends Error {
  constructor(message, status = 0) { super(message); this.status = status; }
}

/**
 * Open the stream and call `onEvent` per event until it ends. Resolves when the server closes it; rejects with
 * StreamError (status) on HTTP errors, `{unsupported: true}` when the browser can't stream fetch bodies.
 */
export async function openEventStream({ path = '/events/stream', token, lastEventId, signal, onEvent }) {
  const headers = { Accept: 'text/event-stream', Authorization: `Bearer ${token}` };
  if (lastEventId) headers['Last-Event-ID'] = lastEventId;
  const response = await fetch(eventsUrl(path), { headers, signal, credentials: 'include', cache: 'no-store' });
  if (!response.ok) throw new StreamError(`stream failed (HTTP ${response.status})`, response.status);
  if (!response.body || typeof response.body.getReader !== 'function') {
    const error = new StreamError('streaming not supported');
    error.unsupported = true;
    throw error;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const parser = new SSEParser();
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    for (const event of parser.push(decoder.decode(value, { stream: true }))) onEvent(event);
  }
}

/** Reconnect delay: 1 s → 30 s, doubling, with ±50 % jitter. */
export function backoffDelay(attempt, random = Math.random) {
  const base = Math.min(30000, 1000 * 2 ** Math.max(0, attempt));
  return Math.round(base * (0.5 + random() / 2));
}
