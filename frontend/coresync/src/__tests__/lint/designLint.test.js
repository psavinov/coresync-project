import { resolve } from 'node:path';
import stylelint from 'stylelint';
import { ESLint } from 'eslint';

const ROOT = resolve(__dirname, '../../..');

const lintCss = async (code, file = 'src/components/Example.module.css') => {
  const { results } = await stylelint.lint({ code, codeFilename: resolve(ROOT, file), configBasedir: ROOT });
  return results[0].warnings.map((w) => w.rule);
};

const lintJs = async (code) => {
  const eslint = new ESLint({ cwd: ROOT });
  const [result] = await eslint.lintText(code, { filePath: resolve(ROOT, 'src/components/Example.js') });
  return result.messages.map((m) => m.ruleId);
};

describe('design-system lint rules (I-09.08)', () => {
  test('stylelint fails on a raw hex, a named colour, !important and an id selector in a module', async () => {
    expect(await lintCss('.a { color: #ff0000; }')).toContain('color-no-hex');
    expect(await lintCss('.a { color: red; }')).toContain('color-named');
    expect(await lintCss('.a { color: var(--cs-text) !important; }')).toContain('declaration-no-important');
    expect(await lintCss('#a { color: var(--cs-text); }')).toContain('selector-max-id');
    expect(await lintCss('.a .b .c .d .e { color: var(--cs-text); }')).toContain('selector-max-specificity');
    expect(await lintCss('.a :global(.b) { color: var(--cs-text); }')).toEqual([]);
  });

  test('tokens.css may hold hex; base/vendor/utilities may use !important', async () => {
    expect(await lintCss(':root { --cs-x: #ffffff; }', 'src/styles/tokens.css')).toEqual([]);
    expect(await lintCss('.a { cursor: pointer !important; }', 'src/styles/utilities.css')).toEqual([]);
    expect(await lintCss(':root { --cs-x: #ffffff; }', 'src/styles/base.css')).toContain('color-no-hex');
  });

  test('ESLint fails on a raw hex in a JSX inline style, but not on variables or tokens', async () => {
    expect(await lintJs("export const A = () => <div style={{ color: '#ff0000' }} />;\n")).toContain('no-restricted-syntax');
    expect(await lintJs('export const A = () => <div style={{ border: `1px solid #abc` }} />;\n')).toContain('no-restricted-syntax');
    expect(await lintJs("export const A = ({ c }) => <div style={{ color: 'var(--cs-text)', '--value-color': c }} />;\n")).toEqual([]);
  });

  test('jsx-a11y strict: a missing label, an icon-only button and autoFocus fail lint (I-04.21)', async () => {
    expect(await lintJs('export const A = () => <label>Email</label>;\n')).toContain('jsx-a11y/label-has-associated-control');
    expect(await lintJs('export const A = () => <button type="button"><svg /></button>;\n')).toContain('jsx-a11y/control-has-associated-label');
    expect(await lintJs('export const A = () => <input autoFocus />;\n')).toContain('jsx-a11y/no-autofocus');
    expect(await lintJs('export const A = () => <div onClick={() => {}} />;\n')).toContain('jsx-a11y/no-static-element-interactions');
    expect(await lintJs('export const A = () => <><label htmlFor="e">Email</label><input id="e" /><button type="button" aria-label="Close"><svg /></button></>;\n')).toEqual([]);
  });

  test('a hard-coded JSX string fails lint; t() and data variables pass (I-01.13)', async () => {
    expect(await lintJs('export function A() { return <p>Hello there</p>; }\n')).toContain('i18next/no-literal-string');
    expect(await lintJs('export function A() { return <input placeholder="Your name" aria-label="x" />; }\n')).toContain('i18next/no-literal-string');
    expect(await lintJs('export function A({ t, name }) { return <p title={t("a.b")}>{t("a.c")} {name} 42</p>; }\n')).toEqual([]);
  });

  test('ESLint bans browser dialogs but allows the confirm() from useConfirm() (I-04.04)', async () => {
    expect(await lintJs("export const a = () => window.alert('x');\n")).toContain('no-restricted-properties');
    expect(await lintJs("export const a = () => window.confirm('x');\n")).toContain('no-restricted-properties');
    expect(await lintJs("export const a = () => alert('x');\n")).toContain('no-restricted-globals');
    expect(await lintJs("export const a = () => confirm('x');\n")).toContain('no-restricted-globals');
    expect(await lintJs('export const a = (confirm) => confirm({ title: "x" });\n')).toEqual([]);
  });
});
