import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import AiResult from '../components/ai/AiResult';
import { checkInAPICall } from '../util/api/actionLog.api';

export const REASONS = ['time', 'energy', 'forgot', 'plans_changed', 'motivation'];
const NOTE_MAX = 280;

/**
 * "What got in the way?" (I-16.15): shown after a skip on Today, optional and dismissible; the skip is already
 * saved, so ignoring this changes nothing. A chip re-sends the skip with `reason`; "Other…" takes a few words
 * (`note`, 280 characters). A note that reads like a crisis gets the calm resources card from the answer. The chosen
 * reason is counted server-side (`check_in_recorded.reason`); the note never leaves the check-in.
 */
export default function SkipReason({ action, date, onClose }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const [writing, setWriting] = useState(false);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [support, setSupport] = useState(null);
  const noteRef = useRef(null);

  useEffect(() => { if (writing) noteRef.current?.focus(); }, [writing]);

  const send = (options) => {
    setBusy(true);
    checkInAPICall(profile._id, action._id, date, 'skipped', profile.token, (data) => {
      setBusy(false);
      if (data?.support) { setSupport(data.support); return; }
      toast.success(t('today.reason_saved'));
      onClose();
    }, (error) => { setBusy(false); toast.error(error, t('today.check_in_failed')); }, options);
  };

  if (support) {
    return (
      <div className="mb-3">
        <AiResult result={{ kind: 'resources', output: support }} />
        <Button size="sm" variant="ghost" className="mt-2" onClick={onClose}>{t('today.reason_close')}</Button>
      </div>
    );
  }

  return (
    <section className="border rounded p-3 mb-3" aria-labelledby="skip-reason-title">
      <div className="d-flex justify-content-between align-items-start gap-2">
        <h2 id="skip-reason-title" className="h6 mb-2">{t('today.reason_title', { summary: action.summary })}</h2>
        <Button size="sm" variant="ghost" onClick={onClose} aria-label={t('today.reason_dismiss')}>
          {t('today.reason_not_now')}
        </Button>
      </div>
      <div className="d-flex flex-wrap gap-2" role="group" aria-label={t('today.reason_group')}>
        {REASONS.map((reason) => (
          <Button key={reason} size="sm" variant="secondary" disabled={busy} onClick={() => send({ reason })}>
            {t(`today.reason.${reason}`)}
          </Button>
        ))}
        <Button size="sm" variant="secondary" disabled={busy} aria-expanded={writing}
          onClick={() => setWriting((open) => !open)}>
          {t('today.reason.other')}
        </Button>
      </div>
      {writing && (
        <Form className="mt-2" onSubmit={(event) => { event.preventDefault(); if (note.trim()) send({ note: note.trim() }); }}>
          <Form.Label htmlFor="skip-reason-note" className="small">{t('today.reason_note_label')}</Form.Label>
          <Form.Control id="skip-reason-note" ref={noteRef} as="textarea" rows={2} maxLength={NOTE_MAX} value={note}
            onChange={(event) => setNote(event.target.value)} aria-describedby="skip-reason-note-help" />
          <Form.Text id="skip-reason-note-help">{t('today.reason_note_help', { left: NOTE_MAX - note.length })}</Form.Text>
          <div className="mt-2">
            <Button type="submit" size="sm" variant="primary" disabled={busy || !note.trim()}>{t('today.reason_save')}</Button>
          </div>
        </Form>
      )}
    </section>
  );
}
