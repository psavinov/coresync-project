/**
 * Shared helpers for the CoreSync frontend test suite.
 *
 * knownBug(id, name, fn) describes the *correct* behaviour of something that
 * is currently broken (see plans/02-frontend-improvement-plan.md). The test
 * passes while the body fails, and fails loudly once the bug is fixed so the
 * wrapper can be removed. (Jest 27 in react-scripts has no test.failing.)
 */
export function knownBug(id, name, fn) {
  test(`[known bug ${id}] ${name}`, async () => {
    let failed = false;
    const originalError = console.error;
    console.error = () => {};
    try {
      await fn();
    } catch (e) {
      failed = true;
    } finally {
      console.error = originalError;
    }
    if (!failed) {
      throw new Error(`${id} looks fixed: "${name}" now passes. Replace knownBug() with test().`);
    }
  });
}

export const PROFILE = {
  _id: 'u1',
  name: 'Ada Lovelace',
  email: 'ada@example.com',
  token: 'jwt-token',
  source: 'CORESYNC',
  subscribed_to_news: false,
  date_of_birth: '1990-01-02T00:00:00',
  gender: null,
  age_range: null,
  location: null,
};

export const VALUE = { _id: 'v1', user_id: 'u1', title: 'Family', custom: false, weight: 4, color: '#ff0000' };
export const GOAL = { _id: 'g1', user_id: 'u1', value_id: 'v1', title: 'Weekly dinner', weight: 3, min: 'once a month', mid: 'twice a month', max: 'every week', achieved: false, deadline: null };
export const ACTION = { _id: 'a1', user_id: 'u1', goal_id: 'g1', value_id: 'v1', summary: 'Call mom', type: 'min', repeat: false, notify: true, google: false, start_date: '2024-05-10T09:00:00', end_date: '2024-05-10T10:00:00' };

/** Resolves a fetch() mock with a JSON body. */
export function jsonResponse(data, { ok = true, status = 200 } = {}) {
  return Promise.resolve({ ok, status, json: () => Promise.resolve(data) });
}

/** Flush pending promise callbacks (fetch().then chains). */
export const flushPromises = () => new Promise((resolve) => setTimeout(resolve, 0));
