import React, { useRef, useState } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import { HexColorPicker } from 'react-colorful';
import Form from 'react-bootstrap/Form';
import Button from 'react-bootstrap/Button';
import { VALUE_PALETTE, nearestPaletteColor } from '../../styles/palette';
import { bestTextContrast, getContrastColor, normalizeHex } from '../../util/colorUtil';
import styles from './ColorPicker.module.css';

const MIN_CONTRAST = 4.5;
const HEX_INPUT = /^#?[0-9a-f]{0,6}$/i;

/** Round colour dot for stripes/dots on neutral surfaces (plans/09 §9.3; used by the values grid, I-04.07). */
export function ColorDot({ color, size = '0.75rem', className = '' }) {
  return (
    <span
      aria-hidden="true"
      className={`d-inline-block rounded-circle ${className}`}
      style={{ width: size, height: size, background: color, border: '1px solid var(--cs-border-strong)' }}
    />
  );
}

/**
 * Value colour picker (plans/11 I-09.03): the 12 curated swatches first (a radio group:
 * arrow keys move, Space/Enter select), then "Custom colour" with a validated hex input
 * and a picker. A live "Aa" preview shows the text colour that will be used, and a custom
 * colour that no text colour can read at 4.5:1 gets a warning with the nearest palette swatch.
 */
export default function ColorPicker({ value, onChange, id = 'value-color' }) {
  const { t } = useTranslation('canvas');
  const color = normalizeHex(value) || '#ffffff';
  const inPalette = VALUE_PALETTE.find((c) => c.hex.toLowerCase() === color.toLowerCase());
  const [custom, setCustom] = useState(!inPalette && !!value);
  const [draft, setDraft] = useState(color);
  const refs = useRef([]);

  const pick = (hex) => {
    setDraft(hex);
    onChange(hex);
  };

  const onKeyDown = (event, index) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const next = (index + step + VALUE_PALETTE.length) % VALUE_PALETTE.length;
    refs.current[next]?.focus();
    pick(VALUE_PALETTE[next].hex);
  };

  const onHexInput = (event) => {
    const text = event.target.value;
    if (!HEX_INPUT.test(text)) return;
    setDraft(text.startsWith('#') ? text : `#${text}`);
    const hex = normalizeHex(text);
    if (hex && text.replace('#', '').length === 6) onChange(hex);
  };

  const hexValid = normalizeHex(draft) !== null && draft.replace('#', '').length === 6;
  const weak = custom && !inPalette && bestTextContrast(color) < MIN_CONTRAST;
  const suggestion = weak ? nearestPaletteColor(color) : null;
  // the roving tab stop is the selected swatch (or the first one)
  const tabbable = Math.max(VALUE_PALETTE.findIndex((c) => c.hex.toLowerCase() === color.toLowerCase()), 0);

  return (
    <div className="color-picker" id={id}>
      <div role="radiogroup" aria-label={t('value.editor.colour')} className="d-flex flex-wrap gap-2 mb-2">
        {VALUE_PALETTE.map((swatch, index) => {
          const selected = !!inPalette && inPalette.hex === swatch.hex;
          return (
            <button
              key={swatch.hex}
              ref={(el) => { refs.current[index] = el; }}
              type="button"
              role="radio"
              aria-checked={selected}
              aria-label={swatch.name}
              title={swatch.name}
              tabIndex={index === tabbable ? 0 : -1}
              onClick={() => { setCustom(false); pick(swatch.hex); }}
              onKeyDown={(event) => onKeyDown(event, index)}
              className={styles.colorSwatch}
              style={{
                background: swatch.hex, color: getContrastColor(swatch.hex),
                outline: selected ? '3px solid var(--cs-text)' : 'none', outlineOffset: 2,
              }}
            >
              {selected ? '✓' : ''}
            </button>
          );
        })}
      </div>

      <Button
        variant="link" size="sm" className="p-0 mb-2" aria-expanded={custom}
        aria-controls={`${id}-custom`} onClick={() => setCustom(!custom)}
      >
        {t('value.editor.custom_colour')}
      </Button>

      {custom && (
        <div id={`${id}-custom`} className="mb-2">
          <HexColorPicker color={color} onChange={pick} />
          <Form.Group className="mt-2" controlId={`${id}-hex`}>
            <Form.Label className="mb-1">{t('value.editor.hex')}</Form.Label>
            <Form.Control
              value={draft} onChange={onHexInput} maxLength={7} spellCheck={false} autoComplete="off"
              isInvalid={!hexValid} aria-invalid={!hexValid} aria-describedby={`${id}-hex-error`} style={{ maxWidth: '8rem' }}
            />
            <Form.Control.Feedback type="invalid" id={`${id}-hex-error`}>
              {t('value.editor.hex_invalid')}
            </Form.Control.Feedback>
          </Form.Group>
        </div>
      )}

      <div className="d-flex align-items-center gap-2">
        <span
          className={styles.colorPreview} data-testid="color-preview"
          style={{ background: color, color: getContrastColor(color) }}
        >
          Aa
        </span>
        <span className="small">{t('value.editor.preview')}</span>
      </div>

      {weak && (
        <div role="alert" className="small mt-2" style={{ color: 'var(--cs-warning-text)' }}>
          <Trans t={t} i18nKey="value.editor.low_contrast" values={{ suggestion: `${suggestion.name} (${suggestion.hex})` }}
            components={[<button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={() => { setCustom(false); pick(suggestion.hex); }}>{suggestion.name}</button>]} />
        </div>
      )}
    </div>
  );
}
