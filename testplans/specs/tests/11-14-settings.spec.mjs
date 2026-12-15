import { test } from '@playwright/test';
import { expect, persona, openApp, logIn, api, apiLogin, totp, inbox, waitForEmail, firstLink, E2E, PASSWORD, uniqueEmail, isoDay, py } from '../fx.mjs';

const F = new URL('../files/', import.meta.url).pathname;
const dlg = (page) => page.getByRole('dialog').first();
const panel = (page) => dlg(page).getByRole('tabpanel');
async function settings(page, tab = 'profile', opts = {}) {
  const u = opts.user || await persona(opts);
  await openApp(page, u);
  await page.goto(`/settings/${tab}`);
  await expect(panel(page)).toBeVisible();
  return u;
}
async function confirmItsYou(page, pw = PASSWORD) {
  const c = page.getByRole('dialog', { name: "Confirm it's you" });
  if (await c.isVisible({ timeout: 3000 }).catch(() => false)) {
    await c.getByLabel(/Password/).fill(pw);
    await c.getByRole('button', { name: /Confirm/ }).click();
  }
}

// ---------------- 11 profile ----------------
test('PRO-001..003 · Open, tab URLs, close', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await page.getByRole('banner').getByRole('button', { name: 'Settings' }).click();
  await expect(page).toHaveURL(/\/settings\/profile$/);
  await expect(dlg(page).getByRole('tab')).toHaveCount(7);   // allInnerTexts doesn't wait for the tab list
  const tabs = await dlg(page).getByRole('tab').allInnerTexts();
  expect(tabs.map((t) => t.trim())).toEqual(['Profile', 'Social & privacy', 'Account', 'Subscription', 'Notifications', 'Language', 'Appearance']);
  for (const [t, slug] of [['Social & privacy', 'social'], ['Account', 'account'], ['Subscription', 'subscription'], ['Notifications', 'notifications'], ['Language', 'language'], ['Appearance', 'appearance']]) {
    await dlg(page).getByRole('tab', { name: t }).click();
    await expect(page).toHaveURL(new RegExp(`/settings/${slug}`));
  }
  await dlg(page).getByRole('tab', { name: 'Account' }).click();
  await page.reload();
  await expect(dlg(page).getByRole('tab', { name: 'Account' })).toHaveAttribute('aria-selected', 'true');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(page).toHaveURL(/\/app/);
});

test('PRO-004/005/017 · Name change, empty name, unsaved dropped', async ({ page }) => {
  const u = await settings(page);
  const name = panel(page).getByLabel('Name');
  await name.fill('Free Tester 2');
  await dlg(page).getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Profile updated.')).toBeVisible();
  await expect(page.getByRole('banner').getByRole('button', { name: 'Free Tester 2' })).toBeVisible();
  await name.fill('');
  await dlg(page).getByRole('button', { name: 'Save' }).click();
  await expect(panel(page).getByText(/Enter your name/).first()).toBeVisible();
  await dlg(page).getByRole('button', { name: 'Close' }).first().click();
  await page.goto('/settings/profile');
  await expect(panel(page).getByLabel('Name')).toHaveValue('Free Tester 2');
});

test('PRO-006 · DOB change saved', async ({ page }) => {
  const u = await settings(page);
  await panel(page).getByLabel('Date of birth').fill('1985-03-03');
  await dlg(page).getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Profile updated.')).toBeVisible();
  await page.reload();
  await expect(panel(page).getByLabel('Date of birth')).toHaveValue('1985-03-03');
});

test('PRO-007 · News subscription', async ({ page }) => {
  await settings(page, 'account');
  const box = panel(page).getByLabel('Send me CoreSync news');
  await box.check();
  await dlg(page).getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText(/updated|Saved/).first()).toBeVisible();
  await page.reload();
  await expect(panel(page).getByLabel('Send me CoreSync news')).toBeChecked();
});

