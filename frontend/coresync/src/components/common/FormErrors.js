import { useCallback, useEffect, useRef, useState } from 'react';
import Alert from 'react-bootstrap/Alert';
import { useTranslation } from 'react-i18next';
import Icon from './Icon';

/**
 * Inline validation (I-04.12, WCAG 1.3.1 / 3.3.1 / 4.1.3).
 *
 * An editor lists its problems as `{ field: <input id>, message }` and calls `useFieldErrors(problems)`:
 *   - `fieldProps(id, helpId)` → `aria-invalid` + `aria-describedby` (help and error text) for that input;
 *   - `<FieldError id>` shows the message under the field once it was left (blur) or the form was submitted;
 *   - `validate()` on Save: false when there are problems; it reveals them all, shows the summary
 *     (`<ErrorSummary>`, a live region) and moves focus to the first invalid field.
 * `immediate` problems (e.g. a duplicate title) show while typing.
 * B-033: a field the dialog focused for you (`data-autofocus`) counts as left only once it was typed in, so clicking
 * elsewhere right after opening doesn't flag an untouched field.
 */
export function useFieldErrors(problems) {
  const [touched, setTouched] = useState({});
  const edited = useRef(new Set());
  const [submitted, setSubmitted] = useState(false);
  const [focusTarget, setFocusTarget] = useState(null);
  // Focus after the error text is rendered, so screen readers read the field with its message.
  useEffect(() => {
    if (!focusTarget) return;
    document.getElementById(focusTarget.field)?.focus();
  }, [focusTarget]);

  const visible = problems.filter((p) => p.immediate || submitted || touched[p.field]);
  const messageFor = (field) => visible.find((p) => p.field === field)?.message || null;
  const errorId = (field) => `${field}-error`;

  const fieldProps = (field, helpId) => {
    const invalid = !!messageFor(field);
    return {
      'aria-invalid': invalid || undefined,
      'aria-describedby': [helpId, invalid ? errorId(field) : null].filter(Boolean).join(' ') || undefined,
      onInput: () => { edited.current.add(field); },
      onBlur: (event) => {
        if (event?.target?.hasAttribute?.('data-autofocus') && !edited.current.has(field)) return;
        setTouched((t) => (t[field] ? t : { ...t, [field]: true }));
      },
    };
  };

  const validate = useCallback(() => {
    setSubmitted(true);
    if (!problems.length) return true;
    setFocusTarget({ field: problems[0].field });   // a new object each time: re-focus on every failed Save
    return false;
  }, [problems]);

  return {
    invalid: (field) => !!messageFor(field),
    messageFor,
    errorId,
    fieldProps,
    validate,
    summary: submitted ? problems : [],
  };
}

/** The message under one field; `id` is what the field's aria-describedby points to. */
export function FieldError({ id, children }) {
  if (!children) return null;
  return <div id={id} className="invalid-feedback d-block"><Icon name="alert" /><span>{children}</span></div>;
}

/** After a failed Save: "Please fix …" with a link to each field. Announced (role=alert). */
export function ErrorSummary({ problems }) {
  const { t } = useTranslation('common');
  if (!problems.length) return null;
  const focus = (event, field) => {
    event.preventDefault();
    document.getElementById(field)?.focus();
  };
  return (
    <Alert variant="danger" role="alert" className="error-summary">
      <p className="mb-1 fw-semibold">
        {t('form.errors', { count: problems.length })}
      </p>
      <ul className="mb-0">
        {problems.map((p) => (
          <li key={p.field}><a href={`#${p.field}`} onClick={(event) => focus(event, p.field)}>{p.message}</a></li>
        ))}
      </ul>
    </Alert>
  );
}
