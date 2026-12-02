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

/** The product's own words (B-026): a copy of backend `util/passwords.CONTEXT_WORDS`; keep the two in step. */
export const CONTEXT_WORDS = [
  'coresync', 'core', 'sync', 'vgf',
  'value', 'values', 'goal', 'goals', 'action', 'actions', 'habit', 'habits', 'target', 'targets',
  'checkin', 'balance', 'focus', 'today', 'report', 'review', 'password', 'login',
  'ценность', 'ценности', 'цель', 'цели', 'действие', 'действия', 'привычка', 'привычки', 'баланс', 'отчет',
  'отчёт', 'пароль',
  'valor', 'valores', 'meta', 'metas', 'objetivo', 'objetivos', 'accion', 'acción', 'acciones', 'habito', 'hábito',
  'habitos', 'hábitos', 'equilibrio', 'informe', 'contraseña',
];

export const STRENGTH_LABELS = ['Very weak', 'Weak', 'Fair', 'Strong', 'Very strong'];
export const MIN_ACCEPTED_SCORE = 2;

/** Resolves to { score: 0..4, label, warning } for the password; userInputs are penalised. */
export async function estimatePasswordStrength(password, userInputs = []) {
  const zxcvbn = await loadZxcvbn();
  const result = zxcvbn.check(password, [...userInputs.filter(Boolean), ...CONTEXT_WORDS]);
  return {
    score: result.score,
    label: STRENGTH_LABELS[result.score],
    warning: result.feedback?.warning || '',
  };
}
