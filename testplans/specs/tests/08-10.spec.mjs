import { test } from '@playwright/test';
import { expect, persona, openApp, api, isoDay, inbox, waitForEmail, py, openMore, E2E, openDetails } from '../fx.mjs';

const main = (page) => page.getByRole('main');
const toast = (page) => page.getByRole('region', { name: 'Messages' });
async function goalPage(page, { mid, ...opts } = {}) {
  const u = await persona({ data: true, ...opts });
  if (mid) await api('PATCH', `/users/${u.id}/goals/${u.seed[0].goal._id}`, { token: u.token, body: { mid } });
  await openApp(page, u);
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  await expect(page.getByRole('heading', { level: 1, name: 'Health goal' })).toBeVisible();
  return u;
}
async function openAdd(page, level = 'Minimum') {
  await main(page).getByRole('button', { name: `Add action for ${level}` }).click();
  const d = page.getByRole('dialog');
  await expect(d).toBeVisible();
  return d;
}
const level = (page, name) => main(page).getByRole('listitem').filter({ has: page.getByRole('button', { name: `Mark ${name} reached` }) }).first();

// ---------------- 08 actions ----------------
test('ACT-001 · One-off action', async ({ page }) => {
  await goalPage(page);
  const d = await openAdd(page);
  await expect(d.getByRole('heading', { name: 'New action' })).toBeVisible();
  await d.getByLabel('What will you do?').fill('Buy running shoes');
  await d.getByLabel('Date', { exact: true }).fill(isoDay(1));
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  await expect(level(page, 'Minimum')).toContainText('Buy running shoes');
});

test('ACT-002 · Summary and date required', async ({ page }) => {
  await goalPage(page);
  const d = await openAdd(page);
  await d.getByLabel('What will you do?').fill('');
  await d.getByLabel('Date', { exact: true }).fill('');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d.getByText('Describe the action.')).toHaveCount(2);
  await expect(d.getByText('Choose a date.')).toHaveCount(2);
});

test('ACT-003..005 · Repeat options and end date', async ({ page }) => {
  await goalPage(page, { mid: '2 runs a week' });
  let d = await openAdd(page, 'Target');
  await d.getByLabel('What will you do?').fill('No end');
  await d.getByLabel('Repeat this action').check();
  await expect(d.getByLabel('End date')).toHaveValue('');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);                                 // I-04.28: no end date needed
  await expect(level(page, 'Target').getByRole('listitem').filter({ hasText: 'No end' })).toContainText('Daily');
  for (const opt of ['Weekly', 'Every 2 weeks', 'Monthly', 'Yearly']) {
    d = await openAdd(page, 'Target');
    await d.getByLabel('What will you do?').fill(`Rep ${opt}`);
    await d.getByLabel('Repeat this action').check();
    await d.getByRole('combobox', { name: 'Repeat' }).selectOption({ label: opt });
    await d.getByLabel('End date').fill(isoDay(60));
    await d.getByRole('button', { name: 'Save' }).click();
    await expect(d).toHaveCount(0);
    await expect(level(page, 'Target').getByRole('listitem').filter({ hasText: `Rep ${opt}` })).toContainText(opt);
  }
});

test('ACT-006 · Start time and length', async ({ page }) => {
  await goalPage(page);
  const d = await openAdd(page);
  await d.getByLabel('What will you do?').fill('Morning stretch');
  await d.getByLabel('Start time').fill('07:00');
  await d.getByLabel('Repeat this action').check();
  await d.getByLabel('How long it takes').selectOption({ label: '30 min' });
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  await expect(level(page, 'Minimum').getByRole('listitem').filter({ hasText: 'Morning stretch' })).toContainText('07:00–07:30');
});

