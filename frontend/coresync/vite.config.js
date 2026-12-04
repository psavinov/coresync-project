/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { securityHeaders } from './src/security/headers.js';
import { helpMarkdown } from './scripts/markdown.mjs';

// Source files keep the .js extension (CRA convention), so JSX is enabled for .js too.
const JSX_IN_JS = /src\/.*\.jsx?$/;

// Preload the Latin subset of Inter (the one every page needs) so text doesn't wait for CSS discovery.
function preloadInter() {
  return {
    name: 'preload-inter',
    transformIndexHtml: {
      order: 'post',
      handler(html, ctx) {
        const file = Object.keys(ctx.bundle || {}).find((name) => /inter-latin-wght-normal.*\.woff2$/.test(name));
        if (!file) return html;
        return html.replace('</head>', `    <link rel="preload" as="font" type="font/woff2" href="/${file}" crossorigin>\n  </head>`);
      },
    },
  };
}

export default defineConfig({
  plugins: [react({ include: JSX_IN_JS }), preloadInter(), helpMarkdown()],   // help pages: .md → HTML at build (I-14.14)
  // Keep the existing REACT_APP_* variable names (Envs.sh, CI); read via import.meta.env.
  envPrefix: ['VITE_', 'REACT_APP_'],
  // Bootstrap 5.3 still uses Sass @import; quiet its deprecation noise until Bootstrap 6 (plans/09 §9.2).
  // CSS Modules (I-09.07): `foo-bar` in X.module.css is `styles.fooBar` in JS.
  css: { modules: { localsConvention: 'camelCaseOnly' }, preprocessorOptions: { scss: { api: 'modern-compiler', quietDeps: true, silenceDeprecations: ['import', 'global-builtin', 'color-functions', 'if-function'] } } },
  esbuild: { loader: 'jsx', include: JSX_IN_JS, exclude: [] },
  optimizeDeps: { esbuildOptions: { loader: { '.js': 'jsx' } } },
  server: { port: 3000, strictPort: true },   // the backend's default CORS_ORIGINS is http://localhost:3000
  // `vite preview` (E2E, Lighthouse) sends the same security headers + CSP as the nginx image (I-13.02). The dev
  // server doesn't: Vite injects inline scripts for hot reload.
  preview: {
    port: 3000,
    strictPort: true,
    headers: securityHeaders({
      apiUrl: process.env.REACT_APP_CORESYNC_SERVER,
      eventsUrl: process.env.REACT_APP_EVENTS_SERVER,
      storageUrl: process.env.REACT_APP_STORAGE_SERVER,
      enforce: process.env.CSP_ENFORCE !== 'false',
    }),
  },
  // Source maps are 'hidden' (no sourceMappingURL in bundles, nginx 404s *.map); the API reads them
  // from SOURCEMAP_DIR to de-minify client errors (I-12.12).
  // The big lazy chunk is the password-strength dictionary (zxcvbn), fetched on the sign-up form only.
  // Scripts are never inlined as data: URLs (ALTCHA's worker file would be): the CSP allows workers from 'self' only.
  build: { outDir: 'build', sourcemap: 'hidden', chunkSizeWarningLimit: 700, assetsInlineLimit: (file) => (file.endsWith('.js') ? false : undefined) },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/setupTests.js'],
    include: ['src/**/*.test.js'],
    mockReset: true,          // same semantics as CRA's `resetMocks: true`
    // Only CSS Modules are processed, unscoped, so tests can keep querying `.canvas-value-node` etc.
    css: { include: /\.module\.css$/, modules: { classNameStrategy: 'non-scoped' } },
    env: {
      REACT_APP_CORESYNC_SERVER: 'http://api.test',
      REACT_APP_GOOGLE_CLIENT_ID: 'google-client-id',
    },
    coverage: {
      provider: 'v8',
      include: ['src/**/*.js'],
      exclude: ['src/index.js', 'src/setupTests.js', 'src/test-utils/**', 'src/**/*.test.js'],
      reporter: ['text-summary', 'json-summary', 'html'],
      thresholds: { lines: 90, branches: 85 },
    },
  },
});
