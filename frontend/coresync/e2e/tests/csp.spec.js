// The SPA works under the enforced CSP (I-13.02): `vite preview` sends the same headers as the nginx image
// (src/security/headers.js). Every page records `securitypolicyviolation` events; any violation fails the test.
import { test, expect } from '@playwright/test';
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
