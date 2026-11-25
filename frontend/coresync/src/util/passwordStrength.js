/**
 * Password strength estimation with zxcvbn-ts (plans/11 I-13.07).
 * Runs locally in the browser (no network); the dictionaries are lazy-loaded
 * the first time a password is checked, so they don't weigh on the main bundle.
 * The backend enforces the same idea (zxcvbn + breached-password list).
 */
let loader = null;

async function loadZxcvbn() {
  if (!loader) {
    loader = Promise.all([
      import('@zxcvbn-ts/core'),
      import('@zxcvbn-ts/language-common'),
      import('@zxcvbn-ts/language-en'),
    ]).then(([core, common, en]) => {
      const options = {
        dictionary: { ...common.dictionary, ...en.dictionary },
        graphs: common.adjacencyGraphs,
        translations: en.translations,
      };
      return new core.ZxcvbnFactory(options);
    });
  }
  return loader;
}

export const STRENGTH_LABELS = ['Very weak', 'Weak', 'Fair', 'Strong', 'Very strong'];
export const MIN_ACCEPTED_SCORE = 2;

/** Resolves to { score: 0..4, label, warning } for the password; userInputs are penalised. */
export async function estimatePasswordStrength(password, userInputs = []) {
  const zxcvbn = await loadZxcvbn();
  const result = zxcvbn.check(password, userInputs.filter(Boolean));
  return {
    score: result.score,
    label: STRENGTH_LABELS[result.score],
    warning: result.feedback?.warning || '',
  };
}