test('ACT-007..009 · Edit, move, delete+undo', async ({ page }) => {
  await goalPage(page, { mid: '2 runs a week' });
  const opts = () => main(page).getByRole('button', { name: 'Options for "Health action"' });
  await opts().click();
  await page.getByRole('button', { name: 'Edit', exact: true }).click();
  const d = page.getByRole('dialog');
  await d.getByLabel('What will you do?').fill('Health action 2');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(level(page, 'Minimum')).toContainText('Health action 2');
  await main(page).getByRole('button', { name: 'Options for "Health action 2"' }).click();
  await page.getByRole('button', { name: 'Move to Target' }).click();
  await expect(toast(page)).toContainText('Moved "Health action 2" to Target.');
  await expect(level(page, 'Target')).toContainText('Health action 2');
  await main(page).getByRole('button', { name: 'Options for "Health action 2"' }).click();
  await page.getByRole('button', { name: 'Delete', exact: true }).click();
  const c = page.getByRole('dialog').getByRole('button', { name: /Delete/ });
  if (await c.isVisible().catch(() => false)) await c.click();
  await expect(toast(page)).toContainText('Deleted "Health action 2".');
  await toast(page).getByRole('button', { name: 'Undo' }).click();
  await expect(level(page, 'Target')).toContainText('Health action 2');
});

test('ACT-010/011 · Ladder', async ({ page }) => {
  await goalPage(page);
  // DS-23: an empty level is only its name and "Add a target" (GOAL-029)
  await expect(main(page).getByRole('button', { name: 'Add a target for Target' })).toBeVisible();
  await expect(main(page).getByText('No target set yet.')).toHaveCount(0);
  await expect(main(page).getByRole('button', { name: 'Mark Target reached' })).toHaveCount(0);
  await expect(level(page, 'Minimum').getByRole('img', { name: /last 4 weeks/ })).toBeVisible();
  await main(page).getByRole('button', { name: 'Mark Minimum reached' }).click();
  await expect(main(page).getByRole('button', { name: 'Minimum reached', exact: true })).toHaveAttribute('aria-pressed', 'true');
});

test('ACT-012/013 · Reminder email, skip today', async ({ page }) => {
  test.setTimeout(480_000);
  const u = await goalPage(page);
  // B-068: reminder emails are opt-in, in Settings › Notifications.
  await page.goto('/settings/notifications');
  const s = page.getByRole('dialog');
  await s.getByLabel('Action reminders by email').selectOption('instant');
  await expect(s.getByRole('status')).toHaveText('Saved.');
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  const d = await openAdd(page);
  await openMore(d);
  await expect(d.getByText('For email reminders, see Settings › Notifications.')).toBeVisible();
  await d.getByLabel('What will you do?').fill('Remind me');
  const t = new Date(Date.now() + 2 * 60_000);
  const hhmm = t.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Madrid' });
  await d.getByLabel('Start time').fill(hhmm);
  await d.getByLabel('Notify me').check();
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  const mail = await waitForEmail(u.email, { subject: /reminder/i, timeout: 400_000 });   // due ≤3 min + 2 min presence window + router tick
  expect(mail.text).toContain('Remind me');
  expect(JSON.stringify(await inbox(u))).toMatch(/REMINDER|Remind me/);
  await main(page).getByRole('button', { name: 'Options for "Remind me"' }).click();
  await page.getByRole('button', { name: "Skip today's reminder" }).click();
  await expect(toast(page)).toContainText('No more reminders for "Remind me" today.');
  await main(page).getByRole('button', { name: 'Options for "Remind me"' }).click();
  await expect(page.getByRole('button', { name: 'Pause', exact: true })).toHaveCount(0);   // a one-off: nothing to pause
});

