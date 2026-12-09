// Shared by the layout and visual specs: a seeded user and the screens to visit, in a given language.
import { expect } from '@playwright/test';
import { answerCookieNotice, api, createUser, firstLink, seedValueGoalAction, waitForEmail } from '../helpers.js';

export const LANG_KEY = 'coresync.lang';

/** The page is ready: its h1 is shown, no skeleton (aria-busy) is left and web fonts are loaded. */
export async function settled(page) {
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
  await page.evaluate(() => document.fonts.ready);
}

/** Device language before the first page load (anonymous pages, and en-XA, which accounts can't store). */
export async function useDeviceLanguage(page, lang) {
  await page.addInitScript(([key, value]) => { try { localStorage.setItem(key, value); } catch { /* ignore */ } }, [LANG_KEY, lang]);
}

/** Log in through `/?login=1` (B-015), which works when the header has collapsed into a menu (375 px). */
export async function logInAnyWidth(page, user) {
  await page.goto('/?login=1');
  const dialog = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await dialog.getByLabel('Email').fill(user.email);
  await dialog.getByLabel('Password', { exact: true }).fill(user.password);
  await dialog.getByRole('button', { name: 'Log in' }).click();
  await expect(dialog).toBeHidden();
  await answerCookieNotice(page);
}

/** A user with one value, goal and done check-in, logged in, with the UI in `lang` (and the account `theme`). */
export async function signedInAs(page, lang, tag, { verified = false, theme } = {}) {
  const accountLang = lang === 'en-XA' ? 'en' : lang;
  const user = await createUser({ tag, language: accountLang, name: 'Alex Morgan', theme });
  if (verified) {   // no "confirm your email" banner (it shows the unique address)
    const mail = await waitForEmail(user.email);
    const token = new URL(firstLink(mail.text, '/verify-email')).searchParams.get('token');
    await api('POST', '/auth/verify-email', { body: { token } });
  }
  const seeded = await seedValueGoalAction(user, { value: 'Health', goal: 'Run 5k', action: 'Morning run' });
  await api('POST', `/users/${user.id}/actions/${seeded.action._id}/logs`, {
    token: user.token, body: { date: new Date().toISOString().slice(0, 10), status: 'done' },
  });
  await logInAnyWidth(page, user);
  if (lang === 'en-XA') await useDeviceLanguage(page, lang);
  return { user, ...seeded };
}

/** [name, path] of the signed-in screens. */
export const appScreens = ({ value, goal }) => [
  ['today', '/app'], ['values', '/app/values'], ['value', `/app/values/${value._id}`], ['goal', `/app/goals/${goal._id}`],
  ['report', '/app/report'], ['review', '/app/review'], ['settings', '/settings'],
];
