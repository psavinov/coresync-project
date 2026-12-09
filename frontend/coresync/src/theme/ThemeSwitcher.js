import React from 'react';
import Dropdown from 'react-bootstrap/Dropdown';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { useTheme } from './ThemeContext';

const OPTIONS = [
  { value: 'light', labelKey: 'theme.light', icon: 'sun' },
  { value: 'dark', labelKey: 'theme.dark', icon: 'moon' },
  { value: 'system', labelKey: 'theme.system', icon: 'monitor' },
];

/** Header theme menu (I-09.20): icon button + Light · Dark · System with a checkmark. */
export default function ThemeSwitcher({ className = '', variant = 'link' }) {
  const { preference, resolved, setPreference, syncError } = useTheme();
  const { t } = useTranslation('common');
  const current = OPTIONS.find((o) => o.value === preference) || OPTIONS[2];
  const name = preference === 'system'
    ? t('theme.label_system', { resolved: t(`theme.${resolved}`).toLowerCase() })
    : t('theme.label', { name: t(current.labelKey) });

  return (
    <Dropdown className={className} align="end">
      <Dropdown.Toggle variant={variant} className="cs-theme-toggle p-0 border-0" aria-label={name} title={name}>
        <Icon name={current.icon} />
      </Dropdown.Toggle>
      <Dropdown.Menu>
        {OPTIONS.map((option) => (
          <Dropdown.Item
            key={option.value}
            as="button"
            role="menuitemradio"
            aria-checked={option.value === preference}
            active={option.value === preference}
            onClick={() => setPreference(option.value)}
            className="d-flex align-items-center gap-2"
          >
            <Icon name={option.icon} />
            <span className="flex-grow-1">{t(option.labelKey)}</span>
            {option.value === preference && <Icon name="checkmark" />}
          </Dropdown.Item>
        ))}
        {syncError && (
          <Dropdown.ItemText className="text-danger small" role="status">{t('theme.sync_failed')}</Dropdown.ItemText>
        )}
      </Dropdown.Menu>
    </Dropdown>
  );
}
