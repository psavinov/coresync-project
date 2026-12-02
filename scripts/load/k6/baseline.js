// k6 API baseline (plans/11 I-12.18, plans/12 §12.8): the key flows at a fixed request rate against the isolated
// E2E stack. Run it with scripts/load/run_k6.sh (it seeds the users and passes them in /load/results/.k6-users.json).
//
// Flows, as shares of the HTTP request rate (RATE, default 200 req/s for DURATION, default 60s):
//   canvas  45 %  GET values + goals + actions (what the app shell loads)
//   today   25 %  GET actions/due-today + inbox/unread-count (Today page + bell)
//   report  15 %  GET /report (the v2 report, computed on every call)
//   refresh 12 %  POST /auth/refresh (rotates the session cookie)
//   login    3 %  POST /auth/login (bcrypt: deliberately slow, so it has its own budget)
// Budgets: p95 < 300 ms per flow (login < 800 ms), < 1 % failed requests (setup excluded). The summary is written to
// /load/results/k6-<timestamp>.json.
import http from 'k6/http';
import { check } from 'k6';
import encoding from 'k6/encoding';

const API = __ENV.API || 'http://api:8000';
const RATE = Number(__ENV.RATE || 200);
const DURATION = __ENV.DURATION || '60s';
const SEED = JSON.parse(open('/load/results/.k6-users.json'));
const HEADERS = { 'Content-Type': 'application/json', 'X-CoreSync-Client': 'web', 'X-Timezone': 'Europe/Madrid' };

const FLOWS = { canvas: [0.45, 3], today: [0.25, 2], report: [0.15, 1], refresh: [0.12, 1], login: [0.03, 1] };
const scenarios = {};
for (const [name, [share, requests]] of Object.entries(FLOWS)) {
  const rate = Math.max(1, Math.round((RATE * share) / requests));
  scenarios[name] = {
    executor: 'constant-arrival-rate', exec: name, rate, timeUnit: '1s', duration: DURATION,
    preAllocatedVUs: Math.max(5, rate), maxVUs: Math.max(20, rate * 4), tags: { flow: name, phase: 'load' },
  };
}

export const options = {
  scenarios,
  setupTimeout: '300s',
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  thresholds: {
    'http_req_failed{phase:load}': ['rate<0.01'],
    'http_reqs{phase:load}': ['count>0'],
    'http_req_duration{flow:canvas}': ['p(95)<300'],
    'http_req_duration{flow:today}': ['p(95)<300'],
    'http_req_duration{flow:report}': ['p(95)<300'],
    'http_req_duration{flow:refresh,name:refresh}': ['p(95)<300'],
    'http_req_duration{flow:login}': ['p(95)<800'],
  },
};

function basic(email) {
  return { ...HEADERS, Authorization: `Basic ${encoding.b64encode(`${email}:${SEED.password}`)}` };
}

function bearer(token) {
  return { ...HEADERS, Authorization: `Bearer ${token}` };
}

function post(path, token, body) {
  const res = http.post(`${API}${path}`, JSON.stringify(body), { headers: bearer(token), tags: { name: 'setup' } });
  if (res.status >= 300) throw new Error(`${path} → ${res.status} ${res.body.slice(0, 200)}`);
  return res.json();
}

const day = (d) => d.toISOString().slice(0, 10);

/** Per user, through the API: 3 values × 2 goals × 2 daily actions, started 3 weeks ago, with 14 days of
 * check-ins (mostly done), so the report and Today have realistic work to do. */
export function setup() {
  const users = [];
  const today = new Date();
  const started = new Date(today.getTime() - 21 * 864e5);
  const until = new Date(today.getTime() + 60 * 864e5);
  for (const u of SEED.users) {
    const login = http.post(`${API}/auth/login`, null, { headers: basic(u.email), tags: { name: 'setup' } });
    if (login.status !== 200) throw new Error(`login ${u.email} → ${login.status} ${login.body.slice(0, 200)}`);
    const { token } = login.json();
    for (let v = 0; v < 3; v += 1) {
      const value = post(`/users/${u.id}/values`, token, { title: `Value ${v}`, weight: 5 - v, color: '#2e7d32', custom: true });
      for (let g = 0; g < 2; g += 1) {
        const goal = post(`/users/${u.id}/goals`, token, { title: `Goal ${v}.${g}`, weight: 4, value_id: value._id, min: 'weekly' });
        for (let a = 0; a < 2; a += 1) {
          const action = post(`/users/${u.id}/actions`, token, {
            summary: `Action ${v}.${g}.${a}`, goal_id: goal._id, value_id: value._id, type: 'min', repeat: true,
            repeat_rule: 'daily', notify: false, start_date: `${day(started)}T07:00:00`, end_date: `${day(until)}T08:00:00`,
          });
          for (let d = 1; d <= 14; d += 1) {
            const date = day(new Date(today.getTime() - d * 864e5));
            post(`/users/${u.id}/actions/${action._id}/logs`, token, { date, status: (d + a) % 4 === 0 ? 'skipped' : 'done' });
          }
        }
      }
    }
    users.push({ id: u.id, email: u.email, token });
  }
  return { users };
}

