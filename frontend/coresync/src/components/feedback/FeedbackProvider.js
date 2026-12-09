import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import Modal from 'react-bootstrap/Modal';
import { useTranslation } from 'react-i18next';
import i18n from '../../i18n';
import Button from 'react-bootstrap/Button';
import Icon from '../common/Icon';
import styles from './Feedback.module.css';

/**
 * Toasts and in-app confirm dialogs (I-04.04, plans/04 §4.4): replace the browser's blocking alert/confirm dialogs.
 *
 *   const toast = useToast();      toast.success('Saved'); toast.error(error, 'Could not save');
 *   const confirm = useConfirm();  if (await confirm({ title: 'Delete value?', confirmLabel: 'Delete', danger: true })) …
 *
 * Toasts render into live regions that exist from the start (errors assertive, the rest polite), so screen
 * readers announce them. Errors stay until dismissed and show the server's request id; others hide after a
 * few seconds, paused while hovered or focused.
 */

export const TOAST_DURATION = { info: 5000, success: 5000, warning: 8000, danger: null };
/** How long a soft delete can be undone from its toast (I-04.06, plans/04 §4.4). */
export const UNDO_DURATION = 10000;
const ICONS = { info: 'info', success: 'check', warning: 'warning', danger: 'alert' };

const ToastContext = createContext(null);
const ConfirmContext = createContext(null);

const missing = (hook) => () => { throw new Error(`${hook}() needs <FeedbackProvider> (App renders it)`); };
const MISSING_TOAST = { show: missing('useToast'), undoable: missing('useToast'), info: missing('useToast'), success: missing('useToast'),
  warning: missing('useToast'), error: missing('useToast'), dismiss: missing('useToast') };

export const useToast = () => useContext(ToastContext) || MISSING_TOAST;
export const useConfirm = () => useContext(ConfirmContext) || missing('useConfirm');

/** Message and request id from an ApiError (or anything with `message`), without the "(Error ID: …)" suffix. */
export function errorDetails(error, fallback = i18n.t('toast.generic_error')) {
  const requestId = error?.requestId || null;
  let message = (typeof error === 'string' ? error : error?.message) || fallback;
  if (requestId) message = message.replace(` (Error ID: ${requestId})`, '');
  return { message, requestId };
}

let nextId = 0;

function Toast({ toast, onDismiss }) {
  const { t } = useTranslation('common');
  const timer = useRef(null);
  const duration = toast.duration === undefined ? TOAST_DURATION[toast.variant] : toast.duration;
  const start = useCallback(() => {
    if (duration) timer.current = setTimeout(() => onDismiss(toast.id), duration);
  }, [duration, onDismiss, toast.id]);
  const stop = useCallback(() => clearTimeout(timer.current), []);
  useEffect(() => { start(); return stop; }, [start, stop]);
  // Pause while hovered or focused (WCAG 2.2.1). Native listeners: the toast itself isn't a control.
  const ref = useRef(null);
  useEffect(() => {
    const node = ref.current;
    const events = [['mouseenter', stop], ['mouseleave', start], ['focusin', stop], ['focusout', start]];
    events.forEach(([name, fn]) => node.addEventListener(name, fn));
    return () => events.forEach(([name, fn]) => node.removeEventListener(name, fn));
  }, [start, stop]);

  return (
    <div ref={ref} className={styles.toast} data-variant={toast.variant}>
      <Icon name={ICONS[toast.variant]} className={styles.toastIcon} />
      <div className={styles.toastBody}>
        <p className={styles.toastMessage}>{toast.message}</p>
        {toast.requestId && <p className={styles.toastMeta}>{t('toast.error_id')} <code>{toast.requestId}</code></p>}
      </div>
      {toast.action && (
        <button type="button" className={styles.toastAction}
          onClick={() => { toast.action.onClick(); onDismiss(toast.id); }}>{toast.action.label}</button>
      )}
      <button type="button" className={styles.toastClose} aria-label={t('action.dismiss')} onClick={() => onDismiss(toast.id)}>
        <Icon name="close" />
      </button>
    </div>
  );
}

