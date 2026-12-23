import { test } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { expect, persona, logIn, expectNoRawKeys, horizontalOverflow } from '../fx.mjs';

// BI-016: the owner's name in the footer comes from the legal entity config.
const OWNER = JSON.parse(readFileSync(new URL('../../../frontend/coresync/src/legal/entity.json', import.meta.url))).name;

const banner = (page) => page.getByRole('banner');
const cookie = (page) => page.locator('section[aria-labelledby="cookie-title"]');
async function reject(page) {
  const b = cookie(page).getByRole("button", { name: "Reject all" });
  await b.waitFor({ timeout: 4000 }).catch(() => {});
  if (await b.isVisible()) { await b.click(); await expect(cookie(page)).toBeHidden(); }
}

test('PUB-001 · Landing page loads', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Welcome to CoreSync' })).toBeVisible();
  await expect(page.getByText('Set goals that match what matters to you, and follow through.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Get started' }).or(page.getByRole('link', { name: 'Get started' })).first()).toBeVisible();
  expect(await horizontalOverflow(page)).toEqual([]);
  expect(errors).toEqual([]);
});

test('PUB-002 · Get started opens sign-up', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await page.getByRole('main').getByRole('button', { name: 'Get started' }).or(page.getByRole('main').getByRole('link', { name: 'Get started' })).first().click();
  await expect(page.getByRole('dialog', { name: 'Create your account' })).toBeVisible();
});

test('PUB-003 · Header About scrolls to About', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await banner(page).getByRole('button', { name: 'About', exact: true }).click();
  const h = page.getByRole('heading', { name: 'Live by what matters most' });
  await expect(h).toBeInViewport();
  await expect(banner(page).getByRole('button', { name: 'About', exact: true })).toHaveAttribute('aria-current', /.+/);
});

test('PUB-004 · Header Contact scrolls to Contact', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await banner(page).getByRole('button', { name: 'Contact', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Contact', exact: true })).toBeInViewport();
  await expect(page.getByText('Questions, ideas or feedback? Get in touch!')).toBeVisible();
  // social links come from REACT_APP_SOCIAL_* (unset in the E2E build)
});

test('PUB-005 · Home returns to top', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await banner(page).getByRole('button', { name: 'Home', exact: true }).click();
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeLessThan(5);
});

test('PUB-006 · Header links work from other pages', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await page.getByRole('contentinfo').getByRole('link', { name: 'Help', exact: true }).click();
  await expect(page).toHaveURL(/help/);
  await banner(page).getByRole('button', { name: 'About', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Live by what matters most' })).toBeInViewport();
});

test('PUB-007 · Google Maps not loaded without consent', async ({ page }) => {
  const google = [];
  page.on('request', (r) => /google\.com\/maps|maps\.google|googleapis/.test(r.url()) && google.push(r.url()));
  await page.goto('/');
  await reject(page);
  await banner(page).getByRole('button', { name: 'Contact', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Load the map' })).toBeVisible();
  await expect(page.getByRole('link', { name: /Open in Google Maps/ })).toBeVisible();
  await expect(page.getByText(/IP address/)).toBeVisible();
  expect(google).toEqual([]);
});

test('PUB-008 · Load the map on request, remembered', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await banner(page).getByRole('button', { name: 'Contact', exact: true }).click();
  await page.getByRole('button', { name: 'Load the map' }).click();
  await expect(page.locator('iframe[src*="google"]')).toBeAttached();
  await page.reload();
  await expect(page.locator('iframe[src*="google"]')).toBeAttached();
});

test('PUB-009 · Footer links', async ({ page }) => {
  const links = { Help: /Help/, 'What’s new': /What.s new/, Accessibility: /Accessibility/, Security: /Security/, 'Privacy policy': /Privacy/, 'Terms of service': /Terms/, 'Cookie notice': /Cookie/ };
  await page.goto('/');
  await reject(page);
  await expect(page.getByRole('contentinfo')).toContainText(`© ${new Date().getFullYear()} ${OWNER}`);
  for (const [name, h] of Object.entries(links)) {
    await page.goto('/');
    await page.getByRole('contentinfo').getByRole('link', { name, exact: true }).click();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(h);
  }
});

test('PUB-010b · Footer items share one style and the page inset (B-065)', async ({ page }) => {
  for (const width of [1280, 375]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('/');
    const nav = page.getByRole('navigation', { name: 'Footer' });
    const look = (el) => el.evaluate((e) => { const s = getComputedStyle(e); return [s.fontSize, s.textDecorationLine, s.color].join(' '); });
    const link = nav.getByRole('link', { name: 'Help' });
    expect(await look(nav.getByRole('button', { name: 'Cookie settings' })), `width ${width}`).toBe(await look(link));
    const x = (await link.boundingBox()).x;
    expect(x, `first footer link inset at ${width}px`).toBeGreaterThanOrEqual(width >= 1200 ? 60 : 12);
  }
});

test('PUB-010 · Cookie banner on first visit', async ({ page }) => {
  await page.goto('/');
  const c = cookie(page);
  await expect(c).toContainText('Cookies and similar storage');
  const btns = ['Reject all', 'Accept all', 'Choose'].map((n) => c.getByRole('button', { name: n }));
  const boxes = [];
  for (const b of btns) { await expect(b).toBeVisible(); boxes.push(await b.boundingBox()); }
  const heights = boxes.map((b) => Math.round(b.height));
  expect(new Set(heights).size, `buttons equal height: ${heights}`).toBe(1);
  const classes = await Promise.all(btns.map((b) => b.getAttribute('class')));
  expect(new Set(classes).size, `buttons equal weight: ${classes.join(' | ')}`).toBe(1);
  await expect(c.getByRole('link', { name: 'Cookie notice' })).toBeVisible();
  await banner(page).getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('dialog', { name: 'Log in to CoreSync' })).toBeVisible();
});

test('PUB-011 · Reject all keeps optional off', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await expect(cookie(page)).toBeHidden();
  await page.getByRole('contentinfo').getByRole('button', { name: 'Cookie settings' }).or(page.getByRole('contentinfo').getByRole('link', { name: 'Cookie settings' })).first().click();
  const d = page.getByRole('dialog');
  await expect(d).toBeVisible();
  await expect(d.getByRole('switch', { name: /Statistics/ }).or(d.getByRole('checkbox', { name: /Statistics/ })).first()).not.toBeChecked();
  await expect(d.getByRole('switch', { name: /External media/ }).or(d.getByRole('checkbox', { name: /External media/ })).first()).not.toBeChecked();
  const nec = d.getByRole('switch', { name: /Strictly necessary/ }).or(d.getByRole('checkbox', { name: /Strictly necessary/ })).first();
  await expect(nec).toBeChecked();
  await expect(nec).toBeDisabled();
});

