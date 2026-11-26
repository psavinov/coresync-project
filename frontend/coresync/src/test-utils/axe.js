import axe from 'axe-core';

// Rules that need layout or real colours can't run in jsdom; the browser run (I-04.22) covers them.
const JSDOM_UNSUPPORTED = { 'color-contrast': { enabled: false }, region: { enabled: false } };

/**
 * axe violations in `node` (I-04.21), as "rule: target" strings, so a failing test names the problem.
 * Component tests: `expect(await axeViolations(container)).toEqual([])`.
 */
export async function axeViolations(node = document.body, rules = {}) {
  const { violations } = await axe.run(node, { iframes: false, rules: { ...JSDOM_UNSUPPORTED, ...rules } });
  return violations.map((v) => `${v.id}: ${v.nodes.map((n) => `${n.target.join(" ")} ${n.html.slice(0, 120)}`).join(", ")}`);
}
