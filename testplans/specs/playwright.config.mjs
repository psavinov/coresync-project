// Test-plan specs (testplans/01–21) against the isolated E2E stack. Run with ./run.sh (see README.md).
import { fileURLToPath } from 'node:url';
import { defineConfig, devices } from '@playwright/test';

const FE = fileURLToPath(new URL('../../frontend/coresync', import.meta.url));

export default defineConfig({
  testDir: './tests',
  outputDir: './.results',
  globalSetup: './global-setup.mjs',
  globalTeardown: './global-teardown.mjs',
  fullyParallel: true,
  retries: 0,
  workers: Number(process.env.W || 4),
  timeout: 90_000,
  expect: { timeout: 8_000 },
  reporter: [['list'], ['json', { outputFile: './results.json' }], ['html', { outputFolder: './.report', open: 'never' }]],
  use: {
    baseURL: 'http://localhost:3100', locale: 'en-GB', timezoneId: 'Europe/Madrid', serviceWorkers: 'block',
    actionTimeout: 8_000, navigationTimeout: 15_000, trace: 'retain-on-failure', screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 900 } } }],
  webServer: {
    cwd: FE,
    // The CSP connect-src is built from these variables when the preview starts, so they must be set here too.
    command: 'npx vite build --outDir e2e/.build --emptyOutDir --logLevel warn && npx vite preview --outDir e2e/.build --port 3100 --strictPort',
    url: 'http://localhost:3100',
    env: { REACT_APP_CORESYNC_SERVER: 'http://localhost:18000', REACT_APP_EVENTS_SERVER: 'http://localhost:18001', REACT_APP_GOOGLE_CLIENT_ID: '', VITE_RELEASE: 'e2e' },
    reuseExistingServer: true,
    timeout: 180_000,
  },
});
