import { useEffect, useId, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Form from 'react-bootstrap/Form';
import Button from 'react-bootstrap/Button';
import { getPlaceAPICall, searchPlacesAPICall } from '../../util/api/places.api';

const MIN_CHARS = 2;
const DEBOUNCE_MS = 250;

/**
 * City picker (I-05.19, plans/05 §5.6): an ARIA 1.2 combobox over `GET /places` (local GeoNames import). Replaces
 * "Locate me": no browser geolocation, no coordinates, no third-party lookup. The chosen city's GeoNames id is the
 * value; its country follows on the server. Results credit GeoNames (CC BY 4.0).
 */
export default function CityPicker({ token, value, onChange, disabled = false }) {
  const { t, i18n } = useTranslation('settings');
  const lang = String(i18n.language || 'en').split('-')[0];
  const ids = useId();
  const listId = `${ids}-cities`;
  const [query, setQuery] = useState('');
  const [selectedName, setSelectedName] = useState('');
  const [items, setItems] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [error, setError] = useState('');
  const requestNo = useRef(0);

  useEffect(() => {                                  // name of the stored city, in the current language
    let alive = true;
    if (!value) { setSelectedName(''); return undefined; }
    getPlaceAPICall(token, value, lang).then((place) => { if (alive) setSelectedName(label(place)); }).catch(() => {});
    return () => { alive = false; };
  }, [token, value, lang]);

  useEffect(() => {
    const q = query.trim();
    if (q.length < MIN_CHARS) { setItems([]); return undefined; }
    const mine = ++requestNo.current;
    const timer = setTimeout(() => {
      searchPlacesAPICall(token, q, { lang })
        .then(({ items: found }) => {
          if (mine !== requestNo.current) return;     // an older answer arriving late
          setItems(found || []);
          setActive(found?.length ? 0 : -1);
          setOpen(true);
          setError('');
        })
        .catch(() => { if (mine === requestNo.current) setError(t('city.search_failed')); });
    }, DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [query, token, lang, t]);

  const choose = (place) => {
    setOpen(false);
    setQuery('');
    setItems([]);
    setSelectedName(label(place));
    onChange(place.id);
  };

  const onKeyDown = (event) => {
    if (event.key === 'ArrowDown') { event.preventDefault(); setOpen(true); setActive((i) => Math.min(items.length - 1, i + 1)); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); setActive((i) => Math.max(0, i - 1)); }
    else if (event.key === 'Enter' && open && items[active]) { event.preventDefault(); choose(items[active]); }
    else if (event.key === 'Escape') { setOpen(false); }
  };

  const showList = open && query.trim().length >= MIN_CHARS;
  return (
    <Form.Group className="mb-3 position-relative" controlId={`${ids}-city`}>
      <Form.Label>{t('city.label')}</Form.Label>
      {value && selectedName && (
        <div className="d-flex align-items-center gap-2 mb-2" data-testid="city-current">
          <span>{t('city.current', { city: selectedName })}</span>
          <Button size="sm" variant="outline-secondary" onClick={() => onChange(null)} disabled={disabled}>
            {t('city.clear')}
          </Button>
        </div>
      )}
      <Form.Control
        type="text"
        role="combobox"
        autoComplete="off"
        aria-autocomplete="list"
        aria-expanded={showList}
        aria-controls={listId}
        aria-activedescendant={showList && active >= 0 ? `${listId}-${active}` : undefined}
        aria-describedby={`${ids}-city-help`}
        placeholder={t('city.placeholder')}
        value={query}
        disabled={disabled}
        onChange={(event) => setQuery(event.target.value)}
        onKeyDown={onKeyDown}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
      />
      {showList && (
        <div id={listId} role="listbox" aria-label={t('city.label')} className="list-group position-absolute w-100 shadow-sm"
          style={{ zIndex: 10, maxHeight: '16rem', overflowY: 'auto' }}>
          {items.length === 0 && <div className="list-group-item text-muted" role="presentation">{t('city.none')}</div>}
          {items.map((place, index) => (
            <div key={place.id} id={`${listId}-${index}`} role="option" aria-selected={index === active} tabIndex={-1}
              className={`list-group-item list-group-item-action ${index === active ? 'active' : ''}`}
              onMouseDown={(event) => { event.preventDefault(); choose(place); }}>
              {label(place)}
            </div>
          ))}
          <div className="list-group-item small text-muted" role="presentation">{t('city.credit')}</div>
        </div>
      )}
      <Form.Text id={`${ids}-city-help`} className="fw-light helper-text" muted>{t('city.help')}</Form.Text>
      {error && <div className="text-danger small" role="alert">{error}</div>}
    </Form.Group>
  );
}

function label(place) {
  return [place?.name, place?.country].filter(Boolean).join(', ');
}
