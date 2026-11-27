// Inbox: the bell shows the new-login alert, a second login arrives live over SSE (events service),
// and "Mark all read" clears the count.
import { test, expect } from '@playwright/test';
import { E2E } from '../config.js';
import { createUser, openApp, waitForEmail } from '../helpers.js';

// A device the account hasn't seen: only those raise a new-login alert (auth/security_alerts.py).
const OTHER_DEVICE = 'Mozilla/5.0 (X11; Linux x86_64; rv:130.0) Gecko/20100101 Firefox/130.0';

async function loginElsewhere(user) {
  const res = await fetch(`${E2E.api}/auth/login`, {
    method: 'POST',
    headers: { Authorization: `Basic ${Buffer.from(`${user.email}:${user.password}`).toString('base64')}`, 'X-CoreSync-Client': 'web', 'User-Agent': OTHER_DEVICE },
  });
  expect(res.status).toBe(200);
}

test('bell: new-login alert, live update, mark all read', async ({ page }) => {
  const user = await createUser({ tag: 'inbox' });
  await openApp(page, user);
  const bell = page.getByRole('banner').getByRole('button', { name: /^Notifications/ });
  await expect(bell).toHaveAccessibleName('Notifications (1)');

  await loginElsewhere(user);                         // no reload: the count comes over the event stream
  await expect(bell).toHaveAccessibleName('Notifications (2)');
  await waitForEmail(user.email, { subject: /login/i });   // the alert is emailed too

  await bell.click();
  const inbox = page.getByRole('dialog', { name: 'Notifications' });
  await expect(inbox.getByRole('link', { name: /New login from/ })).toHaveCount(2);
  await expect(inbox.getByRole('link', { name: /New login from Firefox on Linux/ })).toBeVisible();
  // B-013: a fresh alert reads "now" / "N seconds ago", not the UTC offset ("1 hour ago" in Madrid).
  await expect(inbox.getByRole('link', { name: /New login from Firefox on Linux/ })).toHaveAccessibleName(/(now|second)/);
  await inbox.getByRole('button', { name: 'Mark all read' }).click();
  await expect(bell).toHaveAccessibleName('Notifications');
});
