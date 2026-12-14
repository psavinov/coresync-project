import { useCallback, useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Modal from 'react-bootstrap/Modal';
import DialogShell from './common/DialogShell';
import { useAuth } from '../context/AuthContext';
import { useConfirm } from './feedback/FeedbackProvider';
import useReauth from './reauth/useReauth';
import { toUserMessage } from '../util/api/errorMessages';
import {
  disableMfaAPICall, enableMfaAPICall, getMfaStatusAPICall, regenerateRecoveryCodesAPICall, setupMfaAPICall,
} from '../util/api/user.api';

/** The otpauth URI as an SVG QR code (one path; the QR library is loaded only when setup starts). */
export function QrCode({ value, label }) {
  const [path, setPath] = useState(null);
  useEffect(() => {
    let live = true;
    import('qrcode-generator').then(({ default: qrcode }) => {
      const qr = qrcode(0, 'M');
      qr.addData(value);
      qr.make();
      const n = qr.getModuleCount();
      let d = '';
      for (let r = 0; r < n; r += 1) for (let c = 0; c < n; c += 1) if (qr.isDark(r, c)) d += `M${c + 4} ${r + 4}h1v1h-1z`;
      if (live) setPath({ d, size: n + 8 });
    });
    return () => { live = false; };
  }, [value]);
  if (!path) return <div style={{ width: 192, height: 192 }} aria-busy="true" />;
  return (
    // Light tokens even in dark mode: scanners need dark modules on a light background.
    <svg role="img" aria-label={label} viewBox={`0 0 ${path.size} ${path.size}`} width="192" height="192"
      shapeRendering="crispEdges" data-bs-theme="light" style={{ background: 'var(--cs-white)' }}>
      <path d={path.d} fill="var(--cs-text)" />
    </svg>
  );
}

function Dialog({ titleId, title, onClose, children, footer, focusKey }) {
  const { t } = useTranslation('common');
  return createPortal(
    <DialogShell className="cs-dialog" onClose={onClose} labelledBy={titleId} focusKey={focusKey}>
      <Modal.Dialog centered fullscreen="sm-down">
        <Modal.Header closeButton={Boolean(onClose)} closeLabel={t('action.close')} onHide={onClose}>
          <Modal.Title as="h2" id={titleId} className="h4">{title}</Modal.Title>
        </Modal.Header>
        <Modal.Body>{children}</Modal.Body>
        <Modal.Footer>{footer}</Modal.Footer>
      </Modal.Dialog>
    </DialogShell>,
    document.body,
  );
}

/** Recovery codes, shown once: copy or download, then confirm they're saved. */
function RecoveryCodes({ codes, onDone }) {
  const { t } = useTranslation('settings');
  const [copied, setCopied] = useState(false);
  const text = codes.join('\n');
  const copy = () => navigator.clipboard?.writeText(text).then(() => setCopied(true), () => {});
  const download = () => {
    const url = URL.createObjectURL(new Blob([`CoreSync recovery codes\n\n${text}\n`], { type: 'text/plain' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'coresync-recovery-codes.txt';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  return (
    <Dialog titleId="mfa-codes-title" title={t('mfa.codes_title')}
      footer={<Button onClick={onDone}>{t('mfa.done')}</Button>}>
      <p>{t('mfa.codes_body')}</p>
      <ul className="list-unstyled font-monospace row row-cols-2 g-1 mb-3" aria-label={t('mfa.codes_title')}>
        {codes.map((code) => <li key={code} className="col">{code}</li>)}
      </ul>
      <div className="d-flex gap-2">
        <Button size="sm" variant="outline-secondary" onClick={copy}>{copied ? t('mfa.copied') : t('mfa.copy')}</Button>
        <Button size="sm" variant="outline-secondary" onClick={download}>{t('mfa.download')}</Button>
      </div>
    </Dialog>
  );
}

/**
 * Settings › Security › Two-step verification (I-13.04): turn on (QR + key, confirm with a code, save recovery
 * codes), new recovery codes, turn off. Every change needs a recent login (the "Confirm it's you" dialog, I-13.06).
 */
export default function TwoStepVerification() {
  const { t } = useTranslation('settings');
  const { profile, setProfile } = useAuth();
  const confirm = useConfirm();
  const { guarded, reauthDialog } = useReauth();
  const userId = profile?._id;
  const [status, setStatus] = useState(null);
  const [setup, setSetup] = useState(null);   // {secret, otpauth_uri}
  const [code, setCode] = useState('');
  const [codes, setCodes] = useState(null);
  const [state, setState] = useState({ status: 'idle', message: '' });
  const busy = state.status === 'busy';

  const load = useCallback(() => {
    if (!userId) return;
    getMfaStatusAPICall(userId, profile?.token, setStatus, () => setStatus({ enabled: Boolean(profile?.mfa_enabled) }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);
  useEffect(() => { load(); }, [load]);

  const fail = (error) => setState(error?.code === 'REAUTH_CANCELLED' ? { status: 'idle', message: '' }
    : { status: 'error', message: toUserMessage(error, t('mfa.failed')) });
  const run = (call, onSuccess) => {
    setState({ status: 'busy', message: '' });
    guarded(call, (data) => { setState({ status: 'idle', message: '' }); onSuccess(data); }, fail);
  };
  const markProfile = (enabled) => setProfile({ ...profile, mfa_enabled: enabled });

  const start = () => run((token, ok, err) => setupMfaAPICall(userId, token, ok, err), (data) => { setCode(''); setSetup(data); });

  // B-081: `?setup=mfa` (the staff banner's "Turn it on") starts the setup once the status is known, as the button does.
  const enabledNow = status?.enabled;
  useEffect(() => {
    if (enabledNow !== false || typeof window === 'undefined') return;
    const url = new URL(window.location.href);
    if (url.searchParams.get('setup') !== 'mfa') return;
    url.searchParams.delete('setup');
    window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash);
    start();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabledNow]);
  const verify = (event) => {
    event?.preventDefault();
    run((token, ok, err) => enableMfaAPICall(userId, token, code.trim(), ok, err), (data) => {
      setSetup(null);
      setCodes(data.recovery_codes);
      markProfile(true);
    });
  };
  const regenerate = () => run((token, ok, err) => regenerateRecoveryCodesAPICall(userId, token, ok, err),
    (data) => setCodes(data.recovery_codes));
  const turnOff = async () => {
    const ok = await confirm({ title: t('mfa.turn_off'), message: t('mfa.off_confirm'), confirmLabel: t('mfa.turn_off'),
      cancelLabel: t('common:action.cancel'), danger: true });
    if (!ok) return;
    run((token, done, err) => disableMfaAPICall(userId, token, done, err), (data) => { setStatus(data); markProfile(false); });
  };

  const enabled = Boolean(status?.enabled);
  return (
    <section aria-labelledby="mfa-section-title" className="cs-setting-row mt-4">
      <div>
        <h3 id="mfa-section-title" className="h6 mb-1">{t('mfa.title')}</h3>
        <p className="mb-0 small text-muted">{enabled ? t('mfa.info_on') : t('mfa.info_off')}</p>
        {enabled && <p className="mb-0 small text-muted">{t('mfa.codes_left', { count: status.recovery_codes_left || 0 })}</p>}
        {state.status === 'error' && !setup && <p className="mb-0 small text-danger" role="alert">{state.message}</p>}
      </div>
      <div className="cs-setting-actions d-flex flex-wrap gap-2 flex-shrink-0">
        {!enabled && <Button size="sm" variant="outline-primary" disabled={busy || !status} onClick={start}>{t('mfa.turn_on')}</Button>}
        {enabled && <Button size="sm" variant="outline-secondary" disabled={busy} onClick={regenerate}>{t('mfa.new_codes')}</Button>}
        {enabled && <Button size="sm" variant="outline-danger" disabled={busy} onClick={turnOff}>{t('mfa.turn_off')}</Button>}
      </div>

      {setup && (
        <Dialog titleId="mfa-setup-title" title={t('mfa.setup_title')} onClose={busy ? undefined : () => setSetup(null)}
          focusKey={busy ? null : state.status}
          footer={(
            <>
              <Button variant="secondary" onClick={() => setSetup(null)} disabled={busy}>{t('common:action.cancel')}</Button>
              <Button onClick={verify} disabled={busy || code.trim().length < 6}>{t('mfa.verify')}</Button>
            </>
          )}>
          <form onSubmit={verify} noValidate>
            <p>{t('mfa.scan')}</p>
            <div className="text-center mb-2"><QrCode value={setup.otpauth_uri} label={t('mfa.qr_label')} /></div>
            <p className="small mb-1">{t('mfa.manual')}</p>
            <p className="font-monospace small text-break user-select-all">{setup.secret.replace(/(.{4})/g, '$1 ').trim()}</p>
            {state.status === 'error' && <Alert variant="danger" role="alert">{state.message}</Alert>}
            <label htmlFor="mfa-setup-code" className="form-label">{t('mfa.code')}</label>
            <input id="mfa-setup-code" data-autofocus type="text" inputMode="numeric" autoComplete="one-time-code"
              className="form-control" value={code} onChange={(e) => setCode(e.target.value)} />
          </form>
        </Dialog>
      )}
      {codes && <RecoveryCodes codes={codes} onDone={() => { setCodes(null); load(); }} />}
      {reauthDialog}
    </section>
  );
}
