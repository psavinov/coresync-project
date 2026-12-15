import { test } from '@playwright/test';
import { expect, persona, member, rematch, openApp, api, inbox, py } from '../fx.mjs';

const KEYS = 'achievement ambition dependability entrepreneurship expertise influence initiative innovation leadership power professionalism quality recognition resourcefulness success teamwork community contribution culture diversity duty equality ethics generosity guidance impact justice philanthropy service sustainability teaching unity financial-freedom prosperity security stability wealth adventure enjoyment enthusiasm exploration freedom fun happiness joy passion spontaneity travel authenticity challenge change commitment confidence courage creativity dedication determination discipline flexibility focus growth honesty hope humility independence integrity knowledge learning motivation open-mindedness optimism organization originality patience persistence potential resilience responsibility self-awareness self-reliance simplicity wisdom balance calm comfort energy health mindfulness peace relaxation self-control serenity strength work-life-balance acceptance affection appreciation belonging compassion connection empathy family friendship harmony intimacy kindness love loyalty partnership respect trust understanding faith fulfillment gratitude inspiration meaning nature purpose spirituality'.split(' ');

/** An isolated group: members share 5 values nobody else in the DB is matched on. */
async function group(slot, plans) {
  const values = KEYS.slice(slot * 5, slot * 5 + 5);
  py(`db.profiles.update_many({'derived.top_values': {'$in': ${JSON.stringify(values)}}}, {'$set': {'social.discoverable': False}})`);
  const out = [];
  for (const p of plans) out.push(await member(p, { values }));
  rematch(out);
  return out;
}
const main = (page) => page.getByRole('main');
async function community(page, u, section = '') {
  await openApp(page, u);
  await page.goto(`/app/community${section ? '/' + section : ''}`);
  await expect(main(page).getByRole('heading', { name: 'Community', level: 1 })).toBeVisible();
  const got = main(page).getByRole('button', { name: 'Got it' });
  if (await got.isVisible().catch(() => false)) await got.click();
}
/** The alias `viewer` sees for `other` (from the match list). */
function aliasOf(viewer, other) {
  return py(`r = db.match_candidates.find_one({'user_id': ${JSON.stringify(viewer.id)}, 'candidate_id': ${JSON.stringify(other.id)}})\nprint(r and r.get('alias'))`);
}
async function cardFor(page, viewer, other) {
  const cards = main(page).getByRole('article');
  await expect(cards.first()).toBeVisible();
  const key = aliasOf(viewer, other);
  const names = (await cards.getByRole('heading', { level: 3 }).allInnerTexts()).map((t) => t.trim());
  const want = key && key !== 'None' ? key.replace(/[._-]/g, ' ').toLowerCase() : null;
  let i = names.findIndex((n) => want && n.toLowerCase() === want);
  if (i < 0) i = 0;
  return { card: cards.nth(i), alias: names[i], names, key };
}
async function sendInvite(page, viewer, other, { note } = {}) {
  const { card, alias } = await cardFor(page, viewer, other);
  await card.getByRole('button', { name: `Invite ${alias}` }).click();
  const d = page.getByRole('dialog', { name: `Invite ${alias}` });
  await expect(d).toBeVisible();
  if (note) await d.getByRole('textbox').fill(note);
  await d.getByRole('button', { name: 'Send invite' }).click();
  await expect(page.getByText(`Invite sent to ${alias}.`).first()).toBeVisible();
  return { d, alias };
}

