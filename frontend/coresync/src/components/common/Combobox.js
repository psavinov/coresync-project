import { useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Icon from './Icon';
import styles from './Combobox.module.css';

/** Options whose label contains every word of `query` (case-insensitive); all of them for an empty query. */
export function filterOptions(options, query) {
  const words = String(query || '').toLocaleLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return options;
  return options.filter((option) => {
    const label = String(option.label).toLocaleLowerCase();
    return words.every((word) => label.includes(word));
  });
}

/**
 * Editable combobox with list autocomplete (I-04.18), following the WAI-ARIA APG "combobox with listbox popup":
 * the text box keeps focus (`role="combobox"`, `aria-expanded`, `aria-controls`, `aria-autocomplete="list"`) and
 * points at the highlighted option with `aria-activedescendant`; a polite live region says how many suggestions
 * there are. Typing filters and opens the list, Down/Up (Alt+Down) open it and move, Enter picks, Escape closes it
 * (and only then lets Escape reach the dialog), Tab leaves. Picking calls `onSelect(option)`; free text still goes to
 * `onChange(text)`. With no options it's a plain text box.
 *
 * `options`: `[{ id, label, hint? }]`. Extra `inputProps` (aria-describedby, aria-invalid, onBlur…) go on the input.
 */
export default function Combobox({ id, value, onChange, options, onSelect, onOpen, placeholder, className = 'form-control', inputProps = {} }) {
  const { t } = useTranslation('common');
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');   // what the user typed since the last pick; the prefilled text doesn't filter
  const [active, setActive] = useState(-1);
  const inputRef = useRef(null);
  const listId = `${id}-listbox`;
  const shown = useMemo(() => filterOptions(options, query), [options, query]);
  const expanded = open && shown.length > 0;

  useEffect(() => { if (expanded && onOpen) onOpen(shown); }, [expanded, shown, onOpen]);
  useEffect(() => { if (active >= shown.length) setActive(shown.length - 1); }, [shown.length, active]);

  if (!options.length) {
    return <input id={id} type="text" className={className} value={value} placeholder={placeholder} autoComplete="off"
      onChange={(event) => onChange(event.target.value)} {...inputProps} />;
  }

  const pick = (option) => {
    onSelect(option);
    setQuery('');
    setOpen(false);
    setActive(-1);
  };

  const onKeyDown = (event) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (!open || event.altKey) { setOpen(true); if (event.altKey) return; }
      if (!shown.length) return;
      const step = event.key === 'ArrowDown' ? 1 : -1;
      setActive((index) => (index + step + shown.length) % shown.length);
    } else if (event.key === 'Enter' && expanded && active >= 0) {
      event.preventDefault();
      pick(shown[active]);
    } else if (event.key === 'Escape' && open) {
      event.preventDefault();
      event.stopPropagation();   // close the list, not the dialog around it
      setOpen(false);
      setActive(-1);
    }
  };

  const status = !open ? '' : shown.length ? t('combobox.count', { count: shown.length }) : t('combobox.none');

  return (
    <div className={styles.combobox}>
      <div className="d-flex">
        <input
          ref={inputRef}
          id={id}
          type="text"
          role="combobox"
          className={className}
          value={value}
          placeholder={placeholder}
          autoComplete="off"
          aria-autocomplete="list"
          aria-expanded={expanded}
          aria-controls={listId}
          aria-activedescendant={expanded && active >= 0 ? `${id}-option-${active}` : undefined}
          {...inputProps}
          onChange={(event) => { onChange(event.target.value); setQuery(event.target.value); setOpen(true); setActive(-1); }}
          onKeyDown={onKeyDown}
          onBlur={(event) => { setOpen(false); setActive(-1); inputProps.onBlur?.(event); }}
        />
        <button type="button" tabIndex={-1} className="btn btn-outline-secondary" aria-label={t('combobox.toggle')}
          aria-expanded={expanded} aria-controls={listId}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => { setQuery(''); setOpen((value) => !value); inputRef.current?.focus(); }}>
          <Icon name={expanded ? 'chevron-up' : 'chevron-down'} />
        </button>
      </div>
      <div id={listId} role="listbox" aria-label={t('combobox.list')} className={styles.listbox} hidden={!expanded}>
        {expanded && shown.map((option, index) => (
          // Focus stays in the text box (APG): options are picked with the pointer or Enter on the input.
          // eslint-disable-next-line jsx-a11y/click-events-have-key-events
          <div key={option.id} id={`${id}-option-${index}`} role="option" aria-selected={index === active} tabIndex={-1}
            className={styles.option} onMouseDown={(event) => event.preventDefault()} onClick={() => pick(option)}>
            {option.label}
            {option.hint && <small className="d-block text-muted">{option.hint}</small>}
          </div>
        ))}
      </div>
      <span className="visually-hidden" role="status" aria-live="polite">{status}</span>
    </div>
  );
}
