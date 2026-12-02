import React, { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { apiUrl } from '../../util/api/client';
import workerUrl from 'altcha/worker?url';

/**
 * Self-hosted, accessible bot check (plans/11 I-13.08): the ALTCHA widget solves a
 * small proof-of-work challenge from our own API (`GET /auth/challenge`) in the
 * background. No third-party requests, no puzzles. `onChange(payload | '')` gets
 * the solution to send as `altcha` with the form.
 */
export default function BotCheck({ onChange }) {
  const ref = useRef(null);

  useEffect(() => {
    let cancelled = false;
    import('./altchaWidget').catch(() => {});   // registers <altcha-widget> (CSP-friendly external build)
    const widget = ref.current;
    const handle = (event) => {
      if (cancelled) return;
      const { state, payload } = event.detail || {};
      onChange(state === 'verified' && payload ? payload : '');
    };
    widget?.addEventListener('statechange', handle);
    return () => {
      cancelled = true;
      widget?.removeEventListener('statechange', handle);
    };
  }, [onChange]);

  return (
    <div className="d-flex justify-content-center mt-4">
      <altcha-widget
        ref={ref}
        challengeurl={apiUrl('/auth/challenge')}
        workerurl={workerUrl}
        auto="onload"
        hidelogo=""
        hidefooter=""
      />
    </div>
  );
}

/** Hidden field people never see or fill in; bots that fill every input reveal themselves. */
export function Honeypot({ value, onChange }) {
  const { t } = useTranslation('auth');
  return (
    <div aria-hidden="true" style={{ position: 'absolute', left: '-10000px', width: 1, height: 1, overflow: 'hidden' }}>
      <label htmlFor="website">{t('bot_check.honeypot')}</label>
      <input id="website" name="website" type="text" tabIndex={-1} autoComplete="off"
        value={value} onChange={(event) => onChange(event.target.value)} />
    </div>
  );
}
