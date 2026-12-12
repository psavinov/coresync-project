import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Modal from 'react-bootstrap/Modal';
import DialogShell from '../common/DialogShell';
import UpgradePrompt from '../common/UpgradePrompt';
import { useAuth } from '../../context/AuthContext';
import { sendInviteAPICall } from '../../util/api/social.api';

/** Preset ids, in display order; the backend accepts exactly these (social/invites.py PRESETS). */
export const INVITE_PRESETS = ['accountability', 'health_goals', 'career_goals', 'share_values', 'mentor', 'say_hello'];
export const NOTE_MAX = 200;
const CONTACT_FINDINGS = new Set(['LINK', 'EMAIL', 'PHONE', 'CONTACT_HANDLE']);

/** Why a note was refused (422 CONTENT_BLOCKED `findings`), as one sentence. */
export function blockedReason(findings = [], t) {
  if (findings.includes('SPAM')) return t('community.invite.blocked_spam');
  if (findings.some((f) => CONTACT_FINDINGS.has(f))) return t('community.invite.blocked_contact');
  return t('community.invite.blocked_words');
}

/**
 * Invite an anonymous card (I-06.20, I-06.11): a preset is already picked, so "Invite" → "Send invite" is two taps;
 * an optional note (≤ 200 characters, filtered by the server) goes with it.
 * `onSent()` after 201; `onGone(message)` when the person can no longer be invited (404 / 409).
 */
export default function InviteDialog({ card, onClose, onSent, onGone }) {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const [preset, setPreset] = useState(INVITE_PRESETS[0]);
  const [note, setNote] = useState('');
  const [noteError, setNoteError] = useState('');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    if (note.length > NOTE_MAX) {
      setNoteError(t('community.invite.too_long', { max: NOTE_MAX }));
      return;
    }
    setBusy(true);
    setNoteError('');
    setError(null);
    try {
      await sendInviteAPICall(profile.token, { cardId: card.card_id, presetId: preset, message: note });
      onSent();
    } catch (failure) {
      const code = failure?.code;
      if (code === 'CONTENT_BLOCKED') setNoteError(blockedReason(failure.body?.findings, t));
      else if (code === 'INVITE_PENDING') onGone(t('community.invite.pending'));
      else if (code === 'NOT_FOUND') onGone(t('community.invite.gone'));
      else setError(failure);
    } finally {
      setBusy(false);
    }
  };

  return (
    <DialogShell className="cs-dialog" onClose={onClose} labelledBy="invite-title">
      <Modal.Dialog centered fullscreen="sm-down">
        <Form onSubmit={submit} noValidate>
          <Modal.Header closeButton closeLabel={t('action.close')} onHide={onClose}>
            <Modal.Title as="h2" id="invite-title" className="h4">{t('community.invite.title', { alias: card.alias })}</Modal.Title>
          </Modal.Header>
          <Modal.Body>
            <p className="small text-muted">{t('community.invite.anonymous_note')}</p>
            <Form.Group as="fieldset">
              <Form.Label as="legend" className="h6">{t('community.invite.presets_legend')}</Form.Label>
              {INVITE_PRESETS.map((id) => (
                <Form.Check key={id} type="radio" name="invite-preset" id={`invite-preset-${id}`} className="mb-2"
                  label={t(`community.invite_presets.${id}`)} checked={preset === id} onChange={() => setPreset(id)}
                  data-autofocus={preset === id ? true : undefined} />
              ))}
            </Form.Group>
            <Form.Group controlId="invite-note" className="mt-3">
              <Form.Label>{t('community.invite.note_label')}</Form.Label>
              <Form.Control as="textarea" rows={3} value={note} isInvalid={Boolean(noteError)}
                aria-describedby="invite-note-help invite-note-count"
                onChange={(e) => { setNote(e.target.value); setNoteError(''); }} />
              <Form.Text id="invite-note-help" className="d-block" muted>{t('community.invite.note_help')}</Form.Text>
              <Form.Text id="invite-note-count" className={`d-block ${note.length > NOTE_MAX ? 'text-danger' : ''}`} muted={note.length <= NOTE_MAX}>
                {t('community.invite.counter', { count: note.length, max: NOTE_MAX })}
              </Form.Text>
              {noteError && <Form.Control.Feedback type="invalid" role="alert">{noteError}</Form.Control.Feedback>}
            </Form.Group>
            {error && (error.code === 'LIMIT_REACHED'
              ? <UpgradePrompt error={error.body} className="mt-3" />
              : <div className="text-danger small mt-3" role="alert">{error.message}</div>)}
          </Modal.Body>
          <Modal.Footer>
            <Button variant="outline-secondary" onClick={onClose} disabled={busy}>{t('action.cancel')}</Button>
            <Button type="submit" disabled={busy}>{t('community.invite.send')}</Button>
          </Modal.Footer>
        </Form>
      </Modal.Dialog>
    </DialogShell>
  );
}
