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
    // DS-04: the Core / Dawn / Sync / Ink primitive ramps are internal to tokens.css; use the semantic tokens.
    'declaration-property-value-disallowed-list': [{ '/.*/': ['/var\\(\\s*--cs-(core|dawn|sync|ink)-\\d/'] }, { message: 'Use a semantic token, not a primitive ramp (--cs-core-*, --cs-dawn-*, --cs-sync-*, --cs-ink-*)' }],
  },
  overrides: [
    // The token sheet is where hex values live; bootstrap.scss mirrors them for Sass (a test keeps them in sync).
    { files: ['src/styles/tokens.css', 'src/styles/bootstrap.scss'], rules: { 'color-no-hex': null, 'declaration-property-value-disallowed-list': null } },
    // base: reduced motion / theme switching; vendor: beating Bootstrap utilities; utilities: utility semantics.
    { files: ['src/styles/base.css', 'src/styles/vendor.css', 'src/styles/utilities.css'], rules: { 'declaration-no-important': null } },
    { files: ['**/*.scss'], customSyntax: 'postcss-scss' },
    // DS-08: component styles take radius, shadow and motion from tokens (0, none and inherit stay allowed).
    {
      files: ['src/**/*.module.css'],
      rules: {
        'declaration-property-value-disallowed-list': [{
          '/.*/': ['/var\\(\\s*--cs-(core|dawn|sync|ink)-\\d/'],
          '/^border(-[a-z]+)*-radius$/': ['/\\d(px|rem|em|%)/'],
          'box-shadow': ['/\\d(px|rem|em)/'],
          '/^(transition|animation)(-duration|-delay)?$/': ['/(^|[\\s,])[\\d.]+m?s\\b/'],
        }, { message: 'Use the tokens: --cs-radius-*, --cs-shadow-* / --cs-ring-*, --cs-duration-* (DS-08); no primitive ramps' }],
      },
    },
    // DS-24: the global sheets take motion from tokens too (0 and the 0.01ms reduced-motion reset stay allowed);
    // their radius/shadow rules theme Bootstrap internals (inset stripes, autofill fills) and stay as they are.
    {
      files: ['src/styles/base.css', 'src/styles/vendor.css', 'src/styles/utilities.css'],
      rules: {
        'declaration-property-value-disallowed-list': [{
          '/.*/': ['/var\\(\\s*--cs-(core|dawn|sync|ink)-\\d/'],
          '/^(transition|animation)(-duration|-delay)?$/': ['/(^|[\\s,])(?!0(\\.01)?m?s\\b)[\\d.]+m?s\\b/'],
        }, { message: 'Use the tokens: --cs-duration-* (DS-24); no primitive ramps' }],
      },
    },
  ],
};
