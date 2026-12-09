// Characterization net for the API layer (Simplification CS-02): every exported function of every `*.api.js`
// module is called with placeholder arguments, and the exact requests it builds (method, URL, headers, body) are
// snapshotted, along with how it resolves. A refactor of `util/api/*` must leave this snapshot unchanged; an
// intended change to a request is a functional change and needs its own task.
import { vi } from 'vitest';

vi.mock('../../util/webauthn', () => ({
  createCredential: vi.fn(async () => ({ id: 'new-credential' })),
  getCredential: vi.fn(async () => ({ id: 'existing-credential' })),
}));

const modules = import.meta.glob('../../util/api/*.api.js', { eager: true });

// Placeholder arguments by parameter name, so each call looks like the real one. Unknown names get a string.
const TOKEN = 'tok';
function argFor(name, index) {
  if (name === '{}') return {};
  if (/callback$/i.test(name) || /^(done|fail|on[A-Z])/.test(name)) return vi.fn();
  if (/token$/i.test(name)) return TOKEN;
  if (/^(options|opts|params|query|filters|extra)$/.test(name)) return {};
  if (/(data|update|body|payload|fields|patch|answers|settings|values|item|draft|choice|profile)$/i.test(name)) {
    return { field: `value${index}` };
  }
  if (/^(file|blob|image)$/i.test(name)) return new Blob(['x'], { type: 'image/png' });
  if (/^(limit|page|days|count|size|offset)$/i.test(name)) return 7;
  if (/^(all|enabled|granted|force|include\w*)$/i.test(name)) return true;
  return `${name}-${index}`;
}

// Top-level parameters, read from the source: a destructured parameter becomes '{}' (and gets an empty object).
function paramNames(fn) {
  const src = Function.prototype.toString.call(fn);
  const params = [];
  let depth = 0;
  let current = '';
  for (let i = src.indexOf('(') + 1; i < src.length; i += 1) {
    const ch = src[i];
    if (depth === 0 && (ch === ')' || ch === ',')) {
      params.push(current.trim());
      current = '';
      if (ch === ')') break;
    } else {
      if ('([{'.includes(ch)) depth += 1;
      if (')]}'.includes(ch)) depth -= 1;
      current += ch;
    }
  }
  return params.filter(Boolean).map((p) => (/^[[{]/.test(p) ? '{}' : p.replace(/=[\s\S]*$/, '').trim()));
}

function describeRequest(url, init = {}) {
  const headers = {};
  Object.entries(init.headers || {}).forEach(([k, v]) => {
    if (k === 'X-Timezone') return;                       // depends on the machine running the tests
    headers[k] = v;
  });
  let { body } = init;
  if (body instanceof FormData) body = `FormData(${[...body.keys()].join(',')})`;
  else if (body instanceof Blob) body = `Blob(${body.type})`;
  else if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch (e) { /* keep the raw string */ }
  }
  return { method: init.method || 'GET', url: String(url), headers, ...(body !== undefined ? { body } : {}),
    ...(init.credentials ? { credentials: init.credentials } : {}) };
}

describe('API layer requests (characterization)', () => {
  beforeEach(() => {
    vi.spyOn(globalThis.crypto, 'randomUUID').mockReturnValue('00000000-0000-4000-8000-000000000000');
  });

  Object.entries(modules).sort(([a], [b]) => a.localeCompare(b)).forEach(([path, mod]) => {
    const file = path.split('/').pop();
    Object.entries(mod).filter(([, v]) => typeof v === 'function').sort(([a], [b]) => a.localeCompare(b))
      .forEach(([name, fn]) => {
        it(`${file} › ${name}`, async () => {
          const calls = [];
          globalThis.fetch = vi.fn(async (url, init) => {
            calls.push(describeRequest(url, init));
            return new Response(JSON.stringify({
              items: [], ok: true, state: 's', options: {}, upload_id: 'up1',
              upload: { url: 'https://storage.test/put', method: 'PUT', headers: { 'Content-Type': 'image/png' } },
            }), {
              status: 200, headers: { 'Content-Type': 'application/json' },
            });
          });
          const args = paramNames(fn).map(argFor);
          let outcome;
          try {
            const result = await Promise.race([
              Promise.resolve(fn(...args)),
              new Promise((resolve) => { setTimeout(() => resolve('<pending>'), 200); }),
            ]);
            outcome = result === undefined ? 'undefined' : typeof result;
          } catch (e) {
            outcome = `throws ${e?.name}: ${e?.message}`;
          }
          await new Promise((resolve) => { setTimeout(resolve, 0); });
          expect({ params: paramNames(fn), calls, outcome }).toMatchSnapshot();
        });
      });
  });
});
