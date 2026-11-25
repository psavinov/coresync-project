import { readdirSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';

const ROOT = resolve(__dirname, '../..');

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

/** Every app stylesheet outside tokens/base/fonts: utilities, vendor overrides and all CSS Modules (I-09.07). */
export const APP_CSS = [
  'src/styles/utilities.css',
  'src/styles/vendor.css',
  ...walk(resolve(ROOT, 'src')).filter((path) => path.endsWith('.module.css')).map((path) => relative(ROOT, path)).sort(),
];
