import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Settings from '../../components/Settings';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../theme/ThemeContext';
import { applyStoredMotion, MOTION_KEY, prefersReducedMotion } from '../../util/motion';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../theme/ThemeContext', () => ({ useTheme: vi.fn() }));

const setPreference = vi.fn();
function mockOsReduce(on) {
  window.matchMedia = vi.fn((query) => ({ matches: on && query.includes('reduce'), addEventListener() {}, removeEventListener() {} }));
}

beforeEach(() => {
  useAuth.mockReturnValue({ profile: { _id: 'u1', name: 'Ada', token: 't' }, updateProfile: vi.fn(), setProfile: vi.fn() });
  useTheme.mockReturnValue({ preference: 'system', resolved: 'dark', setPreference, syncError: false });
  localStorage.clear();
  delete document.documentElement.dataset.motion;
  mockOsReduce(false);
});

describe('Settings › Appearance (I-09.21)', () => {
  test('accessible radio group with three preview tiles', async () => {
    const { container } = render(<Settings setOpenSettings={vi.fn()} tab="appearance" />);
    const group = screen.getByRole('group', { name: 'Theme' });
    const radios = screen.getAllByRole('radio');
    expect(radios.map((r) => r.value)).toEqual(['light', 'dark', 'system']);
    expect(screen.getByRole('radio', { name: 'System' })).toBeChecked();
    expect(group).toContainElement(radios[0]);
    expect(screen.getByTestId('theme-tile-light').querySelector('[data-bs-theme="light"]')).not.toBeNull();
    expect(screen.getByTestId('theme-tile-system').querySelectorAll('[data-bs-theme]')).toHaveLength(2);
    userEvent.click(screen.getByRole('radio', { name: 'Dark' }));
    expect(setPreference).toHaveBeenCalledWith('dark');
    expect(await axeViolations(container)).toEqual([]);
  });

  test('reduce motion is kept on this device and marks <html>', () => {
    render(<Settings setOpenSettings={vi.fn()} tab="appearance" />);
    const toggle = screen.getByLabelText('Reduce motion');
    expect(toggle).not.toBeChecked();
    expect(prefersReducedMotion()).toBe(false);
    userEvent.click(toggle);
    expect(localStorage.getItem(MOTION_KEY)).toBe('reduce');
    expect(document.documentElement.dataset.motion).toBe('reduce');
    expect(prefersReducedMotion()).toBe(true);
    userEvent.click(toggle);
    expect(localStorage.getItem(MOTION_KEY)).toBeNull();
    expect(document.documentElement.dataset.motion).toBeUndefined();
  });

  test('the OS setting shows the toggle on and locked; the stored choice applies at start-up', () => {
    mockOsReduce(true);
    render(<Settings setOpenSettings={vi.fn()} tab="appearance" />);
    expect(screen.getByLabelText('Reduce motion')).toBeChecked();
    expect(screen.getByLabelText('Reduce motion')).toBeDisabled();
    expect(screen.getByText('Your device already asks for less motion, so animations stay off.')).toBeInTheDocument();
    localStorage.setItem(MOTION_KEY, 'reduce');
    applyStoredMotion();
    expect(document.documentElement.dataset.motion).toBe('reduce');
  });
});
