import { execSync } from 'node:child_process';
import { resolve } from 'node:path';

// DS-17: the BootstrapMade landing template is gone; none of its class names come back.
const TEMPLATE = ['lnk', 'scrollto', 'navbar-mobile', 'mobile-nav-toggle', 'header-scrolled', 'section-header', 'section-bg',
  'btn-get-started', 'data-aos', 'glightbox', 'swiper', 'isotope', 'php-email-form', 'preloader', 'btn-buy', 'sitename'];

test('no template class names in src (DS-17)', () => {
  const root = resolve(__dirname, '../..');
  const pattern = TEMPLATE.map((name) => `\\b${name}\\b`).join('|');
  const hits = execSync(`grep -rnE '${pattern}' . --include='*.js' --include='*.css' --include='*.scss' --exclude-dir=__tests__ || true`,
    { cwd: root, encoding: 'utf8' }).trim();
  expect(hits).toBe('');
});