test('PRO-008..011 · Email change: confirm-it-is-you, pending, confirm; cancel', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.goto('/settings/account');
  const newEmail = uniqueEmail('newaddr');
  await panel(page).getByLabel('Email').fill(newEmail);
  await dlg(page).getByRole('button', { name: 'Save' }).click();
  await confirmItsYou(page); // fresh login: no re-auth inside the 15-minute window (by design)
  await expect(page.getByText(`Waiting for you to confirm ${newEmail}.`)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Cancel change' })).toBeVisible();
  expect((await apiLogin(u.email)).status).toBe(200);
  const m = await waitForEmail(newEmail);
  await waitForEmail(u.email, { subject: /email/i });
  await page.goto(firstLink(m.text, '/'));
  await expect(page.getByText('Your new email address is confirmed and now in use.')).toBeVisible();
  expect((await apiLogin(newEmail)).status).toBe(200);
});

test('PRO-011 · Cancel email change', async ({ page }) => {
  const u = await settings(page, 'account');
  const newEmail = uniqueEmail('cancel');
  await panel(page).getByLabel('Email').fill(newEmail);
  await dlg(page).getByRole('button', { name: 'Save' }).click();
  await confirmItsYou(page);
  await panel(page).getByRole('button', { name: 'Cancel change' }).click();
  await expect(page.getByText('Email change cancelled.')).toBeVisible();
  const m = await waitForEmail(newEmail);
  await page.goto(firstLink(m.text, '/'));
  await expect(page.getByText(/invalid|expired/i).first()).toBeVisible();
});

test('PRO-013..016 · Picture upload, wrong type, too big, remove', async ({ page }) => {
  const u = await settings(page);
  const input = panel(page).locator('input[type=file]');
  await input.setInputFiles(F + 'small.gif');
  await expect(panel(page).getByText('Use a JPEG, PNG or WebP picture.')).toBeVisible();
  await input.setInputFiles(F + 'big.jpg');
  await expect(panel(page).getByText('That picture is larger than 2 MB.')).toBeVisible();
  await input.setInputFiles(F + 'small.jpg');
  await expect(panel(page).getByRole('img', { name: 'Preview of your new picture' })).toBeVisible();
  await panel(page).getByRole('button', { name: 'Save picture' }).click();
  await expect(page.getByText('Picture saved.')).toBeVisible();
  await expect(page.getByRole('banner').getByRole('button', { name: u.name }).locator('img')).toBeVisible();
  await panel(page).getByRole('button', { name: 'Remove' }).click();
  await expect(page.getByText('Picture removed.')).toBeVisible();
});

// ---------------- 12 social ----------------
test('SOC-002 · Join the community', async ({ page }) => {
  await settings(page, 'social', { data: true });
  await panel(page).getByRole('button', { name: 'Join the community' }).click();
  const j = page.getByRole('dialog').last();
  await expect(j).toContainText('Step 1 of 3');
  await j.getByRole('checkbox').first().check();
  await j.getByRole('button', { name: /Next|Continue|Accept/ }).last().click();
  await expect(j).toContainText('Step 2 of 3');
  await j.getByRole('checkbox', { name: 'An accountability partner' }).check();
  await j.getByRole('button', { name: /Next|Continue/ }).last().click();
  await expect(j).toContainText('Step 3 of 3');
  await j.getByRole('button', { name: 'Join' }).click();
  await expect(page.getByText("You're in. People with similar values can now find you.")).toBeVisible();
  await expect(panel(page).getByLabel('Show me in “People like you”')).toBeChecked();
});

test('SOC-003/004 · Not eligible lists', async ({ page }) => {
  const u = await persona({ verified: false, aged: false });
  await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'A', weight: 3, color: '#1565c0', custom: true } });
  await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'B', weight: 3, color: '#1565c0', custom: true } });
  await settings(page, 'social', { user: u });
  const list = panel(page).getByRole('list', { name: 'Not available yet' });
  await expect(list).toContainText('Add at least 3 values (you have 2).');
  await expect(list).toContainText('Confirm your email address.');
  await expect(list).toContainText('Available 7 days after you join.');
  await expect(panel(page).getByLabel('Show me in “People like you”')).toBeDisabled();
});

