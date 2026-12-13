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

/** The server refuses a solution in the first seconds after its challenge was issued (bot_protection.py). */
export const MIN_FILL_MS = 3000;
const MARGIN_MS = 250;

/**
 * B-060: when a solution received now may be sent. A challenge that carries its `issued` time was issued before it
 * was solved, so waiting MIN_FILL_MS from the moment the solution arrived is always enough (whatever the clock
 * difference to the server). A payload without one (tests, other providers) can be sent at once.
 */
export function botCheckReadyAt(payload, receivedAt = Date.now()) {
  try {
    const { salt } = JSON.parse(atob(payload));
    const issued = new URLSearchParams(String(salt).split('?')[1] || '').get('issued');
    return issued ? receivedAt + MIN_FILL_MS + MARGIN_MS : receivedAt;
  } catch {
    return receivedAt;
  }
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
