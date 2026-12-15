/**
 * BR-05: every error code the API can send to the SPA's users has a message in en, es and ru, so nobody sees the
 * server's English text. Codes only staff (admin screens, English) or API clients (webhooks, token endpoint,
 * beacons) can get are listed below with the reason.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';

const SRC = resolve(__dirname, '../../../../../backend/src');
const NOT_FOR_USERS = new Set([
  'CODE',   // a docstring's example
  // staff screens (English only)
  'EMAIL_NOT_VERIFIED', 'NOT_ALLOWED', 'OWN_SESSIONS', 'TICKET_NO_EMAIL', 'LAST_ADMIN', 'OWN_ADMIN_ROLE', 'UNKNOWN_ROLE',
  'ROLE_EXISTS', 'ROLE_IN_USE', 'ROLE_IS_DEFAULT', 'ROLE_BUILT_IN', 'FLAG_EXISTS', 'EXPERIMENT_EXISTS', 'EXPERIMENT_LOCKED',
  'EXPERIMENT_STATE', 'TEMPLATE_EXISTS',
  // API clients only
  'WEBHOOK_LIMIT', 'WEBHOOK_URL_NOT_ALLOWED', 'ORIGIN_NOT_ALLOWED', 'INVALID_BEACON',
  // handled by the screen that sends it, with its own text
  'CONTENT_BLOCKED', 'CONTENT_WARNING', 'INVALID_IMAGE', 'INVITE_PENDING', 'NOT_DISCOVERABLE', 'SOCIAL_SUSPENDED',
  'STALE_ORDER', 'UPLOAD_EXPIRED', 'UPLOAD_MISSING',
]);

function pyFiles(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return name === 'tests' || name === '__pycache__' ? [] : pyFiles(path);
    return name.endsWith('.py') ? [path] : [];
  });
}

const codes = new Set(pyFiles(SRC).flatMap((f) => [...readFileSync(f, 'utf8').matchAll(/error\([^)]*?code="([A-Z_]+)"/gs)]
  .map((m) => m[1])));

test('the scan finds the API\'s codes', () => {
  expect(codes.size).toBeGreaterThan(60);
  expect(codes).toContain('BILLING_DISABLED');
});

test.each(['en', 'es', 'ru'])('every user-facing error code is translated (%s)', (lang) => {
  const catalogue = JSON.parse(readFileSync(resolve(__dirname, `../../locales/${lang}/errors.json`), 'utf8'));
  expect([...codes].filter((c) => !NOT_FOR_USERS.has(c) && !(c in catalogue)).sort()).toEqual([]);
});