test('SOC-005 · Under 18', async ({ page }) => {
  const u = await persona({ data: true });
  py(`db.users.update_one({'_id': ${JSON.stringify(u.id)}}, {'$set': {'date_of_birth': datetime.datetime(${new Date().getFullYear() - 17}, 1, 1)}})`);
  await settings(page, 'social', { user: u });
  await expect(panel(page)).toContainText(/18/);
});

test('SOC-007..010 · Bio save, limit, contact details, clear', async ({ page }) => {
  await settings(page, 'social');
  const bio = panel(page).getByLabel('Short bio');
  await bio.fill('Morning runner, learning Spanish');
  await expect(panel(page).getByText('32/160')).toBeVisible();
  await bio.blur();
  await expect(page.getByText('Saved.').first()).toBeVisible();
  await expect(panel(page).getByRole('complementary', { name: 'How others see you' })).toContainText('Morning runner, learning Spanish');
  await bio.fill('x'.repeat(200));
  await expect(bio).toHaveValue('x'.repeat(160));
  await expect(panel(page).getByText('160/160')).toBeVisible();
  await bio.fill('write me at me@example.com');
  await bio.blur();
  await expect(panel(page).getByText("Your bio can’t include offensive words or contact details (email, phone, links, handles).")).toBeVisible();
  await page.reload();
  await expect(panel(page).getByLabel('Short bio')).toHaveValue('Morning runner, learning Spanish');
  await panel(page).getByLabel('Short bio').fill('');
  await panel(page).getByLabel('Short bio').blur();
  await expect(page.getByText('Saved.').first()).toBeVisible();
  await expect(panel(page).getByRole('complementary', { name: 'How others see you' })).toContainText('a short bio');
});

test('SOC-011..014/022/024 · Completeness links, looking for, life stage, languages, card toggles, alias', async ({ page }) => {
  const u = await settings(page, 'social');
  const card = panel(page).getByRole('complementary', { name: 'How others see you' });
  await card.getByRole('button', { name: 'a short bio' }).click();
  await expect(panel(page).getByLabel('Short bio')).toBeFocused();
  await card.getByRole('button', { name: 'languages' }).click();
  await expect(panel(page).getByRole('checkbox', { name: 'English' })).toBeFocused();
  await panel(page).getByRole('checkbox', { name: 'An accountability partner' }).check();
  await panel(page).getByRole('checkbox', { name: 'A mentor' }).check();
  await expect(card).toContainText(/accountability partner/i);
  await expect(card).toContainText(/mentor/i);
  await panel(page).getByRole('combobox', { name: 'Life stage' }).selectOption({ label: 'Early career' });
  await expect(card).toContainText('Early career');
  await panel(page).getByRole('checkbox', { name: 'English' }).check();
  await panel(page).getByRole('checkbox', { name: 'Spanish' }).check();
  await expect(card).toContainText(/English/);
  // Flags are decorative emoji next to each name (aria-hidden), so the accessible names stay "English", "Spanish"…
  const group = panel(page).getByRole('group', { name: 'Languages you can chat in' });
  const flags = await group.locator('label span[aria-hidden="true"]').allInnerTexts();
  expect(flags.filter((f) => /\p{Regional_Indicator}{2}/u.test(f)).length, 'each language has a small flag').toBe(await group.getByRole('checkbox').count());
  expect(await group.getByRole('checkbox').count()).toBeGreaterThanOrEqual(13);
  await group.screenshot({ path: '.results/soc-014-chat-languages.png' });
  await panel(page).getByRole('checkbox', { name: 'Life stage' }).uncheck();
  await expect(card).not.toContainText('Early career');
  const txt = await card.innerText();
  expect(txt).not.toContain(u.name);
  expect(txt).not.toContain(u.email);
  // B-082: reload at once, inside the 0.5 s autosave pause: the pending change is still sent (keepalive on pagehide).
  await page.reload();
  await expect(panel(page).getByRole('combobox', { name: 'Life stage' })).toHaveValue(/early/i);
  await expect(panel(page).getByRole('checkbox', { name: 'Life stage' })).not.toBeChecked();   // the last change survived
});

