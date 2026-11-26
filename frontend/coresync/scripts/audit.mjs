// `npm run audit`: npm audit of production dependencies, failing on any advisory that isn't in
// audit-allowlist.json (or whose review date has passed). Part of `make check` (I-12.16).
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

const allow = JSON.parse(readFileSync(new URL('../audit-allowlist.json', import.meta.url))).packages;
let report;
try {
  report = execFileSync('npm', ['audit', '--omit=dev', '--json'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
} catch (error) {
  report = error.stdout;              // npm audit exits 1 when it finds anything
}
const vulnerable = Object.entries(JSON.parse(report).vulnerabilities || {});
const today = new Date().toISOString().slice(0, 10);
const problems = [];
for (const [name, info] of vulnerable) {
  const entry = allow[name];
  if (!entry) problems.push(`${name} (${info.severity}): not in audit-allowlist.json`);
  else if (entry.review_by < today) problems.push(`${name}: allowlist entry expired on ${entry.review_by} (${entry.task})`);
}
for (const [name, entry] of vulnerable.filter(([n]) => allow[n])) console.log(`allowed: ${name} (${entry.severity}) → ${allow[name].task}`);
if (problems.length) {
  console.error(`npm audit: ${problems.length} problem(s)\n  ${problems.join('\n  ')}`);
  process.exit(1);
}
console.log(`npm audit: ${vulnerable.length} known advisory package(s), all allowlisted`);
