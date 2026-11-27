// Addresses of the E2E stack (keep in sync with e2e.env).
export const E2E = {
  api: process.env.E2E_API || 'http://localhost:18000',
  events: process.env.E2E_EVENTS || 'http://localhost:18001',
  mailpit: process.env.E2E_MAILPIT || 'http://localhost:18025',
  app: process.env.E2E_APP || 'http://localhost:3100',
  appPort: 3100,
};
