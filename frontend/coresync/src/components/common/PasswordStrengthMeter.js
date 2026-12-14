import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { estimatePasswordStrength, MIN_ACCEPTED_SCORE } from '../../util/passwordStrength';

const TONES = ['danger', 'danger', 'warning', 'success', 'success'];

/** Live, accessible strength hint for a new password (plans/11 I-13.07). */
export default function PasswordStrengthMeter({ password, userInputs = [], id = 'password-strength' }) {
  const { t } = useTranslation('auth');
  const [strength, setStrength] = useState(null);
  const inputsKey = userInputs.join('|');

  useEffect(() => {
    let cancelled = false;
    if (!password) {
      setStrength(null);
      return undefined;
    }
    estimatePasswordStrength(password, inputsKey ? inputsKey.split('|') : [])
      .then((result) => { if (!cancelled) setStrength(result); })
      .catch(() => { if (!cancelled) setStrength(null); });
    return () => { cancelled = true; };
  }, [password, inputsKey]);

  if (!strength) return null;
  const tooWeak = strength.score < MIN_ACCEPTED_SCORE;
  return (
    <div id={id} className="mb-2" aria-live="polite">
      {/* DS-12: own bar; the text below is the accessible equivalent */}
      <div className="cs-meter" data-tone={TONES[strength.score]} aria-hidden="true">
        {[0, 1, 2, 3, 4].map((step) => <span key={step} className={step <= strength.score ? 'cs-meter-on' : ''} />)}
      </div>
      <small className={tooWeak ? 'text-danger' : 'text-muted'}>
        {t('password_strength.label', { label: t(`password_strength.${strength.score}`) })}
        {tooWeak ? ` ${t('password_strength.too_weak')}` : ''}
        {strength.warning ? ` ${strength.warning}` : ''}
      </small>
    </div>
  );
}