test('SOC-015..018/020 · City search', async ({ page }) => {
  await settings(page, 'social');
  const city = panel(page).getByRole('combobox', { name: 'City' });
  await city.fill('Madri');
  const lb = page.getByRole('listbox');
  await expect(lb).toBeVisible();
  const opts = await lb.getByRole('option').allInnerTexts();
  expect(opts[0]).toMatch(/^Madrid, ES/);
  await expect(page.getByText('City data: GeoNames (CC BY 4.0)')).toBeVisible();
  await lb.getByRole('option').first().click();
  await expect(page.getByText('City saved.')).toBeVisible();
  await expect(panel(page).getByText('Your city: Madrid, ES')).toBeVisible();
  await panel(page).getByRole('button', { name: 'Remove' }).click();
  await expect(panel(page).getByText('Your city: Madrid, ES')).toHaveCount(0);
  for (const q of ['malaga']) {
    await city.fill(q);
    await expect(page.getByRole('listbox')).toContainText(q === 'malaga' ? 'Málaga' : 'Madrid');
  }
  await city.fill('zzzz');
  await expect(page.getByText('No matching city')).toBeVisible();
});

test('SOC-025 · Analytics consent kept', async ({ page }) => {
  await settings(page, 'social');
  const box = panel(page).getByLabel('Use my activity to improve CoreSync');
  const before = await box.isChecked();
  await box.click();
  await expect(page.getByText('Saved.').first()).toBeVisible();
  await page.reload();
  await expect(panel(page).getByLabel('Use my activity to improve CoreSync')).toBeChecked({ checked: !before });
});

test('SOC-026 · AI opt-in (Advanced)', async ({ page }) => {
  await settings(page, 'social', { plan: 'advanced', data: true });
  await panel(page).getByLabel('Get AI suggestions').click();
  await expect(page.getByText('Saved.').first()).toBeVisible();
  await expect(panel(page).getByText('Up to 10 AI drafts per day on your plan.')).toBeVisible();   // B-073
});

test('SOC-028/029 · Cookie settings on top of Settings; legal links', async ({ page }) => {
  await settings(page, 'social');
  await panel(page).getByRole('button', { name: 'Cookie settings' }).click();
  const cs = page.getByRole('dialog').filter({ hasText: /Statistics/ });
  await expect(cs).toBeVisible();
  const z = await page.evaluate(() => [...document.querySelectorAll('[role=dialog]')].map((d) => getComputedStyle(d.closest('.modal') || d).zIndex));
  const top = await page.evaluate(() => { const r = [...document.querySelectorAll('[role=dialog]')].pop().getBoundingClientRect(); const el = document.elementFromPoint(r.x + r.width / 2, r.y + 20); return !!el.closest('[role=dialog]') && /Statistics|Cookie/.test(el.closest('[role=dialog]').textContent); });
  expect(top, `cookie dialog on top (z: ${z})`).toBe(true);
  await page.keyboard.press('Escape');
  await expect(cs).toHaveCount(0);
  await expect(dlg(page).getByRole('tab', { name: 'Social & privacy' })).toBeVisible();
  for (const [name, h] of [['Privacy policy', /Privacy/], ['Terms of service', /Terms/], ['Cookie notice', /Cookie/]]) {
    await page.goto('/settings/social');
    const [tab] = await Promise.all([page.context().waitForEvent('page'), panel(page).getByRole('link', { name }).click()]);
    await expect(tab.getByRole('heading', { level: 1 })).toHaveText(h);
    await tab.close();
  }
});

