import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const pub = (f) => readFileSync(resolve(__dirname, '../../../public', f), 'utf8');

describe('security.txt and disclosure policy (I-13.17)', () => {
  test('RFC 9116 fields are present and not expired', () => {
    const txt = pub('.well-known/security.txt');
    expect(txt).toMatch(/^Contact: mailto:\S+@\S+$/m);
    expect(txt).toMatch(/^Policy: https:\/\/\S+\/security\.html$/m);
    const expires = new Date(txt.match(/^Expires: (.+)$/m)[1]);
    expect(expires.getTime()).toBeGreaterThan(Date.now());
    expect(expires.getTime() - Date.now()).toBeLessThan(366 * 86400 * 1000);   // RFC: less than a year ahead
  });

  test('the policy page links back to security.txt', () => {
    expect(pub('security.html')).toContain('/.well-known/security.txt');
  });
});