function ConfirmDialog({ request, onDone }) {
  const { t } = useTranslation('common');
  const cancelRef = useRef(null);
  const { title, message, confirmLabel = t('action.ok'), cancelLabel = t('action.cancel'), danger = false } = request;
  return (
    <Modal show centered onHide={() => onDone(false)} aria-labelledby="confirm-title"
      aria-describedby={message ? 'confirm-message' : undefined} className="confirm-dialog"
      // The safe choice gets focus first, so Enter never deletes by accident.
      onEntered={() => cancelRef.current?.focus()}>
      <Modal.Header closeButton closeLabel={t('action.close')}>
        <Modal.Title as="h2" id="confirm-title" className="h5">{title}</Modal.Title>
      </Modal.Header>
      {message && <Modal.Body><p id="confirm-message" className="mb-0">{message}</p></Modal.Body>}
      <Modal.Footer>
        <Button ref={cancelRef} variant="outline-secondary" onClick={() => onDone(false)}>{cancelLabel}</Button>
        <Button variant={danger ? 'danger' : 'primary'} onClick={() => onDone(true)}>{confirmLabel}</Button>
      </Modal.Footer>
    </Modal>
  );
}

export default function FeedbackProvider({ children }) {
  const { t } = useTranslation('common');
  const [toasts, setToasts] = useState([]);
  const [request, setRequest] = useState(null);

  const dismiss = useCallback((id) => setToasts((list) => list.filter((t) => t.id !== id)), []);
  const show = useCallback((toast) => {
    const id = ++nextId;
    setToasts((list) => [...list, { variant: 'info', ...toast, id }]);
    return id;
  }, []);
  const toastApi = useMemo(() => ({
    show,
    dismiss,
    info: (message, options) => show({ ...options, message, variant: 'info' }),
    success: (message, options) => show({ ...options, message, variant: 'success' }),
    warning: (message, options) => show({ ...options, message, variant: 'warning' }),
    error: (error, fallback, options) => show({ ...options, ...errorDetails(error, fallback), variant: 'danger' }),
    // "Deleted" with Undo for 10 s (I-04.06). `undo(onDone, onError)` restores; without one, a plain message.
    // `doneMessage`: what the toast says after Undo worked ("Restored." fits deletes; I-03.13 undoes an add).
    undoable: (message, undo, doneMessage = t('toast.restored')) => show({
      message,
      variant: 'info',
      duration: UNDO_DURATION,
      action: undo ? {
        label: t('action.undo'),
        onClick: () => undo(
          () => show({ message: doneMessage, variant: 'success' }),
          (error) => show({ ...errorDetails(error, t('toast.undo_failed')), variant: 'danger' }),
        ),
      } : undefined,
    }),
  }), [show, dismiss, t]);

  const pending = useRef(null);
  const confirm = useCallback((options) => new Promise((resolve) => {
    pending.current?.(false); // only one question at a time: a new one cancels the old
    pending.current = resolve;
    setRequest(options);
  }), []);
  const done = useCallback((answer) => {
    pending.current?.(answer);
    pending.current = null;
    setRequest(null);
  }, []);

  const polite = toasts.filter((t) => t.variant !== 'danger');
  const urgent = toasts.filter((t) => t.variant === 'danger');

  return (
    <ToastContext.Provider value={toastApi}>
      <ConfirmContext.Provider value={confirm}>
        {children}
        <section className={styles.toastRegion} aria-label={t('toast.region')}>
          <div aria-live="assertive" className={styles.toastStack}>
            {urgent.map((t) => <Toast key={t.id} toast={t} onDismiss={dismiss} />)}
          </div>
          <div aria-live="polite" className={styles.toastStack}>
            {polite.map((t) => <Toast key={t.id} toast={t} onDismiss={dismiss} />)}
          </div>
        </section>
        {request && <ConfirmDialog request={request} onDone={done} />}
      </ConfirmContext.Provider>
    </ToastContext.Provider>
  );
}