test('PUB-012 · Choose lets you pick categories', async ({ page }) => {
  await page.goto('/');
  await cookie(page).getByRole('button', { name: 'Choose' }).click();
  const scope = page.getByRole('dialog').or(cookie(page)).first();
  await scope.getByRole('switch', { name: /External media/ }).or(scope.getByRole('checkbox', { name: /External media/ })).first().check();
  await scope.getByRole('button', { name: 'Save choice' }).click();
  await expect(cookie(page)).toBeHidden();
  await page.getByRole('contentinfo').getByRole('button', { name: 'Cookie settings' }).or(page.getByRole('contentinfo').getByRole('link', { name: 'Cookie settings' })).first().click();
  const d = page.getByRole('dialog');
  await expect(d.getByRole('switch', { name: /External media/ }).or(d.getByRole('checkbox', { name: /External media/ })).first()).toBeChecked();
  await expect(d.getByRole('switch', { name: /Statistics/ }).or(d.getByRole('checkbox', { name: /Statistics/ })).first()).not.toBeChecked();
});

test('PUB-013 · Cookie settings closes on Escape, focus returns', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  const trigger = page.getByRole('contentinfo').getByRole('button', { name: 'Cookie settings' }).or(page.getByRole('contentinfo').getByRole('link', { name: 'Cookie settings' })).first();
  await trigger.click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(trigger).toBeFocused();
});

test('PUB-014 · Banner never covers dialog buttons', async ({ page }) => {
  await page.goto('/');
  await banner(page).getByRole('button', { name: 'Log in' }).click();
  const d = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await d.getByLabel('Email').click({ trial: true });
  await d.getByRole('button', { name: 'Log in' }).click({ trial: true });
});

test('PUB-015 · Legal pages show a version, translated', async ({ page }) => {
  for (const name of ['Privacy policy', 'Terms of service', 'Cookie notice']) {
    await page.goto('/');
    await reject(page);
    await page.getByRole('contentinfo').getByRole('link', { name, exact: true }).click();
    await expect(page.getByText(/Version\b/).first()).toBeVisible();
  }
});

test('PUB-016 · Accessibility statement', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await page.getByRole('contentinfo').getByRole('link', { name: 'Accessibility', exact: true }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Accessibility statement' })).toBeVisible();
  await expect(page.getByText(/Last reviewed/)).toBeVisible();
  for (const h of ['Our commitment', 'What we do', 'Known limitations', 'Tell us about a problem']) await expect(page.getByRole('heading', { name: h })).toBeVisible();
  await expect(page.getByRole('link', { name: /@/ }).first()).toBeVisible();
});

