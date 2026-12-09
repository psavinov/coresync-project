// B-033: logging in to an account with two-step verification focuses the code field, so the code can be typed at once.
import { createHmac } from 'node:crypto';
import { test, expect } from '@playwright/test';
import { api, createUser } from '../helpers.js';

/** RFC 6238 TOTP (SHA-1, 6 digits, 30 s), as authenticator apps compute it (backend auth/totp.py). */
function totp(base32Secret, at = Date.now()) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bits = '';
  for (const ch of base32Secret.replace(/=+$/, '').toUpperCase()) bits += alphabet.indexOf(ch).toString(2).padStart(5, '0');
  const key = Buffer.from(bits.match(/.{8}/g).map((byte) => parseInt(byte, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(at / 30_000)));
  const mac = createHmac('sha1', key).update(counter).digest();
  const offset = mac[mac.length - 1] & 0xf;
  return String((mac.readUInt32BE(offset) & 0x7fffffff) % 1_000_000).padStart(6, '0');
}

test('login → the MFA code step has focus; typing goes straight into it', async ({ page }) => {
  const user = await createUser({ tag: 'mfa-focus' });
  const { secret } = await api('POST', `/users/${user.id}/mfa/setup`, { token: user.token, body: {} });
  await api('POST', `/users/${user.id}/mfa/enable`, { token: user.token, body: { code: totp(secret) } });

  await page.goto('/');
  await page.getByRole('banner').getByRole('button', { name: 'Log in' }).click();
  const dialog = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await expect(dialog.getByLabel('Email')).toBeFocused();
  await dialog.getByLabel('Email').fill(user.email);
  await dialog.getByLabel('Password', { exact: true }).fill(user.password);
  await dialog.getByRole('button', { name: 'Log in' }).click();

  const code = dialog.locator('#login-mfa-code');
  await expect(code).toBeFocused();
  await page.keyboard.type('123');
  await expect(code).toHaveValue('123');
});