test('COM-001 · Not set up', async ({ page }) => {
  const u = await persona({ plan: 'advanced', data: true });
  py(`db.users.update_one({'_id': ${JSON.stringify(u.id)}}, {'$addToSet': {'cohorts': 'beta'}})`);
  await openApp(page, u);
  await page.goto('/app/community');
  await expect(main(page)).toContainText(/Community isn't available for your account yet:|Join the community to see people who share your values\./);
  await expect(main(page).getByRole('link', { name: 'Open Social & privacy' })).toBeVisible();
});

test('COM-002/003 · Safety tips, People like you cards', async ({ page }) => {
  const [a, p] = await group(0, ['advanced', 'premium']);
  await openApp(page, a);
  await page.goto('/app/community');
  const tips = main(page).getByRole('region', { name: 'Stay safe in the community' });
  await expect(tips).toBeVisible();
  await expect(tips.getByRole('link', { name: 'Read the safety guide' })).toBeVisible();
  await tips.getByRole('button', { name: 'Got it' }).click();
  await expect(tips).toHaveCount(0);
  await page.reload();
  await expect(main(page).getByRole('heading', { name: 'People like you' })).toBeVisible();
  await expect(main(page).getByRole('region', { name: 'Stay safe in the community' })).toHaveCount(0);
  const { card } = await cardFor(page, a, p);
  await expect(card).toContainText(/Very similar|Similar|Somewhat similar/);
  await expect(card.getByRole('list', { name: 'Why you match' })).toBeVisible();
  const txt = await card.innerText();
  expect(txt).not.toContain(p.name);
  expect(txt).not.toContain(p.email);
  expect(await card.locator('img').count(), 'no photos on cards').toBe(0);
});

test('COM-004 · Daily page limit (Free: 3)', async () => {
  const [f] = await group(1, ['free', 'advanced']);
  const codes = [];
  for (let i = 0; i < 4; i++) {
    const r = await fetch(`http://localhost:18000/api/v1/social/matches`, { headers: { authorization: `Bearer ${f.token}` } });
    codes.push(r.status);
  }
  expect(codes.slice(0, 3)).toEqual([200, 200, 200]);
  expect([403, 429]).toContain(codes[3]);
});

test('COM-005 · Not interested', async ({ page }) => {
  const [a, p] = await group(2, ['advanced', 'premium']);
  await community(page, a);
  const { card, alias } = await cardFor(page, a, p);
  await card.getByRole('button', { name: `Not interested in ${alias}` }).click();
  await expect(page.getByText(`${alias} won't be suggested for 30 days.`)).toBeVisible();
  await expect(main(page).getByRole('article', { name: alias })).toHaveCount(0);
});

test('COM-006..009/011/012/014/015 · Invite, limits, receive, accept; withdraw', async ({ page, browser }) => {
  const [a, p, f] = await group(3, ['advanced', 'premium', 'free']);
  await community(page, a);
  const { card, alias } = await cardFor(page, a, p);
  await card.getByRole('button', { name: `Invite ${alias}` }).click();
  const d = page.getByRole('dialog', { name: `Invite ${alias}` });
  await expect(d).toContainText('Pick a message');
  await expect(d).toContainText('Add a personal note (optional)');
  await expect(d.getByRole('radio', { name: 'Want to keep each other accountable on our goals?' })).toBeChecked();
  const note = d.getByRole('textbox');
  const max = Number((await d.innerText()).match(/0 of (\d+) characters/)?.[1] || 0);
  expect(max, 'note counter "0 of <max>"').toBeGreaterThan(0);
  await note.fill('x'.repeat(max + 5));
  await d.getByRole('button', { name: 'Send invite' }).click();
  await expect(page.getByText(`Keep the note to ${max} characters.`).first(), 'COM-007').toBeVisible();
  await expect(d).toBeVisible();
  await note.fill('call me +34 600 000 000');
  await d.getByRole('button', { name: 'Send invite' }).click();
  await expect(d.getByRole('alert').or(page.getByRole('region', { name: 'Messages' })).filter({ hasText: /contact details/ }).first()).toBeVisible();
  await note.fill('Hello there');
  await d.getByRole('button', { name: 'Send invite' }).click();
  await expect(d).toHaveCount(0);
  // COM-009
  // receive
  const pp = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await community(pp, p, 'invites');
  await expect(pp.getByRole('banner')).toContainText(/1 new|Community/);
  expect(JSON.stringify(await inbox(p))).toMatch(/INVITE_RECEIVED|invite/i);
  const inv = main(pp).getByRole('article').filter({ hasText: 'Hello there' }).first();
  await expect(inv).toBeVisible();
  await inv.getByRole('button', { name: /^Accept/ }).click();
  await expect(pp.getByRole("region", { name: "Messages" })).toContainText(new RegExp(`You.re now contacts with ${a.name}`), { timeout: 10_000 });
  // sent list on A
  await page.goto('/app/community/invites');
  await main(page).getByRole('tab', { name: 'Sent' }).click();
  await expect(main(page).getByRole('tabpanel', { name: 'Sent' })).toContainText('Accepted');
  // withdraw (to F)
  await page.goto('/app/community');
  const s2 = await sendInvite(page, a, f);
  await page.goto('/app/community/invites');
  await main(page).getByRole('tab', { name: 'Sent' }).click();
  await main(page).getByRole('button', { name: /^Withdraw/ }).first().click();
  await expect(page.getByText(`Invite to ${s2.alias} withdrawn.`)).toBeVisible();
});

test('COM-010 · Free weekly invite limit', async ({ page }) => {
  const [f, a, p] = await group(4, ['free', 'advanced', 'premium']);
  await community(page, f);
  await sendInvite(page, f, a);
  await expect(page.getByRole('dialog')).toHaveCount(0);
  const { card, alias } = await cardFor(page, f, p);
  await card.getByRole('button', { name: `Invite ${alias}` }).click();
  const d = page.getByRole('dialog').last();
  if (await d.getByRole('radio').count()) { await d.getByRole('radio').first().check(); await d.getByRole('button', { name: /^Send/ }).click(); }
  await expect(page.getByText(/Invites per week: you’ve used all 1 for now\. More from/)).toBeVisible();
  await expect(page.getByRole('link', { name: 'See what each plan includes' }).first()).toBeVisible();
});

test('COM-013/016 · Decline and block', async ({ page, browser }) => {
  const [f, a, p] = await group(5, ['free', 'advanced', 'premium']);
  const pa = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await community(pa, a);
  const s1 = await sendInvite(pa, a, f);
  const pq = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await community(pq, p);
  await sendInvite(pq, p, f);
  await community(page, f, 'invites');
  const items = main(page).getByRole('article').filter({ has: page.getByRole('button', { name: /^Decline/ }) });
  await expect(items).toHaveCount(2);
  await items.first().getByRole('button', { name: /^Decline/ }).click();
  await expect(page.getByText(/^Invite from .* declined\. They won't be told\.$/)).toBeVisible();
  await main(page).getByRole('button', { name: /^Block/ }).first().click();
  const cd = page.getByRole('dialog', { name: /^Block .*\?$/ });
  await expect(cd).toBeVisible();
  await cd.getByRole('button', { name: /^Block/ }).click();
  await expect(page.getByText(/ is blocked\.$/)).toBeVisible();
});

test('COM-017/018/020..023 · Contacts and chat', async ({ page, browser }) => {
  const [a, p] = await group(6, ['advanced', 'premium']);
  await community(page, a);
  await sendInvite(page, a, p);
  const pp = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await community(pp, p, 'invites');
  await main(pp).getByRole('button', { name: /^Accept/ }).first().click();
  await expect(pp.getByRole('region', { name: 'Messages' })).toContainText(/You're now contacts with/, { timeout: 10_000 });
  await page.goto('/app/community/contacts');
  const row = main(page).getByRole('article').filter({ hasText: p.name }).first();
  await expect(row).toContainText('No messages yet: say hello.');
  await row.getByRole('link').first().click();
  await expect(main(page).getByRole('region', { name: `Conversation with ${p.name}` })).toBeVisible();
  await expect(main(page)).toContainText('Enter to send, Shift+Enter for a new line.');
  await pp.goto('/app/community/contacts');
  await main(pp).getByRole('article').filter({ hasText: a.name }).first().getByRole('link').first().click();
  const box = main(page).getByRole('textbox', { name: `Message to ${p.name}` });
  await box.fill('Hi!');
  await box.press('Enter');
  await expect(main(page).getByRole('listitem').filter({ hasText: 'Hi!' }).first()).toBeVisible();
  await expect(main(pp).getByRole('listitem').filter({ hasText: 'Hi!' }).first()).toBeVisible({ timeout: 15_000 });
  await expect(main(pp)).toContainText('New messages');
  await box.fill('my email is a@b.co');
  await box.press('Enter');
  const warn = page.getByRole('dialog', { name: 'Share contact details?' });
  await expect(warn).toBeVisible();
  await expect(warn.getByRole('button', { name: 'Send anyway' })).toBeVisible();
  await warn.getByRole('button', { name: /Cancel|Edit|Back/ }).first().click();
  await box.fill('y'.repeat(5000));
  await box.press('Enter');
  await expect(page.getByText(/Keep the message to \d+ characters\./)).toBeVisible();
  // remove contact
  await page.goto('/app/community/contacts');
  await main(page).getByRole('button', { name: `More actions for ${p.name}` }).click();
  await main(page).getByRole('button', { name: 'Remove contact' }).click();
  await page.getByRole('dialog').last().getByRole('button', { name: /Remove/ }).click();
  await expect(page.getByText(`${p.name} was removed from your contacts.`)).toBeVisible();
});

test('COM-025 · Chat on Free', async ({ page, browser }) => {
  const [f, a] = await group(7, ['free', 'advanced']);
  const pa = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await community(pa, a);
  await sendInvite(pa, a, f);
  await community(page, f, 'invites');
  await main(page).getByRole('button', { name: /^Accept/ }).first().click();
  await page.goto('/app/community/contacts');
  await main(page).getByRole('article').filter({ hasText: a.name }).first().getByRole('link').first().click();
  await expect(main(page).getByRole('region', { name: `Conversation with ${a.name}` })).toBeVisible();
  await expect(main(page)).not.toContainText('Chat: available on Advanced.');
  const box = main(page).getByRole('textbox').first();
  await box.fill('Hi!');
  await box.press('Enter');
  await expect(main(page)).toContainText('Hi!');
});

test('COM-026 · Report on a card', async ({ page }) => {
  const [a, p] = await group(8, ['advanced', 'premium']);
  await community(page, a);
  const { card, alias } = await cardFor(page, a, p);
  expect(await card.getByRole('button', { name: /Report/ }).count(), 'Report on a card').toBeGreaterThan(0);
});

test('COM-026b · Report from a received invite', async ({ page, browser }) => {
  const [a, p] = await group(10, ['advanced', 'premium']);
  await community(page, a);
  await sendInvite(page, a, p);
  const pp = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await community(pp, p, 'invites');
  // B-075: report straight from the received invite; it is declined, leaves the box and reaches moderation.
  const invite = main(pp).getByRole('article').first();
  const alias = (await invite.getByRole('heading', { level: 3 }).innerText()).trim();
  await invite.getByRole('button', { name: `Report ${alias}` }).click();
  const d = pp.getByRole('dialog', { name: `Report ${alias}` });
  await d.getByRole('radio', { name: 'Harassment or bullying' }).check();
  await d.getByRole('checkbox', { name: `Also block ${alias}` }).uncheck();
  await d.getByRole('button', { name: 'Send report' }).click();
  await expect(main(pp).getByRole('article', { name: alias })).toHaveCount(0);
  const row = JSON.parse(py(`r = db.abuse_reports.find_one({'reporter': ${JSON.stringify(p.id)}, 'target_user': ${JSON.stringify(a.id)}})\nprint(json.dumps(r and {'context': r['context'], 'reason': r['reason'], 'ref': bool(r.get('ref_id'))}))`));
  expect(row).toEqual({ context: 'invite', reason: 'harassment', ref: true });
  expect(py(`print(db.invites.find_one({'to_user': ${JSON.stringify(p.id)}, 'from_user': ${JSON.stringify(a.id)}})['status'])`)).toBe('declined');
});

test('COM-026c · Report dialog', async ({ page, browser }) => {
  const [a, p] = await group(11, ['advanced', 'premium']);
  await community(page, a);
  await sendInvite(page, a, p);
  const pp = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
  await community(pp, p, 'invites');
  await main(pp).getByRole('button', { name: /^Accept/ }).first().click();
  await page.goto('/app/community/contacts');
  await main(page).getByRole('button', { name: `More actions for ${p.name}` }).click();
  await main(page).getByRole('button', { name: 'Report' }).click();
  const d = page.getByRole('dialog').last();
  await d.getByRole('button', { name: /^Send|^Report/ }).last().click();
  await expect(d.getByText('Choose a reason.')).toBeVisible();
  await d.getByRole('radio', { name: 'Spam or advertising' }).check();
  await d.getByRole('textbox').fill('selling stuff');
  await d.getByRole('button', { name: /^Send|^Report/ }).last().click();
  await expect(page.getByRole('region', { name: 'Messages' })).toContainText('Thanks: our moderators will review your report.');
});

test('COM-028 · Opting out removes you', async ({ page }) => {
  const [a, p] = await group(9, ['advanced', 'premium']);
  await api('PATCH', `/users/${p.id}/profile`, { token: p.token, body: { social: { discoverable: false } } });
  await community(page, a);
  await expect(main(page)).toContainText('No suggestions right now.');
});

// COM-030 · the flag itself is global and the run is parallel: the SPA side is checked with the flag answered off
// for this page only; the API side (404 SOCIAL_OFF) is in backend test_social_rollout.py.
test('COM-030 · Community switched off', async ({ page }) => {
  const u = await persona();
  await page.route('**/api/v1/me/entitlements', async (route) => {
    // A navigation can cancel the request mid-flight ("Response has been disposed"): nothing left to answer then.
    try {
      const res = await route.fetch();
      const json = await res.json();
      await route.fulfill({ response: res, json: { ...json, flags: { ...json.flags, social: false } } });
    } catch { /* request gone */ }
  });
  await openApp(page, u);
  await expect(page.getByRole('navigation').getByRole('link', { name: 'Community' })).toHaveCount(0);
  await page.goto('/app/community');
  await expect(page).toHaveURL(/\/app$/);
  await page.goto('/settings/social');
  const d = page.getByRole('dialog').first();
  await expect(d.getByRole('tab', { name: 'Social & privacy', selected: true })).toBeVisible();
  await expect(d.getByText('Community visibility')).toHaveCount(0);
});
