import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render, screen } from '@testing-library/react';
import { FieldError } from '../../components/common/FormErrors';

const SRC = resolve(__dirname, '../..');
const read = (file) => readFileSync(resolve(SRC, file), 'utf8');

describe('form controls (DS-11)', () => {
  test('a field error shows a decorative icon next to the message', () => {
    render(<FieldError id="title-error">Give the goal a title.</FieldError>);
    const error = document.getElementById('title-error');
    expect(error).toHaveTextContent('Give the goal a title.');
    expect(error.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
    expect(screen.getByText('Give the goal a title.')).toBeInTheDocument();
  });

  test('switches only for settings that apply at once: forms saved with a button use checkboxes', () => {
    for (const file of ['canvas/GoalEditor.js', 'canvas/ActionEditor.js', 'components/Signup.js', 'components/CookieConsent.js']) {
      expect([file, /type="switch"/.test(read(file))]).toEqual([file, false]);
    }
    // Settings: the Profile / Account tabs save with a button; their news opt-in is a checkbox.
    expect(read('components/Settings.js')).not.toMatch(/type="switch"\s*\n\s*id="custom-switch"/);
  });

  test('40 px controls, Border-strong outline, filled in Night, token autofill and error colours', () => {
    const css = read('styles/vendor.css');
    expect(css).toMatch(/\.form-control,\s*\.form-select {[^}]*min-height: 2\.5rem;[^}]*border-color: var\(--cs-border-strong\)/);
    expect(css).toMatch(/\[data-bs-theme="dark"\] \.form-control,\s*\[data-bs-theme="dark"\] \.form-select {\s*background-color: var\(--cs-surface-2\)/);
    expect(css).toMatch(/-webkit-autofill[\s\S]*?-webkit-text-fill-color: var\(--cs-text\)/);
    expect(css).toMatch(/--bs-form-invalid-color: var\(--cs-danger\)/);
    expect(read('components/common/Combobox.module.css')).toMatch(/border-radius: var\(--cs-radius-md\);[\s\S]*?box-shadow: var\(--cs-shadow-md\)/);
  });
});