test('ACT-017..019 · Suggested actions (Premium)', async ({ page }) => {
  const u = await persona({ data: false, plan: 'premium' });
  const v = await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'Health', weight: 4, color: '#2e7d32', custom: false, template_key: 'health' } });
  const g = await api('POST', `/users/${u.id}/goals`, { token: u.token, body: { title: 'Exercise regularly', weight: 4, value_id: v._id, min: 'Twice a week' } });
  await openApp(page, u);
  await page.goto(`/app/goals/${g._id}`);
  const btn = main(page).getByRole('button', { name: /^Suggested actions \(\d+\)/ }).first();
  await btn.click();
  await expect(btn).toHaveAttribute('aria-expanded', 'true');
  await expect(main(page).getByRole('button', { name: 'Hide ideas' }).first()).toBeVisible();
  const add = main(page).getByRole('button', { name: /^Add: / }).first();
  const name = (await add.getAttribute('aria-label')).replace('Add: ', '');
  await add.click();
  await expect(toast(page)).toContainText(`Added '${name}'.`);
  await toast(page).getByRole('button', { name: 'Undo' }).click();
  const all = main(page).getByRole('button', { name: /^Add all \d+ minimum actions/ });
  if (!(await all.isVisible().catch(() => false))) await btn.click().catch(() => {});
  const n = Number((await all.innerText()).match(/\d+/)[0]);
  await all.click();
  await expect(toast(page)).toContainText(`Added ${n} actions.`);
  await toast(page).getByRole('button', { name: 'Undo' }).click();
  await expect(toast(page)).toContainText('Removed again.');
});

test('ACT-020 · Free gets suggested actions too', async ({ page }) => {
  const u = await persona({ data: false });
  const v = await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'Health', weight: 4, color: '#2e7d32', custom: false, template_key: 'health' } });
  const g = await api('POST', `/users/${u.id}/goals`, { token: u.token, body: { title: 'Exercise regularly', weight: 4, value_id: v._id, min: 'Twice a week' } });
  await openApp(page, u);
  await page.goto(`/app/goals/${g._id}`);
  await expect(main(page).getByRole('button', { name: /^Suggested actions \(\d+\)/ }).first()).toBeVisible();
  await expect(main(page).getByText('Action ideas: available on Premium.')).toHaveCount(0);
});

// ---------------- 09 map ----------------
test('MAP-001..005 · Map', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  await main(page).getByRole('link', { name: 'Map' }).click();
  await expect(page).toHaveURL(/\/app\/map/);
  const map = main(page).getByRole('group', { name: /Map of your values and goals/ });
  await expect(map).toBeVisible();
  await expect(main(page).getByText('Drag to move · Ctrl or ⌘ + wheel to zoom · Tab moves between items')).toBeVisible();
  const tf = () => map.evaluate((el) => (el.querySelector('[style*="transform"]') || el.querySelector('g[transform]') || el).outerHTML.match(/(scale|matrix)\([^)]*\)/)?.[0] || '');
  const t0 = await tf();
  await main(page).getByRole('button', { name: 'Zoom in' }).click();
  const t1 = await tf();
  expect(t1).not.toBe(t0);
  await main(page).getByRole('button', { name: 'Reset' }).click();
  expect(await tf()).toBe(t0);
  // keyboard
  await map.getByRole('link').first().focus();
  const first = await page.evaluate(() => document.activeElement.getAttribute('aria-label') || document.activeElement.textContent);
  await page.keyboard.press('Tab');
  const second = await page.evaluate(() => document.activeElement.getAttribute('aria-label') || document.activeElement.textContent);
  expect(`${first} → ${second}`).toMatch(/^Value: .* → Goal: /);
  await map.getByRole('link', { name: /^Goal: Health goal/ }).focus();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/app\/goals\//);
  await page.goBack();
  await page.keyboard.press('Escape');
  await expect(page).toHaveURL(/\/app\/values$/);
});

test('MAP-006/007 · Empty map, small screen', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.goto('/app/map');
  await expect(main(page).getByText('Nothing to map yet.')).toBeVisible();
  await expect(main(page).getByRole('link', { name: 'Open your values' })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(main(page).getByText('The map needs a wider screen.')).toBeVisible();
});