test('PUB-017 · Help center home', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await page.getByRole('contentinfo').getByRole('link', { name: 'Help', exact: true }).click();
  const main = page.getByRole('main');
  for (const t of ['Values', 'Goals', 'Targets', 'Actions', 'Plans', 'FAQ', 'Staying safe in the community']) await expect(main.getByRole('link', { name: new RegExp(t, 'i') }).first()).toBeVisible();
  await expect(main.getByRole('link', { name: /score/i }).first()).toBeVisible();
});

test('PUB-018 · Help article opens, breadcrumb back', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await page.getByRole('contentinfo').getByRole('link', { name: 'Help', exact: true }).click();
  await page.getByRole('main').getByRole('link', { name: /^Plans/ }).first().click();
  const main = page.getByRole('main');
  for (const p of ['Free', 'Premium']) await expect(main).toContainText(p);
  await page.getByRole('navigation', { name: 'Help center' }).getByRole('link', { name: 'Help center' }).click();
  await expect(page).toHaveURL(/\/help\/?$/);
});

test('PUB-019 · What\'s new', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await page.getByRole('contentinfo').getByRole('link', { name: 'What’s new', exact: true }).click();
  await expect(page.getByRole('main').getByRole('heading', { level: 2 }).first()).toBeVisible();   // lazy route
  const times = await page.getByRole('main').getByRole('heading', { level: 2 }).evaluateAll((hs) => hs.map((h) => (h.textContent.match(/\d{4}-\d\d-\d\d/) || [''])[0]));
  expect(times.length).toBeGreaterThan(1);
  expect([...times].sort().reverse()).toEqual(times);
});

test('PUB-020 · 404', async ({ page }) => {
  await page.goto('/this-does-not-exist');
  await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible();
  await page.getByRole('link', { name: 'Go to the home page' }).click();
  await expect(page).toHaveURL(/:3100\/$/);
});

test('PUB-021 · Language switcher on public pages', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  for (const [label, hello] of [['Русский', /Добро пожаловать/], ['Español', /Bienvenid/], ['English', /Welcome to CoreSync/]]) {
    await banner(page).getByRole('button', { name: /^(Language|Idioma|Язык)/ }).click();
    await page.getByRole('menuitemradio', { name: label }).click();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(hello);
    await expectNoRawKeys(page);
  }
});

test('PUB-022 · Theme switcher', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  const bg = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  const themeBtn = banner(page).getByRole('button', { name: /theme/i }).first();
  await themeBtn.click();
  await page.getByRole('menuitemradio', { name: 'Dark' }).or(page.getByRole('menuitem', { name: 'Dark' })).or(page.getByRole('option', { name: 'Dark' })).first().click();
  const dark = await bg();
  await themeBtn.click();
  await page.getByRole('menuitemradio', { name: 'Light' }).or(page.getByRole('menuitem', { name: 'Light' })).or(page.getByRole('option', { name: 'Light' })).first().click();
  const light = await bg();
  expect(dark).not.toEqual(light);
});

test('PUB-023 · Signed-in visitor sees Keep improving', async ({ page }) => {
  const u = await persona();
  await logIn(page, u);
  await page.goto('/');
  const btn = page.getByRole('main').getByRole('link', { name: 'Keep improving' }).or(page.getByRole('main').getByRole('button', { name: 'Keep improving' })).first();
  await expect(btn).toBeVisible();
  await btn.click();
  await expect(page).toHaveURL(/\/app/);
});

test('PUB-024 · App pages require login', async ({ page }) => {
  await page.goto('/app/values');
  await expect(page.getByRole('dialog', { name: 'Log in to CoreSync' })).toBeVisible();
  expect(new URL(page.url()).pathname).toBe('/');
});

test('PUB-025 · /?login=1 opens login', async ({ page }) => {
  await page.goto('/?login=1');
  await expect(page.getByRole('dialog', { name: 'Log in to CoreSync' })).toBeVisible();
  await expect(page).toHaveURL('http://localhost:3100/');
});

