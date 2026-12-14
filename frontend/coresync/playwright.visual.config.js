// Layout + visual suite per locale (I-01.19, I-01.20). Same isolated compose stack as `npm run e2e`, but the SPA is
// built with VITE_PSEUDO=1 so the pseudo-locale en-XA can be chosen. One project per language × viewport × theme
// (I-09.23): light projects keep the plain `<lang>-<width>` name, dark ones get a `-dark` suffix.
//   npm run test:layout          overflow check at 375 px (en-XA, ru, es; light only)
//   npm run test:visual          screenshots + axe colour contrast (en, ru, es × 375, 768, 1280 × light, dark)
//                                 + the design gallery (/dev/design, DS-09: en × 375, 768, 1280 × light, dark)
//   npm run test:visual:update   accept intentional changes (rewrites e2e/visual/__screenshots__)
import { defineConfig, devices } from '@playwright/test';
import { E2E } from './e2e/config.js';

const LANGS = ['en', 'ru', 'es', 'en-XA'];
const WIDTHS = { 375: { width: 375, height: 812 }, 768: { width: 768, height: 1024 }, 1280: { width: 1280, height: 900 } };
const THEMES = ['light', 'dark'];

export default defineConfig({
  testDir: './e2e/visual',
  testIgnore: 'audit.spec.js',   // design audit screenshots: playwright.audit.config.js
  outputDir: './e2e/.results-visual',
  snapshotPathTemplate: '{testDir}/__screenshots__/{projectName}/{arg}{ext}',
  globalSetup: './e2e/global-setup.js',
  fullyParallel: true,
  retries: 0,
  workers: process.env.E2E_WORKERS ? Number(process.env.E2E_WORKERS) : 4,
  timeout: 120_000,
  expect: { timeout: 10_000, toHaveScreenshot: { maxDiffPixelRatio: 0.01, animations: 'disabled', caret: 'hide' } },
  reporter: [['list'], ['html', { outputFolder: './e2e/.report-visual', open: 'never' }]],
  use: {
    baseURL: E2E.app,
    locale: 'en-GB',
    timezoneId: 'Europe/Madrid',
    serviceWorkers: 'block',
    reducedMotion: 'reduce',
    trace: 'retain-on-failure',
  },
  projects: LANGS.flatMap((lang) => Object.entries(WIDTHS).flatMap(([w, viewport]) => THEMES.map((theme) => ({
    name: theme === 'light' ? `${lang}-${w}` : `${lang}-${w}-${theme}`,
    metadata: { lang, width: Number(w), theme },
    use: { ...devices['Desktop Chrome'], viewport, isMobile: false, hasTouch: Number(w) < 768, colorScheme: theme },
  })))),
  webServer: {
    command: `npx vite build --outDir e2e/.build-visual --emptyOutDir --logLevel warn && npx vite preview --outDir e2e/.build-visual --port ${E2E.appPort} --strictPort`,
    url: E2E.app,
    env: { REACT_APP_CORESYNC_SERVER: E2E.api, REACT_APP_EVENTS_SERVER: E2E.events, REACT_APP_GOOGLE_CLIENT_ID: '',
      VITE_RELEASE: 'e2e', VITE_PSEUDO: '1', VITE_DESIGN_GALLERY: '1',
      VITE_HERO_FIXED: 'L1', VITE_HERO_PIN: '1', VITE_HINTS: 'off' },   // DS-20: no tips in snapshots   // DS-25: snapshots show index 0 (L1 / D1) unless ?hero= pins another
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