// ---------------- 10 report ----------------
test('REP-001/006/008/010 · Report sections', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.getByRole('banner').getByRole('link', { name: 'Report' }).click();
  const s = main(page).getByRole('region', { name: 'Summary' });
  await expect(s).toContainText(/Alignment/);
  await expect(s).toContainText(/\d+\/100/);
  await expect(s).toContainText(/Your trend shows after your first weekly report\.|(Up|Down) \d+ since/);
  await expect(s).toContainText(/Follow-through/);
  await expect(main(page).getByRole('region', { name: 'Best next move' })).toBeVisible();
  await expect(main(page).getByRole('region', { name: 'Next steps' })).toBeHidden();
  await openDetails(page);
  await expect(main(page).getByRole('region', { name: 'Next steps' })).toBeVisible();
  const v = main(page).getByRole('region', { name: 'Your values' }).getByRole('listitem').first();
  await expect(v).toContainText(/Importance/);
  await expect(v).toContainText(/Effort/);
  await expect(v).toContainText(/Aligned|Needs attention|Over-invested|No goals/);
  await expect(v.getByRole('img', { name: /last 8 weeks/ })).toBeVisible();
  await main(page).getByRole('region', { name: 'Focus' }).getByText('Show the numbers').click();
  await expect(main(page).getByRole('region', { name: 'Focus' }).getByRole('table')).toBeVisible();
  await main(page).getByText('How is this calculated?').click();
  const calc = main(page).getByRole('group').filter({ hasText: 'How is this calculated?' }).last();   // inside "Details"
  await expect(calc).toContainText(/Your score is \d+ out of 100\./);
  await expect(calc).toContainText(/Calculation version \d+/);
});

test('REP-002 · Report without values', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/report');
  await expect(main(page).getByText('Add a value to get your score.')).toBeVisible();
});

test('REP-005 · Hide next step', async ({ page }) => {
  await openApp(page, await persona({ data: true }));
  await page.goto('/app/report');
  await openDetails(page);
  const ns = main(page).getByRole('region', { name: 'Next steps' });
  const first = (await ns.getByRole('listitem').first().innerText()).split('\n')[0];
  await ns.getByRole('button', { name: /^Hide/ }).first().click();
  await expect(toast(page)).toContainText('Hidden for 30 days.');
  await page.reload();
  await expect(main(page).getByRole('region', { name: 'Next steps' })).not.toContainText(first);
});

test('REP-007/009 · Goal health overdue + Mark achieved, wins', async ({ page }) => {
  const u = await persona({ data: true });
  await api('PATCH', `/users/${u.id}/goals/${u.seed[0].goal._id}`, { token: u.token, body: { deadline: `${isoDay(-2)}T00:00:00` } });
  await openApp(page, u);
  await page.goto('/app/report');
  await openDetails(page);
  const gh = main(page).getByRole('region', { name: 'Goal health' });
  await expect(gh).toContainText('past its deadline');
  await gh.getByRole('button', { name: /Mark achieved/ }).first().click();
  await expect(toast(page)).toContainText("'Health goal' is achieved. Well done!");
  await page.reload();
  await expect(main(page).getByRole('region', { name: 'Wins' })).toContainText(/1 goal achieved in the last \d+ days/);
});

test('REP-014/034 · Free: no Explain, compare locked', async ({ page }) => {
  await openApp(page, await persona({ data: true }));
  await page.goto('/app/report');
  await openDetails(page);
  await expect(main(page).getByRole('button', { name: /^Explain/ })).toHaveCount(0);
  await expect(main(page).getByText('Comparing reports: available on Premium.')).toBeVisible();
  await expect(main(page).getByRole('link', { name: 'See what each plan includes' })).toBeVisible();
});

