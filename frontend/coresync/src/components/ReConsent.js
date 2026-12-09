import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import { useAuth } from '../context/AuthContext';
import { consentAPICall } from '../util/api/user.api';
import { legalPath } from '../legal/pages';

/** Legal documents the server can ask the user to (re-)accept (plans/11 I-13.10). */
export const DOCUMENTS = {
  terms: { labelKey: 'reconsent.terms', href: legalPath('terms') },
  privacy: { labelKey: 'reconsent.privacy', href: legalPath('privacy') },
};

/**
 * Shown when the session says `consent_required` is non-empty: the terms or the
 * privacy policy changed since the user last accepted them (or they signed up
 * before versioned consents existed). The user accepts once, or logs out. The
 * server records the version it currently serves (source "reconsent").
 */
export default function ReConsent() {
  const { t } = useTranslation('auth');
  const { profile, setProfile, logout } = useAuth();
  const [state, setState] = useState({ busy: false, error: null });
  const required = (profile?.consent_required || []).filter((kind) => DOCUMENTS[kind]);

  if (!profile?.token || required.length === 0) return null;

  const accept = async () => {
    setState({ busy: true, error: null });
    try {
      for (const kind of required) {
        // eslint-disable-next-line no-await-in-loop
        await consentAPICall(profile._id, profile.token, kind, true, 'reconsent');
      }
      setProfile({ ...profile, consent_required: [] });
    } catch (error) {
      setState({ busy: false, error: error?.message || t('reconsent.failed') });
    }
  };

  const several = required.length > 1;
  return (
    <Modal show backdrop="static" keyboard={false} centered aria-labelledby="reconsent-title">
      <Modal.Header>
        <Modal.Title as="h2" id="reconsent-title" className="h4">
          {several ? t('reconsent.title_several') : t('reconsent.title_single', { document: t(DOCUMENTS[required[0]].labelKey).toLowerCase() })}
        </Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p>{t('reconsent.body')}</p>
        <ul>
          {required.map((kind) => (
            <li key={kind}>
              <a href={DOCUMENTS[kind].href} target="_blank" rel="noreferrer">{t(DOCUMENTS[kind].labelKey)}</a>
            </li>
          ))}
        </ul>
        {state.error && <Alert variant="danger" className="mb-0">{state.error}</Alert>}
      </Modal.Body>
      <Modal.Footer>
        <Button variant="outline-secondary" onClick={() => logout()} disabled={state.busy}>{t('reconsent.log_out')}</Button>
        <Button variant="primary" onClick={accept} disabled={state.busy}>
          {state.busy ? t('reconsent.saving') : t('reconsent.accept')}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
