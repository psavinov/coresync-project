// axe-core scans for the E2E suite (I-04.22): WCAG 2.2 A/AA rules on the page as it is, serious and critical
// violations fail the test, and every scan is attached to the Playwright HTML report (an HTML table + raw JSON).
import { expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

export const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];
export const BLOCKING = new Set(['serious', 'critical']);

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/** A small standalone HTML report of one scan's violations (all impacts; blocking ones first). */
export function htmlReport(name, url, violations) {
  const order = { critical: 0, serious: 1, moderate: 2, minor: 3 };
  const rows = [...violations].sort((a, b) => order[a.impact] - order[b.impact]).map((v) => `
    <tr class="${esc(v.impact)}"><td>${esc(v.impact)}</td>
      <td><a href="${esc(v.helpUrl)}">${esc(v.id)}</a><br>${esc(v.help)}</td>
      <td><ul>${v.nodes.map((n) => `<li><code>${esc(n.target.join(' '))}</code><br><small>${esc(n.failureSummary || '')}</small></li>`).join('')}</ul></td></tr>`);
  return `<!doctype html><meta charset="utf-8"><title>axe: ${esc(name)}</title>
<style>body{font:14px system-ui;margin:1.5rem}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:.4rem;vertical-align:top;text-align:left}
.critical td:first-child,.serious td:first-child{color:#b00020;font-weight:600}code{font-size:12px}</style>
<h1>axe: ${esc(name)}</h1><p>${esc(url)} · ${violations.length} rule(s) violated</p>
${violations.length ? `<table><tr><th>Impact</th><th>Rule</th><th>Elements</th></tr>${rows.join('')}</table>` : '<p>No violations.</p>'}`;
}

/** Scan `page` (optionally only `include`), attach the report and fail on serious/critical violations. */
export async function expectNoA11yViolations(page, testInfo, name, { include, exclude } = {}) {
  let builder = new AxeBuilder({ page }).withTags(AXE_TAGS);
  if (include) builder = builder.include(include);
  if (exclude) builder = builder.exclude(exclude);
  const { violations } = await builder.analyze();
  await testInfo.attach(`axe-${name}.html`, { body: htmlReport(name, page.url(), violations), contentType: 'text/html' });
  await testInfo.attach(`axe-${name}.json`, { body: JSON.stringify(violations, null, 2), contentType: 'application/json' });
  const blocking = violations.filter((v) => BLOCKING.has(v.impact))
    .map((v) => `${v.impact} ${v.id}: ${v.help} → ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
  expect.soft(blocking, `serious/critical axe violations on ${name} (${page.url()})`).toEqual([]);
}
