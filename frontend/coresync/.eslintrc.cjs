// Same rules CRA used (eslint-config-react-app), without the Jest preset.
const DIALOG_MESSAGE = 'Use useToast() or useConfirm() (components/feedback/FeedbackProvider) instead of browser dialogs.';
const HEX ='/^#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/';

module.exports = {
  root: true,
  extends: ['react-app'],
  env: { browser: true, es2022: true },
  parserOptions: { ecmaVersion: 'latest', sourceType: 'module' },
  rules: {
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
    'no-restricted-properties': ['error', ...['alert', 'confirm', 'prompt'].map((property) => ({
      object: 'window', property, message: DIALOG_MESSAGE,
    }))],
  },
};
