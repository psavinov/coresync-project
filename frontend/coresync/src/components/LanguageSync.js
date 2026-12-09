import { useCallback, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useToast } from './feedback/FeedbackProvider';
import i18n, { LANGUAGES, PSEUDO_ENABLED, PSEUDO_LANGUAGE, setLanguage } from '../i18n';

export const LANGUAGE_PATCH_DEBOUNCE_MS = 500;

/**
 * Account ↔ device language (I-01.06). On login / session restore the account's `language` wins (and is
 * remembered locally); before login the device choice is used. Returns `saveChoice(lang)`, which the selector
 * calls: when signed in it PATCHes `language` (debounced) and shows an error toast if that fails.
 */
export function useLanguageSync() {
  const { profile, updateProfile } = useAuth() || {};
  const toast = useToast();
  const { t } = useTranslation('common');
  const accountLanguage = LANGUAGES.includes(profile?.language) ? profile.language : null;
  const timer = useRef(null);
  const pending = useRef(false);
  const profileRef = useRef(profile);
  profileRef.current = profile;

  useEffect(() => {
    // The pseudo-locale is a device-only dev choice: the account language doesn't override it.
    if (PSEUDO_ENABLED && i18n.language === PSEUDO_LANGUAGE) return;
    if (accountLanguage && !pending.current) setLanguage(accountLanguage);
  }, [accountLanguage, profile?._id]);

  useEffect(() => () => clearTimeout(timer.current), []);

  return useCallback((lang) => {
    const current = profileRef.current;
    if (!current?.token || !updateProfile || lang === PSEUDO_LANGUAGE) return;
    pending.current = true;
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      const latest = profileRef.current;
      if (!latest?.token) { pending.current = false; return; }
      updateProfile(latest._id, latest.token, { language: lang },
        () => { pending.current = false; },
        (error) => { pending.current = false; toast.error(error, t('language.save_failed')); });
    }, LANGUAGE_PATCH_DEBOUNCE_MS);
  }, [updateProfile, toast, t]);
}
