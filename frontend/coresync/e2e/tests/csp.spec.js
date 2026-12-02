// The SPA works under the enforced CSP (I-13.02): `vite preview` sends the same headers as the nginx image
// (src/security/headers.js). Every page records `securitypolicyviolation` events; any violation fails the test.
import http from 'node:http';
import { test, expect } from '@playwright/test';
import { E2E } from '../config.js';
import { createUser, logIn, seedValueGoalAction } from '../helpers.js';

async function watchCsp(page) {
  await page.addInitScript(() => {
    window.__cspViolations = [];
    document.addEventListener('securitypolicyviolation', (e) => {
      window.__cspViolations.push(`${e.effectiveDirective} blocked ${e.blockedURI || '(inline)'} at ${e.sourceFile}:${e.lineNumber}`);
    });
  });
}

const violations = (page) => page.evaluate(() => window.__cspViolations || []);

async function visit(page, path) {
  await page.goto(path);
  await expect(page.locator('#root')).not.toBeEmpty();
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
  expect(await violations(page), path).toEqual([]);
}

test('security headers are sent with the enforced CSP', async ({ request }) => {
  const res = await request.get('/');
  const headers = res.headers();
  expect(headers['content-security-policy']).toContain("frame-ancestors 'none'");
  expect(headers['content-security-policy']).not.toContain('unsafe-inline');
  expect(headers['x-content-type-options']).toBe('nosniff');
  expect(headers['referrer-policy']).toBe('strict-origin-when-cross-origin');
});

test('anonymous pages and the sign-up bot check run without CSP violations', async ({ page }) => {
  await watchCsp(page);
  for (const path of ['/', '/accessibility', '/no-such-page', '/forgot-password']) await visit(page, path);
  await page.goto('/security.html');                               // static page: its stylesheet is a file now
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  expect(await violations(page)).toEqual([]);

  // Sign-up: ALTCHA loads its stylesheet and solves the proof of work in its worker file.
  await page.goto('/');
  await page.getByRole('banner').getByRole('button', { name: 'Sign up' }).click();
  await expect(page.getByRole('dialog', { name: 'Create your account' })).toBeVisible();
  await expect(page.locator('altcha-widget .altcha[data-state="verified"]')).toBeVisible({ timeout: 20_000 });
  expect(await violations(page)).toEqual([]);
});

test('app pages run without CSP violations', async ({ page }) => {
  test.setTimeout(90_000);
  await watchCsp(page);
  const user = await createUser({ tag: 'csp' });
  const { value, goal } = await seedValueGoalAction(user);
  await logIn(page, user);
  for (const path of ['/app', '/app/values', `/app/values/${value._id}`, `/app/goals/${goal._id}`, '/app/report',
    '/app/report/history', '/app/review', '/app/map', '/settings']) {
    await visit(page, path);
  }
});

// I-13.03: a test page whose policy reports to the API with report-uri (Chromium batches report-to deliveries for up
// to a minute, and doesn't report for pages fulfilled by page.route, so the page comes from a tiny local server).
// Its inline script is blocked and the browser POSTs the violation to the API. Playwright sees the report request but
// not its response, so storage and grouping are covered by backend/test/test_csp_reports.py.
test('violations from a test page are recorded by the API', async ({ page, context }) => {
  const endpoint = `${E2E.api}/api/v1/csp-reports`;
  const server = http.createServer((req, res) => {
    res.writeHead(200, { 'Content-Type': 'text/html', 'Content-Security-Policy': `script-src 'self'; report-uri ${endpoint}` });
    res.end('<!doctype html><title>CSP test</title><script>window.__injected = true</script>');
  });
  await new Promise((resolve) => { server.listen(0, '127.0.0.1', resolve); });
  try {
    const reported = context.waitForEvent('request', { predicate: (req) => req.url() === endpoint, timeout: 15_000 });
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    const request = await reported;
    expect(request.method()).toBe('POST');
    expect(JSON.parse(request.postData())['csp-report']).toMatchObject({ 'effective-directive': 'script-src-elem', 'blocked-uri': 'inline' });
    expect(await page.evaluate(() => window.__injected)).toBeUndefined();
  } finally {
    server.close();
  }
});
