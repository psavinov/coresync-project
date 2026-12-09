import { useId, useMemo, useState } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Modal from 'react-bootstrap/Modal';
import DialogShell from '../common/DialogShell';
import { ErrorSummary, FieldError, useFieldErrors } from '../common/FormErrors';
import { useToast } from '../feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { getLastFailedRequestId } from '../../util/api/client';
import { sendFeedbackAPICall } from '../../util/api/support.api';

/**
 * In-app feedback widget (I-14.12, plans/14 §14.4): "Send feedback / Report a bug / Request a feature", opened from
 * the profile menu. Creates a support ticket (`POST /api/v1/support/tickets`) with an optional screenshot the user
 * picks, and only this context: app version, route (no query or hash), locale, theme and the request id of the last
 * failed API call. Nothing else about the user is sent; the server takes the account from the session.
 */
export const FEEDBACK_TYPES = ['feedback', 'bug', 'feature'];
export const MAX_SCREENSHOT_BYTES = 2 * 1024 * 1024;
export const MAX_BODY = 10000;
const SCREENSHOT_TYPES = ['image/png', 'image/jpeg', 'image/webp'];

export function feedbackContext() {
  const context = {
    app_version: import.meta.env.VITE_RELEASE || null,
    route: window.location.pathname,
    locale: document.documentElement.lang || null,
    theme: document.documentElement.getAttribute('data-bs-theme') || null,
    request_id: getLastFailedRequestId(),
  };
  return Object.fromEntries(Object.entries(context).filter(([, v]) => v));
}

function readAsDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

function FeedbackDialog({ initialType = 'feedback', onClose }) {
  const { t } = useTranslation('common');
  const { profile } = useAuth();
  const toast = useToast();
  const uid = useId();
  const titleId = `${uid}-title`;
  const [type, setType] = useState(FEEDBACK_TYPES.includes(initialType) ? initialType : 'feedback');
  const [body, setBody] = useState('');
  const [file, setFile] = useState(null);
  const [sending, setSending] = useState(false);

  const problems = useMemo(() => {
    const list = [];
    if (!body.trim()) list.push({ field: 'feedback-body', message: t('support.errors.body_required') });
    else if (body.length > MAX_BODY) list.push({ field: 'feedback-body', message: t('support.errors.body_too_long', { max: MAX_BODY }), immediate: true });
    if (file && !SCREENSHOT_TYPES.includes(file.type)) {
      list.push({ field: 'feedback-screenshot', message: t('support.errors.screenshot_type'), immediate: true });
    } else if (file && file.size > MAX_SCREENSHOT_BYTES) {
      list.push({ field: 'feedback-screenshot', message: t('support.errors.screenshot_size'), immediate: true });
    }
    return list;
  }, [body, file, t]);
  const { fieldProps, messageFor, errorId, validate, summary } = useFieldErrors(problems);

  const submit = async (event) => {
    event.preventDefault();
    if (sending || !validate()) return;
    setSending(true);
    try {
      const payload = { type, body: body.trim(), context: feedbackContext() };
      if (file) payload.screenshot = await readAsDataUrl(file);
      const ticket = await sendFeedbackAPICall(payload, profile?.token);
      toast.success(t('support.sent', { ref: ticket.ref }));
      onClose();
    } catch (error) {
      toast.error(error, t('support.failed'));
      setSending(false);
    }
  };

  return createPortal(
    <DialogShell className="cs-dialog" onClose={onClose} labelledBy={titleId}>
      <Modal.Dialog centered fullscreen="sm-down">
        <Form noValidate onSubmit={submit}>
          <Modal.Header closeButton closeLabel={t('action.close')} onHide={onClose}>
            <Modal.Title as="h2" id={titleId} className="h4">{t(`support.title.${type}`)}</Modal.Title>
          </Modal.Header>
          <Modal.Body>
            <ErrorSummary problems={summary} />
            <fieldset className="mb-3">
              <legend className="form-label fs-6">{t('support.type_label')}</legend>
              {FEEDBACK_TYPES.map((value) => (
                <Form.Check key={value} inline type="radio" id={`feedback-type-${value}`} name="feedback-type"
                  label={t(`support.type.${value}`)} checked={type === value} onChange={() => setType(value)} />
              ))}
            </fieldset>
            <Form.Group className="mb-3" controlId="feedback-body">
              <Form.Label>{t(`support.body_label.${type}`)}</Form.Label>
              <Form.Control as="textarea" rows={5} value={body} data-autofocus maxLength={MAX_BODY + 1}
                onChange={(e) => setBody(e.target.value)} isInvalid={!!messageFor('feedback-body')}
                {...fieldProps('feedback-body')} />
              <FieldError id={errorId('feedback-body')}>{messageFor('feedback-body')}</FieldError>
            </Form.Group>
            <Form.Group className="mb-3" controlId="feedback-screenshot">
              <Form.Label>{t('support.screenshot_label')}</Form.Label>
              <Form.Control type="file" accept={SCREENSHOT_TYPES.join(',')}
                onChange={(e) => setFile(e.target.files?.[0] || null)} isInvalid={!!messageFor('feedback-screenshot')}
                {...fieldProps('feedback-screenshot', 'feedback-screenshot-help')} />
              <Form.Text id="feedback-screenshot-help">{t('support.screenshot_help')}</Form.Text>
              <FieldError id={errorId('feedback-screenshot')}>{messageFor('feedback-screenshot')}</FieldError>
            </Form.Group>
            <p className="small text-body-secondary mb-0">
              {t('support.privacy', { email: profile?.email || '' })}
            </p>
          </Modal.Body>
          <Modal.Footer>
            <Button variant="outline-secondary" onClick={onClose}>{t('action.cancel')}</Button>
            <Button type="submit" variant="primary" aria-busy={sending || undefined}>
              {sending ? t('support.sending') : t('support.send')}
            </Button>
          </Modal.Footer>
        </Form>
      </Modal.Dialog>
    </DialogShell>,
    document.body,
  );
}

export default FeedbackDialog;