test('PUB-026 · Header Pricing', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  const names = await banner(page).getByRole('navigation', { name: 'Main' }).getByRole('button').allTextContents();
  expect(names.map((n) => n.trim()).filter((n) => ['Home', 'About', 'Pricing', 'Contact'].includes(n))).toEqual(['Home', 'About', 'Pricing', 'Contact']);
  await banner(page).getByRole('button', { name: 'Pricing', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Pricing', exact: true })).toBeInViewport();
  const y = async (n) => (await page.getByRole('heading', { name: n, exact: true }).boundingBox()).y;
  const [a, p, c] = [await y('Live by what matters most'), await y('Pricing'), await y('Contact')];
  expect(a < p && p < c).toBe(true);
});

test('PUB-027 · Pricing two cards', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  await banner(page).getByRole('button', { name: 'Pricing', exact: true }).click();
  const sec = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Pricing', exact: true }) }).first();
  for (const t of [/Free/, /€0/, /Premium/, /€7\.99/, /Prices include VAT where it applies\./]) await expect(sec).toContainText(t);
  await expect(sec.getByText('Coming soon!')).toHaveCount(1);   // beta: BIL-091
  await expect(sec).not.toContainText(/Advanced|Webhook/);   // I-07.15
  const cards = sec.getByRole('listitem').filter({ hasText: /\/ month/ });
  const boxes = await sec.locator(':scope h3').evaluateAll((hs) => hs.map((h) => h.getBoundingClientRect().top));
  expect(new Set(boxes.map(Math.round)).size, 'cards side by side').toBeLessThanOrEqual(1);
});

test('PUB-029 · Pricing in Spanish and Russian', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  for (const [label, title, price, per] of [['Español', 'Precios', '7,99 €', '/ mes'], ['Русский', 'Тарифы', '7,99 €', '/ месяц']]) {
    await banner(page).getByRole('button', { name: /^(Language|Idioma|Язык)/ }).click();
    await page.getByRole('menuitemradio', { name: label }).click();
    await expect(banner(page).getByRole('button', { name: title })).toBeVisible();
    await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible();
    const sec = page.locator('section').filter({ has: page.getByRole('heading', { name: title, exact: true }) }).first();
    await expect(sec).toContainText(price);
    await expect(sec).toContainText(per);
  }
});

// ---------------- DS-17 landing ----------------
test('PUB-030 · Hero Log in opens the login dialog; both hero buttons above the fold on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 667 });
  await page.goto('/');
  await reject(page);
  const hero = page.getByRole('main');
  await expect(hero.getByRole('button', { name: 'Get started' }).or(hero.getByRole('link', { name: 'Get started' })).first()).toBeInViewport();
  const login = hero.getByRole('button', { name: 'Log in' }).or(hero.getByRole('link', { name: 'Log in' })).first();
  await expect(login).toBeInViewport();
  await login.click();
  await expect(page.getByRole('dialog', { name: 'Log in to CoreSync' })).toBeVisible();
});

test('PUB-031 · How it works in three steps', async ({ page }) => {
  await page.goto('/');
  await reject(page);
  const about = page.getByRole('region', { name: 'Live by what matters most' });
  for (const s of ['Name your values', 'Set goals that serve them', 'Act a little every day', 'See where your effort goes']) {
    await expect(about.getByText(s).first()).toBeVisible();
  }
  await expect(about.getByRole('listitem')).toHaveCount(3);
  await page.setViewportSize({ width: 375, height: 800 });
  await page.reload();   // load at phone width: a resize would catch the entrance animation mid-way
  await page.locator('#about').scrollIntoViewIfNeeded();
  await page.waitForTimeout(1000);
  expect(await horizontalOverflow(page)).toEqual([]);
});

test('PUB-032 · Top bar over the hero photo, light and dark (B-095)', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  const header = page.locator('#header');
  const look = () => header.evaluate((el) => { const cs = getComputedStyle(el); return { bg: cs.backgroundColor, img: cs.backgroundImage, fg: cs.color }; });
  for (const scheme of ['light', 'dark']) {
    await page.emulateMedia({ colorScheme: scheme });
    await page.goto('/');
    await expect(header).toBeVisible();
    await expect.poll(async () => (await look()).bg).toBe('rgba(0, 0, 0, 0)');      // no solid band over the photo
    const over = await look();
    if (scheme === 'light') {
      expect(over.img).toContain('gradient');                                      // the soft fade behind dark text
      expect(over.fg).not.toBe('rgb(255, 255, 255)');
    } else {
      expect(over.fg).toBe('rgb(255, 255, 255)');
    }
    await page.mouse.wheel(0, 1500);
    await expect.poll(async () => (await look()).bg).not.toBe('rgba(0, 0, 0, 0)');   // solid once past the photo
  }
});

test('PUB-033 · Footer: open-source licences', async ({ page }) => {
  await page.goto('/');
  const link = page.getByRole('contentinfo').getByRole('link', { name: 'Open-source licences' });
  await expect(link).toHaveAttribute('href', '/third-party-notices.txt');
  const res = await page.request.get('/third-party-notices.txt');
  expect(res.ok()).toBe(true);
  const text = await res.text();
  expect(text).toContain('CoreSync: third-party software');
  expect(text).toMatch(/^react-dom \S+: MIT$/m);
});