const pick = (data) => data.users[Math.floor(Math.random() * data.users.length)];

function ok(res, name) {
  check(res, { [`${name} 2xx`]: (r) => r.status >= 200 && r.status < 300 });
}

export function canvas(data) {
  const u = pick(data);
  const params = { headers: bearer(u.token) };
  const responses = http.batch([
    ['GET', `${API}/users/${u.id}/values`, null, { ...params, tags: { name: 'values' } }],
    ['GET', `${API}/users/${u.id}/goals`, null, { ...params, tags: { name: 'goals' } }],
    ['GET', `${API}/users/${u.id}/actions`, null, { ...params, tags: { name: 'actions' } }],
  ]);
  responses.forEach((r) => ok(r, 'canvas'));
}

export function today(data) {
  const u = pick(data);
  const params = { headers: bearer(u.token) };
  ok(http.get(`${API}/users/${u.id}/actions/due-today`, { ...params, tags: { name: 'due-today' } }), 'today');
  ok(http.get(`${API}/users/${u.id}/inbox/unread-count`, { ...params, tags: { name: 'unread-count' } }), 'today');
}

export function report(data) {
  const u = pick(data);
  ok(http.get(`${API}/users/${u.id}/report`, { headers: bearer(u.token), tags: { name: 'report' } }), 'report');
}

// Each VU keeps its own session: one login the first time, then it refreshes. The refresh cookie is `Secure`, which
// k6's cookie jar won't send over plain http, so it's carried by hand (path /auth, like the browser).
// Name: `__Secure-cs_refresh` when the API runs with COOKIE_SECURE, `cs_refresh` in dev mode (B-024).
let refreshCookie = null;
let refreshCookieName = 'cs_refresh';

function takeRefreshCookie(res) {
  for (const name of ['__Secure-cs_refresh', 'cs_refresh']) {
    const value = res.cookies[name]?.[0]?.value;
    if (value) { refreshCookieName = name; return value; }
  }
  return null;
}

export function refresh(data) {
  if (!refreshCookie) {
    const u = pick(data);
    const res = http.post(`${API}/auth/login`, null, { headers: basic(u.email), tags: { name: 'refresh-login' } });
    ok(res, 'refresh-login');
    refreshCookie = takeRefreshCookie(res);
    return;
  }
  const res = http.post(`${API}/auth/refresh`, null, {
    headers: { ...HEADERS, Cookie: `${refreshCookieName}=${refreshCookie}` }, tags: { name: 'refresh' },
  });
  ok(res, 'refresh');
  refreshCookie = takeRefreshCookie(res);
}

export function login(data) {
  const u = pick(data);
  ok(http.post(`${API}/auth/login`, null, { headers: basic(u.email), tags: { name: 'login' } }), 'login');
}

export function handleSummary(data) {
  const stamp = new Date().toISOString().replace(/[-:]/g, '').slice(0, 15);
  const rows = Object.entries(data.metrics)
    .filter(([key]) => key.startsWith('http_req_duration{flow'))
    .map(([key, m]) => `  ${key.padEnd(48)} p95 ${m.values['p(95)'].toFixed(1)} ms  p99 ${m.values['p(99)'].toFixed(1)} ms  ${m.thresholds && Object.values(m.thresholds).some((t) => !t.ok) ? '✘' : '✔'}`);
  const count = data.metrics['http_reqs{phase:load}'].values.count;
  const seconds = parseFloat(DURATION) * (DURATION.endsWith('m') ? 60 : 1);
  const failed = data.metrics['http_req_failed{phase:load}'].values.rate * 100;
  const text = [
    `k6 baseline: ${count} requests in ${DURATION}, ${(count / seconds).toFixed(1)} req/s (target ${RATE}), failed ${failed.toFixed(2)} %`
    + ` (setup requests excluded)`,
    ...rows, '',
  ].join('\n');
  return { stdout: text, [`/load/results/k6-${stamp}.json`]: JSON.stringify({ rate: RATE, duration: DURATION, metrics: data.metrics }, null, 1) };
}
