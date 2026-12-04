import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Settings from '../../components/Settings';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';
import { ageRangeFor } from '../../util/dates';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const TODAY = new Date(2026, 10, 27);

describe('age range from the date of birth (B-008)', () => {
  test.each([
    ['2008-11-28', '0-17'], ['2008-11-27', '18-24'], ['2001-11-27', '25-34'], ['1990-01-02', '35-44'],
    ['1980-06-01', '45-54'], ['1970-06-01', '55-64'], ['1961-11-28', '55-64'], ['1961-11-27', '65+'],
  ])('ageRangeFor(%s) is %s', (dob, expected) => {
    expect(ageRangeFor(`${dob}T00:00:00`, TODAY)).toBe(expected);
  });

  test('no date, no range', () => expect(ageRangeFor(null, TODAY)).toBeNull());

  const renderSettings = (profile) => {
    const auth = { profile, setProfile: vi.fn(), updateProfile: vi.fn() };
    useAuth.mockImplementation(() => auth);
    render(<Settings setOpenSettings={vi.fn()} />);
    return auth;
  };

  test('changing the date of birth fills the age range, which is read-only and sent on save', () => {
    const auth = renderSettings({ ...PROFILE, age_range: null });
    const dob = new Date(); dob.setFullYear(dob.getFullYear() - 30); dob.setDate(dob.getDate() - 1);
    fireEvent.change(screen.getByLabelText('Date of birth'), { target: { value: dob.toISOString().slice(0, 10) } });
    userEvent.click(screen.getByText('Social & privacy'));
    const select = screen.getByLabelText('Age range');
    expect(select).toHaveValue('25-34');
    expect(select).toBeDisabled();
    expect(screen.getByText('Set from your date of birth.')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(auth.updateProfile.mock.calls[0][2].age_range).toBe('25-34');
  });

  test('without a date of birth the age range stays a free choice', () => {
    renderSettings({ ...PROFILE, date_of_birth: null, age_range: null });
    userEvent.click(screen.getByText('Social & privacy'));
    const select = screen.getByLabelText('Age range');
    expect(select).toBeEnabled();
    userEvent.selectOptions(select, '45-54');
    expect(select).toHaveValue('45-54');
  });
});
