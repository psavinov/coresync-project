// ESLint 10 flat config. The rules of CRA's preset (eslint-config-react-app, which stops at ESLint 8) are listed here
// directly, without its Jest, Flow and TypeScript parts.
import { fixupPluginRules } from '@eslint/compat';
import confusingBrowserGlobals from 'confusing-browser-globals';
import i18next from 'eslint-plugin-i18next';
import importX from 'eslint-plugin-import-x';
import jsxA11y from 'eslint-plugin-jsx-a11y';
import react from 'eslint-plugin-react';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';

const DIALOG_MESSAGE = 'Use useToast() or useConfirm() (components/feedback/FeedbackProvider) instead of browser dialogs.';
const HEX = '/^#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/';

const CRA_RULES = {
  'array-callback-return': 'warn',
  'default-case': ['warn', {commentPattern: '^no default$'}],
  'dot-location': ['warn', 'property'],
  'eqeqeq': ['warn', 'smart'],
  'new-parens': 'warn',
  'no-array-constructor': 'warn',
  'no-caller': 'warn',
  'no-cond-assign': ['warn', 'except-parens'],
  'no-const-assign': 'warn',
  'no-control-regex': 'warn',
  'no-delete-var': 'warn',
  'no-dupe-args': 'warn',
  'no-dupe-class-members': 'warn',
  'no-dupe-keys': 'warn',
  'no-duplicate-case': 'warn',
  'no-empty-character-class': 'warn',
  'no-empty-pattern': 'warn',
  'no-eval': 'warn',
  'no-ex-assign': 'warn',
  'no-extend-native': 'warn',
  'no-extra-bind': 'warn',
  'no-extra-label': 'warn',
  'no-fallthrough': 'warn',
  'no-func-assign': 'warn',
  'no-implied-eval': 'warn',
  'no-invalid-regexp': 'warn',
  'no-iterator': 'warn',
  'no-label-var': 'warn',
  'no-labels': ['warn', {allowLoop: true, allowSwitch: false}],
  'no-lone-blocks': 'warn',
  'no-loop-func': 'warn',
  'no-mixed-operators': ['warn', {
    groups: [['&', '|', '^', '~', '<<', '>>', '>>>'], ['==', '!=', '===', '!==', '>', '>=', '<', '<='], ['&&', '||'], ['in', 'instanceof']],
    allowSamePrecedence: false,
  }],
  'no-multi-str': 'warn',
  'no-global-assign': 'warn',
  'no-unsafe-negation': 'warn',
  'no-new-func': 'warn',
  'no-object-constructor': 'warn',
  'no-new-native-nonconstructor': 'warn',
  'no-new-wrappers': 'warn',
  'no-obj-calls': 'warn',
  'no-octal': 'warn',
  'no-octal-escape': 'warn',
  'no-redeclare': 'warn',
  'no-regex-spaces': 'warn',
  'no-script-url': 'warn',
  'no-self-assign': 'warn',
  'no-self-compare': 'warn',
  'no-sequences': 'warn',
  'no-shadow-restricted-names': 'warn',
  'no-sparse-arrays': 'warn',
  'no-template-curly-in-string': 'warn',
  'no-this-before-super': 'warn',
  'no-throw-literal': 'warn',
  'no-undef': 'error',
  'no-unreachable': 'warn',
  'no-unused-expressions': ['error', {allowShortCircuit: true, allowTernary: true, allowTaggedTemplates: true, enforceForJSX: false}],
  'no-unused-labels': 'warn',
  'no-unused-vars': ['warn', {args: 'none', ignoreRestSiblings: true, caughtErrors: 'none'}],
  'no-use-before-define': ['warn', {functions: false, classes: false, variables: false}],
  'no-useless-computed-key': 'warn',
  'no-useless-concat': 'warn',
  'no-useless-constructor': 'warn',
  'no-useless-escape': 'warn',
  'no-useless-rename': ['warn', {ignoreDestructuring: false, ignoreImport: false, ignoreExport: false}],
  'no-with': 'warn',
  'no-whitespace-before-property': 'warn',
  'react-hooks/exhaustive-deps': 'warn',
  'require-yield': 'warn',
  'rest-spread-spacing': ['warn', 'never'],
  'strict': ['warn', 'never'],
  'unicode-bom': ['warn', 'never'],
  'use-isnan': 'warn',
  'valid-typeof': 'warn',
  'getter-return': 'warn',
  'import-x/first': 'error',
  'import-x/no-amd': 'error',
  'import-x/no-anonymous-default-export': 'warn',
  'import-x/no-webpack-loader-syntax': 'error',
  'react/forbid-foreign-prop-types': ['warn', {allowInPropTypes: true}],
  'react/jsx-no-comment-textnodes': 'warn',
  'react/jsx-no-duplicate-props': 'warn',
  'react/jsx-no-target-blank': 'warn',
  'react/jsx-no-undef': 'error',
  'react/jsx-pascal-case': ['warn', {allowAllCaps: true, ignore: []}],
  'react/no-danger-with-children': 'warn',
  'react/no-direct-mutation-state': 'warn',
  'react/no-is-mounted': 'warn',
  'react/no-typos': 'error',
  'react/require-render-return': 'error',
  'react/style-prop-object': 'warn',
  'react-hooks/rules-of-hooks': 'error',
  'react/jsx-uses-vars': 'warn',
  'react/jsx-uses-react': 'warn',
};

export default [
  { ignores: ['src/__tests__/**', 'src/test-utils/**', 'src/setupTests.js'] },
  {
    files: ['src/**/*.js'],
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'module',
      parserOptions: { ecmaFeatures: { jsx: true } },
      globals: { ...globals.browser, ...globals.node },
    },
    // fixupPluginRules: these two still call context methods that ESLint 10 removed.
    plugins: {
      react: fixupPluginRules(react), 'jsx-a11y': fixupPluginRules(jsxA11y), 'react-hooks': reactHooks, 'import-x': importX, i18next,
    },
    linterOptions: { reportUnusedDisableDirectives: 'off' },   // some comments also say why the code is safe
    settings: { react: { version: '18.2' } },
    rules: {
      ...CRA_RULES,
      ...jsxA11y.flatConfigs.strict.rules,
      // CS-19: no function grows more complex than the most complex one outside the list above (GoalEditor 35). ESLint 9+
      // also counts `?.` and default values, so both ceilings were measured again with ESLint 10 (they were 25 and 50).
      complexity: ['error', 35],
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
      'no-restricted-globals': ['error', ...confusingBrowserGlobals, ...['alert', 'prompt'].map((name) => ({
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
  },
  { files: ['src/icons/IconPreview.js', 'src/design/DesignGallery.js'], rules: { 'i18next/no-literal-string': 'off' } },   // dev-only pages
  // CS-19 ceiling: these were above it when it was set; splitting them was dropped (SI-030). Lower, never raise.
  {
    files: ['src/util/api/client.js', 'src/canvas/MyCoreSync.js', 'src/canvas/ActionEditor.js', 'src/components/Header.js',
      'src/canvas/ValueEditor.js', 'src/components/Login.js'],
    rules: { complexity: ['error', 66] },
  },
];
