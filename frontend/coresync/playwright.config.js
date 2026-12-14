// Playwright E2E suite (plans/11 I-12.15). `npm run e2e` starts the isolated compose stack (e2e/stack.mjs),
// serves a production build pointed at it on :3100 and runs e2e/tests. Details: e2e/README.md.
import { defineConfig, devices } from '@playwright/test';
import { E2E } from './e2e/config.js';

export default defineConfig({
  testDir: './e2e/tests',
  outputDir: './e2e/.results',
  globalSetup: './e2e/global-setup.js',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: process.env.E2E_WORKERS ? Number(process.env.E2E_WORKERS) : 4,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [['list'], ['html', { outputFolder: './e2e/.report', open: 'never' }]],
  use: {
    baseURL: E2E.app,
    locale: 'en-GB',
    timezoneId: 'Europe/Madrid',
    serviceWorkers: 'block',          // the PWA worker would cache API calls between tests
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    // A fresh production build (~5 s) against the E2E API, served by `vite preview`.
    command: `npx vite build --outDir e2e/.build --emptyOutDir --logLevel warn && npx vite preview --outDir e2e/.build --port ${E2E.appPort} --strictPort`,
    url: E2E.app,
    env: { REACT_APP_CORESYNC_SERVER: E2E.api, REACT_APP_EVENTS_SERVER: E2E.events, REACT_APP_GOOGLE_CLIENT_ID: '', VITE_RELEASE: 'e2e', VITE_WEB_VITALS_SAMPLE_RATE: '1', VITE_HERO_PIN: '1' },
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
