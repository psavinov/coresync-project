// I-01.19: no horizontal overflow at 375 px in the longest languages (en-XA pseudo, ru, es). Every screen is
// saved as a screenshot (e2e/.results-visual/<test>/<screen>.png, also in the HTML report) for a by-eye look.
import { test, expect } from '@playwright/test';
import { appScreens, settled, signedInAs, useDeviceLanguage } from './screens.js';

/** Visible elements whose box sticks out past the viewport's right edge, unless an ancestor clips or scrolls them. */
async function overflowing(page) {
  return page.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const clipped = (el) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const { overflowX } = getComputedStyle(p);
        if (overflowX !== 'visible') return true;
      }
      return false;
    };
    const out = [];
    for (const el of document.body.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') continue;
      if (r.right > vw + 1 && !clipped(el)) {
        out.push(`${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}.${[...el.classList].slice(0, 2).join('.')} `
          + `right=${Math.round(r.right)} "${(el.textContent || '').trim().slice(0, 40)}"`);
      }
    }
    // Text that runs past the edge without its box doing so (an unbreakable word in a narrow column).
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!node.textContent.trim() || clipped(node.parentElement) || node.parentElement.closest('script,style,noscript')) continue;
      range.selectNodeContents(node);
      if ([...range.getClientRects()].some((r) => r.right > vw + 1)) {
        out.push(`text in ${node.parentElement.tagName.toLowerCase()}: "${node.textContent.trim().slice(0, 40)}"`);
      }
    }
    return { scroll: document.documentElement.scrollWidth, vw, elements: out.slice(0, 10) };
  });
}

async function check(page, testInfo, name) {
  const path = testInfo.outputPath(`${name}.png`);
  await page.screenshot({ path, fullPage: true });
  await testInfo.attach(name, { path, contentType: 'image/png' });
  const result = await overflowing(page);
  expect.soft(result.elements, `${name}: elements past the right edge`).toEqual([]);
  expect.soft(result.scroll, `${name}: page scrolls sideways`).toBeLessThanOrEqual(result.vw);
}

test.beforeEach(({}, testInfo) => {
  const { lang, width, theme } = testInfo.project.metadata;
  test.skip(width !== 375 || lang === 'en' || theme !== 'light', 'layout walk: 375 px, long languages, light theme only');
});

test('anonymous pages', async ({ page }, testInfo) => {
  await useDeviceLanguage(page, testInfo.project.metadata.lang);
  for (const [name, path] of [['landing', '/'], ['accessibility', '/accessibility'], ['forgot-password', '/forgot-password']]) {
    await page.goto(path);
    await expect(page.locator('#root')).not.toBeEmpty();
    await page.evaluate(() => document.fonts.ready);
    await check(page, testInfo, name);
  }
});

test('app screens', async ({ page }, testInfo) => {
  const { lang } = testInfo.project.metadata;
  const seeded = await signedInAs(page, lang, `layout-${lang}`);
  for (const [name, path] of appScreens(seeded)) {
    await page.goto(path);
    await settled(page);
    await check(page, testInfo, name);
  }
  // The goal editor (drawer/sheet) open on the goal page.
  await page.goto(`/app/goals/${seeded.goal._id}?edit=targets`);
  await settled(page);
  await check(page, testInfo, 'goal-editor');
});

// DS-21: every tip (the gallery's Hints section) in the long languages at 375 px.
test('tips', async ({ page }, testInfo) => {
  await useDeviceLanguage(page, testInfo.project.metadata.lang);
  await page.goto('/dev/design');
  const section = page.locator('[data-gallery-section="hints"]');
  await expect(section.getByRole('note')).toHaveCount(6);
  await page.evaluate(() => document.fonts.ready);
  const out = await section.evaluate((root) => {
    const vw = document.documentElement.clientWidth;
    return [...root.querySelectorAll('*')].filter((el) => el.getBoundingClientRect().right > vw + 1)
      .map((el) => `${el.tagName.toLowerCase()} "${(el.textContent || '').trim().slice(0, 40)}"`);
  });
  await section.screenshot({ path: testInfo.outputPath('tips.png') });
  expect(out, 'tips: elements past the right edge').toEqual([]);
});

// DS-24: WCAG 1.4.10 reflow at 320 px and 200 % zoom of a 1280 × 900 window (= 640 × 450 CSS px) on the core screens,
// in the longest language (en-XA) only.
test('reflow 320 px and 200 % zoom', async ({ page }, testInfo) => {
  test.skip(testInfo.project.metadata.lang !== 'en-XA', 'once, in the longest language');
  const seeded = await signedInAs(page, 'en-XA', 'reflow');
  const core = appScreens(seeded).filter(([name]) => ['today', 'values', 'goal', 'report'].includes(name));
  for (const [label, size] of [['320', { width: 320, height: 640 }], ['zoom200', { width: 640, height: 450 }]]) {
    await page.setViewportSize(size);
    for (const [name, path] of core) {
      await page.goto(path);
      await settled(page);
      await check(page, testInfo, `${label}-${name}`);
    }
  }
});
