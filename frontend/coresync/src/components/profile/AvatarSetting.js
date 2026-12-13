import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import { useAuth } from '../../context/AuthContext';
import Avatar from '../common/Avatar';
import { AVATAR_MAX_BYTES, AVATAR_TYPES, deleteAvatarAPICall, uploadAvatar } from '../../util/api/avatar.api';

const ERROR_KEYS = {
  UNSUPPORTED_MEDIA_TYPE: 'avatar.error_type', INVALID_IMAGE: 'avatar.error_type',
  PAYLOAD_TOO_LARGE: 'avatar.error_size', UPLOAD_EXPIRED: 'avatar.error_retry', UPLOAD_MISSING: 'avatar.error_retry',
  UPLOAD_FAILED: 'avatar.error_retry',
};

/**
 * Profile picture (I-05.12, plans/05 §5.3): pick a JPEG/PNG/WebP up to 2 MB, see it before saving, save (uploaded,
 * then re-encoded to 256 px with all metadata removed by the server) or remove it to go back to the generated
 * pattern. Saves at once, like the other profile fields that live outside the Save button.
 */
export default function AvatarSetting() {
  const { profile, setProfile } = useAuth();
  const { t } = useTranslation('settings');
  const input = useRef(null);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [status, setStatus] = useState({ text: '', error: false });
  const [busy, setBusy] = useState(false);

  // B-052: a data: URL, not URL.createObjectURL: the CSP's img-src allows data: but not blob:, so a blob: preview
  // showed as a broken image until the picture was saved.
  useEffect(() => {
    if (!file) { setPreview(null); return undefined; }
    let current = true;
    const reader = new FileReader();
    reader.onload = () => { if (current) setPreview(String(reader.result)); };
    reader.readAsDataURL(file);
    return () => { current = false; reader.abort(); };
  }, [file]);

  const reset = () => { setFile(null); if (input.current) input.current.value = ''; };

  const pick = (event) => {
    const chosen = event.target.files?.[0];
    if (!chosen) return;
    if (!AVATAR_TYPES.includes(chosen.type)) { reset(); setStatus({ text: t('avatar.error_type'), error: true }); return; }
    if (chosen.size > AVATAR_MAX_BYTES) { reset(); setStatus({ text: t('avatar.error_size'), error: true }); return; }
    setStatus({ text: '', error: false });
    setFile(chosen);
  };

  const fail = (error) => setStatus({ text: ERROR_KEYS[error?.code] ? t(ERROR_KEYS[error.code]) : (error?.message || t('save_failed')), error: true });

  const save = () => {
    setBusy(true);
    uploadAvatar(profile._id, profile.token, file)
      .then(({ avatar_url: avatarUrl }) => {
        setProfile({ ...profile, avatar_url: avatarUrl });
        reset();
        setStatus({ text: t('avatar.saved'), error: false });
      })
      .catch(fail)
      .finally(() => setBusy(false));
  };

  const remove = () => {
    setBusy(true);
    deleteAvatarAPICall(profile._id, profile.token)
      .then(() => { setProfile({ ...profile, avatar_url: null }); setStatus({ text: t('avatar.removed'), error: false }); })
      .catch(fail)
      .finally(() => setBusy(false));
  };

  return (
    <fieldset className="mb-3" aria-describedby="avatarHelp">
      <legend className="form-label fs-6 mb-2">{t('avatar.label')}</legend>
      <div className="d-flex align-items-center gap-3 flex-wrap">
        <Avatar seed={profile._id} color={profile.avatar_color} imageUrl={preview || profile.avatar_url} size={64}
          label={preview ? t('avatar.preview') : t('avatar.current')} />
        <input ref={input} id="avatar-file" type="file" accept={AVATAR_TYPES.join(',')} className="visually-hidden"
          aria-label={t('avatar.upload')} tabIndex={-1} onChange={pick} disabled={busy} />
        {file ? (
          <>
            <Button size="sm" onClick={save} disabled={busy}>{t('avatar.save')}</Button>
            <Button size="sm" variant="outline-secondary" onClick={reset} disabled={busy}>{t('avatar.cancel')}</Button>
          </>
        ) : (
          <>
            <Button size="sm" variant="outline-primary" onClick={() => input.current?.click()} disabled={busy}>
              {profile.avatar_url ? t('avatar.change') : t('avatar.upload')}
            </Button>
            {profile.avatar_url && (
              <Button size="sm" variant="outline-danger" onClick={remove} disabled={busy}>{t('avatar.remove')}</Button>
            )}
          </>
        )}
      </div>
      <div id="avatarHelp" className="form-text fw-light helper-text">{t('avatar.help')}</div>
      {status.text && (
        <div className={`small mt-1 ${status.error ? 'text-danger' : ''}`} role={status.error ? 'alert' : 'status'}>
          {status.text}
        </div>
      )}
    </fieldset>
  );
}
