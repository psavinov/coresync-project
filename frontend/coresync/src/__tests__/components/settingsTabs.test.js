import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import Settings, { resolveSettingsTab, SETTINGS_TABS } from '../../components/Settings';
import { useAuth } from '../../context/AuthContext';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../components/AccountSecurity', () => ({ default: () => <div>security panel</div> }));
vi.mock('../../components/PrivacySettings', () => ({ default: () => <div>privacy panel</div> }));
vi.mock('../../components/profile/SocialPrivacySettings', () => ({ default: () => <div>social panel</div> }));
vi.mock('../../components/NotificationSettings', () => ({ default: () => <div>notifications panel</div> }));

const PROFILE = { _id: 'u1', name: 'Ada', email: 'ada@example.com', token: 't' };

function Routed({ tab }) {
  const location = useLocation();
  return (
    <>
      <span data-testid="path">{location.pathname}</span>
      <Settings tab={tab} onTabChange={vi.fn()} setOpenSettings={vi.fn()} />
    </>
  );
}

describe('settings tabs as routes (I-05.16)', () => {
  beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE, updateProfile: vi.fn(), setProfile: vi.fn() }));

  test('tab names, aliases for old links, unknown → profile', () => {
    expect(SETTINGS_TABS).toEqual(['profile', 'social', 'account', 'notifications', 'language', 'appearance']);
    expect(resolveSettingsTab('security')).toBe('account');
    expect(resolveSettingsTab('privacy')).toBe('social');
    expect(resolveSettingsTab('general')).toBe('profile');
    expect(resolveSettingsTab('nope')).toBe('profile');
    expect(resolveSettingsTab(undefined)).toBe('profile');
  });

  test.each([
    ['profile', () => screen.getByLabelText('Name')],
    ['social', () => screen.getByText('privacy panel')],
    ['account', () => screen.getByText('security panel')],
    ['notifications', () => screen.getByText('notifications panel')],
    ['language', () => screen.getByRole('radio', { name: 'Español' })],   // flag is aria-hidden
    ['appearance', () => screen.getByLabelText('Dark')],
  ])('a deep link to /settings/%s opens that tab', (tab, find) => {
    render(<MemoryRouter initialEntries={[`/settings/${tab}`]}><Routes>
      <Route path="/settings/:tab" element={<Routed tab={tab} />} />
    </Routes></MemoryRouter>);
    expect(screen.getByRole('tab', { selected: true })).toHaveTextContent(
      { profile: 'Profile', social: 'Social & privacy', account: 'Account', notifications: 'Notifications', language: 'Language',
        appearance: 'Appearance' }[tab]);
    expect(find()).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Save' }) === null).toBe(['social', 'notifications', 'language', 'appearance'].includes(tab));
  });

  test('[B-071] an empty Name is shown next to the field and not sent; from the Account tab it goes back to Profile', async () => {
    const updateProfile = vi.fn();
    const onTabChange = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, name: '' }, updateProfile, setProfile: vi.fn() });
    render(<Settings tab="profile" onTabChange={onTabChange} setOpenSettings={vi.fn()} />);
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const name = screen.getByLabelText('Name');
    expect(name).toHaveAttribute('aria-invalid', 'true');
    expect(document.getElementById('username-error')).toHaveTextContent('Enter your name.');
    expect(updateProfile).not.toHaveBeenCalled();
    await waitFor(() => expect(name).toHaveFocus());
    expect(onTabChange).toHaveBeenCalledWith('profile');
    userEvent.type(name, 'Ada');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(updateProfile).toHaveBeenCalled();
  });

  test('choosing a tab reports it to the router', () => {
    const onTabChange = vi.fn();
    render(<Settings tab="profile" onTabChange={onTabChange} setOpenSettings={vi.fn()} />);
    userEvent.click(screen.getByRole('tab', { name: 'Appearance' }));
    expect(onTabChange).toHaveBeenCalledWith('appearance');
  });
});
