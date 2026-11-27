// Fails fast with a hint when the E2E stack isn't running (`npm run e2e` starts it; `npm run e2e:test` doesn't).
import { waitForReady } from './stack.mjs';
import { clearMailbox } from './helpers.js';

export default async function globalSetup() {
  try {
    await waitForReady(15_000);
  } catch (error) {
    throw new Error(`${error.message}\nStart it with: npm run e2e:up`);
  }
  await clearMailbox();
}
