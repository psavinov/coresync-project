import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { DEFAULT_LANGUAGE } from '../i18n';

// One lazy chunk per language (I-01.09); I-01.17 fills the RU/ES lists with published translations.
const files = import.meta.glob('../locales/*/quotes.json');

export function loadQuotes(lang) {
  const load = files[`../locales/${lang}/quotes.json`] || files[`../locales/${DEFAULT_LANGUAGE}/quotes.json`];
  return load().then((mod) => mod.default || mod);
}

/**
 * A motivational quote (`{ text, author }`) for `kind` (value | goal | action) in the active language, picked
 * once per mount (FE-14) and re-picked from the new list when the language changes. Null while loading.
 * Languages without their own list fall back to English.
 */
export default function useQuote(kind) {
  const { i18n } = useTranslation();
  const lang = String(i18n.language || DEFAULT_LANGUAGE).split('-')[0];
  const [pick] = useState(Math.random);
  const [quote, setQuote] = useState(null);

  useEffect(() => {
    let alive = true;
    loadQuotes(lang).then(async (quotes) => {
      const list = quotes[kind]?.length ? quotes[kind] : (await loadQuotes(DEFAULT_LANGUAGE))[kind] || [];
      if (alive) setQuote(list.length ? list[Math.floor(pick * list.length)] : null);
    }).catch(() => { if (alive) setQuote(null); });
    return () => { alive = false; };
  }, [lang, kind, pick]);

  return quote;
}
