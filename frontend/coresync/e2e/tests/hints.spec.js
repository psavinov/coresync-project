// DS-20: contextual tips. Keyboard and screen reader: the tip is a labelled note after its anchor, reachable with
// Tab, never focused by itself; Esc = "Got it"; the dismissal is on the account, so another device doesn't show it;
// "Turn off tips" hides it at once and the Settings switch reflects it.
import { test, expect } from '@playwright/test';
import { api, createUser, logIn, openApp, seedValueGoalAction } from '../helpers.js';

// The user JSON (with ui_hints) comes back from any profile update; there's no GET for the user document.
const uiHints = async (user) => (await api('PATCH', `/users/${user.id}`, { token: user.token, body: { name: user.name } })).ui_hints;

test.use({ viewport: { width: 1280, height: 900 } });   // the map (and its tip) is desktop-only

const tipOnMap = async (page) => {
  await page.goto('/app/map');
  const tip = page.getByRole('note', { name: 'The whole picture.' });
  await expect(tip).toBeVisible({ timeout: 6000 });   // after the 2 s delay
  return tip;
};

test('reachable by Tab after its anchor, Esc dismisses, gone on another device', async ({ page, browser }) => {
  const user = await createUser({ tag: 'hint' });
  await seedValueGoalAction(user);
  await openApp(page, user);
  const tip = await tipOnMap(page);
  expect(await page.evaluate(() => !!document.activeElement?.closest('[role="note"]'))).toBe(false);   // focus not stolen

  await page.getByRole('button', { name: 'Close map' }).focus();
  await page.keyboard.press('Tab');
  await expect(tip.getByRole('button', { name: 'Got it' })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(tip).toBeHidden();
  await expect(page).toHaveURL(/\/app\/map$/);   // Esc closed the tip, not the map

  await expect.poll(async () => (await uiHints(user))?.dismissed)
    .toEqual(['map.overview']);
  const other = await browser.newContext({ viewport: { width: 1280, height: 900 } });   // "another device"
  const second = await other.newPage();
  await logIn(second, user);
  await second.goto('/app/map');
  await second.waitForTimeout(3000);
  await expect(second.getByRole('note')).toHaveCount(0);
  await other.close();
});

test('Turn off tips hides the tip at once; Settings shows the switch off and can bring tips back', async ({ page }) => {
  const user = await createUser({ tag: 'hintoff' });
  await seedValueGoalAction(user);
  await openApp(page, user);
  const tip = await tipOnMap(page);
  await tip.getByRole('button', { name: 'Turn off tips' }).click();
  await expect(page.getByRole('note')).toHaveCount(0);

  await page.goto('/settings/appearance');
  const tipsSwitch = page.getByRole('dialog').getByLabel('Show tips');
  await expect(tipsSwitch).not.toBeChecked();
  await page.getByRole('dialog').getByRole('button', { name: 'Show all tips again' }).click();
  await expect(tipsSwitch).toBeChecked();
  await expect.poll(async () => uiHints(user))
    .toEqual({ off: false, dismissed: [] });
});

// DS-21: the per-session budget holds across the core flow; three screens with a tip, at most two tips shown.
test('a new user sees at most 2 tips in one session of the core flow', async ({ page }) => {
  const user = await createUser({ tag: 'hintbudget' });
  const seeded = await seedValueGoalAction(user);
  await openApp(page, user);
  const seen = new Set();
  const look = async () => {
    await page.waitForTimeout(3000);   // past the 2 s delay
    // tips are the notes with "Got it" (other notes on a page aren't tips)
    for (const note of await page.getByRole('note').filter({ has: page.getByRole('button', { name: 'Got it' }) }).all()) {
      if (await note.isVisible()) seen.add((await note.innerText()).split('\n')[0]);
    }
  };
  await page.goto('/app/map');
  await look();
  await page.goto(`/app/goals/${seeded.goal._id}?edit=targets`);
  await look();
  await page.keyboard.press('Escape');
  await page.goto('/settings/appearance');
  await look();
  const session = await page.evaluate(() => JSON.parse(sessionStorage.getItem('coresync.hintSession') || '{"shown":[]}'));
  expect(session.shown.length).toBeLessThanOrEqual(2);
  expect(seen.size).toBeGreaterThan(0);
  expect(seen.size).toBeLessThanOrEqual(2);
});
