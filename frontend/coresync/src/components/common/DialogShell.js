import { useCallback, useEffect, useRef } from 'react';

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * B-033: focus the first `data-autofocus` field that can take focus: not in a hidden part (an inactive tab pane,
 * `[hidden]`) and actually focused afterwards (display:none and disabled fields refuse). True when one took it.
 */
function focusMarkedField(dialog) {
  for (const field of dialog.querySelectorAll('[data-autofocus]')) {
    if (field.closest('[hidden], .tab-pane:not(.active)')) continue;
    field.focus();
    if (document.activeElement === field) return true;
  }
  return false;
}

/** A new step: its marked field; without one, keep focus a step placed inside the dialog, else the dialog. */
function focusStep(dialog) {
  if (!focusMarkedField(dialog) && !dialog.contains(document.activeElement)) dialog.focus();
}

/**
 * Focus handling shared by DialogShell and EditorSurface (FE-16): focus moves into the dialog, Tab is trapped,
 * Escape closes, and focus returns to the previously focused element on close. Returns the ref and onKeyDown.
 */
export function useDialogFocus(onClose, focusKey) {
  const ref = useRef(null);
  const mounted = useRef(false);

  useEffect(() => {
    const previouslyFocused = document.activeElement;
    // The first field marked `data-autofocus` gets focus (instead of the autoFocus prop, I-04.21); else the dialog.
    if (ref.current && !ref.current.contains(document.activeElement) && !focusMarkedField(ref.current)) {
      ref.current.focus();
    }
    return () => {
      if (previouslyFocused && typeof previouslyFocused.focus === 'function' && document.contains(previouslyFocused)) {
        previouslyFocused.focus();
      }
    };
  }, []);

  // B-033: a new step inside the same dialog (e.g. login → MFA code) renders its fields after mount; when `focusKey`
  // changes, focus its `data-autofocus` field; without one, keep focus a step already placed inside the dialog, else
  // focus the dialog, so focus never drops to <body> with the old step. `null` is a busy moment (a request in
  // flight): focus is left alone, and the next non-null key (error, done) moves it again.
  useEffect(() => {
    if (!mounted.current) { mounted.current = true; return; }
    if (focusKey === null || !ref.current) return;
    focusStep(ref.current);
  }, [focusKey]);

  const onKeyDown = useCallback((event) => {
    if (event.key === 'Escape' && onClose) {
      event.stopPropagation();
      onClose();
      return;
    }
    if (event.key !== 'Tab' || !ref.current) return;
    const focusable = [...ref.current.querySelectorAll(FOCUSABLE)];
    if (!focusable.length) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }, [onClose]);

  return { ref, onKeyDown };
}

/**
 * The same step focus for a form nested inside a dialog that owns its own steps (e.g. the forgot-password form in the
 * login dialog): put the returned ref on any element of the form; when `key` changes (null = busy, see above), the
 * enclosing dialog's marked field gets focus, else the dialog.
 */
export function useStepFocus(key) {
  const ref = useRef(null);
  const mounted = useRef(false);
  useEffect(() => {
    if (!mounted.current) { mounted.current = true; return; }
    const dialog = ref.current?.closest('[role="dialog"]');
    if (key === null || !dialog) return;
    focusStep(dialog);
  }, [key]);
  return ref;
}

/**
 * Accessible wrapper for the app's static modal dialogs (FE-16): role=dialog, aria-modal, plus useDialogFocus.
 * Multi-step dialogs pass `focusKey` (the current step) so each step's `data-autofocus` field gets focus (B-033).
 * Always displayed (`d-block`, B-048): Bootstrap hides a bare `.modal`, so a dialog without a class that shows it
 * (the invite and report dialogs) used to open invisibly.
 * Editors use EditorSurface instead (I-04.11).
 */
function DialogShell({ className = '', onClose, labelledBy, focusKey, children }) {
  const { ref, onKeyDown } = useDialogFocus(onClose, focusKey);

  return (
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <div
      ref={ref}
      className={`modal show d-block ${className}`}
      tabIndex="-1"
      role="dialog"
      aria-modal="true"
      aria-labelledby={labelledBy}
      onKeyDown={onKeyDown}
    >
      {children}
    </div>
  );
}

export default DialogShell;
