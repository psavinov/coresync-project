import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../context/AuthContext';
import { useConfirm, useToast } from './feedback/FeedbackProvider';
import useReauth from './reauth/useReauth';
import { toUserMessage } from '../util/api/errorMessages';
import { isCancelled, passkeysSupported } from '../util/webauthn';
import {
  addPasskey, deletePasskeyAPICall, listPasskeysAPICall, renamePasskeyAPICall,
} from '../util/api/passkey.api';

const asCallback = (promise, ok, fail) => promise.then(ok, fail);
const SEPARATOR = ' · ';

/**
 * Passkeys in Settings → Security (I-13.20): list, add (browser dialog), rename, remove. Adding and removing need a
 * recent login; `useReauth` asks for it and retries. Cancelling the browser's dialog is not an error.
 */
export default function Passkeys() {
  const { t, i18n } = useTranslation('settings');
  const { t: tc } = useTranslation();
  const { profile } = useAuth();
  const confirm = useConfirm();
  const toast = useToast();
  const { guarded, reauthDialog } = useReauth();
  const userId = profile?._id;
  const supported = passkeysSupported();
  const [items, setItems] = useState(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(null);     // {id, name}

  const load = useCallback(() => {
    if (!userId) return;
    listPasskeysAPICall(userId, profile?.token).then((data) => setItems(data.items), () => setItems([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);
  useEffect(() => { load(); }, [load]);

  const fail = (fallback) => (error) => {
    setBusy(false);
    if (error?.code === 'REAUTH_CANCELLED' || isCancelled(error)) return;
    toast.error(toUserMessage(error, fallback));
  };
  const date = (value) => (value ? new Date(value).toLocaleDateString(i18n.language, { dateStyle: 'medium' }) : null);

  const add = () => {
    setBusy(true);
    guarded((token, ok, err) => asCallback(addPasskey(userId, token, t('passkeys.default_name')), ok, err), (created) => {
      setBusy(false);
      setItems((list) => [...(list || []), created]);
      setEditing({ id: created.id, name: created.name });     // offer a name right away
      toast.success(t('passkeys.added'));
    }, fail(t('passkeys.add_failed')));
  };

  const saveName = (event) => {
    event.preventDefault();
    const { id, name } = editing;
    if (!name.trim()) return;
    renamePasskeyAPICall(userId, profile?.token, id, name.trim()).then((updated) => {
      setItems((list) => list.map((p) => (p.id === id ? updated : p)));
      setEditing(null);
    }, fail(t('passkeys.rename_failed')));
  };

  const remove = async (passkey) => {
    const ok = await confirm({ title: t('passkeys.remove_title'), message: t('passkeys.remove_confirm', { name: passkey.name }),
      confirmLabel: t('passkeys.remove'), cancelLabel: tc('action.cancel'), danger: true });
    if (!ok) return;
    setBusy(true);
    guarded((token, done, err) => asCallback(deletePasskeyAPICall(userId, token, passkey.id), done, err), () => {
      setBusy(false);
      setItems((list) => list.filter((p) => p.id !== passkey.id));
    }, fail(t('passkeys.remove_failed')));
  };

  return (
    <section aria-labelledby="passkeys-title" className="mt-4">
      <div className="cs-setting-row">
        <div>
          <h3 id="passkeys-title" className="h6 mb-1">{t('passkeys.title')}</h3>
          <p className="mb-0 small text-muted">{t('passkeys.info')}</p>
          {!supported && <p className="mb-0 small text-muted">{t('passkeys.unsupported')}</p>}
        </div>
        <Button size="sm" variant="outline-primary" className="flex-shrink-0" disabled={!supported || busy || items === null}
          onClick={add}>{t('passkeys.add')}</Button>
      </div>
      {items?.length > 0 && (
        <ul className="list-unstyled mt-2 mb-0">
          {items.map((passkey) => (
            <li key={passkey.id} className="d-flex flex-wrap align-items-center justify-content-between gap-2 py-2 border-top">
              {editing?.id === passkey.id ? (
                <form className="d-flex gap-2 flex-grow-1" onSubmit={saveName} noValidate>
                  <label htmlFor={`passkey-name-${passkey.id}`} className="visually-hidden">{t('passkeys.name_label')}</label>
                  <input id={`passkey-name-${passkey.id}`} className="form-control form-control-sm" maxLength={60}
                    value={editing.name} onChange={(e) => setEditing({ ...editing, name: e.target.value })} />
                  <Button size="sm" type="submit" disabled={!editing.name.trim()}>{tc('action.save')}</Button>
                  <Button size="sm" variant="outline-secondary" onClick={() => setEditing(null)}>{tc('action.cancel')}</Button>
                </form>
              ) : (
                <>
                  <div>
                    <div className="fw-semibold">{passkey.name}</div>
                    <div className="small text-muted">
                      {[
                        t('passkeys.added_on', { date: date(passkey.created_at) }),
                        passkey.last_used_at ? t('passkeys.last_used', { date: date(passkey.last_used_at) }) : t('passkeys.never_used'),
                        passkey.synced ? t('passkeys.synced') : null,
                      ].filter(Boolean).join(SEPARATOR)}
                    </div>
                  </div>
                  <div className="d-flex gap-2">
                    <Button size="sm" variant="outline-secondary" disabled={busy}
                      aria-label={t('passkeys.rename_named', { name: passkey.name })}
                      onClick={() => setEditing({ id: passkey.id, name: passkey.name })}>{t('passkeys.rename')}</Button>
                    <Button size="sm" variant="outline-danger" disabled={busy}
                      aria-label={t('passkeys.remove_named', { name: passkey.name })}
                      onClick={() => remove(passkey)}>{t('passkeys.remove')}</Button>
                  </div>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      {reauthDialog}
    </section>
  );
}
