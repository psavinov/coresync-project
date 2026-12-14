// B-096: the top-level tabs Today, Values and Community centre their page header over the content; Report keeps its
// start-aligned header. Measured, not screenshotted: Today and Community aren't in the baselines (`screens`), and the
// Community section is behind the `social` rollout flag, switched on here through the entitlements response.
import { test, expect } from '@playwright/test';
import { settled, signedInAs } from './screens.js';

// eslint-disable-next-line no-empty-pattern -- Playwright needs the fixtures argument destructured
test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.metadata.lang !== 'en' || testInfo.project.metadata.theme !== 'light',
    'alignment is the same in every language and theme');
});

test('page headers: centred on Today, Values and Community; start-aligned on Report', async ({ page }, testInfo) => {
  await page.route('**/entitlements*', async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    await route.fulfill({ response, json: { ...body, flags: { ...(body.flags || {}), social: true } } });
  });
  await signedInAs(page, 'en', `headers-${testInfo.project.name}`, { verified: true, theme: 'light' });
  for (const [path, centred] of [['/app', true], ['/app/values', true], ['/app/community', true], ['/app/report', false]]) {
    await page.goto(path);
    await settled(page);
    expect(new URL(page.url()).pathname).toBe(path);
    const m = await page.evaluate(() => {
      const h1 = document.querySelector('h1');
      const box = h1.closest('header').parentElement.getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(h1);
      const text = range.getBoundingClientRect();
      return { title: text.left + text.width / 2, content: box.left + box.width / 2, start: text.left - box.left };
    });
    if (centred) {
      expect(Math.abs(m.title - m.content), `${path}: title centred (${testInfo.project.name})`).toBeLessThanOrEqual(2);
    } else {
      expect(m.start, `${path}: title at the start (${testInfo.project.name})`).toBeLessThan(40);
    }
  }
});
