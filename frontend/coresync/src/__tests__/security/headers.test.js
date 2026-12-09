import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { buildCsp, cspDirectives, cspReportUrl, nginxHeaderLines, originOf, securityHeaders } from '../../security/headers';
import { THEME_SCRIPT_CSP_HASH } from '../../theme/headScript';

describe('SPA security headers and CSP (I-13.02)', () => {
  test('strict defaults: no unsafe-inline/eval, no framing, no plugins', () => {
    const csp = buildCsp();
    expect(csp).not.toMatch(/unsafe-inline|unsafe-eval|\*(?!\.)/);
    const d = cspDirectives();
    expect(d['default-src']).toEqual(["'self'"]);
    expect(d['frame-ancestors']).toEqual(["'none'"]);
    expect(d['object-src']).toEqual(["'none'"]);
    expect(d['base-uri']).toEqual(["'self'"]);
    expect(d['worker-src']).toEqual(["'self'"]);
  });

  test('the inline theme script is allowed by its hash only', () => {
    expect(cspDirectives()['script-src']).toEqual(["'self'", `'${THEME_SCRIPT_CSP_HASH}'`, 'https://accounts.google.com/gsi/client']);
  });

  test('the API and events origins are allowed for fetch / SSE, deduplicated', () => {
    const connect = cspDirectives({ apiUrl: 'http://localhost:8000/api', eventsUrl: 'http://localhost:8001' })['connect-src'];
    expect(connect).toEqual(expect.arrayContaining(['http://localhost:8000', 'http://localhost:8001']));
    const same = cspDirectives({ apiUrl: 'https://api.coresync.me', eventsUrl: 'https://api.coresync.me/' })['connect-src'];
    expect(same.filter((s) => s === 'https://api.coresync.me')).toHaveLength(1);
    expect(originOf('')).toBeNull();
    expect(originOf('/relative')).toBeNull();
  });

  test('avatars load from the API and, with S3 storage, the bucket, which uploads also go to (I-05.12)', () => {
    const d = cspDirectives({ apiUrl: 'http://localhost:8000', storageUrl: 'http://localhost:9000/' });
    expect(d['img-src']).toEqual(["'self'", 'data:', 'http://localhost:8000', 'http://localhost:9000']);
    expect(d['connect-src']).toContain('http://localhost:9000');
    expect(cspDirectives()['img-src']).toEqual(["'self'", 'data:']);
  });

  test('report-only mode swaps the header name; other headers are always sent', () => {
    expect(securityHeaders()).toHaveProperty('Content-Security-Policy');
    const ro = securityHeaders({ enforce: false });
    expect(ro).not.toHaveProperty('Content-Security-Policy');
    expect(ro['Content-Security-Policy-Report-Only']).toBe(buildCsp());
    expect(ro).toMatchObject({
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'strict-origin-when-cross-origin',
      'Cross-Origin-Opener-Policy': 'same-origin-allow-popups',
    });
    expect(ro['Permissions-Policy']).toMatch(/camera=\(\)/);
  });

  test('Permissions-Policy names only features browsers recognise (B-031)', () => {
    const policy = securityHeaders()['Permissions-Policy'];
    expect(policy).not.toMatch(/browsing-topics|interest-cohort/);
    expect(policy).toMatch(/geolocation=\(\)/);
  });

  test('violations are reported to the API (I-13.03)', () => {
    const d = cspDirectives({ apiUrl: 'http://localhost:8000/' });
    expect(d['report-uri']).toEqual(['http://localhost:8000/api/v1/csp-reports']);
    expect(d['report-to']).toEqual(['csp']);
    expect(securityHeaders({ apiUrl: 'https://api.coresync.me' })['Reporting-Endpoints'])
      .toBe('csp="https://api.coresync.me/api/v1/csp-reports"');
    expect(cspReportUrl('')).toBe('/api/v1/csp-reports');
    // Report-only mode reports too.
    expect(securityHeaders({ enforce: false })['Content-Security-Policy-Report-Only']).toContain('report-to csp');
  });

  test('nginx lines use `always` so error responses carry the headers too', () => {
    const lines = nginxHeaderLines({ apiUrl: 'http://localhost:8000' }).split('\n');
    expect(lines).toHaveLength(Object.keys(securityHeaders()).length);
    lines.forEach((line) => expect(line).toMatch(/^add_header [A-Za-z-]+ ".*" always;$/));
  });

  test('every nginx location that sets its own header re-includes the snippet', () => {
    const conf = readFileSync(resolve(__dirname, '../../../nginx/default.conf'), 'utf8');
    const blocks = conf.split(/\n\s*location /).slice(1);
    blocks.filter((b) => b.includes('add_header')).forEach((b) => expect(b).toContain('security-headers.inc'));
  });

  test('nginx hides dotfiles but keeps /.well-known/ public (SF-030)', () => {
    const conf = readFileSync(resolve(__dirname, '../../../nginx/default.conf'), 'utf8');
    const rule = conf.match(/location ~ (\S+) \{\s*return 404;/g)?.find((l) => l.includes('well-known'));
    expect(rule).toBeDefined();
    const re = new RegExp(rule.match(/location ~ (\S+) /)[1]);
    ['/.DS_Store', '/img/.DS_Store', '/.git/config', '/.env'].forEach((p) => expect(re.test(p)).toBe(true));
    ['/.well-known/security.txt', '/assets/index-abc.js', '/security.html'].forEach((p) => expect(re.test(p)).toBe(false));
  });

  test('static pages have no inline styles or scripts', () => {
    const html = readFileSync(resolve(__dirname, '../../../public/security.html'), 'utf8');
    expect(html).not.toMatch(/<style|<script(?![^>]*src=)|style="/);
  });
});
