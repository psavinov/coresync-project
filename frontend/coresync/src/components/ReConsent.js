import React, { useState } from 'react';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import { useAuth } from '../context/AuthContext';
import { consentAPICall } from '../util/api/user.api';

/** Legal documents the server can ask the user to (re-)accept (plans/11 I-13.10). */
export const DOCUMENTS = {
  terms: { label: 'Terms of service', href: '/terms' },
  privacy: { label: 'Privacy policy', href: '/privacy' },
};

/**
 * Shown when the session says `consent_required` is non-empty: the terms or the
 * privacy policy changed since the user last accepted them (or they signed up
 * before versioned consents existed). The user accepts once, or logs out. The
 * server records the version it currently serves (source "reconsent").
 */
export default function ReConsent() {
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
      setState({ busy: false, error: error?.message || 'Could not save, please try again.' });
    }
  };

  const several = required.length > 1;
  return (
    <Modal show backdrop="static" keyboard={false} centered aria-labelledby="reconsent-title">
      <Modal.Header>
        <Modal.Title as="h2" id="reconsent-title" className="h4">
          {several ? 'We updated our terms' : `We updated our ${DOCUMENTS[required[0]].label.toLowerCase()}`}
        </Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p>Please review and accept the current version to keep using CoreSync:</p>
        <ul>
          {required.map((kind) => (
            <li key={kind}>
              <a href={DOCUMENTS[kind].href} target="_blank" rel="noreferrer">{DOCUMENTS[kind].label}</a>
            </li>
          ))}
        </ul>
        {state.error && <Alert variant="danger" className="mb-0">{state.error}</Alert>}
      </Modal.Body>
      <Modal.Footer>
        <Button variant="outline-secondary" onClick={() => logout()} disabled={state.busy}>Log out</Button>
        <Button variant="primary" onClick={accept} disabled={state.busy}>
          {state.busy ? 'Saving…' : 'Accept and continue'}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
