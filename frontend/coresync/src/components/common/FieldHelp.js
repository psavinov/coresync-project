import { useState } from 'react';
import Form from 'react-bootstrap/Form';
import { useTranslation } from 'react-i18next';
import { helpPath } from '../../help/pages';
import Icon from './Icon';
import styles from './EditorSurface.module.css';

/**
 * Help text as an expandable "?" (I-04.11, plans/04 §4.3 #5). The text keeps its `id`, so a field's
 * `aria-describedby` still reads it to screen readers while it is collapsed; sighted users open it on demand.
 * `learnMore` (a help page slug, I-14.14) adds a "Learn more" link; it opens in a new tab so the form isn't lost.
 */
export default function FieldHelp({ id, label, learnMore, children }) {
  const { t } = useTranslation('common');
  const [open, setOpen] = useState(false);
  return (
    <div className={styles.help}>
      <button type="button" className={styles.helpToggle} aria-expanded={open} aria-controls={id}
        onClick={() => setOpen((value) => !value)}>
        <Icon name="help" /><span>{open ? t('form.help_hide') : (label || t('form.help_show'))}</span>
      </button>
      {/* No `d-block`: its `display: block !important` beats `[hidden]`, so the text never collapsed (B-030). */}
      <Form.Text className={`fw-light helper-text ${styles.helpText}`} id={id} muted hidden={!open}>
        {children}
        {learnMore && (
          <>
            {' '}
            <a href={helpPath(learnMore)} target="_blank" rel="noreferrer">{t('form.learn_more')}</a>
          </>
        )}
      </Form.Text>
    </div>
  );
}
