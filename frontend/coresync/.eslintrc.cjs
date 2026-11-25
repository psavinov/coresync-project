// Same rules CRA used (eslint-config-react-app), without the Jest preset.
module.exports = {
  root: true,
  extends: ['react-app'],
  env: { browser: true, es2022: true },
  parserOptions: { ecmaVersion: 'latest', sourceType: 'module' },
};
