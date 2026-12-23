import { useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Form from 'react-bootstrap/Form';
import Modal from 'react-bootstrap/Modal';
import Button from 'react-bootstrap/Button';
import { addDays } from 'date-fns';
import DateField from '../components/common/DateField';
import EditorSurface from '../components/common/EditorSurface';
import { FieldError } from '../components/common/FormErrors';
import { formatDisplayDate, formatIsoDay, tomorrow } from '../util/dates';

const WEEK = 7;

/** "Paused" / "Paused until 05/10/2024" for a pause from `openPause`. */
export const pauseText = (t, pause) => (pause.until
  ? t('pause.state_until', { date: formatDisplayDate(pause.until) }) : t('pause.state'));

/** How long to pause (I-04.30): until resumed, or up to a date. `onPause("YYYY-MM-DD" | null)`; `children`: more buttons. */
export function PauseForm({ onPause, busy = false, children }) {
  const { t } = useTranslation('canvas');
  const id = useId();
  const [dated, setDated] = useState(false);
  const [until, setUntil] = useState(() => addDays(new Date(), WEEK));
  const [invalid, setInvalid] = useState(false);
  const submit = (event) => {
    event.preventDefault();
    const day = formatIsoDay(until);
    if (dated && day <= formatIsoDay(new Date())) { setInvalid(true); return; }
    onPause(dated ? day : null);
  };
  return (
    <Form onSubmit={submit} noValidate>
      <fieldset>
        <legend className="fs-6">{t('pause.how_long')}</legend>
        <Form.Check type="radio" id={`${id}-open`} name={`${id}-how`} label={t('pause.open')} checked={!dated} onChange={() => setDated(false)} />
        <Form.Check type="radio" id={`${id}-dated`} name={`${id}-how`} label={t('pause.dated')} checked={dated} onChange={() => setDated(true)} />
      </fieldset>
      {dated && (
        <Form.Group controlId={`${id}-until`} className="mt-2">
          <Form.Label>{t('pause.until')}</Form.Label>
          <DateField id={`${id}-until`} value={until} min={tomorrow()} aria-invalid={invalid || undefined}
            aria-describedby={invalid ? `${id}-error` : undefined} onChange={(date) => { setUntil(date); setInvalid(false); }} />
          <FieldError id={`${id}-error`}>{invalid && t('pause.until_required')}</FieldError>
        </Form.Group>
      )}
      <div className="d-flex gap-2 mt-3">
        <Button type="submit" variant="primary" disabled={busy}>{t('pause.action')}</Button>
        {children}
      </div>
    </Form>
  );
}

/** The pause dialog of one action. */
export default function PauseDialog({ action, onPause, onClose, busy }) {
  const { t } = useTranslation('canvas');
  return (
    <EditorSurface onClose={onClose} labelledBy="pause-title">
      <Modal.Header closeButton onHide={onClose}>
        <Modal.Title as="h2" id="pause-title" className="h4">{t('pause.title', { summary: action.summary })}</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p className="text-muted">{t('pause.help')}</p>
        <PauseForm onPause={onPause} busy={busy}>
          <Button variant="ghost" onClick={onClose}>{t('common:action.cancel')}</Button>
        </PauseForm>
      </Modal.Body>
    </EditorSurface>
  );
}