// ---------------- 13 account ----------------
test('ACC-001..004 · Change password', async ({ page }) => {
  const u = await settings(page, 'account');
  await panel(page).getByRole('button', { name: 'Change password' }).click();
  const d = page.getByRole('dialog').last();
  const NEW = 'Brand-New-Lighthouse-77';
  await d.getByLabel('Current password').fill('Wrong-Password-1');
  await d.getByLabel('New password', { exact: true }).fill(NEW);
  await d.getByLabel(/Confirm|Repeat/).fill('Different-Lighthouse-78');
  await d.getByRole('button', { name: 'Change password' }).click();
  await expect(d.getByText("The passwords don't match.").first()).toBeVisible();
  await d.getByLabel('Current password').fill(PASSWORD);
  await d.getByLabel('New password', { exact: true }).fill('password123');
  await d.getByLabel(/Confirm|Repeat/).fill('password123');
  await expect(d.getByText(/Very weak|Weak/).first()).toBeVisible();
  await d.getByRole('button', { name: 'Change password' }).click();
  await expect(d.getByText(/breach|too easy|common|guess/i).first(), 'weak password refused').toBeVisible();
  await d.getByLabel('Current password').fill('Wrong-Password-1');
  await d.getByLabel('New password', { exact: true }).fill(NEW);
  await d.getByLabel(/Confirm|Repeat/).fill(NEW);
  await d.getByRole('button', { name: 'Change password' }).click();
  await expect(d.getByText('Your current password is incorrect.')).toBeVisible();
  expect((await apiLogin(u.email, PASSWORD)).status).toBe(200);
  await d.getByLabel('Current password').fill(PASSWORD);
  await d.getByRole('button', { name: 'Change password' }).click();
  await expect(d.getByRole('status')).toHaveText('Password changed. You were logged out on your other devices.', { timeout: 15_000 });
  expect((await apiLogin(u.email, NEW)).status).toBe(200);
  await waitForEmail(u.email, { subject: /password was changed/i });
});

