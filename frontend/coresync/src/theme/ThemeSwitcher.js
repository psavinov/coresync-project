import React from 'react';
import Dropdown from 'react-bootstrap/Dropdown';
import Icon from '../components/common/Icon';
import { useTheme } from './ThemeContext';

const OPTIONS = [
  { value: 'light', label: 'Light', icon: 'sun' },
  { value: 'dark', label: 'Dark', icon: 'moon' },
  { value: 'system', label: 'System', icon: 'monitor' },
];
const LABELS = Object.fromEntries(OPTIONS.map((o) => [o.value, o.label]));

/** Header theme menu (I-09.20): icon button + Light · Dark · System with a checkmark. */
export default function ThemeSwitcher({ className = '', variant = 'link' }) {
  const { preference, resolved, setPreference, syncError } = useTheme();
  const current = OPTIONS.find((o) => o.value === preference) || OPTIONS[2];
  const name = preference === 'system' ? `Theme: System (${resolved})` : `Theme: ${LABELS[preference]}`;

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
            <span className="flex-grow-1">{option.label}</span>
            {option.value === preference && <Icon name="checkmark" />}
          </Dropdown.Item>
        ))}
        {syncError && (
          <Dropdown.ItemText className="text-danger small" role="status">Couldn't save to your account; it applies on this device.</Dropdown.ItemText>
        )}
      </Dropdown.Menu>
    </Dropdown>
  );
}
