// Same rules CRA used (eslint-config-react-app), without the Jest preset.
const DIALOG_MESSAGE = 'Use useToast() or useConfirm() (components/feedback/FeedbackProvider) instead of browser dialogs.';
const HEX = '/^#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/';

module.exports = {
  root: true,
  extends: ['react-app', 'plugin:jsx-a11y/strict'],
  plugins: ['i18next'],
  overrides: [
    { files: ['src/icons/IconPreview.js', 'src/design/DesignGallery.js'], rules: { 'i18next/no-literal-string': 'off' } },   // dev-only pages
    // CS-19 ceiling: these were above 25 when it was set; splitting them was dropped (SI-030). Lower, never raise.
    { files: ['src/util/api/client.js', 'src/canvas/MyCoreSync.js', 'src/canvas/ActionEditor.js', 'src/components/Header.js',
      'src/canvas/ValueEditor.js', 'src/components/Login.js'], rules: { complexity: ['error', 50] } },
  ],
  env: { browser: true, es2022: true },
  parserOptions: { ecmaVersion: 'latest', sourceType: 'module' },
  rules: {
    // CS-19: no function grows more complex than the most complex one outside the list above (CanvasShell 24).
    complexity: ['error', 25],
    // Design tokens only (I-09.08, plans/09 §9.7.4): no raw hex colours in JSX inline styles.
    'no-restricted-syntax': ['error', {
      selector: `JSXAttribute[name.name='style'] Literal[value=${HEX}]`,
      message: 'Use a design token (var(--cs-*)) or a value colour variable instead of a raw hex colour.',
    }, {
      selector: `JSXAttribute[name.name='style'] TemplateElement[value.raw=/#[0-9a-fA-F]{3,8}\\b/]`,
      message: 'Use a design token (var(--cs-*)) or a value colour variable instead of a raw hex colour.',
    }],
    // I-04.04: blocking browser dialogs are replaced by useToast() and useConfirm(). A local `confirm` from
    // useConfirm() is fine; the global and window.* ones are not. Keeps CRA's confusing-browser-globals list.
    'no-restricted-globals': ['error', ...require('confusing-browser-globals'), ...['alert', 'prompt'].map((name) => ({
      name, message: DIALOG_MESSAGE,
    }))],
    // I-04.21: strict jsx-a11y (extends above) plus: every control has a text label (icon buttons need aria-label).
    'jsx-a11y/control-has-associated-label': ['error', {
      ignoreElements: ['audio', 'canvas', 'embed', 'input', 'textarea', 'tr', 'video'], depth: 3,
    }],
    // I-01.13: user-visible JSX text and text props come from the catalogues (t(), <Trans>). Allowed: brand/data
    // constants rendered through variables, symbols and the dev-only icon preview (override below).
    'i18next/no-literal-string': ['error', {
      mode: 'jsx-only',
      'jsx-attributes': { include: ['label', 'placeholder', 'aria-label', 'title', 'alt', 'confirmLabel', 'cancelLabel', 'closeLabel', 'message'] },
      callees: { exclude: ['i18n(ext)?', 't', 'tc', 'tCanvas', 'tAuth', 'require', 'addEventListener', 'removeEventListener',
        'getElementById', 'querySelector', 'includes', 'indexOf', 'endsWith', 'startsWith', 'match', 'test', 'replace', 'split',
        'fieldProps', 'messageFor', 'errorId', 'invalid', 'useTranslation', 'clickable', 'navItem', 'formatNumber', 'navigate'] },
      words: { exclude: ['[0-9!-/:-@[-`{-~]+', '[A-Z_-]+', '✓', 'Aa', 'CoreSync'] },
      'object-properties': { exclude: ['[A-Z_-]+', 'role', 'aria-hidden', 'focusable'] },
    }],
    'no-restricted-properties': ['error', ...['alert', 'confirm', 'prompt'].map((property) => ({
      object: 'window', property, message: DIALOG_MESSAGE,
    }))],
  },
};