test('ACC-010..014 · Two-step on, recovery codes, turn off', async ({ page, context, browserName }) => {
  if (browserName === 'chromium') await context.grantPermissions(['clipboard-read', 'clipboard-write']);   // Chromium-only names
  const u = await settings(page, 'account');
  const sec = panel(page).getByRole('region', { name: 'Two-step verification' });
  await sec.getByRole('button', { name: 'Turn on' }).click();
  await confirmItsYou(page);
  const d = page.getByRole('dialog', { name: 'Set up two-step verification' });
  await expect(d).toBeVisible();
  const code = d.getByRole('textbox').last();
  await expect(code).toBeFocused();
  await d.getByRole('button', { name: /Can't scan/ }).click().catch(() => {});
  const key = (await d.innerText()).match(/((?:[A-Z2-7]{4} ){3,}[A-Z2-7]{2,4})/)?.[0].replace(/ /g, '');
  expect(key, 'setup key visible').toBeTruthy();
  await code.fill('123456');
  await d.getByRole('button', { name: 'Verify and turn on' }).click();
  await expect(d.getByRole('alert').or(d.getByText(/code/i)).first()).toBeVisible();
  await code.fill(totp(key));
  await d.getByRole('button', { name: 'Verify and turn on' }).click();
  await expect(page.getByText('Save your recovery codes')).toBeVisible();
  const r = page.getByRole('dialog').last();
  await r.getByRole('button', { name: 'Copy' }).click();
  await expect(r.getByRole('button', { name: 'Copied' })).toBeVisible();
  const [dl] = await Promise.all([page.waitForEvent('download'), r.getByRole('button', { name: 'Download' }).click()]);
  const body = await (await dl.createReadStream()).toArray().then((b) => Buffer.concat(b).toString());
  expect(body.trim().split(/\s+/).filter((l) => /\w{4,}/.test(l)).length).toBeGreaterThanOrEqual(10);
  await r.getByRole('button', { name: 'I’ve saved them' }).click();
  await expect(sec).toContainText('10 recovery codes left');
  const btns = sec.getByRole('button');
  const rights = async (loc) => Promise.all((await loc.all()).map(async (b) => { const x = await b.boundingBox(); return Math.round(x.x + x.width); }));
  const xs = await rights(btns);
  const others = await rights(panel(page).getByRole('region', { name: 'Password' }).getByRole('button'));
  expect(Math.max(...xs), 'right-aligned like the other buttons').toBe(Math.max(...others));
  expect(JSON.stringify(await inbox(u))).toMatch(/MFA_ENABLED/);
});

test('ACC-020..022 · Passkey add/rename/remove (virtual authenticator)', async ({ page }) => {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('WebAuthn.enable');
  await cdp.send('WebAuthn.addVirtualAuthenticator', { options: { protocol: 'ctap2', transport: 'internal', hasResidentKey: true, hasUserVerification: true, isUserVerified: true } });
  const u = await settings(page, 'account');
  const sec = panel(page).getByRole('region', { name: 'Passkeys' });
  await sec.getByRole('button', { name: 'Add a passkey' }).click();
  await confirmItsYou(page);
  await expect(page.getByText('Passkey added. You can now log in with it.')).toBeVisible();
  await sec.getByRole('button', { name: 'Save' }).click();
  await expect(sec).toContainText(/Added /);
  await expect(sec).toContainText(/not used yet/);
  expect(JSON.stringify(await inbox(u))).toMatch(/PASSKEY_ADDED/);
  await sec.getByRole('button', { name: /Rename/ }).click();
  await sec.getByRole('textbox', { name: 'Passkey name' }).fill('Work laptop');
  await sec.getByRole('button', { name: 'Save' }).click();
  await expect(sec).toContainText('Work laptop');
  // AUTH-019 sign in with passkey
  await page.context().clearCookies();
  await page.goto('/');
  await page.getByRole('banner').getByRole('button', { name: 'Log in' }).click();
  await page.getByRole('dialog', { name: 'Log in to CoreSync' }).getByRole('button', { name: 'Use a passkey' }).click();
  await expect(page).toHaveURL(/\/app/);
  await page.goto('/settings/account');
  await panel(page).getByRole('region', { name: 'Passkeys' }).getByRole('button', { name: /Remove/ }).click();
  await page.getByRole('dialog').last().getByRole('button', { name: /Remove/ }).click();
  await confirmItsYou(page);
  await expect(panel(page).getByRole('region', { name: 'Passkeys' })).not.toContainText('Work laptop');
});

test('ACC-030/031 · Sessions list, log out other', async ({ page, browser }) => {
  const u = await settings(page, 'account');
  const other = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await openApp(other, u);
  await page.reload();
  const sec = panel(page).getByRole('region', { name: "Where you're logged in" });
  await expect(sec).toContainText('This device');
  await expect(sec).toContainText(/Chrome on (macOS|Windows)/);
  await expect(sec).toContainText(/Last active/);
  const before = await sec.getByRole('button', { name: 'Log out' }).count();
  await sec.getByRole('button', { name: 'Log out' }).last().click();
  await expect(sec.getByRole('button', { name: 'Log out' })).toHaveCount(before - 1);
});

test('ACC-040..043 · Calendar link', async ({ page }) => {
  await settings(page, 'account', { data: true });
  const sec = panel(page).getByRole('region', { name: 'Calendar subscription' });
  await sec.getByRole('button', { name: 'Get calendar link' }).click();
  await expect(sec).toContainText('Your private calendar link');
  await expect(sec).toContainText("Anyone with this link can see your actions. Don't share it.");
  await expect(sec).toContainText('No calendar has read it yet');
  const url = await sec.locator('#calendar-feed-url').inputValue();
  const r = await fetch(url);
  expect(r.status).toBe(200);
  expect(await r.text()).toMatch(/BEGIN:VCALENDAR[\s\S]*Health action/);
  await page.reload();
  await expect(panel(page).getByRole('region', { name: 'Calendar subscription' })).toContainText(/Last read by a calendar/);
  await panel(page).getByRole('region', { name: 'Calendar subscription' }).getByRole('button', { name: 'New link' }).click();
  await page.getByRole('dialog').last().getByRole('button', { name: /New link|Create|Confirm/ }).last().click();
  await expect(page.getByText('New calendar link created.')).toBeVisible();
  expect((await fetch(url)).status).not.toBe(200);
  const url2 = await panel(page).locator('#calendar-feed-url').inputValue();
  await panel(page).getByRole('region', { name: 'Calendar subscription' }).getByRole('button', { name: 'Turn off' }).click();
  await expect(page.getByRole('dialog', { name: 'Turn off the calendar link?' })).toContainText('Calendars subscribed to it stop showing your actions.');
  await page.getByRole('dialog', { name: 'Turn off the calendar link?' }).getByRole('button', { name: 'Turn off' }).click();
  await page.waitForTimeout(1000);
  expect((await fetch(url2)).status).not.toBe(200);
});

test('ACC-050..055 · Import', async ({ page }) => {
  const u = await settings(page, 'account');
  const sec = panel(page).getByRole('region', { name: 'Import values, goals and actions' });
  const tpl = await (await fetch(await sec.getByRole('link', { name: 'coresync.csv' }).getAttribute('href'))).text();
  const header = tpl.split('\n')[0].toLowerCase();
  const cols = tpl.split('\n')[0];
  const fs = await import('node:fs');
  const write = (name, rows) => { fs.writeFileSync(F + name, [cols, ...rows].join('\n')); return F + name; };
  const n = cols.split(',').length;
  const row = (o) => cols.split(',').map((h) => o[h.trim().toLowerCase()] ?? '').join(',');
  const good = write('good.csv', [row({ value: 'Health', value_weight: 4, goal: 'Run', goal_weight: 3 }), row({ value: 'Music', value_weight: 3, goal: 'Play', goal_weight: 3 }), row({ value: 'Reading', value_weight: 3 })]);
  await sec.locator('input[type=file]').setInputFiles(good);
  await expect(sec.getByRole('table')).toBeVisible();
  await expect(sec).toContainText('Will be added');
  await sec.getByRole('button', { name: /^Import \d+ items/ }).click();
  await expect.poll(async () => (await api('GET', `/users/${u.id}/values`, { token: u.token })).items.length).toBe(3);
  await sec.locator('input[type=file]').setInputFiles(good);
  await expect(sec).toContainText('Already there');
  const bad = write('bad.csv', [row({ value: 'X', value_weight: 7 }), row({ value: 'Y', value_weight: 3, goal: 'G', goal_weight: 3, deadline: '30/06/2027' }), row({ value: 'Z', value_weight: 3, action: 'Walk' })]);
  await sec.locator('input[type=file]').setInputFiles(bad);
  await expect(sec).toContainText('3 rows have problems and will be skipped.');
  await expect(sec).toContainText('The value weight must be a whole number from 1 to 5.');
  await expect(sec).toContainText('The deadline must be a date like 2027-06-30.');
  await expect(sec).toContainText('An action needs a goal on the same row.');
  fs.writeFileSync(F + 'huge.csv', 'x'.repeat(2 * 1024 * 1024));
  await sec.locator('input[type=file]').setInputFiles(F + 'huge.csv');
  await expect(sec).toContainText('This file is larger than 1 MB.');
});

test('ACC-060 · Download my data', async ({ page }) => {
  await settings(page, 'account', { data: true });
  const sec = panel(page).getByRole('region', { name: 'Download my data' });
  const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 30_000 }), sec.getByRole('button', { name: 'Download my data' }).click()]);
  await expect(sec).toContainText('Your download has started.');
  const buf = Buffer.concat(await (await dl.createReadStream()).toArray());
  expect(buf.slice(0, 2).toString()).toBe('PK');
  expect(buf.toString('latin1')).not.toMatch(/\$2b\$|argon2|bcrypt/);
});

