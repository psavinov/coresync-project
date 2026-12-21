import { test } from '@playwright/test';
import { expect, persona, logIn, api, coachingDemo, E2E } from '../fx.mjs';

// AI coaching v2 (plans/16-ai-coach-v2.md) on Today. Data comes from scripts.seed_coaching_demo (check-in times
// can't be made through the app).
const main = (page) => page.getByRole('main');
const coach = (page) => main(page).getByRole('region', { name: 'Coach' });
const toast = (page) => page.getByRole('region', { name: 'Messages' });

async function coached(page, plan = 'advanced', scenarios = []) {
  const u = await persona({ plan });
  coachingDemo(u, scenarios);
  await logIn(page, u);
  await page.goto('/app');
  return u;
}

test('TOD-019/020 · Coach suggests the time check-ins cluster around; Move applies it', async ({ page }) => {
  const u = await coached(page, 'advanced', ['times']);
  const card = coach(page);
  await expect(card.getByText('AI suggestion')).toBeVisible();
  // the best-time text, or the same move under "At risk this week" when the walk also slips (each action once)
  await expect(card.getByText(/(around 19:\d\d, not 07:00\. Move it to 19:30\?|Moving it to 19:30 could help\.)/)).toBeVisible();
  await card.getByRole('button', { name: 'Move “Coaching demo · Evening walk” to 19:30' }).click();
  await expect(toast(page).getByText('“Coaching demo · Evening walk” is now at 19:30.')).toBeVisible();
  const actions = (await api('GET', `/users/${u.id}/actions`, { token: u.token })).items;
  const walk = actions.find((a) => a.summary === 'Coaching demo · Evening walk');
  expect(walk.start_date).toMatch(/T19:30:00$/);
  await page.reload();
  await expect(coach(page)).toHaveCount(0);                                   // nothing left to suggest
});

test('TOD-021 · "Not now" hides the draft; Undo brings it back', async ({ page }) => {
  await coached(page, 'premium', ['times']);
  await coach(page).getByRole('button', { name: 'Not now: Coaching demo · Evening walk' }).click();
  await expect(toast(page).getByText('Hidden for 4 weeks.')).toBeVisible();
  await toast(page).getByRole('button', { name: 'Undo' }).click();
  await expect(coach(page).getByRole('button', { name: 'Move “Coaching demo · Evening walk” to 19:30' })).toBeVisible();
  await coach(page).getByRole('button', { name: 'Not now: Coaching demo · Evening walk' }).click();
  await page.reload();
  await expect(main(page).getByRole('heading', { level: 1, name: 'Today' })).toBeVisible();
  await expect(coach(page)).toHaveCount(0);
});

test('TOD-022 / PLN-019 · No Coach on Free (403) or without AI opt-in', async ({ page, browser }) => {
  const u = await coached(page, 'free', ['times']);
  await expect(main(page).getByRole('heading', { name: 'Due today' })).toBeVisible();
  await expect(coach(page)).toHaveCount(0);
  const res = await fetch(`${E2E.api}/api/v1/users/${u.id}/ai/reschedule`,
    { headers: { Authorization: `Bearer ${u.token}` } });
  expect(res.status).toBe(403);
  expect((await res.json()).code).toBe('FEATURE_NOT_AVAILABLE');

  const other = await (await browser.newContext()).newPage();               // a second user: a fresh session
  const a = await coached(other, 'advanced', ['times']);
  await api('POST', `/users/${a.id}/consents`, { token: a.token, body: { kind: 'ai_suggestions', granted: false, source: 'settings' } });
  await other.reload();
  await expect(main(other).getByRole('heading', { name: 'Due today' })).toBeVisible();
  await expect(coach(other)).toHaveCount(0);
});

test('TOD-024/025 · At risk this week: the remedy opens the goal; nothing changes', async ({ page }) => {
  const u = await coached(page, 'premium', ['risk']);
  const card = coach(page);
  await expect(card.getByRole('heading', { name: 'At risk this week' })).toBeVisible();
  await expect(card.getByText(/“Coaching demo · Read 20 pages” is due (today|tomorrow) and may slip: done 4 of the last \d+ times\./)).toBeVisible();
  await expect(card.getByText(/Pausing it for now would take your score from \d+ to \d+\.|A smaller version this week still counts\./)).toBeVisible();
  const before = await api('GET', `/users/${u.id}/actions`, { token: u.token });
  await card.getByRole('link', { name: 'Open the goal of “Coaching demo · Read 20 pages”' }).click();
  await expect(page).toHaveURL(/\/app\/goals\//);
  await expect(main(page).getByText('Coaching demo · Read 20 pages')).toBeVisible();
  expect(await api('GET', `/users/${u.id}/actions`, { token: u.token })).toEqual(before);
});

test('TOD-031 · One question about a repeated reason; "Set a reminder" opens the goal', async ({ page }) => {
  await coached(page, 'advanced', ['reasons']);
  const card = coach(page);
  await expect(card.getByRole('heading', { name: 'One question' })).toBeVisible();
  await expect(card.getByText('“Coaching demo · Stretch” keeps slipping your mind. Would a reminder help?')).toBeVisible();
  await card.getByRole('link', { name: 'Set a reminder for “Coaching demo · Stretch”' }).click();
  await expect(page).toHaveURL(/\/app\/goals\//);
});
