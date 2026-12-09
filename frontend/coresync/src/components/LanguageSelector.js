import React from 'react';
import Dropdown from 'react-bootstrap/Dropdown';
import { useTranslation } from 'react-i18next';
import Icon from './common/Icon';
import { LANGUAGES, LANGUAGE_FLAGS, PSEUDO_LANGUAGE, SELECTABLE_LANGUAGES, setLanguage } from '../i18n';
import { useLanguageSync } from './LanguageSync';

/**
 * Each language is named in itself (plans/01 §1.3, glossary §3.8). Its flag (LANGUAGE_FLAGS) is decoration only:
 * hidden from assistive tech, so the option's name stays the language name, not "flag: United States, English".
 */
export const LANGUAGE_NAMES = {
  en: 'English', ru: 'Русский', es: 'Español',
  ...(import.meta.env.DEV ? { [PSEUDO_LANGUAGE]: 'Pseudo (en-XA, dev)' } : {}),   // dropped from production builds
};

/** A language name with its flag in front; the flag is decoration, so the accessible name stays the language name. */
export function FlagLabel({ code, children }) {
  const flag = LANGUAGE_FLAGS[code];
  return <>{flag && <span aria-hidden="true">{flag}&nbsp;</span>}{children}</>;
}

/**
 * Header language menu (I-01.04): globe + ISO code; options in their own language with `lang` attributes.
 * Switching is instant (no reload) and remembered on this device; I-01.06 also saves it to the account.
 */
export default function LanguageSelector({ className = '', variant = 'link', onChange }) {
  const { t, i18n } = useTranslation('common');
  const saveChoice = useLanguageSync();   // account sync when signed in (I-01.06)
  // `language`, not `resolvedLanguage`: the latter stays "en" while a translation is still missing.
  const base = String(i18n.language || '').split('-')[0];
  const current = i18n.language === PSEUDO_LANGUAGE ? PSEUDO_LANGUAGE : (LANGUAGES.includes(base) ? base : 'en');
  const code = current.toUpperCase();   // in the DOM, not CSS: the name must contain the visible text (WCAG 2.5.3)
  const label = t('language.label', { name: LANGUAGE_NAMES[current], code });

  const choose = (lang) => {
    setLanguage(lang);
    saveChoice(lang);
    onChange?.(lang);
  };

  return (
    <Dropdown className={className} align="end">
      <Dropdown.Toggle variant={variant} className="cs-language-toggle p-0 border-0" aria-label={label} title={label}>
        <Icon name="globe" /><span className="ms-1" aria-hidden="true">{code}</span>
      </Dropdown.Toggle>
      <Dropdown.Menu>
        {SELECTABLE_LANGUAGES.map((lang) => (
          <Dropdown.Item
            key={lang}
            as="button"
            role="menuitemradio"
            aria-checked={lang === current}
            active={lang === current}
            lang={lang}
            onClick={() => choose(lang)}
            className="d-flex align-items-center gap-2"
          >
            <span className="flex-grow-1"><FlagLabel code={lang}>{LANGUAGE_NAMES[lang]}</FlagLabel></span>
            {lang === current && <Icon name="checkmark" />}
          </Dropdown.Item>
        ))}
      </Dropdown.Menu>
    </Dropdown>
  );
}