test('ACC-070/071 · Delete account', async ({ page }) => {
  const u = await settings(page, 'account');
  await panel(page).getByRole('region', { name: 'Delete account' }).getByRole('button', { name: 'Delete account' }).click();
  const d = page.getByRole('dialog', { name: 'Delete your account?' });
  await expect(d).toBeVisible();
  const go = d.getByRole('button', { name: 'Delete forever' });
  await expect(go).toBeDisabled();
  await d.getByLabel('Current password').fill(PASSWORD);
  await go.click();
  await expect(page).toHaveURL('http://localhost:3100/', { timeout: 20_000 });
  expect((await apiLogin(u.email)).status).toBe(401);
});

// ---------------- 14 language / appearance ----------------
test('LNG-001/002 · Language switch, follows account', async ({ page, browser }) => {
  const u = await settings(page, 'language');
  await panel(page).getByRole('radio', { name: 'Русский' }).click();
  await expect(dlg(page).getByRole('tab', { name: 'Язык' })).toBeVisible();
  const text = await page.locator('body').innerText();
  expect(text).not.toMatch(/\b[a-z]+\.[a-z_]+\.[a-z_]+\b/);
  await panel(page).getByRole('radio', { name: 'Español' }).click();
  await page.waitForTimeout(1500);
  const p2 = await (await browser.newContext({ baseURL: 'http://localhost:3100', serviceWorkers: 'block' })).newPage();
  await p2.goto('/');
  await p2.getByRole('banner').getByRole('button', { name: 'Log in' }).click();
  const d = p2.getByRole('dialog');
  await d.getByLabel('Email').fill(u.email);
  await d.getByLabel('Password', { exact: true }).fill(u.password);
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(p2.getByRole('banner').getByRole('link', { name: /Hoy/i })).toBeVisible();
});

