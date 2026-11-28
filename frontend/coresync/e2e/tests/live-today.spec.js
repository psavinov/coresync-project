// Live Today (I-08.17): an action added elsewhere (another device, here the API) with a reminder due in about a
// minute appears on an open Today page once the reminder fires: scheduler → worker → notify() → events service
// SSE → Today refetches due-today. No reload.
import { test, expect } from '@playwright/test';
import { api, createUser, openApp, seedValueGoalAction } from '../helpers.js';

const TZ = 'Europe/Madrid';                 // same as playwright.config timezoneId and the helpers' X-Timezone
const LEAD_MS = 65_000;                     // the reminder's fire time, from now
// The scheduler enqueues `send_due_reminders` at the top of each minute, so the reminder lands within
// LEAD_MS + 60 s (+ worker pick-up and SSE delivery).
const ARRIVAL_MS = LEAD_MS + 60_000 + 30_000;

/** "YYYY-MM-DDTHH:MM:SS" wall-clock time in `tz` (the API stores action dates as naive local times). */
function localIso(date, tz) {
  return new Intl.DateTimeFormat('sv-SE', {
    timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
  }).format(date).replace(' ', 'T');
}

test('a reminder due in a minute appears on Today without a reload', async ({ page }) => {
  test.setTimeout(ARRIVAL_MS + 60_000);
  const fireAt = new Date(Date.now() + LEAD_MS);
  const day = localIso(fireAt, TZ).slice(0, 10);
  test.skip(day !== localIso(new Date(), TZ).slice(0, 10), 'too close to local midnight: the reminder would be tomorrow');

  const user = await createUser({ tag: 'live-today' });
  // Reminders fire in the stored profile timezone (the worker has no request headers).
  await api('PATCH', `/users/${user.id}`, { token: user.token, body: { timezone: TZ } });
  const { goal } = await seedValueGoalAction(user);

  await openApp(page, user);
  const due = page.getByRole('region', { name: 'Due today' });
  await expect(due.getByRole('button', { name: 'Mark Morning run done' })).toBeVisible();
  let reloaded = false;
  page.on('framenavigated', (frame) => { if (frame === page.mainFrame()) reloaded = true; });

  await api('POST', `/users/${user.id}/actions`, {
    token: user.token,
    body: {
      summary: 'Call mum', goal_id: goal._id, type: 'min', repeat: false, notify: true,
      start_date: localIso(fireAt, TZ), end_date: `${day}T23:59:00`,
    },
  });
  // Not there yet: Today only learns about it from the reminder.
  await expect(due.getByRole('button', { name: 'Mark Call mum done' })).toHaveCount(0);

  await expect(due.getByRole('button', { name: 'Mark Call mum done' })).toBeVisible({ timeout: ARRIVAL_MS });
  expect(reloaded).toBe(false);
  await expect(page.getByRole('banner').getByRole('button', { name: /^Notifications \(\d+\)/ })).toBeVisible();
});
