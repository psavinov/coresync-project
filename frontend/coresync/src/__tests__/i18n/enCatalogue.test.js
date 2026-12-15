/**
 * English catalogues (I-01.02, plans/01 §1.2–1.3): semantic keys, i18next placeholders and plurals, and every
 * wording fix from the §1.2 table present with the proposed text.
 */
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const DIR = resolve(__dirname, '../../locales/en');
const NAMESPACES = ['common', 'auth', 'canvas', 'report', 'settings', 'landing', 'errors'];
const load = (ns) => JSON.parse(readFileSync(resolve(DIR, `${ns}.json`), 'utf8'));
const CATALOGUE = Object.fromEntries(NAMESPACES.map((ns) => [ns, load(ns)]));

function flatten(obj, prefix = '') {
  return Object.entries(obj).flatMap(([k, v]) => (v && typeof v === 'object' ? flatten(v, `${prefix}${k}.`) : [[`${prefix}${k}`, v]]));
}
const ENTRIES = Object.fromEntries(NAMESPACES.map((ns) => [ns, Object.fromEntries(flatten(CATALOGUE[ns]))]));
const get = (ns, key) => {
  const value = ENTRIES[ns][key];
  if (value === undefined) throw new Error(`missing ${ns}:${key}`);
  return value;
};

describe('EN catalogue files (I-01.02)', () => {
  test('exactly the planned namespaces (plus quotes) exist and parse', () => {
    const files = readdirSync(DIR).filter((f) => f.endsWith('.json')).map((f) => f.replace('.json', '')).sort();
    expect(files).toEqual([...NAMESPACES, 'quotes'].sort());
  });

  test.each(NAMESPACES)('%s: keys are semantic identifiers, never sentences', (ns) => {
    for (const [key, value] of Object.entries(ENTRIES[ns])) {
      // Lowercase dotted words; error codes (errors.EMAIL_TAKEN) are the one upper-case exception.
      expect(key).toMatch(ns === 'errors' ? /^[A-Za-z0-9_.-]+$/ : /^[a-z0-9_.-]+$/);
      expect(typeof value).toBe('string');
      expect(value.trim()).toBe(value);
      expect(value.length).toBeGreaterThan(0);
    }
  });

  test.each(NAMESPACES)('%s: only i18next {{placeholders}}, and every plural has _one and _other', (ns) => {
    for (const [key, value] of Object.entries(ENTRIES[ns])) {
      expect(value).not.toMatch(/\$\{|%s|\{[a-z]+\}(?!\})/); // no template-literal, printf or single-brace leftovers
      const plural = key.match(/^(.*)_(one|other)$/);
      if (plural) {
        expect(ENTRIES[ns][`${plural[1]}_one`]).toBeDefined();
        expect(ENTRIES[ns][`${plural[1]}_other`]).toBeDefined();
        if (plural[2] === 'other') expect(value).toContain('{{count}}');   // _one may say "this problem"
      }
    }
  });

  test('glossary terms: no "Weight", "child goal", "Lifetime goal", "CORESYNC" or verb "Login" in the copy', () => {
    const all = NAMESPACES.flatMap((ns) => Object.values(ENTRIES[ns])).join('\n');
    expect(all).not.toMatch(/\bWeight\b|child goal|children goals|Lifetime goal|CORESYNC|\bLogin\b|\bLogout\b|\bSignup\b/);
  });

  test('helper texts are at most one sentence (longer goes behind "?" or Learn more)', () => {
    const helps = NAMESPACES.flatMap((ns) => Object.entries(ENTRIES[ns]).filter(([k]) => /(^|[._])help$/.test(k)));
    expect(helps.length).toBeGreaterThan(10);
    // "One idea": short (≤ 90 characters) or at most two sentences; two privacy texts are deliberately explicit.
    const long = helps.filter(([k, v]) => v.length > 90 && v.split(/(?<=[.!?])\s+/).length > 2 && !/privacy\.|social\.location_help/.test(k));
    expect(long).toEqual([]);
  });

  test('quotes: text + author only, doubtful attributions left out (§1.2 #34)', () => {
    const quotes = JSON.parse(readFileSync(resolve(DIR, 'quotes.json'), 'utf8'));
    expect(Object.keys(quotes).sort()).toEqual(['action', 'goal', 'value']);
    for (const list of Object.values(quotes)) {
      expect(list.length).toBeGreaterThanOrEqual(5);
      list.forEach((q) => expect(Object.keys(q).sort()).toEqual(['author', 'text']));
    }
    const authors = Object.values(quotes).flat().map((q) => `${q.author}: ${q.text}`).join('\n');
    expect(authors).not.toMatch(/Elvis Presley|Pablo Picasso: Action|Mahatma Gandhi: The future|Albert Einstein: If you want/);
    // I-01.17: unsourced or misattributed (docs/i18n/quotes-sources.md)
    expect(authors).not.toMatch(/Ralph Waldo Emerson: To be yourself|Confucius: The man who moves|Dale Carnegie: Inaction|Zig Ziglar: You don/);
  });

  test('quotes: every language has the same quotes in the same order (I-01.17)', () => {
    const load = (lang) => JSON.parse(readFileSync(resolve(DIR, '..', lang, 'quotes.json'), 'utf8'));
    const en = load('en');
    for (const lang of ['ru', 'es']) {
      const other = load(lang);
      for (const kind of Object.keys(en)) expect(other[kind]).toHaveLength(en[kind].length);
    }
    const sources = readFileSync(resolve(DIR, '../../../../../docs/i18n/quotes-sources.md'), 'utf8');
    Object.values(en).flat().forEach((q) => expect(sources).toContain(q.author.replace('Benjamin Mays', 'Benjamin E. Mays')));
  });
});