test('REP-020..025 · Weekly review end to end', async ({ page }) => {
  // not aged: a 30-day-old account is offered the NPS survey on Today first, and one survey a quarter hides the CSAT
  const u = await persona({ data: true, aged: false });
  await api('PATCH', `/users/${u.id}/goals/${u.seed[0].goal._id}`, { token: u.token, body: { deadline: `${isoDay(-2)}T00:00:00` } });
  await openApp(page, u);
  await page.goto('/app/report');
  await main(page).getByRole('link', { name: 'Weekly review' }).click();
  await expect(main(page).getByRole('button', { name: 'Step 1 of 3: Overdue goals' })).toBeVisible();
  const step = main(page).getByRole('region').first();
  await expect(step).toContainText('Health goal');
  await expect(step).toContainText(/due /);
  await step.getByRole('button', { name: /Keep for now/ }).first().click();
  await main(page).getByRole('button', { name: 'Next', exact: true }).last().click();
  await expect(main(page).getByRole('heading', { name: 'Not checked in yet' })).toBeVisible();
  await main(page).getByRole('button', { name: 'Next', exact: true }).last().click();
  await expect(main(page).getByText(/Pick up to \d+ goals to focus on next week\./)).toBeVisible();
  const max = Number((await main(page).getByText(/Pick up to \d+ goals/).innerText()).match(/\d+/)[0]);
  const boxes = main(page).getByRole('checkbox');
  for (let i = 0; i < await boxes.count(); i++) await boxes.nth(i).check().catch(() => {});
  await expect(main(page).getByText(new RegExp(`Focus goals \\((\\d+) of ${max}\\)`))).toBeVisible();
  await main(page).getByRole('button', { name: 'Finish review' }).click();
  await expect(main(page).getByText(/Review done/)).toBeVisible();
  await expect(main(page).getByText(/Your review is saved as a report, so you can compare weeks\./)).toBeVisible();
  await expect(page.getByText('How useful was this weekly review?')).toBeVisible();
  await main(page).getByRole('link', { name: 'Open the report' }).click();
  await expect(page).toHaveURL(/\/app\/report\/[0-9a-f]{24}$/);                       // RP-01: the report just saved
  await expect(main(page).getByText(/Saved report from .*\(weekly review\)/)).toBeVisible();
});

test('REP-030/032/033 · History and compare (Premium)', async ({ page }) => {
  const u = await persona({ data: true, plan: 'premium' });
  for (let i = 0; i < 2; i++) await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} }).catch((e) => console.log('save report', e.message));
  await openApp(page, u);
  await page.goto('/app/report/history');
  await expect(main(page).getByRole('combobox')).toContainText('Overall');
  await expect(main(page).getByRole('link', { name: 'Back to the report' })).toBeVisible();
  await expect(main(page).getByRole('link', { name: 'Compare with the one before' })).toHaveCount(1);
  await page.goto('/app/report');
  await openDetails(page);
  await main(page).getByRole('link', { name: 'Compare reports' }).click();
  await expect(page).toHaveURL(/\/app\/report\/compare\?a=.+&b=.+/);                 // the latest two
  await expect(main(page).getByRole('heading', { name: 'Value by value' })).toBeVisible();
  await expect(main(page).getByRole('heading', { name: 'Health' })).toBeVisible();
  await expect(main(page).getByText(/\d+% → \d+%/).first()).toBeVisible();
  const from = main(page).getByRole('combobox', { name: /From/ });
  const to = main(page).getByRole('combobox', { name: /To/ });
  const opts = await from.locator('option').allInnerTexts();
  expect(opts.filter((o) => / · score \d+/.test(o)).length).toBeGreaterThanOrEqual(2);
  await from.selectOption({ index: 1 });
  await to.selectOption({ index: 1 });
  await expect(main(page).getByText('Choose two different reports.')).toBeVisible();
});