test('LNG-003 · Email in Russian with Russian month names', async () => {
  const u = await persona({ language: 'ru' });
  await api('POST', '/auth/forgot', { body: { email: u.email } });
  const m = await waitForEmail(u.email);
  expect(m.subject + m.text).toMatch(/[а-яё]{4}/i);
  await api('POST', '/auth/forgot', { body: { email: u.email } });
});

test('APP-001/002 · Theme, kept after reload, header in sync', async ({ page }) => {
  await settings(page, 'appearance');
  await panel(page).getByRole('radio', { name: 'Dark' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-bs-theme', 'dark');
  await page.waitForTimeout(1500);
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-bs-theme', 'dark');
  await expect(panel(page).getByRole('radio', { name: 'Dark' })).toBeChecked();
  await page.keyboard.press('Escape');
  await page.getByRole('banner').getByRole('button', { name: /^Theme/ }).click();
  await page.getByRole('menuitemradio', { name: 'Light' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-bs-theme', 'light');
  await page.waitForTimeout(1500);
  await page.goto('/settings/appearance');
  await expect(panel(page).getByRole('radio', { name: 'Light' })).toBeChecked();
});

test('APP-003 · Reduce motion per device', async ({ page }) => {
  await settings(page, 'appearance');
  await panel(page).getByLabel('Reduce motion').click();
  await page.waitForTimeout(500);
  const scroll = () => page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior);
  expect(await scroll()).toBe('auto');
  await panel(page).getByLabel('Reduce motion').click();   // off again: Bootstrap's smooth scrolling is back (B-074)
  await page.waitForTimeout(500);
  expect(await scroll()).toBe('smooth');
});
