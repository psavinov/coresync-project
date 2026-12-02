import { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { categoryIcon, VALUE_CATEGORIES } from '../icons/categories';
import { getValueCatalogueAPICall } from '../util/api/value.api';
import { activeLanguage } from '../i18n';
import styles from './canvas.module.css';

export const SEARCH_DEBOUNCE_MS = 250;

/**
 * Value catalogue as chips grouped by category (I-03.11, plans/03 §3.6), with search in the UI language.
 * Each category is a labelled group of toggle buttons (`aria-pressed`): Tab moves between chips, Space/Enter
 * picks one. Hovering or focusing a chip shows its description in a polite live region. Values the user already
 * has are marked and can't be picked twice. `onSelect(entry)` gets `{ template_key, title, description, … }`.
 * `selectedKeys` marks several picks at once (the onboarding wizard, I-04.17).
 */
export default function ValueCatalogue({ inputId, selectedKey, selectedKeys = [], onSelect, ownedKeys = [], ownedTitles = [], inputProps = {} }) {
  const { t, i18n } = useTranslation('canvas');
  const lang = activeLanguage();
  const [query, setQuery] = useState('');
  const [debounced, setDebounced] = useState('');
  const [items, setItems] = useState(null);
  const [failed, setFailed] = useState(false);
  const [described, setDescribed] = useState(null);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(query.trim()), SEARCH_DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    let alive = true;
    getValueCatalogueAPICall(lang, debounced, (list) => { if (alive) { setItems(list); setFailed(false); } },
      () => { if (alive) setFailed(true); });
    return () => { alive = false; };
  }, [lang, debounced, i18n.language]);

  const owned = useMemo(() => ({
    keys: new Set(ownedKeys),
    titles: new Set(ownedTitles.map((title) => String(title).trim().toLowerCase())),
  }), [ownedKeys, ownedTitles]);
  const isOwned = (entry) => owned.keys.has(entry.template_key) || owned.titles.has(entry.title.trim().toLowerCase());

  const groups = VALUE_CATEGORIES.map((category) => ({ category, entries: (items || []).filter((e) => e.category === category) }))
    .filter((group) => group.entries.length);

  return (
    <div className={styles.catalogue}>
      <input id={inputId} type="search" className="form-control mb-2" placeholder={t('value.catalogue.search_placeholder')}
        value={query} onChange={(event) => setQuery(event.target.value)} autoComplete="off" {...inputProps} />
      {failed && <p role="alert" className="small text-danger">{t('value.catalogue.failed')}</p>}
      {!failed && items === null && <p className="small text-muted" role="status">{t('value.catalogue.loading')}</p>}
      {!failed && items && !items.length && <p className="small text-muted" role="status">{t('value.catalogue.no_results')}</p>}
      <div className={styles.catalogueGroups}>
        {groups.map(({ category, entries }) => (
          <div key={category} role="group" aria-labelledby={`catalogue-${category}`} className={styles.catalogueGroup}>
            <h3 id={`catalogue-${category}`} className={styles.catalogueHeading}>
              <Icon name={categoryIcon(category)} className="me-1" />{t(`category.${category}`)}
            </h3>
            <div className={styles.catalogueChips}>
              {entries.map((entry) => {
                const taken = isOwned(entry);
                const selected = entry.template_key === selectedKey || selectedKeys.includes(entry.template_key);
                return (
                  <button key={entry.template_key} type="button" className={styles.catalogueChip}
                    aria-pressed={selected} disabled={taken} title={entry.description}
                    aria-describedby="catalogue-description"
                    onClick={() => onSelect(entry)}
                    onFocus={() => setDescribed(entry)} onMouseEnter={() => setDescribed(entry)}>
                    {entry.title}
                    {taken && <span className="visually-hidden"> ({t('value.catalogue.owned')})</span>}
                    {taken && <Icon name="checkmark" className="ms-1" />}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
      <p id="catalogue-description" className={`${styles.catalogueDescription} small`} aria-live="polite">
        {described ? `${described.title}: ${described.description}` : ''}
      </p>
    </div>
  );
}
