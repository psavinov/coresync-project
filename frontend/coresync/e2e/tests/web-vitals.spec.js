// OB-22: web vitals are sent only with the analytics cookie choice (docs/privacy/business-metrics.md §7). The E2E build
// samples every page view (VITE_WEB_VITALS_SAMPLE_RATE=1 in playwright.config.js), so "nothing sent" means consent.
import { test, expect } from '@playwright/test';

const BEACON = /\/api\/v1\/telemetry\/vitals$/;

async function beaconsOfOneVisit(page, choose) {
  const beacons = [];
  page.on('request', (request) => {
    if (BEACON.test(request.url()) && request.method() === 'POST') beacons.push(request);
  });
  await page.goto('/');
  const notice = page.getByRole('region', { name: 'Cookies and similar storage' });
  if (choose) await notice.getByRole('button', { name: choose }).click();
  await page.mouse.click(5, 5);                   // an interaction, so LCP is final
  await page.waitForTimeout(500);                 // a choice made in the page starts the reporter (dynamic import)
  // Page hidden (tab switch): the library finalises LCP/CLS/INP and the reporter flushes. A real navigation also
  // flushes, but Playwright doesn't see keepalive requests sent while a page unloads.
  await page.evaluate(() => {
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await page.waitForTimeout(1_000);
  return beacons;
}

test('without analytics consent the SPA sends no web vitals', async ({ page }) => {
  expect(await beaconsOfOneVisit(page, 'Reject all')).toHaveLength(0);
});

test('without any choice yet the SPA sends no web vitals', async ({ page }) => {
  expect(await beaconsOfOneVisit(page, null)).toHaveLength(0);
});

test('with analytics consent one beacon carries the section and numbers, no cookie', async ({ page }) => {
  const beacons = await beaconsOfOneVisit(page, 'Accept all');
  expect(beacons.length).toBeGreaterThanOrEqual(1);
  const body = beacons[0].postDataJSON();
  expect(body.route_group).toBe('landing');
  expect(Object.keys(body.metrics).every((name) => ['LCP', 'INP', 'CLS', 'TTFB'].includes(name))).toBe(true);
  expect(await beacons[0].headerValue('cookie')).toBeNull();
  expect((await beacons[0].response()).status()).toBe(204);       // the API accepted it
});
