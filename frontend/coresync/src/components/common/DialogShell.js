import { useCallback, useEffect, useRef } from 'react';

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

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
    if (ref.current && !ref.current.contains(document.activeElement)) {
      (ref.current.querySelector('[data-autofocus]') || ref.current).focus();
    }
    return () => {
      if (previouslyFocused && typeof previouslyFocused.focus === 'function' && document.contains(previouslyFocused)) {
        previouslyFocused.focus();
      }
    };
  }, []);

  // B-033: a new step inside the same dialog (e.g. login → MFA code) renders its fields after mount; when `focusKey`
  // changes, focus its `data-autofocus` field; without one, keep focus a step already placed inside the dialog, else
  // focus the dialog, so focus never drops to <body> with the old step.
  useEffect(() => {
    if (!mounted.current) { mounted.current = true; return; }
    const dialog = ref.current;
    if (!dialog) return;
    const field = dialog.querySelector('[data-autofocus]');
    if (field) field.focus();
    else if (!dialog.contains(document.activeElement)) dialog.focus();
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
 * Accessible wrapper for the app's static modal dialogs (FE-16): role=dialog, aria-modal, plus useDialogFocus.
 * Multi-step dialogs pass `focusKey` (the current step) so each step's `data-autofocus` field gets focus (B-033).
 * Editors use EditorSurface instead (I-04.11).
 */
function DialogShell({ className = '', onClose, labelledBy, focusKey, children }) {
  const { ref, onKeyDown } = useDialogFocus(onClose, focusKey);

  return (
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <div
      ref={ref}
      className={`modal show ${className}`}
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