// plans/01 §1.2 "Typos, grammar and clarity fixes": row → [namespace, key, proposed text (or matcher)]. Rows 16 and 30
// (missing-target labels, the "Add ▾" menu) went with the legacy goal cards and toolbar (I-04.27); rows 24 and 25
// (old insight titles, "Values overview") with the legacy report (I-02.25), replaced by `code.*` and `values.title`.
const FIXES = {
  1: [['landing', 'contact.intro', 'Questions, ideas or feedback? Get in touch!']],
  2: [['auth', 'signup.have_account', 'Already have an account?']],
  3: [['auth', 'signup.title', 'Create your account'], ['auth', 'login.title', 'Log in to CoreSync']],
  4: [['auth', 'signup.google', 'Sign up with Google']],
  5: [['auth', 'signup.terms', /^I agree to the Terms and Conditions/]],
  6: [['auth', 'login.open', 'Log in'], ['auth', 'signup.open', 'Sign up'], ['auth', 'profile_menu.log_out', 'Log out'],
    ['auth', 'profile_menu.log_out_everywhere', 'Log out on all devices']],
  7: [['canvas', 'value.editor.catalog_help', "Start typing to find a value. Can't find it? Add your own."]],
  8: [['canvas', 'value.editor.colour_help', 'The colour marks this value and its goals and actions.']],
  9: [['canvas', 'importance.help', 'How important is this to you? 1 = a little, 5 = a lot.']],
  10: [['canvas', 'value.editor.colour_choose', 'Choose a colour']],
  11: [['canvas', 'value.editor.duplicate', 'You already have a value with this name.']],
  12: [['canvas', 'goal.editor.deadline_toggle', 'Set a deadline']],
  13: [['canvas', 'goal.editor.deadline_help', 'A deadline turns a wish into a plan. Leave it off for ongoing goals.']],
  14: [['canvas', 'target.min_help', "The least you'd be happy with."], ['canvas', 'target.mid_help', 'What success looks like.'],
    ['canvas', 'target.max_help', 'Your best-case result.']],
  15: [['canvas', 'goal.editor.help', 'Describe your goal in a few words.']],
  17: [['canvas', 'goal.card.add_action', 'Add action']],
  18: [['canvas', 'goal.empty', 'No goals here yet. Create your first one!']],
  19: [['canvas', 'value.empty', 'You have no values yet. Adding one is a great start!']],
  20: [['report', 'insight.many_high_priority_goals.title', 'More than half of your goals are high priority']],
  21: [['report', 'overview.explain.under', "This value matters a lot to you, but your goals don't reflect it yet. Consider adding a goal or an action."]],
  22: [['report', 'overview.explain.over', "You're investing more here than this value's importance suggests. Is that intentional?"]],
  23: [['report', 'overview.explain.none', "No goals yet. Add one, or lower this value's importance."]],
  27: [['settings', 'general.news', 'Send me CoreSync news'], ['settings', 'general.news_help', 'Only important updates, never spam.']],
  // 28 (location not found) retired with "Locate me" (I-05.19)
  // 29 (gender help) retired with the field (I-05.21)
  31: [['canvas', 'today.due', 'Due today']],          // the due list moved from the bell to Today (I-04.15 / I-08.15)
  32: [['landing', 'hero.subtitle', 'Set goals that match what matters to you, and follow through.']],
  35: [['errors', 'CAPTCHA_FAILED', /^We couldn't verify you're human/], ['errors', 'SERVER_ERROR', /^Something went wrong on our side/]],
};

describe('§1.2 wording fixes have keys with the proposed text (I-01.02)', () => {
  test.each(Object.entries(FIXES))('row #%s', (row, checks) => {
    for (const [ns, key, expected] of checks) {
      if (expected instanceof RegExp) expect(get(ns, key)).toMatch(expected);
      else expect(get(ns, key)).toBe(expected);
    }
  });

  test('row #26: every report insight body is one or two plain sentences', () => {
    const bodies = Object.entries(ENTRIES.report).filter(([k]) => k.endsWith('.body'));
    expect(bodies.length).toBe(4);
    bodies.forEach(([, text]) => expect(text.split(/(?<=[.!?])\s+/).length).toBeLessThanOrEqual(2));
  });

  test('row #33 (reworked by B-046): About is a short pitch and four short steps (values → goals → actions → report)', () => {
    const about = CATALOGUE.landing.about;
    expect(Object.keys(about)).toEqual(['title', 'lead', 'steps', 'help_text', 'help_link']);   // B-121: Help center invite
    expect(about.lead.length).toBeLessThan(200);
    expect(about.help_text.length).toBeLessThan(140);
    expect(about.help_link.length).toBeLessThan(40);
    expect(Object.keys(about.steps)).toEqual(['values', 'goals', 'actions', 'report']);
    Object.values(about.steps).forEach((step) => {
      expect(step.title.length).toBeLessThan(40);
      expect(step.text.length).toBeLessThan(140);
    });
  });

  test('row #34 (quotes) is covered by quotes.json above, 16, 24, 25, 28, 29 and 30 are retired (I-04.27, I-02.25, I-05.19, I-05.21); every row 1–35 is accounted for', () => {
    const covered = new Set([...Object.keys(FIXES).map(Number), 16, 24, 25, 26, 28, 29, 30, 33, 34]);
    for (let row = 1; row <= 35; row += 1) expect(covered.has(row)).toBe(true);
  });
});
