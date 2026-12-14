import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Dropdown from 'react-bootstrap/Dropdown';
import Form from 'react-bootstrap/Form';
import Modal from 'react-bootstrap/Modal';
import DialogShell from '../common/DialogShell';
import Icon from '../common/Icon';
import { useConfirm, useToast } from '../feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { blockPersonAPICall, removeContactAPICall, reportPersonAPICall } from '../../util/api/social.api';

/** The reasons `POST /social/reports` accepts (social/models.py REPORT_REASONS), in display order. */
export const REPORT_REASONS = ['harassment', 'spam', 'scam', 'hate', 'sexual', 'impersonation', 'underage', 'other'];
export const REPORT_NOTE_MAX = 1000;

export const personName = (person) => person?.display_name || (person?.handle ? `@${person.handle}` : '');

/**
 * The ⋯ menu for a contact (I-06.22, plans/06 §6.7): Remove / Block / Report. None of them tells the other person.
 * `onGone(message)` when the contact leaves the list (removed, blocked, or already gone); `onReported(message)`.
 */
export default function ContactActions({ contact, onGone, onReported, align = 'end' }) {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [reporting, setReporting] = useState(false);
  const name = personName(contact.person);

  const run = async (work) => {
    try { await work(); } catch (failure) {
      if (failure?.status === 404) onGone(t('community.contacts.gone'));
      else toast.error(failure);
    }
  };
  const remove = () => run(async () => {
    const ok = await confirm({ title: t('community.contacts.remove_title', { name }),
      message: t('community.contacts.remove_confirm'), confirmLabel: t('community.contacts.remove'), danger: true });
    if (!ok) return;
    await removeContactAPICall(profile.token, contact.id);
    onGone(t('community.contacts.removed', { name }));
  });
  const block = () => run(async () => {
    const ok = await confirm({ title: t('community.invites.block_title', { alias: name }),
      message: t('community.contacts.block_confirm'), confirmLabel: t('community.invites.block'), danger: true });
    if (!ok) return;
    await blockPersonAPICall(profile.token, contact.user_ref);
    onGone(t('community.invites.blocked', { alias: name }));
  });

  return (
    <>
      <Dropdown align={align}>
        <Dropdown.Toggle variant="outline-secondary" size="sm" id={`contact-actions-${contact.id}`}
          aria-label={t('community.contacts.actions_label', { name })}>
          <Icon name="more" />
        </Dropdown.Toggle>
        <Dropdown.Menu>
          <Dropdown.Item as="button" onClick={remove}>{t('community.contacts.remove')}</Dropdown.Item>
          <Dropdown.Item as="button" onClick={block}>{t('community.invites.block')}</Dropdown.Item>
          <Dropdown.Item as="button" onClick={() => setReporting(true)}>{t('community.report.action')}</Dropdown.Item>
        </Dropdown.Menu>
      </Dropdown>
      {reporting && (
        <ReportDialog contact={contact} name={name} onClose={() => setReporting(false)}
          onDone={(message, blocked) => {
            setReporting(false);
            if (blocked) onGone(message);
            else onReported?.(message);
          }} />
      )}
    </>
  );
}

/**
 * Report a person: a reason (required), an optional note, and "Also block" (on by default).
 * `targetRef` is the person's ref (a contact's `user_ref`, or a card's/invite's `card_id`, B-075); `afterReport`
 * runs once the report is filed and before `onDone`, e.g. to decline the reported invite.
 */
export function ReportDialog({ contact, targetRef = contact?.user_ref, name, onClose, onDone, context = 'contact', refId,
  afterReport }) {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const toast = useToast();
  const [reason, setReason] = useState('');
  const [note, setNote] = useState('');
  const [alsoBlock, setAlsoBlock] = useState(true);
  const [reasonError, setReasonError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    if (!reason) {
      setReasonError(t('community.report.reason_required'));
      return;
    }
    setBusy(true);
    try {
      await reportPersonAPICall(profile.token, { targetRef, context, reason, note, refId });
      if (afterReport) await afterReport();
      if (alsoBlock) await blockPersonAPICall(profile.token, targetRef);
      const message = t(alsoBlock ? 'community.report.done_blocked' : 'community.report.done', { name });
      toast.success(message);
      onDone(message, alsoBlock);
    } catch (failure) {
      if (failure?.status === 404) onDone(t('community.contacts.gone'), true);
      else toast.error(failure);
    } finally {
      setBusy(false);
    }
  };

  return (
    <DialogShell className="cs-dialog" onClose={onClose} labelledBy="report-title">
      <Modal.Dialog centered fullscreen="sm-down">
        <Form onSubmit={submit} noValidate>
          <Modal.Header closeButton closeLabel={t('action.close')} onHide={onClose}>
            <Modal.Title as="h2" id="report-title" className="h4">{t('community.report.title', { name })}</Modal.Title>
          </Modal.Header>
          <Modal.Body>
            <p className="small text-muted">{t('community.report.intro')}</p>
            <Form.Group as="fieldset" aria-describedby={reasonError ? 'report-reason-error' : undefined}>
              <Form.Label as="legend" className="h6">{t('community.report.reason_legend')}</Form.Label>
              {REPORT_REASONS.map((id, index) => (
                <Form.Check key={id} type="radio" name="report-reason" id={`report-reason-${id}`} className="mb-1"
                  label={t(`community.report.reasons.${id}`)} checked={reason === id} isInvalid={Boolean(reasonError)}
                  data-autofocus={index === 0 ? true : undefined}
                  onChange={() => { setReason(id); setReasonError(''); }} />
              ))}
              {reasonError && <div id="report-reason-error" className="text-danger small" role="alert">{reasonError}</div>}
            </Form.Group>
            <Form.Group controlId="report-note" className="mt-3">
              <Form.Label>{t('community.report.note_label')}</Form.Label>
              <Form.Control as="textarea" rows={3} maxLength={REPORT_NOTE_MAX} value={note}
                onChange={(e) => setNote(e.target.value)} />
            </Form.Group>
            <Form.Check className="mt-3" type="checkbox" id="report-also-block" checked={alsoBlock}
              label={t('community.report.also_block', { name })} onChange={(e) => setAlsoBlock(e.target.checked)} />
          </Modal.Body>
          <Modal.Footer>
            <Button variant="outline-secondary" onClick={onClose} disabled={busy}>{t('action.cancel')}</Button>
            <Button type="submit" variant="danger" disabled={busy}>{t('community.report.send')}</Button>
          </Modal.Footer>
        </Form>
      </Modal.Dialog>
    </DialogShell>
  );
}
