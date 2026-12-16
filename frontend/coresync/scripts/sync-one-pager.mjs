// I-14.17: copy the newest one-pager (docs/CS One-Pager_<year>_latest.pdf at the repo root) to
// public/docs/coresync-one-pager.pdf, the stable URL the landing Contact section links to. The repo-root docs/ folder is
// outside the web image's build context, so the copy is committed; a unit test fails when it is out of date.
import { copyFileSync, existsSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
export const DOCS_DIR = join(here, '..', '..', '..', 'docs');
export const TARGET = join(here, '..', 'public', 'docs', 'coresync-one-pager.pdf');
const PATTERN = /^CS One-Pager_(\d{4})_latest\.pdf$/;

/** The newest one-pager in docs/ (highest year), or null when the folder or file is missing. */
export function latestOnePager(dir = DOCS_DIR) {
  if (!existsSync(dir)) return null;
  const found = readdirSync(dir).map((name) => [name, PATTERN.exec(name)]).filter(([, m]) => m)
    .sort((a, b) => Number(b[1][1]) - Number(a[1][1]));
  return found.length ? join(dir, found[0][0]) : null;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const source = latestOnePager();
  if (!source) {
    console.error(`No "CS One-Pager_<year>_latest.pdf" in ${DOCS_DIR}`);
    process.exit(1);
  }
  copyFileSync(source, TARGET);
  console.log(`Copied ${source} -> ${TARGET}`);
}
