// Design audit screenshots (DS-01, reused by DS-24 for before/after): every route, full page, English,
// 375 / 768 / 1280 px × light / dark. Not a test of anything: it only writes PNGs.
//   npm run design:audit                    → e2e/.audit/<width>-<theme>/<screen>.png
//   AUDIT_DIR=/some/folder npm run design:audit
// Same isolated stack as `npm run e2e` (start it with `npm run e2e:up`).
import { defineConfig, devices } from '@playwright/test';
import { E2E } from './e2e/config.js';

const WIDTHS = { 375: { width: 375, height: 812 }, 768: { width: 768, height: 1024 }, 1280: { width: 1280, height: 900 } };
const THEMES = ['light', 'dark'];

export default defineConfig({
  testDir: './e2e/visual',
  testMatch: 'audit.spec.js',
  outputDir: './e2e/.results-audit',
  globalSetup: './e2e/global-setup.js',
  fullyParallel: true,
  retries: 0,
  workers: process.env.E2E_WORKERS ? Number(process.env.E2E_WORKERS) : 4,
  timeout: 240_000,
  reporter: [['list']],
  use: {
    baseURL: E2E.app,
    locale: 'en-GB',
    timezoneId: 'Europe/Madrid',
    serviceWorkers: 'block',
    reducedMotion: 'reduce',
  },
  projects: Object.entries(WIDTHS).flatMap(([w, viewport]) => THEMES.map((theme) => ({
    name: `${w}-${theme}`,
    metadata: { width: Number(w), theme },
    use: { ...devices['Desktop Chrome'], viewport, isMobile: false, hasTouch: Number(w) < 768, colorScheme: theme },
  }))),
  webServer: {
    command: `npx vite build --outDir e2e/.build-audit --emptyOutDir --logLevel warn && npx vite preview --outDir e2e/.build-audit --port ${E2E.appPort} --strictPort`,
    url: E2E.app,
    env: { REACT_APP_CORESYNC_SERVER: E2E.api, REACT_APP_EVENTS_SERVER: E2E.events, REACT_APP_GOOGLE_CLIENT_ID: '', VITE_RELEASE: 'e2e', VITE_HINTS: 'off' },
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