test('REP-038/040 · Open a saved report; page through; gone state (RP-01)', async ({ page }) => {
  const u = await persona({ data: true });
  const ids = [];
  for (let i = 0; i < 2; i++) ids.push((await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} })).id);
  await openApp(page, u);
  await page.goto('/app/report/history');
  await main(page).getByRole('table').getByRole('link').first().click();
  await expect(page).toHaveURL(new RegExp(`/app/report/${ids[1]}$`));
  await expect(main(page).getByRole('heading', { level: 1, name: 'Saved report' })).toBeVisible();
  await expect(main(page).getByText(/Saved report from .*\(saved\)/)).toBeVisible();
  await expect(main(page).getByRole('button', { name: /^Hide/ })).toHaveCount(0);
  await expect(main(page).getByRole('link', { name: 'Next report' })).toHaveCount(0);
  await main(page).getByRole('link', { name: 'Previous report' }).click();
  await expect(page).toHaveURL(new RegExp(`/app/report/${ids[0]}$`));
  await expect(main(page).getByRole('link', { name: 'Previous report' })).toHaveCount(0);
  await expect(main(page).getByRole('link', { name: 'Compare with the previous one' })).toHaveCount(0);   // Free
  await main(page).getByRole('link', { name: "Today's report" }).click();
  await expect(page).toHaveURL(/\/app\/report$/);
  await page.goto('/app/report/000000000000000000000000');
  await expect(main(page).getByText('This report is no longer available.')).toBeVisible();
  await expect(main(page).getByRole('link', { name: 'History' }).last()).toHaveAttribute('href', '/app/report/history');
});

test('REP-041 · History chart by keyboard and touch (RP-01)', async ({ page }) => {
  const u = await persona({ data: true });
  for (let i = 0; i < 2; i++) await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await openApp(page, u);
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto('/app/report/history');
  const chart = main(page).getByRole('slider');
  await chart.focus();
  await page.keyboard.press('Home');
  await expect(chart).toHaveAttribute('aria-valuenow', '1');
  await page.keyboard.press('ArrowRight');
  await expect(chart).toHaveAttribute('aria-valuenow', '2');
  await expect(main(page).getByRole('link', { name: /Open the report from/ })).toBeVisible();
  const scroll = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
  expect(scroll).toBe(true);
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/app\/report\/[0-9a-f]{24}$/);
});

test('REP-044 · Where the points go adds up to 100 − score (RP-02)', async ({ page }) => {
  await openApp(page, await persona({ data: true }));
  await page.goto('/app/report');
  const summary = main(page).getByRole('region', { name: 'Summary' });
  const score = Number((await summary.getByLabel(/^\d+ out of 100$/).getAttribute('aria-label')).match(/\d+/)[0]);
  await expect(summary.getByRole('heading', { name: 'Where the points go' })).toBeVisible();
  const lines = await summary.getByRole('list').first().getByRole('listitem').allInnerTexts();
  const total = lines.map((line) => Number((line.match(/(\d+) points?/) || [0, 0])[1])).reduce((a, b) => a + b, 0);
  expect(total).toBe(100 - score);
  const first = summary.getByRole('list').first().getByRole('link').first();
  if (await first.count()) {
    const name = await first.innerText();
    await first.click();
    await expect(main(page).getByRole('listitem').filter({ has: page.getByRole('heading', { name }) }).first()).toBeFocused();
  }
});

