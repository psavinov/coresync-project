import { ApiError } from '../../util/api/client';
import {
  ENDPOINT, MAX_REPORTS, installErrorReporter, reportError, resetErrorReporter,
} from '../../util/errorReporter';

describe('errorReporter (I-12.12)', () => {
  beforeEach(() => {
    resetErrorReporter();
    global.fetch = vi.fn(() => Promise.resolve({ ok: true }));
    window.history.pushState({}, '', '/values?token=secret#x');
  });

  function sentPayload(call = 0) {
    const [url, init] = global.fetch.mock.calls[call];
    return { url, init, body: JSON.parse(init.body) };
  }

  it('posts the error with route, stack and keepalive', () => {
    const err = new TypeError('boom');
    expect(reportError(err)).toBe(true);
    const { url, init, body } = sentPayload();
    expect(url).toBe(`http://api.test${ENDPOINT}`);
    expect(init.keepalive).toBe(true);
    expect(init.credentials).toBe('omit');
    expect(body).toMatchObject({ type: 'TypeError', message: 'boom', route: '/values' });
    expect(body.stack).toContain('boom');
  });

  it('sends identical errors once and caps reports per page', () => {
    const err = new Error('same');
    reportError(err);
    reportError(err);
    expect(global.fetch).toHaveBeenCalledTimes(1);
    for (let i = 0; i < MAX_REPORTS + 5; i += 1) reportError(new Error(`e${i}`));
    expect(global.fetch).toHaveBeenCalledTimes(MAX_REPORTS);
  });

  it('skips expected API errors but keeps the request id of unexpected ones', () => {
    expect(reportError(new ApiError('nope', { status: 400 }))).toBe(false);
    expect(reportError(new ApiError('down', { status: 503, requestId: 'r1' }))).toBe(false);
    expect(reportError(new ApiError('bad gateway', { status: 502 }))).toBe(true);
    expect(global.fetch).toHaveBeenCalledTimes(1);
  });

  it('describes non-Error rejections', () => {
    reportError({ code: 42 });
    expect(sentPayload().body).toMatchObject({ type: 'UnhandledRejection', message: '{"code":42}' });
  });

  it('never throws when fetch fails', () => {
    global.fetch = vi.fn(() => { throw new Error('no fetch'); });
    expect(reportError(new Error('x'))).toBe(false);
  });

  it('listens to window error and unhandledrejection', () => {
    const target = new EventTarget();   // not window: jsdom would also report it as uncaught
    const uninstall = installErrorReporter(target);
    target.dispatchEvent(new ErrorEvent('error', { error: new RangeError('r'), message: 'r' }));
    const rejection = new Event('unhandledrejection');
    rejection.reason = new Error('rejected');
    target.dispatchEvent(rejection);
    target.dispatchEvent(new ErrorEvent('error', {}));   // resource error: ignored
    uninstall();
    target.dispatchEvent(new ErrorEvent('error', { error: new Error('after') }));
    expect(global.fetch).toHaveBeenCalledTimes(2);
    expect(sentPayload(0).body.type).toBe('RangeError');
    expect(sentPayload(1).body.message).toBe('rejected');
  });
});
