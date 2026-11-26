import { useState } from 'react';
import Form from 'react-bootstrap/Form';
import { useTranslation } from 'react-i18next';
import Icon from './Icon';
import styles from './EditorSurface.module.css';

/**
 * Help text as an expandable "?" (I-04.11, plans/04 §4.3 #5). The text keeps its `id`, so a field's
 * `aria-describedby` still reads it to screen readers while it is collapsed; sighted users open it on demand.
 */
export default function FieldHelp({ id, label, children }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  return (
    <div className={styles.help}>
      <button type="button" className={styles.helpToggle} aria-expanded={open} aria-controls={id}
        onClick={() => setOpen((value) => !value)}>
        <Icon name="help" /><span>{open ? t('form.help_hide') : (label || t('form.help_show'))}</span>
      </button>
      <Form.Text className="fw-light helper-text d-block" id={id} muted hidden={!open}>{children}</Form.Text>
    </div>
  );
}
