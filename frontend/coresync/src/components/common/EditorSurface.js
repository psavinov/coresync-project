import { useEffect } from 'react';
import { createPortal } from 'react-dom';
import { useDialogFocus } from './DialogShell';
import styles from './EditorSurface.module.css';

let openSurfaces = 0;
/** How many editor surfaces are mounted; the app shows at most one (I-04.11). */
export const openEditorSurfaces = () => openSurfaces;

/**
 * The one surface every editor uses (I-04.11, plans/04 §4.3 #5): a side drawer from 992 px up, a full-screen
 * sheet below. Children are react-bootstrap Modal.Header / Modal.Body / Modal.Footer; the body scrolls and the
 * footer (primary button) stays pinned to the bottom. Rendered into <body> so no ancestor transform clips it.
 * `size="wide"` is for list-like editors (actions). Clicking the backdrop closes it like Escape, unless busy.
 */
export default function EditorSurface({ className = '', onClose, labelledBy, size = 'default', children }) {
  const { ref, onKeyDown } = useDialogFocus(onClose);

  useEffect(() => {
    openSurfaces += 1;
    if (openSurfaces > 1 && import.meta.env.DEV) {
      console.warn('EditorSurface: more than one editor is open; close the first before opening another.');
    }
    return () => { openSurfaces -= 1; };
  }, []);

  return createPortal(
    <div className={styles.layer}>
      <div className={styles.backdrop} aria-hidden="true" onClick={onClose} />
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
      <div
        ref={ref}
        className={`modal-content ${styles.surface} ${size === 'wide' ? styles.wide : ''} ${className}`}
        tabIndex="-1"
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        data-editor-surface=""
        onKeyDown={onKeyDown}
      >
        {children}
      </div>
    </div>,
    document.body,
  );
}
