import React, { useEffect, useState } from 'react';
import ProgressBar from 'react-bootstrap/ProgressBar';
import { estimatePasswordStrength, MIN_ACCEPTED_SCORE } from '../../util/passwordStrength';

const VARIANTS = ['danger', 'danger', 'warning', 'success', 'success'];

/** Live, accessible strength hint for a new password (plans/11 I-13.07). */
export default function PasswordStrengthMeter({ password, userInputs = [], id = 'password-strength' }) {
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
      <ProgressBar
        now={(strength.score + 1) * 20}
        variant={VARIANTS[strength.score]}
        style={{ height: 6 }}
        aria-hidden="true"
      />
      <small className={tooWeak ? 'text-danger' : 'text-muted'}>
        Password strength: {strength.label}
        {tooWeak ? '. Try a longer phrase or mix in more words.' : ''}
        {strength.warning ? ` ${strength.warning}` : ''}
      </small>
    </div>
  );
}
