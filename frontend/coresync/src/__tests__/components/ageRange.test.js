import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Settings, { EDITABLE_FIELDS } from '../../components/Settings';
import { useAuth } from '../../context/AuthContext';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../components/AccountSecurity', () => ({ default: () => null }));
vi.mock('../../components/PrivacySettings', () => ({ default: () => null }));

// I-05.21 (data minimisation): gender and age range are no longer asked for, anywhere.
describe('retired profile fields', () => {
  test('settings neither show nor send gender or age range', () => {
    const auth = { profile: { _id: 'u1', name: 'Ada', email: 'a@x.io', gender: 'female', age_range: '25-34' },
      updateProfile: vi.fn(), setProfile: vi.fn() };
    useAuth.mockReturnValue(auth);
    render(<Settings setOpenSettings={vi.fn()} />);
    for (const tab of ['Profile', 'Social & privacy', 'Account']) {
      userEvent.click(screen.getByRole('tab', { name: tab }));
      expect(screen.queryByLabelText(/gender/i)).toBeNull();
      expect(screen.queryByLabelText(/age range/i)).toBeNull();
    }
    expect(EDITABLE_FIELDS).not.toContain('gender');
    expect(EDITABLE_FIELDS).not.toContain('age_range');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const update = auth.updateProfile.mock.calls[0][2];
    expect(update).not.toHaveProperty('gender');
    expect(update).not.toHaveProperty('age_range');
  });
});
