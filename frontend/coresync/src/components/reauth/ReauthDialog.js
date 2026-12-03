import { useState } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import { GoogleLogin } from '@react-oauth/google';
import DialogShell from '../common/DialogShell';
import WithGoogle from '../common/WithGoogle';
import { useAuth } from '../../context/AuthContext';
import { reauthAPICall } from '../../util/api/user.api';
import { toUserMessage } from '../../util/api/errorMessages';

/**
 * "Confirm it's you" (I-13.06): asked before a sensitive action when the login is older than 15 minutes. Accounts
 * with a password type it; Google-only accounts sign in with Google again. With two-step verification on, the
 * authenticator code (or a recovery code) is asked too. `onDone(sessionData)` gets the fresh session.
 */
export default function ReauthDialog({ onDone, onCancel }) {
  const { t } = useTranslation('settings');
  const { t: tc } = useTranslation();
  const { profile } = useAuth();
  const usesPassword = profile?.has_password !== false;
  const needsCode = Boolean(profile?.mfa_enabled);
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [recovery, setRecovery] = useState(false);
  const [state, setState] = useState({ status: 'idle', message: '' });
  const busy = state.status === 'busy';

  const send = (proof) => {
    const second = !needsCode ? {} : recovery ? { recovery_code: code.trim() } : { code: code.trim() };
    setState({ status: 'busy', message: '' });
    reauthAPICall(profile.token, { ...proof, ...second }, onDone,
      (error) => setState({ status: 'error', message: toUserMessage(error, t('reauth.failed')) }));
  };
  const submit = (event) => {
    event?.preventDefault();
    if (usesPassword) send({ password });
  };
  const cancel = () => { if (!busy) onCancel(); };

  return createPortal(
    <DialogShell className="cs-dialog" onClose={cancel} labelledBy="reauth-title">
      <Modal.Dialog centered fullscreen="sm-down">
        <form onSubmit={submit} noValidate>
          <Modal.Header closeButton closeLabel={tc('action.close')} onHide={cancel}>
            <Modal.Title as="h2" id="reauth-title" className="h4">{t('reauth.title')}</Modal.Title>
          </Modal.Header>
          <Modal.Body>
            <p>{t('reauth.body')}</p>
            {state.status === 'error' && <Alert variant="danger" role="alert">{state.message}</Alert>}
            {usesPassword && (
              <>
                <label htmlFor="reauth-password" className="form-label">{t('security.current_password')}</label>
                <input id="reauth-password" data-autofocus type="password" autoComplete="current-password"
                  className="form-control mb-2" value={password} onChange={(e) => setPassword(e.target.value)} />
              </>
            )}
            {needsCode && (
              <>
                <label htmlFor="reauth-code" className="form-label">{recovery ? t('mfa.recovery_code') : t('mfa.code')}</label>
                <input id="reauth-code" type="text" inputMode={recovery ? 'text' : 'numeric'} autoComplete="one-time-code"
                  className="form-control" value={code} onChange={(e) => setCode(e.target.value)} />
                <Button variant="link" size="sm" className="px-0" onClick={() => { setRecovery(!recovery); setCode(''); }}>
                  {recovery ? t('mfa.use_app') : t('mfa.use_recovery')}
                </Button>
              </>
            )}
            {!usesPassword && (
              <div className="mt-2">
                <WithGoogle>
                  <GoogleLogin onSuccess={(response) => send({ credential: response.credential })}
                    onError={() => setState({ status: 'error', message: t('reauth.failed') })} />
                </WithGoogle>
              </div>
            )}
          </Modal.Body>
          <Modal.Footer>
            <Button variant="secondary" onClick={cancel} disabled={busy}>{tc('action.cancel')}</Button>
            {usesPassword && (
              <Button type="submit" disabled={busy || !password || (needsCode && !code.trim())}>
                {busy ? t('reauth.checking') : t('reauth.confirm')}
              </Button>
            )}
          </Modal.Footer>
        </form>
      </Modal.Dialog>
    </DialogShell>,
    document.body,
  );
}
