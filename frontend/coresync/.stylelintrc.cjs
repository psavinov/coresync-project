// Design-system guard rails (I-09.08, plans/09 §9.6): colours only from tokens.css, no !important fights,
// no specificity escalation. Formatting is not linted here.
module.exports = {
  rules: {
    'color-no-hex': true,
    'color-named': 'never',
    'color-no-invalid-hex': true,
    'declaration-no-important': true,
    'selector-max-specificity': ['0,4,4', { ignoreSelectors: [':global'] }],
    'selector-max-id': 0,
    'declaration-block-no-duplicate-properties': [true, { ignore: ['consecutive-duplicates-with-different-values'] }],
    'block-no-empty': true,
  },
  overrides: [
    // The token sheet is where hex values live; bootstrap.scss mirrors them for Sass (a test keeps them in sync).
    { files: ['src/styles/tokens.css', 'src/styles/bootstrap.scss'], rules: { 'color-no-hex': null } },
    // base: reduced motion / theme switching; vendor: beating Bootstrap utilities; utilities: utility semantics.
    { files: ['src/styles/base.css', 'src/styles/vendor.css', 'src/styles/utilities.css'], rules: { 'declaration-no-important': null } },
    { files: ['**/*.scss'], customSyntax: 'postcss-scss' },
  ],
};