test('REP-046 · Your rhythm heatmap; no log download (RP-03)', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  const logRequests = [];
  page.on('request', (req) => { if (/\/action-logs/.test(req.url())) logRequests.push(req.url()); });
  await page.goto('/app/report');
  await openDetails(page);
  const rhythm = main(page).getByRole('region', { name: 'Your rhythm' });
  await expect(rhythm).toBeVisible();
  const table = rhythm.getByRole('table');
  if (await table.count()) {
    await expect(table.getByRole('rowheader')).toHaveCount(7);
    await expect(table.getByText(/: (\d+ of \d+ done\.|nothing planned\.)/).first()).toBeAttached();
  } else {
    await expect(rhythm).toContainText('Your rhythm appears once you plan repeating actions.');
  }
  expect(logRequests).toEqual([]);
  await page.setViewportSize({ width: 375, height: 800 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test('REP-048/049 · Biggest moves and Try it yourself; nothing saved (RP-04)', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/report');
  await openDetails(page);
  const moves = main(page).getByRole('region', { name: 'Biggest moves' });
  await expect(moves).toBeVisible();
  await expect(moves).toContainText('It isn’t a grade.');
  const plan = moves.getByRole('link', { name: 'Plan it' }).first();
  if (await plan.count()) await expect(plan).toHaveAttribute('href', /\/app\/goals\/[0-9a-f]{24}\?edit=action&repeat=weekly/);
  const writes = [];
  page.on('request', (req) => { if (req.method() !== 'GET' && !/simulate|analytics|events/.test(req.url())) writes.push(req.url()); });
  await main(page).getByText('Try it yourself').click();
  const importance = main(page).getByLabel(/^Importance of /).first();
  await importance.selectOption((await importance.inputValue()) === '1' ? '5' : '1');
  await expect(main(page).getByText(/^This would make it \d+ \(now \d+\)\.$/)).toBeVisible();
  await main(page).getByRole('button', { name: 'Reset' }).click();
  expect(writes).toEqual([]);
});

test('REP-050 · simulate rejects foreign ids and too many changes; other users 403 (RP-04)', async () => {
  const u = await persona({ data: true });
  const other = await persona({ data: true, tag: 'other' });
  const post = (userId, changes) => fetch(`${E2E.api}/api/v1/users/${userId}/report/simulate`, { method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${u.token}`, 'X-CoreSync-Client': 'web' },
    body: JSON.stringify({ changes }) }).then((r) => r.status);
  const theirValue = other.seed[0].value._id;
  expect(await post(u.id, [{ type: 'set_value_weight', value_id: theirValue, weight: 3 }])).toBe(400);
  expect(await post(u.id, Array(11).fill({ type: 'add_weekly_action', value_id: u.seed[0].value._id }))).toBe(400);
  expect(await post(u.id, [{ type: 'drop_table' }])).toBe(400);
  expect(await post(other.id, [])).toBe(403);
  expect(await post(u.id, [])).toBe(200);
});

test('REP-051/052 · recap from a review snapshot; focus strip on Today (RP-05)', async ({ page }) => {
  const u = await persona({ data: true });
  const goalId = u.seed[0].goal._id;
  const first = await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  const review = await api('POST', `/users/${u.id}/reports`, { token: u.token, body: { trigger: 'review', focus_goal_ids: [goalId] } });
  await openApp(page, u);
  await page.goto('/app');
  const strip = main(page).getByRole('region', { name: 'This week’s focus' });
  await expect(strip.getByRole('link').first()).toHaveAttribute('href', `/app/goals/${goalId}`);
  await page.goto(`/app/report/${review.id}`);
  await main(page).getByRole('link', { name: 'Play recap' }).click();
  await expect(page).toHaveURL(new RegExp(`/app/report/${review.id}/recap`));
  await expect(main(page).getByRole('region', { name: 'Your week' })).toContainText('out of 100');
  await expect(main(page).getByText(/^Card 1 of \d$/)).toBeVisible();
  await page.keyboard.press('ArrowRight');
  await expect(main(page).getByRole('heading', { name: 'Biggest mover' })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page).toHaveURL(new RegExp(`/app/report/${review.id}$`));
  expect(first.id).toBeTruthy();
  await page.goto('/app/report/000000000000000000000000/recap');
  await expect(main(page).getByText('This report is no longer available.')).toBeVisible();
});

// ---------------- DS-15 / DS-23 additions ----------------
test('ACT-022 · New action defaults: summary first, next full hour, reminder summary', async ({ page }) => {
  await goalPage(page);
  const d = await openAdd(page);
  const first = d.locator('input, textarea, select').filter({ visible: true }).first();
  await expect(first).toHaveAccessibleName('What will you do?');
  await expect(d.getByLabel('Date', { exact: true })).toHaveValue(/^\d{4}-\d\d-\d\d$/);
  const start = await d.getByLabel('Start time').inputValue();
  expect(start).toMatch(/^\d\d:00$/);
  await expect(d.getByLabel('How long it takes')).toHaveValue('');
  await expect(d.getByRole('button', { name: /^More options/ }).or(d.getByRole('button', { name: /^Fewer options/ }))).toBeVisible();
  const toggle = d.getByRole('button', { name: /^More options/ });
  if (await toggle.count()) await expect(toggle).toContainText(/Reminder (on|off)/);
});

test('ACT-023 · Renew an ended action from Today', async ({ page }) => {
  const u = await persona({ data: true });
  const { goal, value } = u.seed[0];
  await api('POST', `/users/${u.id}/actions`, { token: u.token, body: { summary: 'Old habit', goal_id: goal._id, value_id: value._id,
    type: 'min', repeat: true, repeat_rule: 'daily', notify: false, start_date: `${isoDay(-20)}T07:00:00`, end_date: `${isoDay(-6)}T07:20:00` } });
  await openApp(page, u);
  await expect(page.getByRole('heading', { name: 'Ended recently' })).toBeVisible();
  await page.goto(`/app/goals/${goal._id}`);
  const item = main(page).getByRole('listitem').filter({ hasText: 'Old habit' }).last();
  await expect(item).toContainText('Ended');
  await page.goto('/app');
  await page.getByRole('button', { name: 'Renew Old habit' }).click();
  await expect(toast(page)).toContainText('goes on from today');
  await expect(page.getByRole('heading', { name: 'Ended recently' })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Mark Old habit done' })).toBeVisible();
});

test('REP-037 · Report header; one filled next-step button', async ({ page }) => {
  await openApp(page, await persona({ data: true }));
  await page.goto('/app/report');
  await openDetails(page);
  const head = main(page).locator('header').first();
  await expect(head.getByRole('heading', { level: 1, name: 'Report' })).toBeVisible();
  await expect(head).toContainText('How your effort lines up with what matters to you.');
  for (const n of ['Weekly review', 'History', 'Save as PDF']) await expect(head.getByRole('link', { name: n }).or(head.getByRole('button', { name: n })).first()).toBeVisible();
  expect(await main(page).locator('.btn-primary').count()).toBeLessThanOrEqual(1);
  await page.setViewportSize({ width: 375, height: 800 });
  for (const n of ['Weekly review', 'History']) {
    const el = head.getByRole('link', { name: n }).or(head.getByRole('button', { name: n })).first();
    const box = await el.boundingBox();
    expect(box.height).toBeLessThan(50);   // one line, no wrapping
  }
});

test('REP-055 · One screen first; Details remembered', async ({ page }) => {
  await openApp(page, await persona({ data: true }));
  await page.goto('/app/report');
  for (const name of ['Summary', 'Best next move', 'Your values']) await expect(main(page).getByRole('region', { name })).toBeVisible();
  for (const name of ['Next steps', 'Goal health', 'Focus', 'Wins']) await expect(main(page).getByRole('region', { name })).toBeHidden();
  await openDetails(page);
  await expect(main(page).getByRole('region', { name: 'Goal health' })).toBeVisible();
  await page.reload();
  await expect(main(page).getByRole('region', { name: 'Goal health' })).toBeVisible();
});

test('REP-053 · The score counts time, mostly what was done', async ({ page }) => {
  const u = await persona();
  const day = isoDay(0);
  const values = [];
  for (const title of ['Short', 'Long']) values.push(await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title, weight: 3, color: '#1565c0', custom: true } }));
  const plan = (value, summary, repeat_rule, duration_minutes) => api('POST', `/users/${u.id}/actions`, { token: u.token,
    body: { summary, type: 'min', value_id: value._id, repeat: true, repeat_rule, duration_minutes, start_date: `${day}T08:00:00` } });
  await plan(values[0], 'Stretch', 'daily', 5);
  const walk = await plan(values[1], 'Long walk', 'weekly', 120);
  const { metrics } = await api('GET', `/users/${u.id}/report`, { token: u.token });
  expect(metrics.by_value[values[1]._id].effort).toBeGreaterThan(metrics.by_value[values[0]._id].effort);
  await api('POST', `/users/${u.id}/actions/${walk._id}/logs`, { token: u.token, body: { date: day, status: 'done' } });
  await openApp(page, u);
  await page.goto('/app/report');
  await openDetails(page);
  await main(page).getByText('How is this calculated?').click();
  await expect(main(page).getByText(/Effort is time: 75% of it what you did/)).toBeVisible();
});
